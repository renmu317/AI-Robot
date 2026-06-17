#!/usr/bin/env python3
"""
Autonomous Robot Main Program
Boot-time auto-start, no MCP/HTTP required

LOW OBSTACLE FIX:
- LIDAR at 20cm height misses low obstacles
- Ultrasonic at bumper level detects them
- SensorFusion combines both for comprehensive detection
"""

import time
import signal
import logging
from brain import AutonomousBrain
from perceive import Perceiver
from motion.base import BaseController

# Optional: Try to import SensorFusion for LIDAR + Ultrasonic fusion
try:
    from perception.fusion import SensorFusion
    FUSION_AVAILABLE = True
except ImportError:
    SensorFusion = None
    FUSION_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%H:%M:%S'
)
log = logging.getLogger(__name__)


class Robot:
    def __init__(self):
        log.info("Initializing robot...")

        self.base = BaseController()
        self.perceiver = Perceiver()
        self.brain = AutonomousBrain()
        self.running = True
        self.fusion = None

        # Try to initialize SensorFusion with LIDAR (optional)
        if FUSION_AVAILABLE:
            try:
                # Try to import LIDAR sensor
                from perception.rplidar_sensor import RPLidarSensor
                lidar = RPLidarSensor()
                self.fusion = SensorFusion(
                    lidar_sensor=lidar,
                    ultrasonic_sensor=self.perceiver.ultrasonic
                )
                log.info("SensorFusion initialized with LIDAR + Ultrasonic")
            except ImportError:
                log.info("LIDAR not available, using ultrasonic only")
            except Exception as e:
                log.warning(f"Failed to initialize fusion: {e}")

        # Graceful shutdown
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)

        log.info("Robot initialized successfully")

    def _shutdown(self, *args):
        log.info("Shutdown signal received")
        self.running = False
        self.base.stop()

    def run(self):
        """Main loop: Perceive -> Decide -> Execute"""
        log.info("Starting autonomous mode...")
        if self.fusion:
            log.info("Low obstacle detection ENABLED (LIDAR + Ultrasonic fusion)")
        else:
            log.info("Low obstacle detection DISABLED (no LIDAR)")

        loop_count = 0

        while self.running:
            try:
                t0 = time.time()

                # 1. Perceive (~70ms)
                world = self.perceiver.sense()

                # 1b. Get fused obstacles - from world.obstacles (Pi version) or self.fusion
                fused_obstacles = getattr(world, 'obstacles', None)
                if fused_obstacles is None and self.fusion:
                    # Fallback: call fusion directly
                    camera_dets = getattr(world, 'detections', None)
                    fused_obstacles = self.fusion.update(camera_dets)

                if fused_obstacles and getattr(fused_obstacles, 'low_obstacle_detected', False):
                    log.warning(f"LOW OBSTACLE: US={fused_obstacles.ultrasonic_front:.0f}cm, "
                                f"LIDAR={fused_obstacles.lidar_front:.0f}cm")

                # 2. Decide (~5ms)
                action = self.brain.decide(world, fused_obstacles)

                # 3. Execute (~200-500ms)
                self._execute(action)

                # Stats
                loop_count += 1
                elapsed = (time.time() - t0) * 1000

                if loop_count % 10 == 0:
                    log.info(f"Loop {loop_count}: state={self.brain.state.value}, "
                             f"action={action.type}, latency={elapsed:.0f}ms")

            except Exception as e:
                log.error(f"Error in main loop: {e}")
                self.base.stop()
                time.sleep(1)

        log.info("Shutdown complete")

    def _execute(self, action):
        """Execute action from brain"""
        if action.type == "forward":
            self.base.move(action.speed, action.duration)

        elif action.type == "backward":
            # Move backward (negative speed or reverse method)
            self.base.move(-action.speed, action.duration)

        elif action.type == "turn_left":
            self.base.move_with_steering(action.duration, "left", action.speed)

        elif action.type == "turn_right":
            self.base.move_with_steering(action.duration, "right", action.speed)

        elif action.type == "stop":
            self.base.stop()

        elif action.type == "search":
            # Rotate in place to search
            self.base.move_with_steering(0.5, "left", 0.6)


def main():
    log.info("=" * 50)
    log.info("AUTONOMOUS ROBOT STARTING")
    log.info("=" * 50)

    try:
        robot = Robot()
        robot.run()
    except Exception as e:
        log.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    main()
