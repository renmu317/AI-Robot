"""
世界模型模块 - 机器人环境感知与导航
提供：
- 障碍物地图
- 路径规划辅助
- 目标追踪
- 导航状态机
"""

import time
import math
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from collections import deque
from enum import Enum

import numpy as np

from perception.adaptive_speed import (
    AdaptiveSpeedController,
    FrictionDetector,
    AdaptiveTurnController,
    TurnPredictor,
    SmartTurnController
)

logger = logging.getLogger(__name__)


class NavigationState(Enum):
    """导航状态"""
    IDLE = "idle"
    EXPLORING = "exploring"
    APPROACHING = "approaching"
    AVOIDING = "avoiding"
    REACHED = "reached"
    STUCK = "stuck"


@dataclass
class Obstacle:
    """障碍物"""
    position: np.ndarray  # [x, y] cm
    radius: float = 10.0  # 估计半径 cm
    confidence: float = 1.0
    last_seen: float = 0.0
    hit_count: int = 1

    def to_dict(self) -> dict:
        return {
            "position": self.position.tolist(),
            "radius": round(self.radius, 1),
            "confidence": round(self.confidence, 2),
            "distance": round(float(np.linalg.norm(self.position)), 1)
        }


@dataclass
class Target:
    """导航目标"""
    position: np.ndarray  # [x, y] cm
    class_name: str = "unknown"
    reached: bool = False
    approach_distance: float = 20.0  # 到达判定距离 cm

    def to_dict(self) -> dict:
        return {
            "position": self.position.tolist(),
            "class_name": self.class_name,
            "distance": round(float(np.linalg.norm(self.position)), 1),
            "reached": self.reached
        }


class ObstacleMap:
    """障碍物地图"""

    # 地图参数
    MERGE_DISTANCE = 15.0  # 合并距离 cm
    DECAY_TIME = 10.0      # 衰减时间 秒
    MIN_CONFIDENCE = 0.3   # 最小置信度

    def __init__(self):
        self.obstacles: Dict[str, Obstacle] = {}
        self._obstacle_id = 0

    def _generate_id(self) -> str:
        self._obstacle_id += 1
        return f"obs_{self._obstacle_id}"

    def add_obstacle(self, position: np.ndarray, radius: float = 10.0) -> str:
        """添加或更新障碍物"""
        now = time.time()

        # 查找是否有可合并的障碍物
        for obs_id, obs in self.obstacles.items():
            dist = np.linalg.norm(position - obs.position)
            if dist < self.MERGE_DISTANCE:
                # 更新现有障碍物
                alpha = 0.3
                obs.position = alpha * position + (1 - alpha) * obs.position
                obs.radius = max(obs.radius, radius)
                obs.confidence = min(1.0, obs.confidence + 0.1)
                obs.last_seen = now
                obs.hit_count += 1
                return obs_id

        # 创建新障碍物
        obs_id = self._generate_id()
        self.obstacles[obs_id] = Obstacle(
            position=position.copy(),
            radius=radius,
            confidence=1.0,
            last_seen=now,
            hit_count=1
        )
        return obs_id

    def update_from_ultrasonic(self, distance: float, angle: float = 0.0):
        """从超声波读数更新障碍物"""
        if distance <= 0 or distance > 200:
            return

        # 计算障碍物位置
        angle_rad = math.radians(angle)
        x = distance * math.sin(angle_rad)
        y = distance * math.cos(angle_rad)

        self.add_obstacle(np.array([x, y]), radius=10.0)

    def update_from_detection(self, position: np.ndarray, size: float = 0.01):
        """从视觉检测更新障碍物"""
        # 根据检测大小估计半径
        radius = max(5.0, min(30.0, 100 * math.sqrt(size)))
        self.add_obstacle(position, radius=radius)

    def decay(self):
        """衰减旧障碍物"""
        now = time.time()
        to_remove = []

        for obs_id, obs in self.obstacles.items():
            age = now - obs.last_seen
            if age > self.DECAY_TIME:
                obs.confidence *= 0.9
                if obs.confidence < self.MIN_CONFIDENCE:
                    to_remove.append(obs_id)

        for obs_id in to_remove:
            del self.obstacles[obs_id]

    def get_obstacles_in_range(self, max_distance: float) -> List[Obstacle]:
        """获取指定距离内的障碍物"""
        return [
            obs for obs in self.obstacles.values()
            if np.linalg.norm(obs.position) <= max_distance
        ]

    def is_path_clear(self, angle: float, distance: float, width: float = 20.0) -> bool:
        """检查指定方向的路径是否畅通"""
        angle_rad = math.radians(angle)

        for obs in self.obstacles.values():
            obs_dist = np.linalg.norm(obs.position)
            if obs_dist > distance:
                continue

            # 计算障碍物相对于路径的横向距离
            obs_angle = math.atan2(obs.position[0], obs.position[1])
            angle_diff = abs(obs_angle - angle_rad)

            # 横向距离
            lateral_dist = obs_dist * math.sin(angle_diff)

            if lateral_dist < (width / 2 + obs.radius):
                return False

        return True

    def clear(self):
        """清空地图"""
        self.obstacles.clear()

    def to_dict(self) -> dict:
        return {
            "obstacle_count": len(self.obstacles),
            "obstacles": {k: v.to_dict() for k, v in self.obstacles.items()}
        }


