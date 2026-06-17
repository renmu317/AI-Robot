"""
Multi-Sensor Fusion Module
Combines RPLIDAR, Ultrasonic, and Camera for comprehensive obstacle detection

KEY FIX: LIDAR mounted at 20cm height - misses low obstacles
Ultrasonic sensor is at bumper level (< 10cm) - PRIMARY for low obstacles!
"""

import time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class FusedObstacles:
    """Fused obstacle data from multiple sensors"""
    timestamp: float = 0

    # Front sector (most important for forward movement)
    front_distance: float = float('inf')  # Minimum of all front sensors
    front_source: str = 'none'            # Which sensor detected it

    # Side sectors
    front_left_distance: float = float('inf')
    front_right_distance: float = float('inf')
    left_distance: float = float('inf')
    right_distance: float = float('inf')
    back_distance: float = float('inf')

    # Navigation recommendations
    can_go_forward: bool = True
    can_go_backward: bool = True
    can_turn_left: bool = True
    can_turn_right: bool = True
    recommended_direction: str = 'forward'  # forward, left, right, backward, stop

    # Raw sensor data for debugging
    lidar_front: float = float('inf')
    ultrasonic_front: float = float('inf')
    camera_obstacle: bool = False

    # Low obstacle detection flag
    low_obstacle_detected: bool = False


