"""
自适应速度控制器 - 基于超声波反馈检测地面摩擦力
根据移动效率自动调整电机动力
"""

import time
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class MovementRecord:
    """移动记录"""
    timestamp: float
    expected_distance: float  # cm
    actual_distance: float    # cm
    efficiency: float
    speed_used: float
    action_taken: str


@dataclass
class TurnRecord:
    """转向记录 (V1 - 用于 AdaptiveSpeedController)"""
    timestamp: float
    direction: str            # "left" or "right"
    speed_used: float
    turned: bool              # 转向是否成功
    action_taken: str


@dataclass
class TurnRecordV2:
    """转向记录 V2 - 同时记录速度和时间"""
    timestamp: float
    direction: str            # "left" or "right"
    speed_used: float
    duration_used: float      # 转向持续时间
    success: bool             # 转向是否成功
    distance_change: float    # 超声波变化量 (cm)


class AdaptiveSpeedController:
    """
    自适应速度控制器

    当地面摩擦力发生变化时（斜坡、粗糙地面），
    自动检测并调整电机动力，确保稳定移动。
    """

    # 速度参数
    BASE_SPEED = 0.8         # 基础速度
    MIN_SPEED = 0.6          # 最小速度
    MAX_SPEED = 1.0          # 最大速度

    # 检测阈值
    STUCK_THRESHOLD = 0.3    # 移动效率低于此值视为受阻
    SLIP_THRESHOLD = 1.5     # 移动效率高于此值可能打滑
    STUCK_COUNT_LIMIT = 2    # 连续受阻次数阈值

    # 调整步长
    SPEED_INCREASE = 0.15    # 每次增加速度
    SPEED_DECREASE = 0.05    # 每次降低速度

    # 速度-距离映射参数 (需要校准)
    # speed=1.0, duration=1s 大约移动 20cm
    DISTANCE_PER_SECOND_AT_MAX = 20.0  # cm/s at speed=1.0

    def __init__(
        self,
        base_speed: float = 0.8,
        min_speed: float = 0.6,
        max_speed: float = 1.0,
        stuck_threshold: float = 0.3,
        slip_threshold: float = 1.5,
        stuck_count_limit: int = 2,
        speed_increase: float = 0.15,
        speed_decrease: float = 0.05
    ):
        """
        初始化自适应速度控制器

        Args:
            base_speed: 基础速度 (0-1)
            min_speed: 最小速度 (0-1)
            max_speed: 最大速度 (0-1)
            stuck_threshold: 受阻阈值 (移动效率)
            slip_threshold: 打滑阈值 (移动效率)
            stuck_count_limit: 连续受阻次数阈值
            speed_increase: 速度增加步长
            speed_decrease: 速度降低步长
        """
        self.BASE_SPEED = base_speed
        self.MIN_SPEED = min_speed
        self.MAX_SPEED = max_speed
        self.STUCK_THRESHOLD = stuck_threshold
        self.SLIP_THRESHOLD = slip_threshold
        self.STUCK_COUNT_LIMIT = stuck_count_limit
        self.SPEED_INCREASE = speed_increase
        self.SPEED_DECREASE = speed_decrease

        self.current_speed = self.BASE_SPEED
        self.stuck_count = 0
        self.efficiency_history: List[float] = []
        self.movement_records: List[MovementRecord] = []

        # 转向速度管理 (独立于前进速度)
        self.turn_speed = self.BASE_SPEED
        self.turn_stuck_count = 0
        self.turn_records: List[TurnRecord] = []

        # 统计
        self.total_adjustments = 0
        self.increases = 0
        self.decreases = 0
        self.turn_adjustments = 0
        self.turn_increases = 0

        logger.info(f"AdaptiveSpeedController initialized: base={base_speed}, range=[{min_speed}, {max_speed}]")

    def estimate_expected_distance(self, speed: float, duration: float) -> float:
        """
        估算预期移动距离

        基于速度和持续时间估算应该移动的距离

        Args:
            speed: 速度 (0-1)
            duration: 持续时间 (秒)

        Returns:
            预期移动距离 (cm)
        """
        return speed * duration * self.DISTANCE_PER_SECOND_AT_MAX

    def evaluate_movement(
        self,
        expected_distance_cm: float,
        actual_distance_cm: float
    ) -> Dict:
        """
        评估移动效率，调整速度

        Args:
            expected_distance_cm: 预期移动距离 (cm)
            actual_distance_cm: 实际移动距离 (cm)

        Returns:
            {
                "efficiency": float,      # 移动效率
                "action": str,            # "increase" | "decrease" | "normalize" | "none"
                "new_speed": float,       # 调整后的速度
                "reason": str,            # 原因
                "stuck_count": int        # 当前连续受阻次数
            }
        """
        # 计算效率，避免除零
        efficiency = actual_distance_cm / max(expected_distance_cm, 0.1)
        self.efficiency_history.append(efficiency)

        # 保留最近10次记录
        if len(self.efficiency_history) > 10:
            self.efficiency_history.pop(0)

        result = {
            "efficiency": round(efficiency, 2),
            "action": "none",
            "new_speed": self.current_speed,
            "reason": "movement normal",
            "stuck_count": self.stuck_count
        }

        old_speed = self.current_speed

        # 移动受阻 (效率低于阈值)
        if efficiency < self.STUCK_THRESHOLD:
            self.stuck_count += 1
            result["stuck_count"] = self.stuck_count

            if self.stuck_count >= self.STUCK_COUNT_LIMIT:
                # 增加速度
                self.current_speed = min(
                    self.MAX_SPEED,
                    self.current_speed + self.SPEED_INCREASE
                )
                self.stuck_count = 0
                self.total_adjustments += 1
                self.increases += 1

                result["action"] = "increase"
                result["new_speed"] = self.current_speed
                result["reason"] = f"stuck {self.STUCK_COUNT_LIMIT}x, speed {old_speed:.2f} -> {self.current_speed:.2f}"
                result["stuck_count"] = 0

                logger.info(f"Speed increased: {old_speed:.2f} -> {self.current_speed:.2f} (stuck)")
            else:
                result["reason"] = f"low efficiency ({efficiency:.2f}), stuck_count={self.stuck_count}"

        # 可能打滑 (效率高于阈值)
        elif efficiency > self.SLIP_THRESHOLD:
            self.current_speed = max(
                self.MIN_SPEED,
                self.current_speed - self.SPEED_DECREASE
            )
            self.stuck_count = 0
            self.total_adjustments += 1
            self.decreases += 1

            result["action"] = "decrease"
            result["new_speed"] = self.current_speed
            result["reason"] = f"slipping (eff={efficiency:.2f}), speed {old_speed:.2f} -> {self.current_speed:.2f}"

            logger.info(f"Speed decreased: {old_speed:.2f} -> {self.current_speed:.2f} (slip)")

        # 移动正常
        else:
            self.stuck_count = 0

            # 如果速度高于基础值且移动正常，逐步恢复到基础速度
            if self.current_speed > self.BASE_SPEED and efficiency > 0.7:
                self.current_speed = max(
                    self.BASE_SPEED,
                    self.current_speed - self.SPEED_DECREASE
                )
                result["action"] = "normalize"
                result["new_speed"] = self.current_speed
                result["reason"] = f"movement normal, reducing {old_speed:.2f} -> {self.current_speed:.2f}"

        # 记录移动
        record = MovementRecord(
            timestamp=time.time(),
            expected_distance=expected_distance_cm,
            actual_distance=actual_distance_cm,
            efficiency=efficiency,
            speed_used=old_speed,
            action_taken=result["action"]
        )
        self.movement_records.append(record)

        # 只保留最近50条记录
        if len(self.movement_records) > 50:
            self.movement_records.pop(0)

        return result

    def evaluate_with_ultrasonic(
        self,
        speed: float,
        duration: float,
        distance_before: float,
        distance_after: float
    ) -> Dict:
        """
        使用超声波测量评估移动

        这是一个便捷方法，结合了距离估算和效率评估

        Args:
            speed: 使用的速度
            duration: 移动持续时间 (秒)
            distance_before: 移动前的超声波距离 (cm)
            distance_after: 移动后的超声波距离 (cm)

        Returns:
            评估结果字典
        """
        expected = self.estimate_expected_distance(speed, duration)

        # 实际移动距离 = 之前距离 - 之后距离 (假设向前移动)
        # 如果向前移动，距离应该减小
        actual = distance_before - distance_after

        # 如果实际距离为负，说明距离增加了（可能后退或目标移动）
        # 取绝对值处理
        actual = abs(actual)

        return self.evaluate_movement(expected, actual)

    def evaluate_turn(self, turned: bool, direction: str = "unknown") -> Dict:
        """
        评估转向是否成功，调整转向速度

        Args:
            turned: 转向是否成功（视觉变化或超声波变化）
            direction: 转向方向 "left" or "right"

        Returns:
            {
                "turned": bool,           # 是否成功转向
                "adjusted": bool,         # 是否调整了速度
                "turn_speed": float,      # 当前转向速度
                "stuck_count": int,       # 连续卡住次数
                "reason": str             # 原因
            }
        """
        result = {
            "turned": turned,
            "adjusted": False,
            "turn_speed": self.turn_speed,
            "stuck_count": self.turn_stuck_count,
            "reason": "turn successful"
        }

        old_speed = self.turn_speed

        if not turned:
            # 转向失败
            self.turn_stuck_count += 1
            result["stuck_count"] = self.turn_stuck_count

            if self.turn_stuck_count >= self.STUCK_COUNT_LIMIT:
                # 连续失败，增加转向速度
                self.turn_speed = min(self.MAX_SPEED, self.turn_speed + self.SPEED_INCREASE)
                self.turn_stuck_count = 0
                self.turn_adjustments += 1
                self.turn_increases += 1

                result["adjusted"] = True
                result["turn_speed"] = self.turn_speed
                result["stuck_count"] = 0
                result["reason"] = f"turn stuck {self.STUCK_COUNT_LIMIT}x, speed {old_speed:.2f} -> {self.turn_speed:.2f}"

                logger.info(f"Turn speed increased: {old_speed:.2f} -> {self.turn_speed:.2f} (stuck)")
            else:
                result["reason"] = f"turn failed, stuck_count={self.turn_stuck_count}"
        else:
            # 转向成功
            self.turn_stuck_count = 0

            # 如果速度高于基础值且转向成功，逐步恢复到基础速度
            if self.turn_speed > self.BASE_SPEED:
                self.turn_speed = max(self.BASE_SPEED, self.turn_speed - self.SPEED_DECREASE)
                result["adjusted"] = True
                result["turn_speed"] = self.turn_speed
                result["reason"] = f"turn successful, reducing {old_speed:.2f} -> {self.turn_speed:.2f}"

        # 记录转向
        record = TurnRecord(
            timestamp=time.time(),
            direction=direction,
            speed_used=old_speed,
            turned=turned,
            action_taken="increase" if result["adjusted"] and not turned else "normalize" if result["adjusted"] else "none"
        )
        self.turn_records.append(record)

        # 只保留最近50条记录
        if len(self.turn_records) > 50:
            self.turn_records.pop(0)

        return result

    def get_turn_speed(self) -> float:
        """获取当前转向速度"""
        return self.turn_speed

    def set_turn_speed(self, speed: float):
        """手动设置转向速度"""
        self.turn_speed = max(self.MIN_SPEED, min(self.MAX_SPEED, speed))
        logger.info(f"Turn speed manually set to {self.turn_speed:.2f}")

    def get_current_speed(self) -> float:
        """获取当前速度"""
        return self.current_speed

    def set_speed(self, speed: float):
        """手动设置速度"""
        self.current_speed = max(self.MIN_SPEED, min(self.MAX_SPEED, speed))
        logger.info(f"Speed manually set to {self.current_speed:.2f}")

    def reset(self):
        """重置到基础速度"""
        self.current_speed = self.BASE_SPEED
        self.stuck_count = 0
        self.efficiency_history.clear()
        # 重置转向速度
        self.turn_speed = self.BASE_SPEED
        self.turn_stuck_count = 0
        logger.info(f"AdaptiveSpeedController reset to base speed {self.BASE_SPEED:.2f} (move and turn)")

    def get_stats(self) -> Dict:
        """获取统计信息"""
        avg_efficiency = 0.0
        if self.efficiency_history:
            avg_efficiency = sum(self.efficiency_history) / len(self.efficiency_history)

        return {
            "current_speed": round(self.current_speed, 2),
            "base_speed": self.BASE_SPEED,
            "speed_range": [self.MIN_SPEED, self.MAX_SPEED],
            "stuck_count": self.stuck_count,
            "stuck_threshold": self.STUCK_THRESHOLD,
            "slip_threshold": self.SLIP_THRESHOLD,
            "avg_efficiency": round(avg_efficiency, 2),
            "history_len": len(self.efficiency_history),
            "total_adjustments": self.total_adjustments,
            "increases": self.increases,
            "decreases": self.decreases,
            # 转向速度统计
            "turn_speed": round(self.turn_speed, 2),
            "turn_stuck_count": self.turn_stuck_count,
            "turn_adjustments": self.turn_adjustments,
            "turn_increases": self.turn_increases,
            "turn_records_len": len(self.turn_records)
        }

    def get_recent_records(self, count: int = 10) -> List[Dict]:
        """获取最近的移动记录"""
        records = self.movement_records[-count:]
        return [
            {
                "timestamp": r.timestamp,
                "expected_distance": round(r.expected_distance, 1),
                "actual_distance": round(r.actual_distance, 1),
                "efficiency": round(r.efficiency, 2),
                "speed_used": round(r.speed_used, 2),
                "action_taken": r.action_taken
            }
            for r in records
        ]

    def get_recent_turn_records(self, count: int = 10) -> List[Dict]:
        """获取最近的转向记录"""
        records = self.turn_records[-count:]
        return [
            {
                "timestamp": r.timestamp,
                "direction": r.direction,
                "speed_used": round(r.speed_used, 2),
                "turned": r.turned,
                "action_taken": r.action_taken
            }
            for r in records
        ]

    def calibrate(
        self,
        test_movements: List[Tuple[float, float, float]]
    ) -> Dict:
        """
        校准速度-距离映射

        通过一系列测试移动来校准 DISTANCE_PER_SECOND_AT_MAX 参数

        Args:
            test_movements: 测试移动列表 [(speed, duration, actual_distance_cm), ...]

        Returns:
            校准结果
        """
        if not test_movements:
            return {"status": "error", "message": "No test data provided"}

        # 计算每个测试的 distance_per_second_at_max
        k_values = []
        for speed, duration, actual_distance in test_movements:
            if speed > 0 and duration > 0:
                # actual = speed * duration * k
                # k = actual / (speed * duration)
                k = actual_distance / (speed * duration)
                k_values.append(k)

        if not k_values:
            return {"status": "error", "message": "No valid test data"}

        import statistics
        avg_k = statistics.mean(k_values)
        std_k = statistics.stdev(k_values) if len(k_values) > 1 else 0

        old_k = self.DISTANCE_PER_SECOND_AT_MAX
        self.DISTANCE_PER_SECOND_AT_MAX = avg_k

        logger.info(f"Calibrated DISTANCE_PER_SECOND_AT_MAX: {old_k:.1f} -> {avg_k:.1f} cm/s")

        return {
            "status": "success",
            "old_value": round(old_k, 1),
            "new_value": round(avg_k, 1),
            "std": round(std_k, 2),
            "samples": len(k_values)
        }