class NavigationPlanner:
    """导航规划器"""

    # 导航参数
    SAFE_DISTANCE = 30.0       # 安全距离 cm
    APPROACH_DISTANCE = 20.0   # 接近距离 cm
    STUCK_THRESHOLD = 5        # 卡住判定次数
    TURN_ANGLES = [-45, -30, -15, 15, 30, 45, 90, -90, 180]  # 避障尝试角度

    def __init__(self, obstacle_map: ObstacleMap):
        self.obstacle_map = obstacle_map
        self.state = NavigationState.IDLE
        self.target: Optional[Target] = None
        self.stuck_count = 0
        self.last_position = np.zeros(2)
        self.position_history: deque = deque(maxlen=10)

    def set_target(self, position: np.ndarray, class_name: str = "target"):
        """设置导航目标"""
        self.target = Target(
            position=position.copy(),
            class_name=class_name,
            approach_distance=self.APPROACH_DISTANCE
        )
        self.state = NavigationState.APPROACHING
        self.stuck_count = 0
        logger.info(f"Target set: {class_name} at {position}")

    def clear_target(self):
        """清除目标"""
        self.target = None
        self.state = NavigationState.IDLE

    def update_position(self, position: np.ndarray):
        """更新机器人位置（用于卡住检测）"""
        self.position_history.append(position.copy())

        if len(self.position_history) >= 5:
            # 检查是否卡住（位置变化很小）
            positions = np.array(list(self.position_history))
            movement = np.std(positions, axis=0).sum()

            if movement < 2.0:  # 移动很小
                self.stuck_count += 1
                if self.stuck_count > self.STUCK_THRESHOLD:
                    self.state = NavigationState.STUCK
            else:
                self.stuck_count = 0

    def get_navigation_command(
        self,
        current_distance: float,
        free_directions: List[float]
    ) -> dict:
        """
        获取导航命令

        Returns:
            {
                "action": "move" | "turn" | "stop",
                "direction": float (度),
                "speed": float (0-1),
                "reason": str
            }
        """
        # 检查是否到达目标
        if self.target is not None:
            target_dist = np.linalg.norm(self.target.position)
            if target_dist < self.target.approach_distance:
                self.target.reached = True
                self.state = NavigationState.REACHED
                return {
                    "action": "stop",
                    "direction": 0,
                    "speed": 0,
                    "reason": "target_reached"
                }

        # 卡住状态 - 尝试随机方向
        if self.state == NavigationState.STUCK:
            if free_directions:
                # 选择最远离当前方向的自由方向
                import random
                direction = random.choice(free_directions)
                self.state = NavigationState.AVOIDING
                self.stuck_count = 0
                return {
                    "action": "turn",
                    "direction": direction,
                    "speed": 0.5,
                    "reason": "escape_stuck"
                }
            else:
                # 无路可走，后退
                return {
                    "action": "move",
                    "direction": 180,
                    "speed": -0.3,
                    "reason": "backup_stuck"
                }

        # 检查前方是否有障碍物
        if current_distance < self.SAFE_DISTANCE:
            self.state = NavigationState.AVOIDING

            # 找最佳避障方向
            if free_directions:
                # 如果有目标，选择最接近目标方向的自由方向
                if self.target is not None:
                    target_angle = math.degrees(
                        math.atan2(self.target.position[0], self.target.position[1])
                    )
                    best_dir = min(free_directions, key=lambda d: abs(d - target_angle))
                else:
                    # 无目标，选择最接近直行的方向
                    best_dir = min(free_directions, key=abs)

                return {
                    "action": "turn",
                    "direction": best_dir,
                    "speed": 0.5,
                    "reason": "avoid_obstacle"
                }
            else:
                # 无自由方向，后退
                return {
                    "action": "move",
                    "direction": 180,
                    "speed": -0.3,
                    "reason": "backup_no_path"
                }

        # 有目标 - 朝目标移动
        if self.target is not None:
            target_angle = math.degrees(
                math.atan2(self.target.position[0], self.target.position[1])
            )

            # 检查目标方向是否可通行
            if self.obstacle_map.is_path_clear(target_angle, 50.0):
                self.state = NavigationState.APPROACHING
                speed = min(0.5, target_dist / 100.0)  # 接近时减速
                return {
                    "action": "move",
                    "direction": target_angle,
                    "speed": speed,
                    "reason": "approach_target"
                }
            else:
                # 目标方向有障碍，绕行
                if free_directions:
                    best_dir = min(free_directions, key=lambda d: abs(d - target_angle))
                    return {
                        "action": "turn",
                        "direction": best_dir,
                        "speed": 0.4,
                        "reason": "detour_to_target"
                    }

        # 无目标 - 探索模式
        self.state = NavigationState.EXPLORING
        if free_directions:
            # 优先直行
            best_dir = min(free_directions, key=abs)
            return {
                "action": "move",
                "direction": best_dir,
                "speed": 0.4,
                "reason": "explore"
            }

        # 默认停止
        return {
            "action": "stop",
            "direction": 0,
            "speed": 0,
            "reason": "no_action"
        }

    def get_state(self) -> dict:
        return {
            "state": self.state.value,
            "target": self.target.to_dict() if self.target else None,
            "stuck_count": self.stuck_count
        }