class SensorFusion:
    """
    Fuses data from LIDAR, Ultrasonic, and Camera for obstacle avoidance

    Sensor trust levels:
    - LIDAR (20cm height): 360° coverage, but MISSES low obstacles
    - Ultrasonic (bumper level): PRIMARY for low obstacle detection in front
    - Camera: Can detect objects LIDAR might miss (glass, thin obstacles)

    LOW OBSTACLE DETECTION:
    If ultrasonic sees obstacle but LIDAR doesn't = LOW OBSTACLE
    This happens when obstacle height < 20cm (LIDAR mount height)
    """

    def __init__(self,
                 lidar_sensor=None,
                 ultrasonic_sensor=None,
                 camera_detector=None,
                 # Obstacle thresholds in cm
                 danger_threshold: float = 15.0,    # Emergency stop
                 warning_threshold: float = 30.0,   # Slow down
                 clear_threshold: float = 50.0,     # Safe to proceed
                 # Low obstacle detection thresholds
                 low_obstacle_us_threshold: float = 50.0,   # US sees obstacle
                 low_obstacle_lidar_threshold: float = 80.0):  # LIDAR sees nothing

        self.lidar = lidar_sensor
        self.ultrasonic = ultrasonic_sensor
        self.camera = camera_detector

        self.danger_threshold = danger_threshold
        self.warning_threshold = warning_threshold
        self.clear_threshold = clear_threshold

        # Low obstacle detection thresholds
        self.low_obstacle_us_threshold = low_obstacle_us_threshold
        self.low_obstacle_lidar_threshold = low_obstacle_lidar_threshold

        print(f"[FUSION] Initialized with thresholds: "
              f"danger={danger_threshold}cm, warning={warning_threshold}cm, clear={clear_threshold}cm")
        print(f"[FUSION] Low obstacle detection: US<{low_obstacle_us_threshold}cm AND LIDAR>{low_obstacle_lidar_threshold}cm")

    def update(self, camera_detections: List = None) -> FusedObstacles:
        """
        Get fused obstacle data from all sensors

        Args:
            camera_detections: Optional list of camera detections to check for obstacles

        Returns:
            FusedObstacles with combined sensor data
        """
        result = FusedObstacles(timestamp=time.time())

        # 1. Get LIDAR data (if available)
        if self.lidar:
            try:
                scan = self.lidar.read()
                result.lidar_front = scan.front
                result.front_left_distance = min(result.front_left_distance, scan.front_left)
                result.front_right_distance = min(result.front_right_distance, scan.front_right)
                result.left_distance = min(result.left_distance, scan.left)
                result.right_distance = min(result.right_distance, scan.right)
                result.back_distance = min(result.back_distance, scan.back)
            except Exception as e:
                print(f"[FUSION] LIDAR read error: {e}")

        # 2. Get Ultrasonic data (if available)
        if self.ultrasonic:
            try:
                us_dist = self.ultrasonic.read()
                if us_dist and us_dist > 0:
                    result.ultrasonic_front = us_dist
            except Exception as e:
                print(f"[FUSION] Ultrasonic read error: {e}")

        # 3. Check camera for large obstacles (if detections provided)
        if camera_detections:
            result.camera_obstacle = self._check_camera_obstacles(camera_detections)

        # 4. LOW OBSTACLE DETECTION - CRITICAL FIX
        # If ultrasonic sees obstacle but LIDAR doesn't = LOW OBSTACLE (height < 20cm)
        if (result.ultrasonic_front < self.low_obstacle_us_threshold and
            result.lidar_front > self.low_obstacle_lidar_threshold):
            result.low_obstacle_detected = True
            print(f"[FUSION] LOW OBSTACLE DETECTED! US={result.ultrasonic_front:.0f}cm, LIDAR={result.lidar_front:.0f}cm")

        # 5. Determine front distance - USE MINIMUM of both sensors
        # If ultrasonic is broken (always high), LIDAR will catch obstacles
        # If LIDAR misses low obstacles, ultrasonic will catch them
        result.front_distance = min(result.lidar_front, result.ultrasonic_front)

        # Determine which sensor provided the minimum
        if result.front_distance == result.lidar_front:
            result.front_source = 'lidar'
        else:
            result.front_source = 'ultrasonic'

        # Debug: print sensor comparison
        if result.lidar_front < 100 or result.ultrasonic_front < 100:
            print(f"[FUSION] Sensors: LIDAR={result.lidar_front:.0f}cm, US={result.ultrasonic_front:.0f}cm -> using {result.front_source} ({result.front_distance:.0f}cm)")

        # 6. Determine navigation recommendations
        result.can_go_forward = result.front_distance > self.danger_threshold
        result.can_go_backward = result.back_distance > self.danger_threshold
        result.can_turn_left = result.left_distance > self.danger_threshold and \
                               result.front_left_distance > self.danger_threshold
        result.can_turn_right = result.right_distance > self.danger_threshold and \
                                result.front_right_distance > self.danger_threshold

        # Camera override: if camera sees large obstacle ahead, block forward
        if result.camera_obstacle:
            result.can_go_forward = False

        # Low obstacle override: block forward movement
        if result.low_obstacle_detected and result.ultrasonic_front < self.warning_threshold:
            result.can_go_forward = False

        # 7. Recommend best direction
        result.recommended_direction = self._recommend_direction(result)

        return result

    def _check_camera_obstacles(self, detections: List) -> bool:
        """
        Check if camera detections include large/close obstacles

        Large bounding boxes in center of frame suggest close obstacles
        """
        frame_width = 640
        frame_height = 480
        center_x = frame_width / 2

        for det in detections:
            # Check if object is large (close) and centered
            bbox_width = det.xmax - det.xmin
            bbox_height = det.ymax - det.ymin
            bbox_area = bbox_width * bbox_height
            obj_center_x = (det.xmin + det.xmax) / 2

            # Large object (>30% of frame) in center area
            if bbox_area > 0.3 * frame_width * frame_height:
                if abs(obj_center_x - center_x) < frame_width * 0.3:
                    # This is a close, centered obstacle
                    return True

        return False

    def _recommend_direction(self, obstacles: FusedObstacles) -> str:
        """Recommend best direction based on obstacle data"""

        # ULTRASONIC PRIORITY for close range / low obstacles
        # If ultrasonic sees obstacle but LIDAR doesn't = LOW OBSTACLE
        if obstacles.low_obstacle_detected:
            if obstacles.ultrasonic_front < self.danger_threshold:
                print(f"[FUSION] Low obstacle too close ({obstacles.ultrasonic_front:.0f}cm), backing up")
                return 'backward'
            else:
                print(f"[FUSION] Low obstacle ahead ({obstacles.ultrasonic_front:.0f}cm), turning right")
                return 'turn_right'  # Avoid low obstacle

        # Priority: forward > turn > backward > stop

        # If front is clear, go forward
        if obstacles.front_distance > self.clear_threshold:
            return 'forward'

        # If front has warning but not danger, can still proceed carefully
        if obstacles.front_distance > self.warning_threshold:
            return 'forward_slow'

        # Front blocked, try turning
        if obstacles.can_turn_left and obstacles.can_turn_right:
            # Choose direction with more space
            if obstacles.left_distance > obstacles.right_distance:
                return 'turn_left'
            else:
                return 'turn_right'
        elif obstacles.can_turn_left:
            return 'turn_left'
        elif obstacles.can_turn_right:
            return 'turn_right'

        # Can't turn, try backing up
        if obstacles.can_go_backward:
            return 'backward'

        # Completely stuck
        return 'stop'

    def get_escape_route(self, obstacles: FusedObstacles) -> Dict[str, Any]:
        """
        Calculate best escape route when stuck

        Returns dict with direction and estimated clear distance
        """
        directions = [
            ('front', obstacles.front_distance),
            ('front_left', obstacles.front_left_distance),
            ('front_right', obstacles.front_right_distance),
            ('left', obstacles.left_distance),
            ('right', obstacles.right_distance),
            ('back', obstacles.back_distance),
        ]

        # Sort by distance (most clear first)
        directions.sort(key=lambda x: x[1], reverse=True)

        best_dir, best_dist = directions[0]
        return {
            'direction': best_dir,
            'distance': best_dist,
            'is_clear': best_dist > self.clear_threshold
        }

    def is_emergency(self, obstacles: FusedObstacles = None) -> bool:
        """Check if any obstacle is dangerously close"""
        if obstacles is None:
            obstacles = self.update()

        # Include low obstacle in emergency check
        if obstacles.low_obstacle_detected and obstacles.ultrasonic_front < self.danger_threshold:
            return True

        return (obstacles.front_distance < self.danger_threshold or
                obstacles.front_left_distance < self.danger_threshold * 0.7 or
                obstacles.front_right_distance < self.danger_threshold * 0.7)

    def check_low_obstacle(self) -> Dict[str, Any]:
        """
        Quick check for low obstacles using sensor discrepancy

        Returns:
            dict with low_obstacle flag and sensor readings
        """
        result = {
            'low_obstacle': False,
            'ultrasonic_cm': float('inf'),
            'lidar_cm': float('inf'),
            'confidence': 0.0
        }

        # Read both sensors
        if self.ultrasonic:
            try:
                result['ultrasonic_cm'] = self.ultrasonic.read()
            except:
                pass

        if self.lidar:
            try:
                scan = self.lidar.read()
                result['lidar_cm'] = scan.front
            except:
                pass

        # Check for low obstacle pattern
        us = result['ultrasonic_cm']
        lidar = result['lidar_cm']

        if us < self.low_obstacle_us_threshold and lidar > self.low_obstacle_lidar_threshold:
            result['low_obstacle'] = True
            # Higher confidence when discrepancy is larger
            result['confidence'] = min(1.0, (lidar - us) / 100.0)

        return result


# Test function
if __name__ == '__main__':
    # Create mock sensors for testing
    fusion = SensorFusion()

    # Simulate some readings
    result = fusion.update()
    print(f"Front: {result.front_distance}cm ({result.front_source})")
    print(f"Low obstacle: {result.low_obstacle_detected}")
    print(f"Recommended: {result.recommended_direction}")
    print(f"Can go: F={result.can_go_forward}, B={result.can_go_backward}, "
          f"L={result.can_turn_left}, R={result.can_turn_right}")
