#!/usr/bin/env python3
"""Robot V3 API Server with TPU Vision and Sensor Fusion"""

from flask import Flask, request, jsonify
import io
import base64
import time
import logging
import cv2

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Initialize controllers (lazy loading)
arm_controller = None
base_controller = None
camera = None
ball_detector = None
ultrasonic_sensor = None
sensor_fusion = None

def get_arm():
    global arm_controller
    if arm_controller is None:
        from motion import ArmController
        arm_controller = ArmController()
        logger.info("Arm controller initialized")
    return arm_controller

def get_base():
    global base_controller
    if base_controller is None:
        from motion import BaseController
        base_controller = BaseController()
        logger.info("Base controller initialized")
    return base_controller

def get_camera():
    global camera
    if camera is None:
        from picamera2 import Picamera2
        camera = Picamera2()
        camera.configure(camera.create_still_configuration())
        camera.start()
        time.sleep(1)
        logger.info("Camera initialized")
    return camera

def get_detector():
    global ball_detector
    if ball_detector is None:
        from vision.detector import BallDetector
        ball_detector = BallDetector()
        logger.info("TPU Ball detector initialized")
    return ball_detector

def get_ultrasonic():
    global ultrasonic_sensor
    if ultrasonic_sensor is None:
        from perception import UltrasonicSensor
        ultrasonic_sensor = UltrasonicSensor(echo_pin=8, trigger_pin=11)
        logger.info("Ultrasonic sensor initialized")
    return ultrasonic_sensor

def get_fusion():
    global sensor_fusion
    if sensor_fusion is None:
        from perception import SensorFusion
        sensor_fusion = SensorFusion(
            ultrasonic=get_ultrasonic(),
            camera=get_camera(),
            detector=get_detector()
        )
        logger.info("Sensor fusion initialized")
    return sensor_fusion

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "robot-v3", "tpu": "available"})

@app.route("/capture", methods=["GET"])
def capture():
    """Capture image from camera"""
    try:
        cam = get_camera()
        buffer = io.BytesIO()
        cam.capture_file(buffer, format="jpeg")
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.read()).decode("utf-8")
        return jsonify({"status": "success", "image": img_base64})
    except Exception as e:
        logger.error(f"Capture error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/move", methods=["POST"])
def move():
    """Move robot base"""
    try:
        data = request.json or {}
        speed = data.get("speed", 0.5)
        duration = data.get("duration", 1.0)
        result = get_base().move(speed, duration)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Move error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/turn", methods=["POST"])
def turn():
    """Turn robot"""
    try:
        data = request.json or {}
        direction = data.get("direction", "left")
        speed = data.get("speed", 0.5)
        duration = data.get("duration", 0.5)
        result = get_base().turn(direction, speed, duration)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Turn error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/stop", methods=["POST"])
def stop():
    """Stop robot"""
    try:
        result = get_base().stop()
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/arm/home", methods=["POST"])
def arm_home():
    """Move arm to home position"""
    try:
        result = get_arm().home()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Arm home error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/arm/move", methods=["POST"])
def arm_move():
    """Move arm joint"""
    try:
        data = request.json or {}
        joint = data.get("joint")
        angle = data.get("angle", 90)
        result = get_arm().move_joint(joint, angle)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Arm move error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/arm/grab", methods=["POST"])
def arm_grab():
    """Grab with gripper"""
    try:
        result = get_arm().grab()
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/arm/release", methods=["POST"])
def arm_release():
    """Release gripper"""
    try:
        result = get_arm().release()
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/arm/status", methods=["GET"])
def arm_status():
    """Get arm status"""
    try:
        result = get_arm().get_status()
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/status", methods=["GET"])
def status():
    """Get robot status"""
    return jsonify({
        "status": "ok",
        "arm_initialized": arm_controller is not None,
        "base_initialized": base_controller is not None,
        "camera_initialized": camera is not None,
        "detector_initialized": ball_detector is not None,
        "ultrasonic_initialized": ultrasonic_sensor is not None,
        "fusion_initialized": sensor_fusion is not None
    })

# ============== TPU Vision Endpoints ==============

@app.route("/detect", methods=["GET", "POST"])
def detect():
    """
    Detect objects using TPU

    Query params / JSON:
        threshold: Detection confidence (default 0.3)
        balls_only: Only return ball detections (default true)
    """
    try:
        if request.method == "POST":
            data = request.json or {}
        else:
            data = {}

        threshold = float(data.get("threshold", request.args.get("threshold", 0.3)))
        balls_only_str = str(data.get("balls_only", request.args.get("balls_only", "true")))
        balls_only = balls_only_str.lower() != "false"

        # Capture frame
        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Detect
        detector = get_detector()
        if balls_only:
            detections = detector.detect(frame_bgr, threshold=threshold, balls_only=True)
        else:
            detections = detector.detect_any_object(frame_bgr, threshold=threshold)

        return jsonify({
            "status": "success",
            "count": len(detections),
            "detections": detections
        })

    except Exception as e:
        logger.error(f"Detection error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/detect_with_image", methods=["GET"])