class WorldModelManager:
    """世界模型管理器 - 整合所有感知和导航"""

    def __init__(self):
        self.obstacle_map = ObstacleMap()
        self.planner = NavigationPlanner(self.obstacle_map)

        # 自适应速度控制器
        self.speed_controller = AdaptiveSpeedController()
        self.friction_detector = FrictionDetector()

        # 自适应转向控制器 V2 (速度+时间)
        self.turn_controller = AdaptiveTurnController()

        # V3: 转向预测器和智能转向控制器
        self.turn_predictor = TurnPredictor()
        self.smart_turn_controller = SmartTurnController(self.turn_predictor)

        # 追踪的目标物体
        self.tracked_targets: Dict[str, np.ndarray] = {}

        # 统计
        self.update_count = 0
        self.start_time = time.time()

        # 上次测量的距离 (用于自适应速度)
        self.last_ultrasonic_distance: Optional[float] = None

    def update_from_fusion(self, world_dict: dict):
        """从传感器融合结果更新"""
        self.update_count += 1

        # 更新障碍物地图
        ultrasonic = world_dict.get("ultrasonic_filtered", 0)
        if ultrasonic > 0 and ultrasonic < 150:
            self.obstacle_map.update_from_ultrasonic(ultrasonic)

        # 从检测到的物体更新
        for obj_id, obj in world_dict.get("objects", {}).items():
            position = np.array(obj["position"])
            self.obstacle_map.update_from_detection(position, 0.01)

            # 记录追踪的目标
            class_name = obj.get("class_name", "unknown")
            self.tracked_targets[class_name] = position

        # 衰减旧障碍物
        self.obstacle_map.decay()

    def set_target_by_class(self, class_name: str) -> bool:
        """设置目标为已追踪的物体类别"""
        if class_name in self.tracked_targets:
            self.planner.set_target(
                self.tracked_targets[class_name],
                class_name
            )
            return True
        return False

    def get_navigation_command(
        self,
        current_distance: float,
        free_directions: List[float]
    ) -> dict:
        """获取导航命令"""
        return self.planner.get_navigation_command(current_distance, free_directions)

    def evaluate_movement(
        self,
        speed: float,
        duration: float,
        distance_before: float,
        distance_after: float
    ) -> dict:
        """
        评估移动效率，自动调整速度

        Args:
            speed: 使用的速度
            duration: 移动持续时间 (秒)
            distance_before: 移动前的超声波距离 (cm)
            distance_after: 移动后的超声波距离 (cm)

        Returns:
            评估结果字典
        """
        result = self.speed_controller.evaluate_with_ultrasonic(
            speed, duration, distance_before, distance_after
        )

        # 更新摩擦力检测器
        self.friction_detector.add_sample(result["efficiency"])

        return result

    def get_current_speed(self) -> float:
        """获取当前自适应速度"""
        return self.speed_controller.get_current_speed()

    def get_turn_speed(self) -> float:
        """获取当前转向速度 (V1 兼容)"""
        return self.turn_controller.turn_speed

    def get_turn_params(self) -> Tuple[float, float]:
        """
        获取转向参数 (V2)

        Returns:
            (turn_speed, turn_duration) 元组
        """
        return self.turn_controller.get_turn_params()

    def evaluate_turn_v2(
        self,
        distance_before: float,
        distance_after: float,
        direction: str = "unknown"
    ) -> dict:
        """
        评估转向结果 V2 - 基于超声波距离变化

        Args:
            distance_before: 转向前超声波距离 (cm)
            distance_after: 转向后超声波距离 (cm)
            direction: 转向方向 "left" or "right"

        Returns:
            评估结果字典，包含 success, distance_change, adjusted, turn_speed, turn_duration
        """
        return self.turn_controller.evaluate_turn(distance_before, distance_after, direction)

    def evaluate_turn(self, turned: bool, direction: str = "unknown") -> dict:
        """
        评估转向是否成功 (V1 兼容，使用旧的 AdaptiveSpeedController)

        Args:
            turned: 转向是否成功（通过视觉或超声波变化检测）
            direction: 转向方向 "left" or "right"

        Returns:
            评估结果字典
        """
        return self.speed_controller.evaluate_turn(turned, direction)

    def get_turn_stats(self) -> dict:
        """获取转向控制器统计 (V2)"""
        return self.turn_controller.get_stats()

    # ============== V3: 智能转向控制 ==============

    def predict_turn(self, position: str) -> dict:
        """
        V3: 根据视觉位置预测转向参数

        Args:
            position: 目标位置 (left/center/right 等)

        Returns:
            {
                "direction": str,
                "duration": float,
                "target_angle": float,
                "confidence": float
            }
        """
        return self.turn_predictor.predict_turn(position)

    def calibrate_turn(
        self,
        position_before: str,
        position_after: str,
        duration: float
    ) -> dict:
        """
        V3: 用实测数据标定转向速度

        Args:
            position_before: 转向前位置
            position_after: 转向后位置
            duration: 实际转向时间 (秒)

        Returns:
            标定结果字典
        """
        return self.turn_predictor.calibrate(position_before, position_after, duration)

    def prepare_smart_turn(self, target_position: str, timeout: float = 5.0) -> dict:
        """
        V3: 准备智能转向

        Args:
            target_position: 目标当前位置
            timeout: 最大转向时间

        Returns:
            准备结果，包含是否需要转向和预测参数
        """
        return self.smart_turn_controller.prepare_smart_turn(target_position, timeout)

    def start_smart_turn(
        self,
        target: str,
        direction: str,
        predicted_duration: float,
        max_duration: float = 5.0
    ):
        """
        V3: 开始智能转向

        Args:
            target: 目标描述
            direction: 转向方向
            predicted_duration: 预测的转向时间
            max_duration: 最大转向时间
        """
        self.smart_turn_controller.start_turn(
            target, direction, predicted_duration, max_duration
        )

    def check_smart_turn_progress(self, current_position: str) -> dict:
        """
        V3: 检查智能转向进度

        Args:
            current_position: 当前目标位置

        Returns:
            进度状态，包含是否应该停止和原因
        """
        return self.smart_turn_controller.check_turn_progress(current_position)

    def finish_smart_turn(
        self,
        initial_position: str,
        final_position: str,
        actual_duration: float
    ) -> dict:
        """
        V3: 完成智能转向

        Args:
            initial_position: 转向前位置
            final_position: 转向后位置
            actual_duration: 实际转向时间

        Returns:
            转向结果，包含成功与否和标定信息
        """
        return self.smart_turn_controller.finish_turn(
            initial_position, final_position, actual_duration
        )

    def get_smart_turn_stats(self) -> dict:
        """V3: 获取智能转向控制器统计"""
        return self.smart_turn_controller.get_stats()

    def get_predictor_stats(self) -> dict:
        """V3: 获取转向预测器统计"""
        return self.turn_predictor.get_stats()

    def is_smart_turning(self) -> bool:
        """V3: 检查是否正在智能转向"""
        return self.smart_turn_controller.is_turning

    def reset_speed(self):
        """重置速度到基础值（包括转向速度和时间、V3智能转向）"""
        self.speed_controller.reset()
        self.friction_detector.reset()
        self.turn_controller.reset()
        # V3
        self.turn_predictor.reset()
        self.smart_turn_controller.reset()

    def get_friction_status(self) -> dict:
        """获取摩擦力检测状态"""
        return self.friction_detector.detect()

    def get_speed_stats(self) -> dict:
        """获取速度控制器统计"""
        return self.speed_controller.get_stats()

    def get_status(self) -> dict:
        """获取完整状态"""
        uptime = time.time() - self.start_time
        turn_speed, turn_duration = self.turn_controller.get_turn_params()
        return {
            "uptime": round(uptime, 1),
            "update_count": self.update_count,
            "updates_per_sec": round(self.update_count / max(uptime, 1), 1),
            "obstacle_map": self.obstacle_map.to_dict(),
            "navigation": self.planner.get_state(),
            "tracked_targets": {
                k: v.tolist() for k, v in self.tracked_targets.items()
            },
            "speed_controller": self.speed_controller.get_stats(),
            "turn_controller": self.turn_controller.get_stats(),
            "friction": self.friction_detector.detect(),
            "current_speed": self.speed_controller.get_current_speed(),
            "turn_speed": turn_speed,
            "turn_duration": turn_duration,
            # V3 stats
            "smart_turn_controller": self.smart_turn_controller.get_stats(),
            "turn_predictor": self.turn_predictor.get_stats()
        }

    def clear(self):
        """清空所有状态"""
        self.obstacle_map.clear()
        self.planner.clear_target()
        self.tracked_targets.clear()
        self.speed_controller.reset()
        self.friction_detector.reset()
        self.turn_controller.reset()
        # V3
        self.turn_predictor.reset()
        self.smart_turn_controller.reset()


# 全局实例
_world_manager: Optional[WorldModelManager] = None

def get_world_manager() -> WorldModelManager:
    """获取全局世界模型管理器"""
    global _world_manager
    if _world_manager is None:
        _world_manager = WorldModelManager()
    return _world_manager


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    manager = get_world_manager()

    # 模拟一些感知数据
    for i in range(10):
        mock_world = {
            "ultrasonic_filtered": 50 + i * 5,
            "objects": {
                "obj_1": {
                    "position": [10, 40],
                    "class_name": "orange"
                }
            }
        }
        manager.update_from_fusion(mock_world)

        cmd = manager.get_navigation_command(
            current_distance=mock_world["ultrasonic_filtered"],
            free_directions=[-20, 0, 20]
        )
        print(f"Step {i+1}: {cmd}")

    print("\nFinal status:")
    print(manager.get_status())