class FrictionDetector:
    """
    地面摩擦力检测器

    通过分析历史移动效率，检测地面摩擦力变化
    """

    # 摩擦力等级
    FRICTION_LOW = "low"        # 打滑风险
    FRICTION_NORMAL = "normal"  # 正常
    FRICTION_HIGH = "high"      # 需要更大动力

    def __init__(self, history_size: int = 20):
        self.efficiency_history: List[float] = []
        self.history_size = history_size
        self.current_friction = self.FRICTION_NORMAL

    def add_sample(self, efficiency: float):
        """添加效率样本"""
        self.efficiency_history.append(efficiency)
        if len(self.efficiency_history) > self.history_size:
            self.efficiency_history.pop(0)

    def detect(self) -> Dict:
        """
        检测当前摩擦力状况

        Returns:
            {
                "friction": str,           # "low" | "normal" | "high"
                "avg_efficiency": float,
                "trend": str,              # "stable" | "increasing" | "decreasing"
                "confidence": float        # 0-1
            }
        """
        if len(self.efficiency_history) < 5:
            return {
                "friction": "unknown",
                "avg_efficiency": 0.0,
                "trend": "unknown",
                "confidence": 0.0
            }

        import statistics

        avg = statistics.mean(self.efficiency_history)

        # 检测趋势 (最近5个 vs 之前的平均)
        recent = self.efficiency_history[-5:]
        older = self.efficiency_history[:-5] if len(self.efficiency_history) > 5 else []

        trend = "stable"
        if older:
            recent_avg = statistics.mean(recent)
            older_avg = statistics.mean(older)
            diff = recent_avg - older_avg

            if diff > 0.2:
                trend = "increasing"
            elif diff < -0.2:
                trend = "decreasing"

        # 判断摩擦力等级
        if avg < 0.5:
            friction = self.FRICTION_HIGH
        elif avg > 1.2:
            friction = self.FRICTION_LOW
        else:
            friction = self.FRICTION_NORMAL

        # 置信度基于样本数量
        confidence = min(1.0, len(self.efficiency_history) / self.history_size)

        self.current_friction = friction

        return {
            "friction": friction,
            "avg_efficiency": round(avg, 2),
            "trend": trend,
            "confidence": round(confidence, 2)
        }

    def get_recommended_speed(self, base_speed: float = 0.8) -> float:
        """
        根据摩擦力状况推荐速度

        Args:
            base_speed: 基础速度

        Returns:
            推荐速度 (0-1)
        """
        result = self.detect()
        friction = result["friction"]

        if friction == self.FRICTION_HIGH:
            return min(1.0, base_speed + 0.15)
        elif friction == self.FRICTION_LOW:
            return max(0.5, base_speed - 0.1)
        else:
            return base_speed

    def reset(self):
        """重置检测器"""
        self.efficiency_history.clear()
        self.current_friction = self.FRICTION_NORMAL