def detect_with_image():
    """Detect and return annotated image"""
    try:
        threshold = float(request.args.get("threshold", 0.3))

        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        detector = get_detector()
        balls = detector.detect(frame_bgr, threshold=threshold, balls_only=True)
        all_objects = detector.detect_any_object(frame_bgr, threshold=threshold)

        # Draw detections
        h, w = frame_bgr.shape[:2]
        for ball in balls:
            box = ball['box']
            x1, y1 = int(box[1] * w), int(box[0] * h)
            x2, y2 = int(box[3] * w), int(box[2] * h)
            cv2.rectangle(frame_bgr, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame_bgr, f"Ball: {ball['score']:.2f}", (x1, y1-5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        _, buffer = cv2.imencode('.jpg', frame_bgr)
        img_base64 = base64.b64encode(buffer).decode('utf-8')

        return jsonify({
            "status": "success",
            "balls": balls,
            "all_objects": all_objects[:10],
            "image": img_base64
        })

    except Exception as e:
        logger.error(f"Detect with image error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/grab_ball_vision", methods=["POST"])
def grab_ball_vision():
    """
    Vision-guided ball grabbing using TPU detection

    Replaces unreliable ultrasonic distance sensing.
    """
    try:
        logger.info("Starting vision-guided grab...")

        from vision.grab_with_vision import VisionGrabber
        grabber = VisionGrabber()
        result = grabber.find_and_grab_ball()
        grabber.cleanup()

        logger.info(f"Vision grab result: {result}")
        return jsonify(result)

    except Exception as e:
        logger.error(f"Vision grab error: {e}")
        return jsonify({
            "success": False,
            "phase": "init",
            "message": str(e)
        }), 500

@app.route("/calibrate_distance", methods=["POST"])
def calibrate_distance():
    """
    Calibrate distance estimation

    JSON: { "actual_distance_cm": 30 }
    """
    try:
        import math

        data = request.json or {}
        actual_distance = data.get("actual_distance_cm")

        if actual_distance is None:
            return jsonify({
                "status": "error",
                "message": "Please provide actual_distance_cm"
            }), 400

        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        detector = get_detector()
        balls = detector.detect(frame_bgr, threshold=0.3, balls_only=True)

        if not balls:
            return jsonify({
                "status": "error",
                "message": "No ball detected. Place a ball in view."
            }), 400

        ball = balls[0]
        measured_size = ball['size']
        k = actual_distance * math.sqrt(measured_size)

        return jsonify({
            "status": "success",
            "actual_distance_cm": actual_distance,
            "measured_size": measured_size,
            "calibration_k": k,
            "note": "Update estimate_distance() in detector.py with this k value"
        })

    except Exception as e:
        logger.error(f"Calibration error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ============== Sensor Fusion Endpoints ==============

@app.route("/ultrasonic", methods=["GET"])
def ultrasonic():
    """
    Get ultrasonic distance reading with Kalman filtering

    Returns:
        raw: Raw distance in cm
        filtered: Kalman-filtered distance in cm
        velocity: Estimated velocity in cm/s
    """
    try:
        sensor = get_ultrasonic()
        filtered, raw = sensor.measure_with_raw()
        velocity = sensor.get_velocity()

        return jsonify({
            "status": "success",
            "raw": round(raw, 1),
            "filtered": round(filtered, 1),
            "velocity": round(velocity, 1)
        })

    except Exception as e:
        logger.error(f"Ultrasonic error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/ultrasonic/test", methods=["GET"])
def ultrasonic_test():
    """
    Run ultrasonic sensor test with statistics

    Query params:
        samples: Number of samples (default 30)
        interval: Interval between samples in ms (default 100)
    """
    try:
        import numpy as np

        samples = int(request.args.get("samples", 30))
        interval_ms = int(request.args.get("interval", 100))
        interval = interval_ms / 1000.0

        sensor = get_ultrasonic()

        raw_values = []
        filtered_values = []

        for _ in range(samples):
            filtered, raw = sensor.measure_with_raw()
            raw_values.append(raw)
            filtered_values.append(filtered)
            time.sleep(interval)

        raw_arr = np.array(raw_values)
        filtered_arr = np.array(filtered_values)
        raw_std = float(np.std(raw_arr))
        filtered_std = float(np.std(filtered_arr))

        noise_reduction = (1 - filtered_std/raw_std)*100 if raw_std > 0 else 0

        return jsonify({
            "status": "success",
            "samples": samples,
            "raw_mean": round(float(np.mean(raw_arr)), 1),
            "raw_std": round(raw_std, 2),
            "filtered_mean": round(float(np.mean(filtered_arr)), 1),
            "filtered_std": round(filtered_std, 2),
            "noise_reduction_pct": round(noise_reduction, 1)
        })

    except Exception as e:
        logger.error(f"Ultrasonic test error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/perceive_fused", methods=["GET", "POST"])
def perceive_fused():
    """
    Get fused perception from camera + ultrasonic

    Returns world model with:
        - Detected objects with fused distances
        - Ultrasonic readings (raw and filtered)
        - Closest obstacle distance
    """
    try:
        fusion = get_fusion()
        world = fusion.update()

        return jsonify({
            "status": "success",
            "world": world.to_dict()
        })

    except Exception as e:
        logger.error(f"Perceive fused error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/perceive", methods=["GET", "POST"])
def perceive():
    """
    MCP-compatible perception endpoint using Gemini vision.

    Returns PerceptionResult format expected by MCP:
        success: bool
        timestamp: number
        scene: SceneUnderstanding
        objects: DetectedObject[]
        world_state: WorldState
        pose: {pitch, roll, yaw}
        position: {x, y, z}
        confidence: number
        image_base64?: string
    """
    try:
        import google.generativeai as genai
        import json as json_module

        data = request.json or {}
        focus = data.get("focus", request.args.get("focus", ""))
        include_image = data.get("include_image", False)

        # Capture image
        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Get ultrasonic distance
        try:
            sensor = get_ultrasonic()
            ultrasonic_dist = sensor.measure()
        except:
            ultrasonic_dist = 100.0  # default

        # Encode image for Gemini
        _, buffer = cv2.imencode('.jpg', frame_bgr)
        img_bytes = buffer.tobytes()

        # Configure Gemini
        genai.configure(api_key=os.getenv('GEMINI_API_KEY', 'your_gemini_api_key_here'))
        model = genai.GenerativeModel('gemini-2.0-flash')

        # Build prompt for MCP-compatible format
        prompt = f"""You are a robot vision system. Analyze this image and return a JSON response.

Focus: {focus if focus else 'general scene analysis'}

Return JSON with this EXACT structure (no markdown):
{{
  "description": "Brief description of what the robot sees",
  "objects": [
    {{
      "id": "obj_1",
      "name": "object name",
      "description": "detailed description",
      "relative_position": "left/center-left/center/center-right/right",
      "estimated_distance": "very_near/near/medium/far",
      "size": "small/medium/large",
      "graspable": true/false,
      "grasp_suggestion": "how to grasp if graspable"
    }}
  ],
  "spatial_relations": ["object A is to the left of object B"],
  "hazards": ["any dangers or obstacles"],
  "navigation_suggestions": ["move forward", "turn left to avoid obstacle"]
}}

Only return valid JSON."""

        # Call Gemini
        import PIL.Image
        pil_image = PIL.Image.open(io.BytesIO(img_bytes))
        response = model.generate_content([prompt, pil_image])

        # Parse response
        response_text = response.text.strip()
        if response_text.startswith("```"):
            lines = response_text.split("```")
            if len(lines) > 1:
                response_text = lines[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
        response_text = response_text.strip()

        try:
            gemini_data = json_module.loads(response_text)
        except:
            gemini_data = {
                "description": response_text[:200] if response_text else "Unable to analyze scene",
                "objects": [],
                "spatial_relations": [],
                "hazards": [],
                "navigation_suggestions": []
            }

        # Convert to MCP DetectedObject format
        mcp_objects = []
        for i, obj in enumerate(gemini_data.get("objects", [])):
            mcp_obj = {
                "id": obj.get("id", f"obj_{i+1}"),
                "name": obj.get("name", "unknown"),
                "description": obj.get("description", ""),
                "position": {
                    "relative": obj.get("relative_position", "center"),
                    "estimated_distance": obj.get("estimated_distance", "medium"),
                },
                "size": obj.get("size", "medium"),
                "graspable": obj.get("graspable", False),
                "grasp_suggestion": obj.get("grasp_suggestion"),
                "confidence": 0.8
            }
            mcp_objects.append(mcp_obj)

        # Build MCP SceneUnderstanding
        scene = {
            "description": gemini_data.get("description", ""),
            "objects": mcp_objects,
            "spatial_relations": gemini_data.get("spatial_relations", []),
            "hazards": gemini_data.get("hazards", []),
            "navigation_suggestions": gemini_data.get("navigation_suggestions", [])
        }

        # Build MCP WorldState
        world_state = {
            "robot": {
                "position": {"x": 0, "y": 0, "yaw": 0},
                "orientation": {"pitch": 0, "roll": 0},
                "status": "ready"
            },
            "environment": {
                "description": gemini_data.get("description", ""),
                "hazards": gemini_data.get("hazards", [])
            },
            "objects": mcp_objects,
            "obstacles": [
                {"direction": "front", "distance": ultrasonic_dist, "danger": "low" if ultrasonic_dist > 50 else "medium" if ultrasonic_dist > 20 else "high"}
            ] if ultrasonic_dist > 0 else [],
            "navigable": ultrasonic_dist > 30 if ultrasonic_dist > 0 else True
        }

        # Build full MCP PerceptionResult
        result = {
            "success": True,
            "timestamp": time.time(),
            "scene": scene,
            "objects": mcp_objects,
            "world_state": world_state,
            "pose": {"pitch": 0, "roll": 0, "yaw": 0},
            "position": {"x": 0, "y": 0, "z": 0},
            "confidence": 0.85,
            "ultrasonic_cm": round(ultrasonic_dist, 1)
        }

        if include_image:
            result["image_base64"] = base64.b64encode(img_bytes).decode('utf-8')

        return jsonify(result)

    except Exception as e:
        logger.error(f"Perceive error: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": time.time(),
            "scene": None,
            "objects": [],
            "world_state": None,
            "pose": {"pitch": 0, "roll": 0, "yaw": 0},
            "position": {"x": 0, "y": 0, "z": 0},
            "confidence": 0
        }), 500


@app.route("/locate", methods=["POST"])
def locate():
    """
    MCP-compatible locate endpoint - find specific object using Gemini vision.

    JSON:
        target: What to find (e.g., "yellow cylinder on black box")

    Returns:
        found: Whether target was located
        position: Position of target (left/center/right)
        distance: Estimated distance
        approach: Navigation suggestion
    """
    try:
        import google.generativeai as genai

        data = request.json or {}
        target = data.get("target", "")

        if not target:
            return jsonify({
                "status": "error",
                "message": "Please provide target to locate"
            }), 400

        # Capture image
        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # Get ultrasonic distance
        try:
            sensor = get_ultrasonic()
            ultrasonic_dist = sensor.measure()
        except:
            ultrasonic_dist = -1

        # Encode image
        _, buffer = cv2.imencode('.jpg', frame_bgr)
        img_bytes = buffer.tobytes()

        # Configure Gemini
        genai.configure(api_key=os.getenv('GEMINI_API_KEY', 'your_gemini_api_key_here'))
        model = genai.GenerativeModel('gemini-2.0-flash')

        prompt = f"""You are a robot vision system. Find this target in the image: "{target}"

Return JSON with this exact structure:
{{
  "found": true/false,
  "confidence": 0.0-1.0,
  "position": "left/center-left/center/center-right/right",
  "vertical_position": "top/middle/bottom",
  "distance": "very_near/near/medium/far/very_far",
  "distance_estimate_cm": estimated distance in centimeters,
  "description": "brief description of what you see",
  "approach_suggestion": "how to navigate to the target"
}}

Be specific about position. If not found, set found=false and explain why in description.
Only return valid JSON, no markdown."""

        # Call Gemini
        import PIL.Image
        pil_image = PIL.Image.open(io.BytesIO(img_bytes))
        response = model.generate_content([prompt, pil_image])

        # Parse response
        response_text = response.text.strip()
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
        response_text = response_text.strip()

        import json
        try:
            locate_data = json.loads(response_text)
        except:
            locate_data = {
                "found": False,
                "description": response_text
            }

        return jsonify({
            "status": "success",
            "target": target,
            "result": locate_data,
            "ultrasonic_cm": round(ultrasonic_dist, 1) if ultrasonic_dist > 0 else None
        })

    except Exception as e:
        logger.error(f"Locate error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/world", methods=["GET"])
def get_world():
    """
    Get current world model without updating

    Returns cached world model from last update
    """
    try:
        fusion = get_fusion()
        world = fusion.get_world()

        return jsonify({
            "status": "success",
            "world": world.to_dict()
        })

    except Exception as e:
        logger.error(f"Get world error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/find_object", methods=["POST"])
def find_object():
    """
    Find a specific object by class name

    JSON: { "class_name": "orange" }

    Returns the tracked object if found
    """
    try:
        data = request.json or {}
        class_name = data.get("class_name")

        if not class_name:
            return jsonify({
                "status": "error",
                "message": "Please provide class_name"
            }), 400

        fusion = get_fusion()
        world = fusion.update()
        obj = fusion.find_object_by_class(class_name)

        if obj is None:
            return jsonify({
                "status": "success",
                "found": False,
                "message": f"No {class_name} detected"
            })

        return jsonify({
            "status": "success",
            "found": True,
            "object": obj.to_dict()
        })

    except Exception as e:
        logger.error(f"Find object error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/objects_in_range", methods=["GET"])
def objects_in_range():
    """
    Get objects within a specified distance

    Query params:
        max_distance: Maximum distance in cm (default 100)
    """
    try:
        max_distance = float(request.args.get("max_distance", 100))

        fusion = get_fusion()
        world = fusion.update()
        objects = fusion.get_objects_in_range(max_distance)

        return jsonify({
            "status": "success",
            "max_distance": max_distance,
            "count": len(objects),
            "objects": [obj.to_dict() for obj in objects]
        })

    except Exception as e:
        logger.error(f"Objects in range error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/tracking_stats", methods=["GET"])
def tracking_stats():
    """
    Get object tracking statistics

    Returns:
        active_tracks: Number of active tracking targets
        confirmed_tracks: Number of confirmed tracks (after MIN_HITS)
        total_tracks_created: Total tracks created since startup
    """
    try:
        fusion = get_fusion()
        stats = fusion.get_tracking_stats()

        return jsonify({
            "status": "success",
            **stats
        })

    except Exception as e:
        logger.error(f"Tracking stats error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/free_directions", methods=["GET"])
def free_directions():
    """
    Get obstacle-free directions for navigation

    Returns:
        free_directions: List of angles (degrees) where no obstacles detected
        closest_obstacle: Distance to closest obstacle (cm)
    """
    try:
        fusion = get_fusion()
        world = fusion.update()

        return jsonify({
            "status": "success",
            "free_directions": [round(d, 1) for d in world.free_directions],
            "closest_obstacle": round(world.closest_obstacle, 1),
            "ultrasonic": round(world.ultrasonic_filtered, 1)
        })

    except Exception as e:
        logger.error(f"Free directions error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/best_direction", methods=["GET"])
def best_direction():
    """
    Get best direction to move (closest to straight ahead)

    Returns:
        direction: Best angle to move (degrees, 0 = straight)
        has_path: True if any free direction exists
    """
    try:
        fusion = get_fusion()
        world = fusion.update()
        best = fusion.get_best_free_direction()

        if best is None:
            return jsonify({
                "status": "success",
                "has_path": False,
                "direction": None,
                "message": "No clear path available"
            })

        return jsonify({
            "status": "success",
            "has_path": True,
            "direction": round(best, 1),
            "closest_obstacle": round(world.closest_obstacle, 1)
        })

    except Exception as e:
        logger.error(f"Best direction error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/calibrate_fusion", methods=["POST"])
def calibrate_fusion():
    """
    Calibrate sensor fusion distance estimation

    JSON: { "actual_distance_cm": 50 }

    Place an object at known distance and call this endpoint
    """
    try:
        import math

        data = request.json or {}
        actual_distance = data.get("actual_distance_cm")

        if actual_distance is None:
            return jsonify({
                "status": "error",
                "message": "Please provide actual_distance_cm"
            }), 400

        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        detector = get_detector()
        detections = detector.detect_any_object(frame_bgr, threshold=0.3)

        if not detections:
            return jsonify({
                "status": "error",
                "message": "No object detected. Place an object in view."
            }), 400

        det = detections[0]
        measured_size = det.get('size', 0.01)
        new_k = actual_distance * math.sqrt(measured_size)

        # Update fusion calibration
        fusion = get_fusion()
        fusion.calibrate_distance_k(actual_distance, measured_size)

        return jsonify({
            "status": "success",
            "actual_distance_cm": actual_distance,
            "measured_size": measured_size,
            "new_distance_k": round(new_k, 2),
            "object_class": det.get('class_name', 'unknown')
        })

    except Exception as e:
        logger.error(f"Calibrate fusion error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ============== Navigation Endpoints ==============

world_manager = None

def get_world_manager():
    global world_manager
    if world_manager is None:
        from perception.world_model import get_world_manager as _get_wm
        world_manager = _get_wm()
        logger.info("World manager initialized")
    return world_manager

@app.route("/nav/update", methods=["POST"])
def nav_update():
    """
    Update world model from current sensor fusion

    This should be called periodically to build obstacle map
    """
    try:
        fusion = get_fusion()
        world = fusion.update()

        wm = get_world_manager()
        wm.update_from_fusion(world.to_dict())

        return jsonify({
            "status": "success",
            "update_count": wm.update_count
        })

    except Exception as e:
        logger.error(f"Nav update error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/status", methods=["GET"])
def nav_status():
    """
    Get full navigation status

    Returns obstacle map, navigation state, tracked targets
    """
    try:
        wm = get_world_manager()
        return jsonify({
            "status": "success",
            **wm.get_status()
        })

    except Exception as e:
        logger.error(f"Nav status error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/obstacles", methods=["GET"])
def nav_obstacles():
    """
    Get obstacle map

    Query params:
        max_distance: Maximum distance in cm (default 150)
    """
    try:
        max_distance = float(request.args.get("max_distance", 150))

        wm = get_world_manager()
        obstacles = wm.obstacle_map.get_obstacles_in_range(max_distance)

        return jsonify({
            "status": "success",
            "count": len(obstacles),
            "obstacles": [obs.to_dict() for obs in obstacles]
        })

    except Exception as e:
        logger.error(f"Nav obstacles error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/set_target", methods=["POST"])
def nav_set_target():
    """
    Set navigation target

    JSON: { "class_name": "orange" } - target by detected object class
    or
    JSON: { "x": 50, "y": 100 } - target by position (cm)
    """
    try:
        import numpy as np

        data = request.json or {}
        wm = get_world_manager()

        # First update world model
        fusion = get_fusion()
        world = fusion.update()
        wm.update_from_fusion(world.to_dict())

        class_name = data.get("class_name")
        if class_name:
            if wm.set_target_by_class(class_name):
                return jsonify({
                    "status": "success",
                    "target_set": True,
                    "class_name": class_name,
                    "navigation": wm.planner.get_state()
                })
            else:
                return jsonify({
                    "status": "success",
                    "target_set": False,
                    "message": f"No {class_name} currently tracked"
                })

        x = data.get("x")
        y = data.get("y")
        if x is not None and y is not None:
            wm.planner.set_target(np.array([x, y]), "position")
            return jsonify({
                "status": "success",
                "target_set": True,
                "position": [x, y],
                "navigation": wm.planner.get_state()
            })

        return jsonify({
            "status": "error",
            "message": "Provide class_name or x,y position"
        }), 400

    except Exception as e:
        logger.error(f"Nav set target error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/command", methods=["GET"])
def nav_command():
    """
    Get navigation command based on current state

    Returns recommended action (move/turn/stop) with direction and speed
    """
    try:
        # Update sensors
        fusion = get_fusion()
        world = fusion.update()

        wm = get_world_manager()
        wm.update_from_fusion(world.to_dict())

        # Get command
        cmd = wm.get_navigation_command(
            current_distance=world.closest_obstacle,
            free_directions=world.free_directions
        )

        return jsonify({
            "status": "success",
            "command": cmd,
            "navigation_state": wm.planner.state.value,
            "closest_obstacle": round(world.closest_obstacle, 1)
        })

    except Exception as e:
        logger.error(f"Nav command error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/execute", methods=["POST"])
def nav_execute():
    """
    Execute one navigation step

    Combines nav/command with actual robot movement
    """
    try:
        # Get navigation command
        fusion = get_fusion()
        world = fusion.update()

        wm = get_world_manager()
        wm.update_from_fusion(world.to_dict())

        cmd = wm.get_navigation_command(
            current_distance=world.closest_obstacle,
            free_directions=world.free_directions
        )

        result = {"command": cmd, "executed": False}

        # Execute command
        if cmd["action"] == "move":
            if cmd["speed"] < 0:
                # Backward
                get_base().move(abs(cmd["speed"]), 0.3)
            else:
                get_base().move(cmd["speed"], 0.5)
            result["executed"] = True

        elif cmd["action"] == "turn":
            direction = "left" if cmd["direction"] < 0 else "right"
            # Convert angle to duration (rough estimate)
            duration = abs(cmd["direction"]) / 90 * 0.5
            get_base().turn(direction, 0.5, duration)
            result["executed"] = True

        elif cmd["action"] == "stop":
            get_base().stop()
            result["executed"] = True

        return jsonify({
            "status": "success",
            **result,
            "navigation_state": wm.planner.state.value
        })

    except Exception as e:
        logger.error(f"Nav execute error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/clear", methods=["POST"])
def nav_clear():
    """
    Clear navigation state (obstacles, target, history)
    """
    try:
        wm = get_world_manager()
        wm.clear()

        return jsonify({
            "status": "success",
            "message": "Navigation state cleared"
        })

    except Exception as e:
        logger.error(f"Nav clear error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/nav/path_clear", methods=["GET"])
def nav_path_clear():
    """
    Check if path in a direction is clear

    Query params:
        angle: Direction angle in degrees (default 0 = straight)
        distance: Check distance in cm (default 50)
    """
    try:
        angle = float(request.args.get("angle", 0))
        distance = float(request.args.get("distance", 50))

        wm = get_world_manager()

        # Update first
        fusion = get_fusion()
        world = fusion.update()
        wm.update_from_fusion(world.to_dict())

        is_clear = wm.obstacle_map.is_path_clear(angle, distance)

        return jsonify({
            "status": "success",
            "angle": angle,
            "distance": distance,
            "is_clear": is_clear
        })

    except Exception as e:
        logger.error(f"Nav path clear error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ============== Adaptive Speed Control Endpoints ==============

@app.route("/nav/adaptive_speed", methods=["GET"])
def adaptive_speed_status():
    """Get adaptive speed controller status"""
    try:
        wm = get_world_manager()
        stats = wm.get_speed_stats()

        return jsonify({
            "status": "success",
            "speed": stats
        })

    except Exception as e:
        logger.error(f"Adaptive speed status error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/adaptive_speed/reset", methods=["POST"])
def adaptive_speed_reset():
    """Reset adaptive speed to base value"""
    try:
        wm = get_world_manager()
        wm.reset_speed()

        return jsonify({
            "status": "success",
            "speed": wm.get_current_speed()
        })

    except Exception as e:
        logger.error(f"Adaptive speed reset error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/adaptive_speed/evaluate", methods=["POST"])
def adaptive_speed_evaluate():
    """
    Evaluate movement efficiency and adjust speed

    JSON:
        speed: Speed used (0-1)
        duration: Duration (seconds)
        distance_before: Ultrasonic distance before move (cm)
        distance_after: Ultrasonic distance after move (cm)
    """
    try:
        data = request.json or {}

        required = ["speed", "duration", "distance_before", "distance_after"]
        for key in required:
            if key not in data:
                return jsonify({
                    "status": "error",
                    "message": f"Missing required field: {key}"
                }), 400

        wm = get_world_manager()
        result = wm.evaluate_movement(
            float(data["speed"]),
            float(data["duration"]),
            float(data["distance_before"]),
            float(data["distance_after"])
        )

        return jsonify({
            "status": "success",
            "result": result,
            "current_speed": wm.get_current_speed()
        })

    except Exception as e:
        logger.error(f"Adaptive speed evaluate error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/friction", methods=["GET"])
def friction_status():
    """Get friction detection status"""
    try:
        wm = get_world_manager()
        friction = wm.get_friction_status()

        return jsonify({
            "status": "success",
            "friction": friction
        })

    except Exception as e:
        logger.error(f"Friction status error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ============== Turn Speed Control Endpoints ==============

@app.route("/nav/turn_speed", methods=["GET"])
def turn_speed_status():
    """
    Get turn speed controller status (V1 compatibility)

    Returns turn speed independently from move speed
    """
    try:
        wm = get_world_manager()
        stats = wm.get_speed_stats()

        return jsonify({
            "status": "success",
            "turn_speed": stats.get("turn_speed", 0.8),
            "move_speed": stats.get("current_speed", 0.8),
            "turn_stuck_count": stats.get("turn_stuck_count", 0),
            "turn_adjustments": stats.get("turn_adjustments", 0)
        })

    except Exception as e:
        logger.error(f"Turn speed status error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/turn_params", methods=["GET"])
def turn_params_status():
    """
    Get turn parameters V2 (speed + duration)

    Returns both turn speed and turn duration, which are adjusted automatically
    based on turn success/failure detection.
    """
    try:
        wm = get_world_manager()
        speed, duration = wm.get_turn_params()
        stats = wm.get_turn_stats()

        return jsonify({
            "status": "success",
            "turn_speed": speed,
            "turn_duration": duration,
            "stats": stats
        })

    except Exception as e:
        logger.error(f"Turn params status error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/evaluate_turn", methods=["POST"])
def evaluate_turn():
    """
    Evaluate turn success and adjust turn parameters V2

    JSON (V2 - recommended):
        distance_before: float - ultrasonic distance before turn (cm)
        distance_after: float - ultrasonic distance after turn (cm)
        direction: str - "left" or "right" (optional)

    JSON (V1 - legacy):
        turned: bool - whether the turn was successful
        direction: str - "left" or "right" (optional)

    V2 automatically detects turn success by ultrasonic change (> 10cm = success).
    If turn failed multiple times, both turn speed AND duration will be increased.
    """
    try:
        data = request.json or {}
        direction = data.get("direction", "unknown")

        wm = get_world_manager()

        # Check if V2 parameters are provided
        if "distance_before" in data and "distance_after" in data:
            # V2 mode: use distance change detection
            distance_before = float(data["distance_before"])
            distance_after = float(data["distance_after"])

            result = wm.evaluate_turn_v2(distance_before, distance_after, direction)

            return jsonify({
                "status": "success",
                "version": "v2",
                **result
            })
        else:
            # V1 mode: use boolean turned flag
            turned = data.get("turned", False)
            result = wm.evaluate_turn(turned, direction)

            return jsonify({
                "status": "success",
                "version": "v1",
                **result
            })

    except Exception as e:
        logger.error(f"Evaluate turn error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/execute_adaptive", methods=["POST"])
def nav_execute_adaptive():
    """
    Execute one navigation step with adaptive speed + duration feedback (V2)

    This endpoint:
    1. Gets perception data
    2. Gets navigation command using adaptive speed (move) or turn params (turn)
    3. Executes movement with adaptive turn duration
    4. Measures result (distance change for move, ultrasonic change for turn)
    5. Updates speed AND duration based on success

    V2 improvements:
    - Turn uses both adaptive speed AND duration
    - Turn success detected by ultrasonic change (> 10cm = success)
    - Duration increased first, then speed (more effective strategy)
    """
    try:
        wm = get_world_manager()
        fusion = get_fusion()
        base = get_base()

        # 1. Update perception
        world = fusion.update()
        wm.update_from_fusion(world.to_dict())

        # 2. Get current adaptive speeds
        move_speed = wm.get_current_speed()
        turn_speed, turn_duration = wm.get_turn_params()

        # 3. Get navigation command
        ultrasonic = world.ultrasonic_filtered
        free_dirs = []  # TODO: calculate from obstacle map

        cmd = wm.get_navigation_command(ultrasonic, free_dirs)

        # 4. Record distance before
        distance_before = ultrasonic

        # 5. Execute command with appropriate speed and duration
        turn_dir = None

        if cmd["action"] == "move":
            direction = cmd.get("direction", 0)
            if abs(direction) < 15:  # Forward
                cmd["speed"] = move_speed  # Use move speed
                base.move(cmd["speed"], cmd.get("duration", 1.0))
            else:  # Need to turn first - use move_with_steering
                turn_dir = "right" if direction > 0 else "left"
                cmd["speed"] = turn_speed
                cmd["duration"] = turn_duration  # Use adaptive turn duration
                base.move_with_steering(turn_speed, turn_dir, turn_duration, steer_power=100)
        elif cmd["action"] == "turn":
            turn_dir = "right" if cmd.get("direction", 0) > 0 else "left"
            cmd["speed"] = turn_speed
            cmd["duration"] = turn_duration  # Use adaptive turn duration
            base.move_with_steering(turn_speed, turn_dir, turn_duration, steer_power=100)
        elif cmd["action"] == "stop":
            base.stop()

        # 6. Wait and measure after
        time.sleep(0.3)
        world_after = fusion.update()
        distance_after = world_after.ultrasonic_filtered

        # 7. Evaluate and adjust parameters
        eval_result = {}

        if cmd["action"] == "move" and abs(cmd.get("direction", 0)) < 15:
            # Forward movement - evaluate move efficiency
            eval_result = wm.evaluate_movement(
                cmd["speed"],
                cmd.get("duration", 1.0),
                distance_before,
                distance_after
            )
            eval_result["type"] = "move"
        elif cmd["action"] == "turn" or (cmd["action"] == "move" and turn_dir):
            # Turn action - evaluate using V2 (distance change detection)
            turn_eval_result = wm.evaluate_turn_v2(
                distance_before,
                distance_after,
                turn_dir or "unknown"
            )

            eval_result = {
                "type": "turn",
                **turn_eval_result
            }

        # Get updated turn params after evaluation
        new_turn_speed, new_turn_duration = wm.get_turn_params()

        return jsonify({
            "status": "success",
            "command": cmd,
            "distance_before": round(distance_before, 1),
            "distance_after": round(distance_after, 1),
            "evaluation": eval_result,
            "move_speed": wm.get_current_speed(),
            "turn_speed": new_turn_speed,
            "turn_duration": new_turn_duration,
            "friction": wm.get_friction_status()
        })

    except Exception as e:
        logger.error(f"Nav execute adaptive error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ============== V3: Smart Turn and Navigation Endpoints ==============


def locate_target(target: str) -> dict:
    """
    Helper function to locate target using Gemini vision.

    Returns dict with 'result' containing position, distance, etc.
    """
    import google.generativeai as genai
    import PIL.Image
    import json as json_module

    cam = get_camera()
    frame = cam.capture_array()
    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    _, buffer = cv2.imencode('.jpg', frame_bgr)
    img_bytes = buffer.tobytes()

    genai.configure(api_key=os.getenv('GEMINI_API_KEY', 'your_gemini_api_key_here'))
    model = genai.GenerativeModel('gemini-2.0-flash')

    prompt = f"""Find this target in the image: "{target}"

Return JSON with this exact structure:
{{
  "found": true/false,
  "confidence": 0.0-1.0,
  "position": "far-left/left/center-left/center/center-right/right/far-right",
  "distance_estimate_cm": estimated distance in centimeters,
  "description": "brief description"
}}

Be specific about position using the 7-level scale.
Only return valid JSON, no markdown."""

    pil_image = PIL.Image.open(io.BytesIO(img_bytes))
    response = model.generate_content([prompt, pil_image])

    response_text = response.text.strip()
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
    response_text = response_text.strip()

    try:
        locate_data = json_module.loads(response_text)
    except:
        locate_data = {
            "found": False,
            "position": "center",
            "distance_estimate_cm": 100,
            "description": response_text
        }

    return {"result": locate_data}


@app.route("/nav/predict_turn", methods=["POST"])
def nav_predict_turn():
    """
    V3: Predict turn parameters based on visual position

    JSON:
        position: Target position (left/center/right/etc.)

    Returns:
        direction: Turn direction
        duration: Predicted turn duration
        target_angle: Target turn angle
        confidence: Prediction confidence
    """
    try:
        data = request.json or {}
        position = data.get("position", "center")

        wm = get_world_manager()
        result = wm.predict_turn(position)

        return jsonify({
            "status": "success",
            **result
        })

    except Exception as e:
        logger.error(f"Predict turn error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/calibrate_turn", methods=["POST"])
def nav_calibrate_turn():
    """
    V3: Calibrate turn speed using actual measurement

    JSON:
        position_before: Position before turn
        position_after: Position after turn
        duration: Actual turn duration (seconds)

    Returns:
        actual_angle: Calculated turn angle
        measured_speed: Measured turn speed (deg/s)
        new_angle_per_second: Updated calibration value
    """
    try:
        data = request.json or {}
        position_before = data.get("position_before")
        position_after = data.get("position_after")
        duration = data.get("duration", 0)

        if not position_before or not position_after:
            return jsonify({
                "status": "error",
                "message": "Provide position_before and position_after"
            }), 400

        wm = get_world_manager()
        result = wm.calibrate_turn(position_before, position_after, float(duration))

        return jsonify({
            "status": "success",
            **result
        })

    except Exception as e:
        logger.error(f"Calibrate turn error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/smart_turn", methods=["POST"])
def nav_smart_turn():
    """
    V3: Smart turn to target with real-time visual correction

    This endpoint:
    1. Locates target
    2. Predicts turn time
    3. Executes turn with periodic visual checks
    4. Stops when target reaches center
    5. Auto-calibrates turn speed

    JSON:
        target: Target description (e.g., "yellow cylinder")
        timeout: Maximum turn time (seconds, default 5)

    Returns:
        success: Whether target was centered
        initial_position: Starting position
        final_position: Ending position
        predicted_duration: Predicted turn time
        actual_duration: Actual turn time
        calibration: Calibration update info
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow object")
        timeout = float(data.get("timeout", 5.0))

        wm = get_world_manager()
        base = get_base()

        # 1. Initial locate
        locate_result = locate_target(target)
        if not locate_result["result"].get("found", False):
            return jsonify({
                "status": "success",
                "action": "target_not_found",
                "result": locate_result["result"]
            })

        initial_position = locate_result["result"]["position"]
        distance = locate_result["result"].get("distance_estimate_cm", 100)

        # 2. Prepare smart turn
        prep = wm.prepare_smart_turn(initial_position, timeout)

        if not prep["needs_turn"]:
            return jsonify({
                "status": "success",
                "action": "no_turn_needed",
                "position": initial_position,
                "distance": distance
            })

        direction = prep["direction"]
        predicted_duration = prep["predicted_duration"]

        # 3. Start turn
        wm.start_smart_turn(target, direction, predicted_duration, timeout)

        # Get V2 adaptive turn params for power
        turn_speed, _ = wm.get_turn_params()

        # Use move_with_steering for this robot (requires forward + steering together)
        # Execute in short bursts with visual feedback
        start_time = time.time()
        step_duration = 1.0  # Each turn step is 1.0 seconds (increased from 0.5)
        final_position = initial_position

        try:
            while True:
                # Execute short turn step using move_with_steering
                # This robot needs forward motion to turn effectively
                base.move_with_steering(
                    speed=turn_speed,
                    direction=direction,
                    duration=step_duration,
                    steer_power=100
                )

                # Check position after each step
                check_result = locate_target(target)
                current_position = check_result["result"].get("position", "center")
                final_position = current_position

                # Check if should stop
                progress = wm.check_smart_turn_progress(current_position)

                elapsed = progress["elapsed_time"]
                logger.info(f"Smart turn: {elapsed:.1f}s, pos={current_position}, reason={progress['reason']}")

                if progress["should_stop"]:
                    break

        finally:
            # Stop motors
            base.stop()

        # 4. Finish turn
        actual_duration = time.time() - start_time
        result = wm.finish_smart_turn(initial_position, final_position, actual_duration)

        return jsonify({
            "status": "success",
            "action": f"turn_{direction}",
            **result,
            "distance": distance
        })

    except Exception as e:
        logger.error(f"Smart turn error: {e}")
        # Make sure motors stop on error
        try:
            get_base().stop()
        except:
            pass
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/step_to_target", methods=["POST"])
def nav_step_to_target():
    """
    V3: Execute one step of closed-loop navigation

    This is a simple step-based approach:
    1. Locate target
    2. If not centered, turn using V2 adaptive params
    3. If centered, move forward

    JSON:
        target: Target description
        turn_step: Turn duration (seconds, default 0.8)
        move_step: Move duration (seconds, default 1.0)
        goal_distance: Target distance (cm, default 10)

    Returns:
        action: What was done (turn_left/turn_right/move/reached)
        position: Current target position
        distance: Current distance to target
        reached: Whether goal was reached
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow object")
        turn_step = float(data.get("turn_step", 0.8))
        move_step = float(data.get("move_step", 1.0))
        goal_distance = float(data.get("goal_distance", 10))

        wm = get_world_manager()
        base = get_base()

        # 1. Locate target
        locate_result = locate_target(target)
        result_data = locate_result["result"]

        if not result_data.get("found", False):
            return jsonify({
                "status": "success",
                "action": "target_not_found",
                "position": None,
                "distance": None,
                "reached": False
            })

        position = result_data.get("position", "center")
        distance = result_data.get("distance_estimate_cm", 100)

        # 2. Check if reached
        if distance < goal_distance:
            return jsonify({
                "status": "success",
                "action": "reached",
                "position": position,
                "distance": distance,
                "reached": True
            })

        # 3. Get V2 adaptive turn params
        turn_speed, turn_duration = wm.get_turn_params()

        # 4. Execute action (use move_with_steering for turning)
        action = "none"
        if "left" in position and position != "center-left":
            # Need to turn left - use move_with_steering
            actual_duration = max(turn_step, turn_duration)
            base.move_with_steering(turn_speed, "left", actual_duration, steer_power=100)
            action = "turn_left"
        elif "right" in position and position != "center-right":
            # Need to turn right - use move_with_steering
            actual_duration = max(turn_step, turn_duration)
            base.move_with_steering(turn_speed, "right", actual_duration, steer_power=100)
            action = "turn_right"
        else:
            # Centered enough, move forward
            move_speed = wm.get_current_speed()
            base.move(move_speed, move_step)
            action = "move_forward"

        return jsonify({
            "status": "success",
            "action": action,
            "position": position,
            "distance": distance,
            "reached": False,
            "turn_speed": turn_speed,
            "turn_duration": turn_duration if "turn" in action else None,
            "move_speed": wm.get_current_speed() if action == "move_forward" else None
        })

    except Exception as e:
        logger.error(f"Step to target error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/auto_navigate", methods=["POST"])
def nav_auto_navigate():
    """
    V3: Automatic closed-loop navigation to target

    Repeatedly:
    1. Locate target
    2. Turn if not centered
    3. Move forward if centered
    4. Stop when close enough

    JSON:
        target: Target description
        goal_distance: Target distance (cm, default 10)
        max_steps: Maximum navigation steps (default 20)

    Returns:
        success: Whether target was reached
        steps: List of navigation steps taken
        final_distance: Final distance to target
        total_steps: Number of steps taken
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow object")
        goal_distance = float(data.get("goal_distance", 10))
        max_steps = int(data.get("max_steps", 20))

        wm = get_world_manager()
        base = get_base()

        steps = []
        final_distance = None

        for i in range(max_steps):
            # Locate
            locate_result = locate_target(target)
            result_data = locate_result["result"]

            if not result_data.get("found", False):
                step = {
                    "step": i + 1,
                    "action": "target_lost",
                    "position": None,
                    "distance": None
                }
                steps.append(step)
                # Try to continue
                continue

            position = result_data.get("position", "center")
            distance = result_data.get("distance_estimate_cm", 100)
            final_distance = distance

            step = {
                "step": i + 1,
                "position": position,
                "distance": distance
            }

            # Check if reached
            if distance < goal_distance:
                step["action"] = "reached"
                steps.append(step)
                return jsonify({
                    "status": "success",
                    "success": True,
                    "steps": steps,
                    "final_distance": distance,
                    "total_steps": i + 1
                })

            # Get V2 adaptive params
            turn_speed, turn_duration = wm.get_turn_params()

            # Execute action (use move_with_steering for turning)
            if "left" in position and position != "center-left":
                base.move_with_steering(turn_speed, "left", turn_duration, steer_power=100)
                step["action"] = "turn_left"
            elif "right" in position and position != "center-right":
                base.move_with_steering(turn_speed, "right", turn_duration, steer_power=100)
                step["action"] = "turn_right"
            else:
                move_speed = wm.get_current_speed()
                base.move(move_speed, 1.0)
                step["action"] = "move_forward"

            steps.append(step)
            time.sleep(0.3)  # Stabilization

        # Max steps exceeded
        return jsonify({
            "status": "success",
            "success": False,
            "steps": steps,
            "final_distance": final_distance,
            "total_steps": max_steps,
            "reason": "max_steps_exceeded"
        })

    except Exception as e:
        logger.error(f"Auto navigate error: {e}")
        try:
            get_base().stop()
        except:
            pass
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/smart_navigate", methods=["POST"])
def nav_smart_navigate():
    """
    V3: Smart navigation using predictive turn + closed-loop

    Combines smart turn (with real-time visual correction) and forward movement.

    JSON:
        target: Target description
        goal_distance: Target distance (cm, default 10)
        max_steps: Maximum navigation steps (default 20)

    Returns:
        success: Whether target was reached
        steps: List of navigation steps
        final_distance: Final distance to target
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow object")
        goal_distance = float(data.get("goal_distance", 10))
        max_steps = int(data.get("max_steps", 20))

        wm = get_world_manager()
        base = get_base()

        steps = []
        final_distance = None

        for i in range(max_steps):
            # Locate
            locate_result = locate_target(target)
            result_data = locate_result["result"]

            if not result_data.get("found", False):
                step = {
                    "step": i + 1,
                    "action": "target_lost",
                    "position": None,
                    "distance": None
                }
                steps.append(step)
                continue

            position = result_data.get("position", "center")
            distance = result_data.get("distance_estimate_cm", 100)
            final_distance = distance

            step = {
                "step": i + 1,
                "position": position,
                "distance": distance
            }

            # Check if reached
            if distance < goal_distance:
                step["action"] = "reached"
                steps.append(step)
                return jsonify({
                    "status": "success",
                    "success": True,
                    "steps": steps,
                    "final_distance": distance,
                    "total_steps": i + 1
                })

            # Decide action
            if position not in ["center", "center-left", "center-right"]:
                # Need to turn - use smart turn with move_with_steering
                prep = wm.prepare_smart_turn(position, timeout=5.0)
                direction = prep["direction"]
                predicted_duration = prep["predicted_duration"]

                turn_speed, _ = wm.get_turn_params()

                wm.start_smart_turn(target, direction, predicted_duration, 5.0)

                # Execute turn with visual feedback using move_with_steering
                start_time = time.time()
                step_duration = 0.5
                final_pos = position

                try:
                    while True:
                        # Execute short turn step
                        base.move_with_steering(turn_speed, direction, step_duration, steer_power=100)

                        check_result = locate_target(target)
                        current_pos = check_result["result"].get("position", "center")
                        final_pos = current_pos

                        progress = wm.check_smart_turn_progress(current_pos)
                        if progress["should_stop"]:
                            break
                finally:
                    base.stop()

                actual_duration = time.time() - start_time
                turn_result = wm.finish_smart_turn(position, final_pos, actual_duration)

                step["action"] = f"smart_turn_{direction}"
                step["turn_result"] = turn_result
            else:
                # Centered - move forward
                move_speed = wm.get_current_speed()
                base.move(move_speed, 1.0)
                step["action"] = "move_forward"

            steps.append(step)
            time.sleep(0.3)

        return jsonify({
            "status": "success",
            "success": False,
            "steps": steps,
            "final_distance": final_distance,
            "total_steps": max_steps,
            "reason": "max_steps_exceeded"
        })

    except Exception as e:
        logger.error(f"Smart navigate error: {e}")
        try:
            get_base().stop()
        except:
            pass
        return jsonify({"status": "error", "message": str(e)}), 500


# ============== Safe Navigation with Collision Avoidance ==============

@app.route("/nav/safe_step", methods=["POST"])
def nav_safe_step():
    """
    安全导航单步 - 带碰撞避免和近距离减速

    安全特性:
    1. 距离 < 15cm 时停止 (碰撞避免)
    2. 距离 < 30cm 时减速
    3. 目标在侧面且很近时，先原地转向再前进
    4. 使用 steer_delay=1.0 确保转向有效

    JSON:
        target: 目标描述 (默认 "yellow cylinder")
        goal_distance: 目标距离 (cm, 默认 10)
        collision_distance: 碰撞停止距离 (cm, 默认 15)
        slow_distance: 减速距离 (cm, 默认 30)

    Returns:
        action: 执行的动作
        distance: 当前距离
        position: 目标位置
        speed_used: 使用的速度
        safety_stop: 是否因安全原因停止
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow cylinder")
        goal_distance = float(data.get("goal_distance", 10))
        collision_distance = float(data.get("collision_distance", 15))
        slow_distance = float(data.get("slow_distance", 30))

        base = get_base()
        wm = get_world_manager()

        # 1. 获取超声波距离
        ultrasonic = get_ultrasonic()
        us_distance, _ = ultrasonic.measure_with_raw()

        # 2. 碰撞检测 - 距离太近直接停止
        if us_distance < collision_distance:
            base.stop()
            return jsonify({
                "status": "success",
                "action": "safety_stop",
                "distance": us_distance,
                "position": None,
                "speed_used": 0,
                "safety_stop": True,
                "reason": f"Too close ({us_distance:.1f}cm < {collision_distance}cm)"
            })

        # 3. 定位目标
        locate_result = locate_target(target)
        result_data = locate_result["result"]

        if not result_data.get("found", False):
            return jsonify({
                "status": "success",
                "action": "target_not_found",
                "distance": us_distance,
                "position": None,
                "speed_used": 0,
                "safety_stop": False,
                "reached": False
            })

        position = result_data.get("position", "center")
        vision_distance = result_data.get("distance_estimate_cm", 100)

        # 使用超声波和视觉距离的较小值
        distance = min(us_distance, vision_distance) if us_distance > 0 else vision_distance

        # 4. 检查是否到达目标
        if distance < goal_distance:
            base.stop()
            return jsonify({
                "status": "success",
                "action": "reached",
                "distance": distance,
                "position": position,
                "speed_used": 0,
                "safety_stop": False,
                "reached": True
            })

        # 5. 计算安全速度
        if distance < slow_distance:
            # 近距离减速: 线性减速从 1.0 到 0.4
            speed_ratio = (distance - collision_distance) / (slow_distance - collision_distance)
            speed_ratio = max(0.4, min(1.0, speed_ratio))
            base_speed = 0.4 + 0.6 * speed_ratio
        else:
            base_speed = 1.0

        # 6. 决策并执行
        action = "none"
        speed_used = base_speed

        # 判断是否需要转向
        needs_turn = position in ["left", "right", "far-left", "far-right"]

        if needs_turn:
            # 目标在侧面 - 转向接近
            direction = "left" if "left" in position else "right"

            # 近距离时用较短的转向时间
            if distance < slow_distance:
                turn_duration = 0.8  # 近距离小步转
            else:
                turn_duration = 1.5  # 远距离大步转

            base.move_with_steering(
                speed=speed_used,
                direction=direction,
                duration=turn_duration,
                steer_delay=1.0  # 关键: 确保转向有效
            )
            action = f"turn_{direction}"

        else:
            # 目标在中心区域 - 直行
            # 近距离时用较短的移动时间
            if distance < slow_distance:
                move_duration = 0.3  # 近距离小步移动
            else:
                move_duration = 1.0  # 远距离正常移动

            base.move(speed_used, move_duration)
            action = "move_forward"

        # 7. 执行后再次检查距离
        time.sleep(0.1)
        us_after, _ = ultrasonic.measure_with_raw()

        return jsonify({
            "status": "success",
            "action": action,
            "distance": distance,
            "distance_after": us_after,
            "position": position,
            "speed_used": round(speed_used, 2),
            "safety_stop": False,
            "reached": False
        })

    except Exception as e:
        logger.error(f"Safe step error: {e}")
        try:
            get_base().stop()
        except:
            pass
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/safe_navigate", methods=["POST"])
def nav_safe_navigate():
    """
    安全自动导航 - 带碰撞避免的完整导航

    JSON:
        target: 目标描述
        goal_distance: 目标距离 (cm, 默认 10)
        max_steps: 最大步数 (默认 30)
        collision_distance: 碰撞停止距离 (cm, 默认 15)

    Returns:
        success: 是否到达目标
        steps: 执行的步骤
        final_distance: 最终距离
        safety_stopped: 是否因安全原因停止
    """
    try:
        data = request.json or {}
        target = data.get("target", "yellow cylinder")
        goal_distance = float(data.get("goal_distance", 10))
        max_steps = int(data.get("max_steps", 30))
        collision_distance = float(data.get("collision_distance", 15))

        base = get_base()
        ultrasonic = get_ultrasonic()
        wm = get_world_manager()

        steps = []
        final_distance = 999
        safety_stopped = False

        for i in range(max_steps):
            # 获取超声波距离
            us_distance, _ = ultrasonic.measure_with_raw()

            # 碰撞检测
            if us_distance < collision_distance:
                base.stop()
                steps.append({
                    "step": i + 1,
                    "action": "safety_stop",
                    "distance": us_distance,
                    "reason": "collision_avoidance"
                })
                safety_stopped = True
                final_distance = us_distance
                break

            # 定位目标
            locate_result = locate_target(target)
            result_data = locate_result["result"]

            if not result_data.get("found", False):
                steps.append({
                    "step": i + 1,
                    "action": "target_lost",
                    "distance": us_distance
                })
                # 尝试继续，可能只是暂时看不到
                time.sleep(0.5)
                continue

            position = result_data.get("position", "center")
            vision_distance = result_data.get("distance_estimate_cm", 100)
            distance = min(us_distance, vision_distance) if us_distance > 0 else vision_distance
            final_distance = distance

            step = {
                "step": i + 1,
                "position": position,
                "distance": round(distance, 1),
                "ultrasonic": round(us_distance, 1)
            }

            # 检查是否到达
            if distance < goal_distance:
                base.stop()
                step["action"] = "reached"
                steps.append(step)
                return jsonify({
                    "status": "success",
                    "success": True,
                    "steps": steps,
                    "final_distance": round(distance, 1),
                    "total_steps": i + 1,
                    "safety_stopped": False
                })

            # 计算安全速度
            slow_distance = 30
            if distance < slow_distance:
                speed_ratio = (distance - collision_distance) / (slow_distance - collision_distance)
                speed = max(0.4, min(1.0, 0.4 + 0.6 * speed_ratio))
            else:
                speed = 1.0

            # 执行动作
            needs_turn = position in ["left", "right", "far-left", "far-right"]

            if needs_turn:
                direction = "left" if "left" in position else "right"
                turn_duration = 0.8 if distance < slow_distance else 1.5

                base.move_with_steering(
                    speed=speed,
                    direction=direction,
                    duration=turn_duration,
                    steer_delay=1.0
                )
                step["action"] = f"turn_{direction}"
                step["speed"] = round(speed, 2)
            else:
                move_duration = 0.3 if distance < slow_distance else 1.0
                base.move(speed, move_duration)
                step["action"] = "move_forward"
                step["speed"] = round(speed, 2)

            steps.append(step)
            time.sleep(0.2)

        # 超过最大步数
        base.stop()
        return jsonify({
            "status": "success",
            "success": False,
            "steps": steps,
            "final_distance": round(final_distance, 1),
            "total_steps": max_steps,
            "safety_stopped": safety_stopped,
            "reason": "max_steps_exceeded"
        })

    except Exception as e:
        logger.error(f"Safe navigate error: {e}")
        try:
            get_base().stop()
        except:
            pass
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/test/move_with_steering", methods=["POST"])
def test_move_with_steering():
    """
    Test move_with_steering directly

    JSON:
        speed: Forward speed (0-1, default 0.8)
        direction: "left" or "right"
        duration: seconds (default 2)
        steer_power: 0-100 (default 100)
        steer_delay: Custom steering delay in seconds (default 1.0)
        turn_size: "small" (0.1s) or "large" (0.3s) - ignored if steer_delay set
    """
    try:
        data = request.json or {}
        speed = float(data.get("speed", 0.8))
        direction = data.get("direction", "right")
        duration = float(data.get("duration", 2.0))
        steer_power = int(data.get("steer_power", 100))
        steer_delay = data.get("steer_delay")
        if steer_delay is not None:
            steer_delay = float(steer_delay)
        turn_size = data.get("turn_size", "small")

        base = get_base()
        result = base.move_with_steering(
            speed=speed,
            direction=direction,
            duration=duration,
            steer_power=steer_power,
            steer_delay=steer_delay,
            turn_size=turn_size
        )

        return jsonify({
            "status": "success",
            **result
        })

    except Exception as e:
        logger.error(f"Test move_with_steering error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/smart_turn_stats", methods=["GET"])
def nav_smart_turn_stats():
    """
    V3: Get smart turn controller statistics

    Returns turn predictor and smart turn controller stats
    """
    try:
        wm = get_world_manager()

        return jsonify({
            "status": "success",
            "smart_turn": wm.get_smart_turn_stats(),
            "predictor": wm.get_predictor_stats()
        })

    except Exception as e:
        logger.error(f"Smart turn stats error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ============== TPU Steering Endpoints ==============

# TPU steering calculator instance
_tpu_steering = None

def get_tpu_steering():
    """Get or create TPU steering calculator"""
    global _tpu_steering
    if _tpu_steering is None:
        from perception.adaptive_speed import TPUSteeringCalculator
        # 使用 TurnPredictor 的标定值
        wm = get_world_manager()
        angle_per_second = wm.get_predictor_stats().get("angle_per_second", 17.4)
        _tpu_steering = TPUSteeringCalculator(angle_per_second=angle_per_second)
        logger.info(f"TPU steering calculator initialized: {angle_per_second:.1f}°/s")
    return _tpu_steering


@app.route("/nav/tpu_turn", methods=["POST"])
def nav_tpu_turn():
    """
    TPU 精确转向 - 使用 TPU 物体检测计算并执行转向

    原理:
    - TPU 检测物体 → 获取边界框
    - 边界框中心 x 坐标 → 计算角度偏移
    - 角度偏移 → 计算转向时间
    - 执行转向

    JSON:
        target_class: 目标类别 (如 "orange", "ball", "person")
        threshold: 检测阈值 (默认 0.3)
        execute: 是否执行转向 (默认 true)
        steer_delay: 转向延迟 (默认 1.0s)

    Returns:
        angle: 计算的转向角度 (度)
        direction: 转向方向 (left/right/center)
        duration: 转向时间 (秒)
        detection: 检测信息
        executed: 是否已执行转向
    """
    try:
        data = request.json or {}
        target_class = data.get("target_class", "orange")
        threshold = float(data.get("threshold", 0.3))
        execute = data.get("execute", True)
        steer_delay = float(data.get("steer_delay", 1.0))

        # 1. 捕获图像
        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # 2. TPU 检测
        detector = get_detector()
        detections = detector.detect_any_object(frame_bgr, threshold=threshold)

        if not detections:
            return jsonify({
                "status": "success",
                "found": False,
                "message": f"No objects detected (threshold={threshold})",
                "direction": "none",
                "angle": 0,
                "executed": False
            })

        # 3. 计算转向参数
        tpu_steering = get_tpu_steering()
        result = tpu_steering.calculate_from_detections(detections, target_class)

        if "error" in result:
            return jsonify({
                "status": "success",
                "found": False,
                "message": result["error"],
                "direction": "none",
                "angle": 0,
                "executed": False
            })

        # 4. 执行转向 (如果需要且方向不是 center)
        executed = False
        if execute and result["direction"] != "center":
            base = get_base()
            base.move_with_steering(
                speed=1.0,
                direction=result["direction"],
                duration=result["duration"],
                steer_delay=steer_delay
            )
            executed = True

        return jsonify({
            "status": "success",
            "found": True,
            "angle": result["angle"],
            "direction": result["direction"],
            "duration": result["duration"],
            "bbox_center_x": result["bbox_center_x"],
            "offset_ratio": result["offset_ratio"],
            "detection": result["detection"],
            "executed": executed,
            "steer_delay": steer_delay
        })

    except Exception as e:
        logger.error(f"TPU turn error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/tpu_turn_calculate", methods=["POST"])
def nav_tpu_turn_calculate():
    """
    TPU 转向计算 (仅计算，不执行)

    返回转向参数但不执行动作，用于预览或调试。

    JSON:
        target_class: 目标类别 (如 "orange", "ball")
        threshold: 检测阈值 (默认 0.3)

    Returns:
        angle: 计算的转向角度
        direction: 转向方向
        duration: 预测转向时间
        detection: 检测信息
    """
    try:
        data = request.json or {}
        target_class = data.get("target_class", "orange")
        threshold = float(data.get("threshold", 0.3))

        # 捕获图像
        cam = get_camera()
        frame = cam.capture_array()
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # TPU 检测
        detector = get_detector()
        detections = detector.detect_any_object(frame_bgr, threshold=threshold)

        if not detections:
            return jsonify({
                "status": "success",
                "found": False,
                "detections_count": 0,
                "message": "No objects detected"
            })

        # 计算转向参数
        tpu_steering = get_tpu_steering()
        result = tpu_steering.calculate_from_detections(detections, target_class)

        return jsonify({
            "status": "success",
            "found": "error" not in result,
            "detections_count": len(detections),
            **result
        })

    except Exception as e:
        logger.error(f"TPU turn calculate error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/tpu_steering_stats", methods=["GET"])
def nav_tpu_steering_stats():
    """
    获取 TPU 转向计算器状态

    Returns:
        angle_per_second: 转向速度 (度/秒)
        camera_fov: 相机视场角
        image_size: 图像尺寸
        deadzone: 死区角度
    """
    try:
        tpu_steering = get_tpu_steering()
        stats = tpu_steering.get_stats()

        return jsonify({
            "status": "success",
            **stats
        })

    except Exception as e:
        logger.error(f"TPU steering stats error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/nav/tpu_steering_calibrate", methods=["POST"])
def nav_tpu_steering_calibrate():
    """
    同步 TPU 转向计算器的标定值

    从 TurnPredictor 同步最新的 angle_per_second 值

    Returns:
        old_value: 旧的转向速度
        new_value: 新的转向速度
    """
    try:
        tpu_steering = get_tpu_steering()
        old_value = tpu_steering.angle_per_second

        # 从 TurnPredictor 获取最新标定值
        wm = get_world_manager()
        new_value = wm.get_predictor_stats().get("angle_per_second", 17.4)

        tpu_steering.update_calibration(new_value)

        return jsonify({
            "status": "success",
            "old_value": round(old_value, 1),
            "new_value": round(new_value, 1),
            "synced": True
        })

    except Exception as e:
        logger.error(f"TPU steering calibrate error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    logger.info("Starting Robot V3 API Server on port 5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
