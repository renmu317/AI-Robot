"""
Autonomous Brain - State Machine Decision Making
No external API calls, pure local logic
"""

import time
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

log = logging.getLogger(__name__)


class State(Enum):
    IDLE = "idle"
    SEARCHING = "searching"      # Looking for target
    APPROACHING = "approaching"  # Moving towards target
    AVOIDING = "avoiding"        # Obstacle avoidance
    REACHED = "reached"          # Arrived at target


@dataclass
class Action:
    type: str           # forward, turn_left, turn_right, stop, search
    speed: float = 0.8
    duration: float = 0.5


class AutonomousBrain:
    def __init__(self):
        self.state = State.SEARCHING

        # Navigation parameters
        self.goal_distance = 15.0       # cm - stop when this close
        self.obstacle_threshold = 50.0  # cm - avoid obstacles closer than this (increased from 25!)

        # Search behavior
        self.search_count = 0
        self.search_direction = "left"
        self.max_search_before_big_turn = 5

        # Approach behavior
        self.approach_speed = 0.4    # Slower approach = more time to detect obstacles
        self.turn_speed = 0.8

        # Low obstacle detection thresholds
        self.low_obstacle_us_threshold = 40.0   # Ultrasonic sees obstacle
        self.low_obstacle_lidar_threshold = 80.0  # LIDAR sees nothing (obstacle < 20cm height)
        self.turn_duration_small = 0.3
        self.turn_duration_large = 0.8

        # State tracking
        self.last_target_time = 0
        self.target_lost_timeout = 3.0  # seconds

        log.info("AutonomousBrain initialized")

    def decide(self, world, fused_obstacles=None) -> Action:
        """
        Main decision function

        Args:
            world: WorldState from Perceiver
            fused_obstacles: Optional FusedObstacles from SensorFusion (contains LIDAR + ultrasonic)

        Returns:
            Action to execute
        """
        target = world.target
        obstacle = world.obstacle_distance

        # Priority 0: Low obstacle detection (ultrasonic sees it, LIDAR doesn't)
        if fused_obstacles and fused_obstacles.low_obstacle_detected:
            return self._handle_low_obstacle(fused_obstacles)

        # Priority 1: Obstacle avoidance
        if obstacle < self.obstacle_threshold:
            return self._avoid_obstacle(obstacle, fused_obstacles)

        # Priority 2: Target tracking
        if target:
            return self._track_target(target)

        # Priority 3: Search for target
        return self._search()

    def _handle_low_obstacle(self, fused_obstacles) -> Action:
        """
        Handle low obstacle detected by ultrasonic but missed by LIDAR

        Low obstacles are < 20cm height (LIDAR mount height)
        Examples: books, shoes, small toys, cables

        Strategy: Back up first, then turn to avoid
        """
        self.state = State.AVOIDING
        us_dist = fused_obstacles.ultrasonic_front

        log.warning(f"[BRAIN] LOW OBSTACLE! US={us_dist:.0f}cm, LIDAR={fused_obstacles.lidar_front:.0f}cm")

        # Very close - back up immediately
        if us_dist < self.low_obstacle_us_threshold:
            log.warning(f"[BRAIN] Low obstacle too close, backing up")
            return Action(
                type="backward",
                speed=0.6,
                duration=0.8
            )

        # Not too close - turn to avoid
        return Action(
            type="turn_right",
            speed=self.turn_speed,
            duration=self.turn_duration_large
        )

    def _avoid_obstacle(self, distance: float, fused_obstacles=None) -> Action:
        """Emergency obstacle avoidance"""
        self.state = State.AVOIDING

        # Check for low obstacle pattern (ultrasonic sees it, LIDAR doesn't)
        if fused_obstacles:
            if (fused_obstacles.ultrasonic_front < self.low_obstacle_us_threshold and
                fused_obstacles.lidar_front > self.low_obstacle_lidar_threshold):
                return self._handle_low_obstacle(fused_obstacles)

        # Turn away from obstacle
        # Use opposite of last search direction for variety
        direction = "right" if self.search_direction == "left" else "left"

        log.warning(f"Obstacle at {distance:.0f}cm, avoiding {direction}")

        return Action(
            type=f"turn_{direction}",
            speed=self.turn_speed,
            duration=self.turn_duration_large
        )

    def _track_target(self, target) -> Action:
        """Track and approach target"""
        self.last_target_time = time.time()
        self.search_count = 0  # Reset search counter

        # Check if reached
        if target.distance < self.goal_distance:
            self.state = State.REACHED
            log.info(f"TARGET REACHED at {target.distance:.1f}cm!")
            return Action(type="stop")

        self.state = State.APPROACHING

        # Align with target first
        if target.position == "left":
            log.debug(f"Target left, turning left")
            return Action(
                type="turn_left",
                speed=self.turn_speed,
                duration=self.turn_duration_small
            )

        elif target.position == "right":
            log.debug(f"Target right, turning right")
            return Action(
                type="turn_right",
                speed=self.turn_speed,
                duration=self.turn_duration_small
            )

        # Target centered - move forward (short bursts for frequent sensor checks)
        log.debug(f"Target centered at {target.distance:.0f}cm, approaching")
        return Action(
            type="forward",
            speed=self.approach_speed,
            duration=0.3  # Short bursts = more frequent obstacle checks
        )

    def _search(self) -> Action:
        """Search for lost target"""
        self.state = State.SEARCHING
        self.search_count += 1

        # Check if target was recently seen
        time_since_target = time.time() - self.last_target_time

        # Big turn every N searches to explore new area
        if self.search_count % self.max_search_before_big_turn == 0:
            log.info(f"Search #{self.search_count}: big turn {self.search_direction}")

            # Alternate direction for big turns
            action = Action(
                type=f"turn_{self.search_direction}",
                speed=self.turn_speed,
                duration=1.0
            )

            # Flip direction for next big turn
            self.search_direction = "right" if self.search_direction == "left" else "left"

            return action

        # Small search turn
        return Action(
            type="search",
            speed=0.6,
            duration=0.3
        )

    def reset(self):
        """Reset brain state"""
        self.state = State.SEARCHING
        self.search_count = 0
        self.last_target_time = 0
        log.info("Brain state reset")

    def set_goal_distance(self, distance: float):
        """Change goal distance at runtime"""
        self.goal_distance = distance
        log.info(f"Goal distance set to {distance}cm")
