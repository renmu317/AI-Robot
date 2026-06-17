"""
Perception Layer - TPU + Ultrasonic Fusion
No Gemini API, pure local inference
"""

import time
import logging
from dataclasses import dataclass
from typing import Optional, List

log = logging.getLogger(__name__)


@dataclass
class Detection:
    label: str
    score: float
    xmin: float
    ymin: float
    xmax: float
    ymax: float


@dataclass
class Target:
    position: str      # "left", "center", "right"
    distance: float    # estimated distance in cm
    confidence: float  # detection confidence


@dataclass
class WorldState:
    target: Optional[Target]
    obstacle_distance: float  # ultrasonic distance in cm
    detections: List[Detection]
    latency_ms: float


class Perceiver:
    def __init__(self, target_class: str = "orange"):
        """
        Initialize perception system

        Args:
            target_class: COCO class name to track (default: orange ball)
        """
        self.target_class = target_class
        self.image_width = 640
        self.image_height = 480

        # Distance estimation calibration constant
        # distance = k / sqrt(bbox_area)
        self.distance_k = 80.0

        # Position thresholds (normalized 0-1)
        self.left_threshold = 0.35
        self.right_threshold = 0.65

        # Lazy initialization
        self._detector = None
        self._ultrasonic = None

        log.info(f"Perceiver initialized, target class: {target_class}")

    @property
    def detector(self):
        if self._detector is None:
            from vision.detector import BallDetector
            self._detector = BallDetector()
            log.info("TPU detector initialized")
        return self._detector

    @property
    def ultrasonic(self):
        if self._ultrasonic is None:
            from perception.ultrasonic import UltrasonicSensor
            self._ultrasonic = UltrasonicSensor()
            log.info("Ultrasonic sensor initialized")
        return self._ultrasonic

    def sense(self) -> WorldState:
        """
        Fuse all sensors and return world state

        Returns:
            WorldState with target info, obstacle distance, and timing
        """
        t0 = time.time()

        # 1. TPU object detection (~50ms)
        detections = self._detect_objects()

        # 2. Ultrasonic distance (~20ms)
        obstacle_distance = self._read_ultrasonic()

        # 3. Find target object
        target = self._find_target(detections)

        latency = (time.time() - t0) * 1000

        return WorldState(
            target=target,
            obstacle_distance=obstacle_distance,
            detections=detections,
            latency_ms=latency
        )

    def _detect_objects(self, threshold: float = 0.25) -> List[Detection]:
        """Run TPU inference"""
        try:
            raw_detections = self.detector.detect(threshold=threshold)
            return [
                Detection(
                    label=d.label,
                    score=d.score,
                    xmin=d.xmin,
                    ymin=d.ymin,
                    xmax=d.xmax,
                    ymax=d.ymax
                )
                for d in raw_detections
            ]
        except Exception as e:
            log.warning(f"Detection failed: {e}")
            return []

    def _read_ultrasonic(self) -> float:
        """Read ultrasonic distance with fallback"""
        try:
            return self.ultrasonic.read()
        except Exception as e:
            log.warning(f"Ultrasonic read failed: {e}")
            return 999.0  # Safe fallback

    def _find_target(self, detections: List[Detection]) -> Optional[Target]:
        """
        Find target object in detections

        Returns:
            Target with position and distance, or None if not found
        """
        for det in detections:
            if det.label == self.target_class:
                # Calculate center x (normalized 0-1)
                cx = (det.xmin + det.xmax) / 2 / self.image_width

                # Determine position
                if cx < self.left_threshold:
                    position = "left"
                elif cx > self.right_threshold:
                    position = "right"
                else:
                    position = "center"

                # Estimate distance from bbox size
                bbox_width = det.xmax - det.xmin
                bbox_height = det.ymax - det.ymin
                bbox_area = bbox_width * bbox_height

                if bbox_area > 0:
                    distance = self.distance_k / (bbox_area ** 0.5)
                else:
                    distance = 999.0

                return Target(
                    position=position,
                    distance=distance,
                    confidence=det.score
                )

        return None

    def set_target_class(self, class_name: str):
        """Change target class at runtime"""
        self.target_class = class_name
        log.info(f"Target class changed to: {class_name}")

    def calibrate_distance(self, actual_distance: float, bbox_area: float):
        """
        Calibrate distance estimation

        Args:
            actual_distance: Measured distance in cm
            bbox_area: Bounding box area in pixels
        """
        if bbox_area > 0:
            self.distance_k = actual_distance * (bbox_area ** 0.5)
            log.info(f"Distance calibrated: k={self.distance_k:.1f}")