class AdaptiveTurnController:
    """
    自适应转向控制器 V2 - 同时管理速度和时间

    V1 的问题：只调整转向速度，时间固定 0.3s
    V2 改进：同时调整速度和时间，先时间后速度

    调整策略：
    1. 转向失败时，先增加时间（时间对转向效果影响更大）
    2. 时间达到上限后，再增加速度
    3. 转向成功后，逐步恢复到基础值
    """

    # 速度参数
    BASE_TURN_SPEED = 0.8
    MIN_TURN_SPEED = 0.6
    MAX_TURN_SPEED = 1.0
    SPEED_INCREASE = 0.1

    # 时间参数
    BASE_TURN_DURATION = 0.5
    MIN_TURN_DURATION = 0.3
    MAX_TURN_DURATION = 2.0
    DURATION_INCREASE = 0.3  # 每次增加 0.3 秒

    # 检测阈值
    SUCCESS_THRESHOLD = 10.0   # 超声波变化 > 10cm = 成功
    PARTIAL_THRESHOLD = 3.0    # 变化 3-10cm = 部分成功
    STUCK_COUNT_LIMIT = 2      # 连续失败次数阈值

    def __init__(
        self,
        base_speed: float = 0.8,
        base_duration: float = 0.5,
        min_speed: float = 0.6,
        max_speed: float = 1.0,
        min_duration: float = 0.3,
        max_duration: float = 2.0,
        success_threshold: float = 10.0,
        partial_threshold: float = 3.0,
        stuck_count_limit: int = 2
    ):
        """
        初始化自适应转向控制器

        Args:
            base_speed: 基础转向速度 (0-1)
            base_duration: 基础转向时间 (秒)
            min_speed: 最小速度 (0-1)
            max_speed: 最大速度 (0-1)
            min_duration: 最小时间 (秒)
            max_duration: 最大时间 (秒)
            success_threshold: 成功阈值 (超声波变化 cm)
            partial_threshold: 部分成功阈值 (超声波变化 cm)
            stuck_count_limit: 连续失败次数阈值
        """
        self.BASE_TURN_SPEED = base_speed
        self.BASE_TURN_DURATION = base_duration
        self.MIN_TURN_SPEED = min_speed
        self.MAX_TURN_SPEED = max_speed
        self.MIN_TURN_DURATION = min_duration
        self.MAX_TURN_DURATION = max_duration
        self.SUCCESS_THRESHOLD = success_threshold
        self.PARTIAL_THRESHOLD = partial_threshold
        self.STUCK_COUNT_LIMIT = stuck_count_limit

        self.turn_speed = self.BASE_TURN_SPEED
        self.turn_duration = self.BASE_TURN_DURATION
        self.stuck_count = 0
        self.turn_records: List[TurnRecordV2] = []

        # 统计
        self.total_turns = 0
        self.successful_turns = 0
        self.adjustments = 0

        logger.info(
            f"AdaptiveTurnController initialized: "
            f"speed={base_speed}, duration={base_duration}s, "
            f"range=[{min_speed}-{max_speed}], dur_range=[{min_duration}-{max_duration}s]"
        )

    def evaluate_turn(
        self,
        distance_before: float,
        distance_after: float,
        direction: str = "unknown"
    ) -> Dict:
        """
        评估转向结果，自动调整参数

        Args:
            distance_before: 转向前超声波距离 (cm)
            distance_after: 转向后超声波距离 (cm)
            direction: 转向方向 "left" or "right"

        Returns:
            {
                "success": bool,
                "distance_change": float,
                "adjusted": bool,
                "turn_speed": float,
                "turn_duration": float,
                "reason": str
            }
        """
        distance_change = abs(distance_after - distance_before)
        self.total_turns += 1

        # 判断转向结果
        if distance_change >= self.SUCCESS_THRESHOLD:
            success = True
            self.successful_turns += 1
        elif distance_change >= self.PARTIAL_THRESHOLD:
            success = True  # 部分成功也算成功
            self.successful_turns += 1
        else:
            success = False

        result = {
            "success": success,
            "distance_change": round(distance_change, 1),
            "adjusted": False,
            "turn_speed": self.turn_speed,
            "turn_duration": self.turn_duration,
            "reason": "turn successful" if success else "turn failed"
        }

        old_speed = self.turn_speed
        old_duration = self.turn_duration

        if not success:
            # 转向失败
            self.stuck_count += 1

            if self.stuck_count >= self.STUCK_COUNT_LIMIT:
                # 连续失败，调整参数
                self._increase_turn_params()
                self.stuck_count = 0
                self.adjustments += 1

                result["adjusted"] = True
                result["turn_speed"] = self.turn_speed
                result["turn_duration"] = self.turn_duration
                result["reason"] = (
                    f"stuck {self.STUCK_COUNT_LIMIT}x, "
                    f"speed {old_speed:.1f}→{self.turn_speed:.1f}, "
                    f"duration {old_duration:.1f}→{self.turn_duration:.1f}s"
                )

                logger.info(
                    f"Turn params increased: speed {old_speed:.2f}→{self.turn_speed:.2f}, "
                    f"duration {old_duration:.2f}→{self.turn_duration:.2f}s (stuck)"
                )
            else:
                result["reason"] = f"turn failed, stuck_count={self.stuck_count}"
        else:
            # 转向成功，重置卡住计数
            self.stuck_count = 0

            # 如果参数高于基础值且转向成功，逐步恢复
            if self._is_above_base():
                self._decrease_turn_params()
                result["adjusted"] = True
                result["turn_speed"] = self.turn_speed
                result["turn_duration"] = self.turn_duration
                result["reason"] = (
                    f"success, restoring: "
                    f"speed {old_speed:.1f}→{self.turn_speed:.1f}, "
                    f"duration {old_duration:.1f}→{self.turn_duration:.1f}s"
                )

                logger.info(
                    f"Turn params decreased: speed {old_speed:.2f}→{self.turn_speed:.2f}, "
                    f"duration {old_duration:.2f}→{self.turn_duration:.2f}s (restoring)"
                )

        # 记录
        record = TurnRecordV2(
            timestamp=time.time(),
            direction=direction,
            speed_used=old_speed,
            duration_used=old_duration,
            success=success,
            distance_change=distance_change
        )
        self.turn_records.append(record)
        if len(self.turn_records) > 50:
            self.turn_records.pop(0)

        return result

    def _increase_turn_params(self):
        """增加转向参数（先时间后速度）"""
        # 先增加时间
        if self.turn_duration < self.MAX_TURN_DURATION:
            self.turn_duration = min(
                self.MAX_TURN_DURATION,
                self.turn_duration + self.DURATION_INCREASE
            )
        # 时间到上限后，增加速度
        elif self.turn_speed < self.MAX_TURN_SPEED:
            self.turn_speed = min(
                self.MAX_TURN_SPEED,
                self.turn_speed + self.SPEED_INCREASE
            )

    def _decrease_turn_params(self):
        """降低转向参数（恢复到基础值）"""
        # 先降低速度
        if self.turn_speed > self.BASE_TURN_SPEED:
            self.turn_speed = max(
                self.BASE_TURN_SPEED,
                self.turn_speed - self.SPEED_INCREASE
            )
        # 速度恢复后，降低时间
        elif self.turn_duration > self.BASE_TURN_DURATION:
            self.turn_duration = max(
                self.BASE_TURN_DURATION,
                self.turn_duration - self.DURATION_INCREASE
            )

    def _is_above_base(self) -> bool:
        """检查参数是否高于基础值"""
        return (self.turn_speed > self.BASE_TURN_SPEED or
                self.turn_duration > self.BASE_TURN_DURATION)

    def get_turn_params(self) -> Tuple[float, float]:
        """获取当前转向参数 (speed, duration)"""
        return self.turn_speed, self.turn_duration

    def reset(self):
        """重置到基础值"""
        self.turn_speed = self.BASE_TURN_SPEED
        self.turn_duration = self.BASE_TURN_DURATION
        self.stuck_count = 0
        logger.info(
            f"AdaptiveTurnController reset: "
            f"speed={self.BASE_TURN_SPEED:.2f}, duration={self.BASE_TURN_DURATION:.2f}s"
        )

    def get_stats(self) -> Dict:
        """获取统计信息"""
        success_rate = 0.0
        if self.total_turns > 0:
            success_rate = self.successful_turns / self.total_turns

        return {
            "turn_speed": round(self.turn_speed, 2),
            "turn_duration": round(self.turn_duration, 2),
            "base_speed": self.BASE_TURN_SPEED,
            "base_duration": self.BASE_TURN_DURATION,
            "speed_range": [self.MIN_TURN_SPEED, self.MAX_TURN_SPEED],
            "duration_range": [self.MIN_TURN_DURATION, self.MAX_TURN_DURATION],
            "stuck_count": self.stuck_count,
            "total_turns": self.total_turns,
            "successful_turns": self.successful_turns,
            "success_rate": round(success_rate, 2),
            "adjustments": self.adjustments
        }

    def get_recent_records(self, count: int = 10) -> List[Dict]:
        """获取最近的转向记录"""
        records = self.turn_records[-count:]
        return [
            {
                "timestamp": r.timestamp,
                "direction": r.direction,
                "speed_used": round(r.speed_used, 2),
                "duration_used": round(r.duration_used, 2),
                "success": r.success,
                "distance_change": round(r.distance_change, 1)
            }
            for r in records
        ]


class TurnPredictor:
    """
    转向预测器 V3 - 根据视觉位置预测转向时间

    基于 Pi Camera FOV ≈ 62° 的位置到角度映射，
    预测需要转多少时间才能让目标对准中心。

    自动标定功能：通过实际转向结果自动校准 angle_per_second 参数。
    """

    # 位置到角度映射 (基于 Pi Camera FOV ≈ 62°)
    POSITION_ANGLES = {
        "far-left": 45,     # 需要左转 45°
        "left": 25,         # 需要左转 25° (原设计22°，略微增大)
        "center-left": 12,  # 需要左转 12°
        "center": 0,        # 无需转向
        "center-right": 12, # 需要右转 12°
        "right": 25,        # 需要右转 25°
        "far-right": 45,    # 需要右转 45°
    }

    # 初始转向速度 (度/秒) - 会通过标定自动更新
    DEFAULT_ANGLE_PER_SECOND = 15.0  # 地毯上的初始估计

    def __init__(self, angle_per_second: float = None):
        """
        初始化转向预测器

        Args:
            angle_per_second: 转向速度 (度/秒)，None 则使用默认值
        """
        self.angle_per_second = angle_per_second or self.DEFAULT_ANGLE_PER_SECOND

        # 标定历史
        self.calibration_history: List[Dict] = []
        self.total_calibrations = 0

        logger.info(f"TurnPredictor initialized: {self.angle_per_second:.1f}°/s")

    def predict_turn(self, position: str) -> Dict:
        """
        根据目标位置预测转向参数

        Args:
            position: 视觉返回的位置 (left/center/right 等)

        Returns:
            {
                "direction": "left" | "right" | "none",
                "duration": float,      # 预测的转向时间
                "target_angle": float,  # 目标转向角度
                "confidence": float     # 预测置信度 (基于标定次数)
            }
        """
        # 获取角度
        target_angle = self.POSITION_ANGLES.get(position, 0)

        if target_angle < 5:  # 角度太小，不需要转向
            return {
                "direction": "none",
                "duration": 0,
                "target_angle": 0,
                "confidence": 1.0
            }

        # 判断转向方向
        if "left" in position:
            direction = "left"
        elif "right" in position:
            direction = "right"
        else:
            direction = "none"

        # 计算预测转向时间
        duration = target_angle / self.angle_per_second

        # 限制在合理范围 (0.5 - 5.0 秒)
        duration = max(0.5, min(duration, 5.0))

        # 置信度基于标定次数 (更多标定 = 更高置信度)
        confidence = min(0.9, 0.5 + 0.1 * self.total_calibrations)

        return {
            "direction": direction,
            "duration": round(duration, 2),
            "target_angle": target_angle,
            "confidence": round(confidence, 2)
        }

    def calibrate(self, position_before: str, position_after: str, duration: float) -> Dict:
        """
        用实测数据标定转向速度

        Args:
            position_before: 转向前的目标位置
            position_after: 转向后的目标位置
            duration: 实际转向时间 (秒)

        Returns:
            {
                "actual_angle": float,  # 计算出的实际转向角度
                "measured_speed": float, # 测量的转向速度 (度/秒)
                "new_angle_per_second": float,  # 更新后的参数
                "calibration_count": int
            }
        """
        if duration <= 0:
            return {
                "error": "Duration must be positive",
                "actual_angle": 0,
                "measured_speed": 0,
                "new_angle_per_second": self.angle_per_second,
                "calibration_count": self.total_calibrations
            }

        # 计算实际转向角度
        angle_before = self.POSITION_ANGLES.get(position_before, 0)
        angle_after = self.POSITION_ANGLES.get(position_after, 0)

        # 如果位置在不同侧 (left -> right)，角度变化更大
        if "left" in position_before and "right" in position_after:
            actual_angle = angle_before + angle_after
        elif "right" in position_before and "left" in position_after:
            actual_angle = angle_before + angle_after
        else:
            actual_angle = abs(angle_after - angle_before)

        if actual_angle == 0:
            return {
                "error": "No angle change detected",
                "actual_angle": 0,
                "measured_speed": 0,
                "new_angle_per_second": self.angle_per_second,
                "calibration_count": self.total_calibrations
            }

        # 计算测量的转向速度
        measured_speed = actual_angle / duration

        # 移动平均更新 (0.7 旧值 + 0.3 新测量)
        old_speed = self.angle_per_second
        self.angle_per_second = 0.7 * self.angle_per_second + 0.3 * measured_speed

        # 限制在合理范围 (5 - 60 度/秒)
        self.angle_per_second = max(5.0, min(60.0, self.angle_per_second))

        # 记录标定历史
        self.total_calibrations += 1
        record = {
            "timestamp": time.time(),
            "position_before": position_before,
            "position_after": position_after,
            "duration": duration,
            "actual_angle": actual_angle,
            "measured_speed": measured_speed,
            "old_speed": old_speed,
            "new_speed": self.angle_per_second
        }
        self.calibration_history.append(record)
        if len(self.calibration_history) > 20:
            self.calibration_history.pop(0)

        logger.info(
            f"TurnPredictor calibrated: {old_speed:.1f}°/s -> {self.angle_per_second:.1f}°/s "
            f"(measured: {measured_speed:.1f}°/s, angle: {actual_angle:.0f}°, dur: {duration:.1f}s)"
        )

        return {
            "actual_angle": round(actual_angle, 1),
            "measured_speed": round(measured_speed, 1),
            "new_angle_per_second": round(self.angle_per_second, 1),
            "calibration_count": self.total_calibrations
        }

    def reset(self):
        """重置到默认值"""
        self.angle_per_second = self.DEFAULT_ANGLE_PER_SECOND
        self.total_calibrations = 0
        self.calibration_history.clear()
        logger.info(f"TurnPredictor reset to {self.DEFAULT_ANGLE_PER_SECOND:.1f}°/s")

    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            "angle_per_second": round(self.angle_per_second, 1),
            "default_speed": self.DEFAULT_ANGLE_PER_SECOND,
            "calibration_count": self.total_calibrations,
            "history_len": len(self.calibration_history)
        }


class SmartTurnController:
    """
    智能转向控制器 V3 - 预测 + 实时视觉校正

    核心思路：
    1. 根据视觉位置预测转向时间
    2. 开始转向（非阻塞）
    3. 每 0.3 秒检测一次视觉，目标到中心时停止
    4. 用实际转向结果自动标定参数

    使用方法：
    - 调用 prepare_smart_turn() 获取预测参数
    - 调用 execute_turn_step() 执行分步转向并检测
    - 或使用 execute_smart_turn_blocking() 一次性完成
    """

    # 检测间隔
    CHECK_INTERVAL = 0.3  # 秒

    # 目标对准判定
    CENTER_POSITIONS = ["center", "center-left", "center-right"]

    def __init__(self, turn_predictor: TurnPredictor = None):
        """
        初始化智能转向控制器

        Args:
            turn_predictor: 转向预测器实例，None 则创建新实例
        """
        self.predictor = turn_predictor or TurnPredictor()

        # 转向状态
        self.is_turning = False
        self.turn_start_time = 0
        self.turn_target = ""
        self.turn_direction = ""
        self.turn_max_duration = 0
        self.predicted_duration = 0

        # 转向历史
        self.turn_history: List[Dict] = []
        self.total_turns = 0
        self.successful_turns = 0

        logger.info("SmartTurnController initialized")

    def prepare_smart_turn(self, target_position: str, timeout: float = 5.0) -> Dict:
        """
        准备智能转向 - 获取预测参数但不执行

        Args:
            target_position: 目标当前位置 (left/center/right 等)
            timeout: 最大转向时间 (秒)

        Returns:
            {
                "needs_turn": bool,
                "direction": str,
                "predicted_duration": float,
                "target_angle": float,
                "confidence": float
            }
        """
        prediction = self.predictor.predict_turn(target_position)

        if prediction["direction"] == "none":
            return {
                "needs_turn": False,
                "direction": "none",
                "predicted_duration": 0,
                "target_angle": 0,
                "confidence": 1.0
            }

        return {
            "needs_turn": True,
            "direction": prediction["direction"],
            "predicted_duration": min(prediction["duration"], timeout),
            "target_angle": prediction["target_angle"],
            "confidence": prediction["confidence"]
        }

    def start_turn(
        self,
        target: str,
        direction: str,
        predicted_duration: float,
        max_duration: float = 5.0
    ):
        """
        开始转向 - 设置状态但不执行电机控制

        实际电机控制需要外部执行

        Args:
            target: 目标描述
            direction: 转向方向 "left" or "right"
            predicted_duration: 预测的转向时间
            max_duration: 最大转向时间
        """
        self.is_turning = True
        self.turn_start_time = time.time()
        self.turn_target = target
        self.turn_direction = direction
        self.turn_max_duration = max_duration
        self.predicted_duration = predicted_duration

        logger.info(
            f"Smart turn started: {direction}, "
            f"predicted {predicted_duration:.1f}s, max {max_duration:.1f}s"
        )

    def check_turn_progress(self, current_position: str) -> Dict:
        """
        检查转向进度

        Args:
            current_position: 当前目标位置

        Returns:
            {
                "should_stop": bool,
                "reason": str,
                "elapsed_time": float,
                "current_position": str
            }
        """
        if not self.is_turning:
            return {
                "should_stop": True,
                "reason": "not_turning",
                "elapsed_time": 0,
                "current_position": current_position
            }

        elapsed = time.time() - self.turn_start_time

        # 检查是否到达中心
        if current_position in self.CENTER_POSITIONS:
            return {
                "should_stop": True,
                "reason": "reached_center",
                "elapsed_time": elapsed,
                "current_position": current_position
            }

        # 检查是否过转 (目标从一侧跑到另一侧)
        if self.turn_direction == "left" and "right" in current_position:
            return {
                "should_stop": True,
                "reason": "overshot",
                "elapsed_time": elapsed,
                "current_position": current_position
            }
        if self.turn_direction == "right" and "left" in current_position:
            return {
                "should_stop": True,
                "reason": "overshot",
                "elapsed_time": elapsed,
                "current_position": current_position
            }

        # 检查是否超时
        if elapsed >= self.turn_max_duration:
            return {
                "should_stop": True,
                "reason": "timeout",
                "elapsed_time": elapsed,
                "current_position": current_position
            }

        # 检查是否超过预测时间的 1.5 倍
        if elapsed >= self.predicted_duration * 1.5:
            return {
                "should_stop": True,
                "reason": "exceeded_prediction",
                "elapsed_time": elapsed,
                "current_position": current_position
            }

        # 继续转向
        return {
            "should_stop": False,
            "reason": "in_progress",
            "elapsed_time": elapsed,
            "current_position": current_position
        }

    def finish_turn(self, initial_position: str, final_position: str, actual_duration: float) -> Dict:
        """
        完成转向 - 记录结果并标定

        Args:
            initial_position: 转向前位置
            final_position: 转向后位置
            actual_duration: 实际转向时间

        Returns:
            {
                "success": bool,
                "initial_position": str,
                "final_position": str,
                "predicted_duration": float,
                "actual_duration": float,
                "calibration": dict
            }
        """
        self.is_turning = False
        self.total_turns += 1

        # 判断是否成功
        success = (
            final_position in self.CENTER_POSITIONS or
            (self.turn_direction == "left" and "right" in final_position) or
            (self.turn_direction == "right" and "left" in final_position)
        )

        if success:
            self.successful_turns += 1

        # 标定转向速度
        calibration = {}
        if actual_duration > 0:
            calibration = self.predictor.calibrate(
                initial_position, final_position, actual_duration
            )

        # 记录历史
        record = {
            "timestamp": time.time(),
            "target": self.turn_target,
            "direction": self.turn_direction,
            "initial_position": initial_position,
            "final_position": final_position,
            "predicted_duration": self.predicted_duration,
            "actual_duration": actual_duration,
            "success": success
        }
        self.turn_history.append(record)
        if len(self.turn_history) > 30:
            self.turn_history.pop(0)

        logger.info(
            f"Smart turn finished: {'success' if success else 'failed'}, "
            f"{initial_position} -> {final_position}, "
            f"predicted {self.predicted_duration:.1f}s, actual {actual_duration:.1f}s"
        )

        return {
            "success": success,
            "initial_position": initial_position,
            "final_position": final_position,
            "predicted_duration": round(self.predicted_duration, 2),
            "actual_duration": round(actual_duration, 2),
            "calibration": calibration
        }

    def get_predictor(self) -> TurnPredictor:
        """获取转向预测器"""
        return self.predictor

    def reset(self):
        """重置控制器"""
        self.is_turning = False
        self.total_turns = 0
        self.successful_turns = 0
        self.turn_history.clear()
        self.predictor.reset()
        logger.info("SmartTurnController reset")

    def get_stats(self) -> Dict:
        """获取统计信息"""
        success_rate = 0.0
        if self.total_turns > 0:
            success_rate = self.successful_turns / self.total_turns

        return {
            "is_turning": self.is_turning,
            "total_turns": self.total_turns,
            "successful_turns": self.successful_turns,
            "success_rate": round(success_rate, 2),
            "history_len": len(self.turn_history),
            "predictor": self.predictor.get_stats()
        }


class TPUSteeringCalculator:
    """
    TPU 转向角度计算器

    利用 TPU 物体检测的边界框位置计算精确转向角度。

    原理:
    - Pi Camera FOV ≈ 62°
    - 图像宽度 640 像素
    - 物体在图像中的 x 坐标 → 相对于中心的角度偏移

    公式:
    steering_angle = (bbox_center_x - IMAGE_CENTER) / IMAGE_CENTER × HALF_FOV

    优势:
    - 延迟: ~30ms (vs Gemini ~500-2000ms)
    - 精度: 像素级 (±1°)
    - 离线: 无需网络
    """

    # 相机参数 (Pi Camera v1/v2)
    CAMERA_FOV = 62.0        # 视场角 (度)
    IMAGE_WIDTH = 640        # 图像宽度 (像素)
    IMAGE_HEIGHT = 480       # 图像高度 (像素)
    IMAGE_CENTER_X = 320     # 图像中心 x
    IMAGE_CENTER_Y = 240     # 图像中心 y
    HALF_FOV = 31.0          # 半视场角 (度)

    # 转向标定参数 (从 TurnPredictor 获取)
    DEFAULT_ANGLE_PER_SECOND = 17.4  # 已标定值

    # 死区 (角度很小时不转向)
    DEADZONE_ANGLE = 3.0  # 度

    def __init__(self, angle_per_second: float = None):
        """
        初始化 TPU 转向计算器

        Args:
            angle_per_second: 转向速度 (度/秒)，None 则使用默认标定值
        """
        self.angle_per_second = angle_per_second or self.DEFAULT_ANGLE_PER_SECOND
        logger.info(f"TPUSteeringCalculator initialized: {self.angle_per_second:.1f}°/s")

    def calculate_steering_angle(self, bbox: list) -> float:
        """
        从 TPU 检测结果计算转向角度

        Args:
            bbox: [x1, y1, x2, y2] 边界框坐标
                  - 归一化格式 (0-1): 自动转换为像素
                  - 像素格式 (0-640): 直接使用

        Returns:
            steering_angle: 转向角度 (度)
                - 负值 = 目标在左侧，需要左转
                - 正值 = 目标在右侧，需要右转
                - 0 = 目标在中心
        """
        x1, y1, x2, y2 = bbox[0], bbox[1], bbox[2], bbox[3]

        # 检测是否为归一化坐标 (所有值都 < 2)
        is_normalized = all(v < 2.0 for v in [x1, y1, x2, y2])

        if is_normalized:
            # 归一化坐标 → 像素坐标
            x1 = x1 * self.IMAGE_WIDTH
            x2 = x2 * self.IMAGE_WIDTH

        # 计算边界框中心 x 坐标 (像素)
        bbox_center_x = (x1 + x2) / 2

        # 计算相对于图像中心的偏移 (-1 到 +1)
        offset_ratio = (bbox_center_x - self.IMAGE_CENTER_X) / self.IMAGE_CENTER_X

        # 转换为角度
        steering_angle = offset_ratio * self.HALF_FOV

        return steering_angle

    def calculate_turn_params(self, bbox: list) -> Dict:
        """
        计算完整的转向参数

        Args:
            bbox: [x1, y1, x2, y2] 边界框坐标 (归一化或像素)

        Returns:
            {
                "angle": float,        # 转向角度 (度)
                "direction": str,      # "left" / "right" / "center"
                "duration": float,     # 预测转向时间 (秒)
                "bbox_center_x": float,# 边界框中心 x (像素)
                "offset_ratio": float  # 偏移比例 (-1 到 +1)
            }
        """
        x1, x2 = bbox[0], bbox[2]

        # 检测是否为归一化坐标
        is_normalized = all(v < 2.0 for v in bbox)
        if is_normalized:
            x1 = x1 * self.IMAGE_WIDTH
            x2 = x2 * self.IMAGE_WIDTH

        # 计算角度
        angle = self.calculate_steering_angle(bbox)
        bbox_center_x = (x1 + x2) / 2
        offset_ratio = (bbox_center_x - self.IMAGE_CENTER_X) / self.IMAGE_CENTER_X

        # 判断方向
        if abs(angle) < self.DEADZONE_ANGLE:
            direction = "center"
            duration = 0
        elif angle < 0:
            direction = "left"
            duration = abs(angle) / self.angle_per_second
        else:
            direction = "right"
            duration = abs(angle) / self.angle_per_second

        # 限制转向时间
        duration = min(duration, 3.0)  # 最大 3 秒

        return {
            "angle": round(angle, 1),
            "direction": direction,
            "duration": round(duration, 2),
            "bbox_center_x": round(bbox_center_x, 1),
            "offset_ratio": round(offset_ratio, 3)
        }

    def calculate_from_detections(self, detections: List[Dict], target_class: str = None) -> Dict:
        """
        从检测结果列表计算转向参数

        Args:
            detections: TPU 检测结果列表
            target_class: 目标类别名称，None 则使用最大的检测结果

        Returns:
            转向参数字典，或 {"error": "..."} 如果没有检测到目标
        """
        if not detections:
            return {"error": "no_detections", "direction": "none", "angle": 0}

        # 筛选目标类别
        if target_class:
            target_class_lower = target_class.lower()
            filtered = [d for d in detections
                       if target_class_lower in d.get("label", "").lower()
                       or target_class_lower in d.get("class", "").lower()]
            if filtered:
                detections = filtered

        # 选择最大的检测结果 (通常是最近的)
        def get_size(d):
            bbox = d.get("bbox", d.get("box", [0, 0, 0, 0]))
            return (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])

        best_detection = max(detections, key=get_size)
        bbox = best_detection.get("bbox", best_detection.get("box", []))

        if len(bbox) < 4:
            return {"error": "invalid_bbox", "direction": "none", "angle": 0}

        # 计算转向参数
        result = self.calculate_turn_params(bbox)
        result["detection"] = {
            "label": best_detection.get("label", best_detection.get("class", "unknown")),
            "confidence": best_detection.get("confidence", best_detection.get("score", 0)),
            "bbox": bbox,
            "size": get_size(best_detection)
        }

        return result

    def update_calibration(self, angle_per_second: float):
        """更新标定参数"""
        self.angle_per_second = angle_per_second
        logger.info(f"TPUSteeringCalculator calibration updated: {self.angle_per_second:.1f}°/s")

    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            "angle_per_second": self.angle_per_second,
            "camera_fov": self.CAMERA_FOV,
            "image_size": [self.IMAGE_WIDTH, self.IMAGE_HEIGHT],
            "deadzone": self.DEADZONE_ANGLE
        }


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    controller = AdaptiveSpeedController()

    print("\n=== AdaptiveSpeedController Test ===\n")

    # 模拟正常移动
    print("1. Normal movement simulation:")
    for i in range(5):
        result = controller.evaluate_movement(
            expected_distance_cm=15.0,
            actual_distance_cm=14.0  # 效率 ~0.93
        )
        print(f"   Step {i+1}: efficiency={result['efficiency']}, action={result['action']}, speed={result['new_speed']:.2f}")

    # 模拟受阻
    print("\n2. Stuck simulation:")
    for i in range(5):
        result = controller.evaluate_movement(
            expected_distance_cm=15.0,
            actual_distance_cm=3.0  # 效率 ~0.2 (stuck)
        )
        print(f"   Step {i+1}: efficiency={result['efficiency']}, action={result['action']}, speed={result['new_speed']:.2f}, stuck_count={result['stuck_count']}")

    # 模拟打滑
    print("\n3. Slip simulation:")
    for i in range(3):
        result = controller.evaluate_movement(
            expected_distance_cm=10.0,
            actual_distance_cm=20.0  # 效率 2.0 (slip)
        )
        print(f"   Step {i+1}: efficiency={result['efficiency']}, action={result['action']}, speed={result['new_speed']:.2f}")

    print("\n4. Statistics:")
    stats = controller.get_stats()
    for k, v in stats.items():
        print(f"   {k}: {v}")
