# 视觉+声纳传感器融合 - 实时世界模型

## 更新日期: 2026-02-10

## 目标
使用摄像头和超声波传感器融合，建立实时世界模型，实现精确的物体定位和导航。

---

## 当前硬件状态

| 组件 | 状态 | 引脚/配置 |
|------|------|----------|
| Pi Camera OV5647 | ✅ 工作 | 640x480, 30fps |
| Coral Edge TPU | ✅ 工作 | micromamba coral 环境 |
| 超声波 HC-SR04 | ✅ 已测试 | GPIO 8(echo), 11(trigger) |
| 电机控制 | ✅ 修复 | MF(26,21)/MB(18,27)/MR(4,17) |

---

## 推荐方案：两阶段传感器融合

### 阶段 1: 底层传感器融合 (10-20Hz)

```
超声波 (10Hz) ──┐
                ├──> Kalman Filter ──> 融合距离
TPU检测 (15Hz) ──┘
```

**卡尔曼滤波器平滑超声波噪声：**
- 状态向量: `[距离, 速度]`
- 测量: 原始超声波距离
- 过程模型: `distance_t = distance_{t-1} + velocity * dt`

### 阶段 2: 语义世界模型 (5-10Hz)

```
融合距离 + TPU物体 ──> 世界模型 ──> 导航决策
```

---

## 摄像头-超声波坐标对齐

### 问题
- 超声波测量的是**锥形区域**内的距离（15-30°）
- 摄像头提供**2D像素坐标**
- 需要判断检测到的物体是否在超声波锥形区域内

### 解决方案：FOV 交叉验证

```python
# 物体在画面中的位置
object_center_x = (box_x1 + box_x2) / 2
relative_angle = (object_center_x - 320) * (62.2 / 640)  # Pi Camera FOV ~62°

# 超声波锥形区域约 15°
if abs(relative_angle) < 7.5:
    # 物体在超声波范围内 - 可以融合
    fused_distance = 0.8 * ultrasonic_dist + 0.2 * camera_estimated
else:
    # 物体在超声波范围外 - 仅用视觉估计
    fused_distance = camera_estimated
```

### 物理安装建议
```
       [摄像头]  --> 朝前
          |
    ------+------
          |
     [超声波] --> 朝前, 在摄像头下方 3-5cm
```

---

## 世界模型数据结构

### 追踪物体
```python
@dataclass
class TrackedObject:
    id: str
    class_name: str          # 从 TPU 检测 (如 "ball", "person")
    position: np.ndarray     # [x, y] 机器人坐标系 (cm)
    distance: float          # 融合后的距离
    confidence: float        # 检测置信度
    last_seen: float         # 时间戳
    kalman_state: np.ndarray # 用于追踪 [x, y, vx, vy]
```

### 世界模型
```python
@dataclass
class WorldModel:
    objects: Dict[str, TrackedObject]  # 追踪的物体
    closest_obstacle: float            # 最近障碍物距离 (cm)
    free_directions: List[float]       # 无障碍方向 (角度)
    robot_pose: np.ndarray             # [x, y, theta] 可选
    timestamp: float
```

---

## 核心代码实现

### 1. 卡尔曼滤波器 (filters/kalman.py)

```python
import numpy as np

class KalmanDistance:
    """一维卡尔曼滤波器，用于平滑超声波距离测量"""

    def __init__(self, process_noise=1.0, measurement_noise=25.0):
        # 状态: [距离, 速度]
        self.x = np.array([0.0, 0.0])
        self.P = np.eye(2) * 100  # 初始协方差

        # 噪声参数
        self.Q = np.diag([process_noise, 0.1])  # 过程噪声
        self.R = np.array([[measurement_noise]])  # 测量噪声 (5cm std -> 25)

        # 观测矩阵
        self.H = np.array([[1.0, 0.0]])

        # 状态转移矩阵 (假设 dt=0.1s)
        self.dt = 0.1
        self.F = np.array([[1, self.dt], [0, 1]])

    def predict(self):
        """预测步骤"""
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q

    def update(self, measurement: float) -> float:
        """更新步骤，返回滤波后的距离"""
        # 预测
        self.predict()

        # 计算卡尔曼增益
        y = measurement - self.H @ self.x  # 残差
        S = self.H @ self.P @ self.H.T + self.R  # 残差协方差
        K = self.P @ self.H.T @ np.linalg.inv(S)  # 卡尔曼增益

        # 更新状态
        self.x = self.x + K @ y
        self.P = (np.eye(2) - K @ self.H) @ self.P

        return self.x[0]  # 返回滤波后的距离

    def reset(self, initial_distance: float = 0.0):
        """重置滤波器状态"""
        self.x = np.array([initial_distance, 0.0])
        self.P = np.eye(2) * 100
```

### 2. 超声波驱动 (perception/ultrasonic.py)

```python
from gpiozero import DistanceSensor
import time
from filters.kalman import KalmanDistance

class FilteredUltrasonic:
    """带卡尔曼滤波的超声波传感器"""

    def __init__(self, echo_pin=8, trigger_pin=11, max_distance=2.0):
        self.sensor = DistanceSensor(
            echo=echo_pin,
            trigger=trigger_pin,
            max_distance=max_distance
        )
        self.kalman = KalmanDistance()
        self.last_raw = 0.0
        self.last_filtered = 0.0

    def measure_raw(self) -> float:
        """获取原始距离 (cm)"""
        distance = self.sensor.distance * 100
        self.last_raw = distance
        return distance

    def measure(self) -> float:
        """获取滤波后的距离 (cm)"""
        raw = self.measure_raw()
        if raw > 0:  # 有效测量
            self.last_filtered = self.kalman.update(raw)
        return self.last_filtered

    def get_both(self) -> tuple:
        """同时返回原始和滤波值"""
        raw = self.measure_raw()
        if raw > 0:
            filtered = self.kalman.update(raw)
        else:
            filtered = self.last_filtered
        return raw, filtered
```

### 3. 传感器融合 (perception/fusion.py)

```python
import numpy as np
import time
from picamera2 import Picamera2
from perception.ultrasonic import FilteredUltrasonic
# from perception.coral_detector import CoralDetector  # TPU 检测器

class SensorFusion:
    """视觉 + 超声波传感器融合"""

    # 摄像头参数
    CAMERA_FOV = 62.2  # Pi Camera 水平视角 (度)
    CAMERA_WIDTH = 640
    CAMERA_HEIGHT = 480

    # 超声波参数
    ULTRASONIC_FOV = 15.0  # 超声波锥形角度 (度)

    def __init__(self):
        # 初始化传感器
        self.ultrasonic = FilteredUltrasonic(echo=8, trigger=11)
        self.camera = Picamera2()
        self.camera.configure(self.camera.create_preview_configuration(
            main={"size": (self.CAMERA_WIDTH, self.CAMERA_HEIGHT)}
        ))
        self.camera.start()

        # TPU 检测器 (需要单独初始化)
        # self.detector = CoralDetector(...)

    def pixel_to_angle(self, pixel_x: float) -> float:
        """将像素 x 坐标转换为相对角度"""
        center_x = self.CAMERA_WIDTH / 2
        relative_x = pixel_x - center_x
        angle = relative_x * (self.CAMERA_FOV / self.CAMERA_WIDTH)
        return angle

    def is_in_ultrasonic_fov(self, pixel_x: float) -> bool:
        """判断物体是否在超声波视野内"""
        angle = abs(self.pixel_to_angle(pixel_x))
        return angle < (self.ULTRASONIC_FOV / 2)

    def fuse_distance(self, detection, ultrasonic_dist: float) -> float:
        """融合视觉估计和超声波距离"""
        center_x = (detection['box'][1] + detection['box'][3]) / 2 * self.CAMERA_WIDTH

        if self.is_in_ultrasonic_fov(center_x):
            # 物体在超声波范围内 - 加权融合
            # 超声波近距离更可靠
            if ultrasonic_dist < 50:
                weight_us = 0.8
            else:
                weight_us = 0.5

            # 视觉估计距离 (基于物体大小)
            visual_dist = self.estimate_distance_from_size(detection['size'])

            fused = weight_us * ultrasonic_dist + (1 - weight_us) * visual_dist
            return fused
        else:
            # 物体在超声波范围外 - 仅用视觉
            return self.estimate_distance_from_size(detection['size'])

    def estimate_distance_from_size(self, box_size: float) -> float:
        """基于检测框大小估计距离 (需要标定)"""
        if box_size < 0.01:
            return 200.0  # 太小，认为很远
        # 简化公式，需要实际标定
        return 5.0 / box_size

    def perceive(self) -> dict:
        """获取融合感知结果"""
        # 读取传感器
        raw_dist, filtered_dist = self.ultrasonic.get_both()
        frame = self.camera.capture_array()

        # TODO: TPU 物体检测
        # detections = self.detector.detect(frame)
        detections = []  # 占位

        # 融合
        objects = []
        for det in detections:
            fused_dist = self.fuse_distance(det, filtered_dist)
            objects.append({
                'class': det.get('class', 'unknown'),
                'distance': fused_dist,
                'confidence': det.get('score', 0.0),
                'in_ultrasonic_fov': self.is_in_ultrasonic_fov(
                    (det['box'][1] + det['box'][3]) / 2 * self.CAMERA_WIDTH
                )
            })

        return {
            'ultrasonic_raw': raw_dist,
            'ultrasonic_filtered': filtered_dist,
            'objects': objects,
            'timestamp': time.time()
        }
```

---

## 文件结构

```
/home/<user>/robot-v3/runtime/
├── filters/                   # 新建目录
│   ├── __init__.py
│   └── kalman.py              # 卡尔曼滤波器
├── perception/
│   ├── camera.py              # 已有
│   ├── ultrasonic.py          # 新建: 超声波 + 滤波
│   ├── fusion.py              # 新建: 传感器融合
│   └── world_model.py         # 新建: 世界模型 (后续)
└── motion/
    └── base.py                # 已更新 (MF/MB/MR)
```

---

## 性能预算

| 组件 | 目标延迟 | 可行性 |
|------|---------|--------|
| 超声波测量 | 30ms | ✅ |
| 卡尔曼更新 | <1ms | ✅ |
| TPU 推理 | 40ms | ✅ |
| 融合计算 | <5ms | ✅ |
| **总计** | **~80ms (12Hz)** | ✅ |

---

## 实施步骤

### Phase 1: 卡尔曼滤波 + 超声波 ⭐ 当前
1. 创建 `filters/` 目录和 `__init__.py`
2. 创建 `filters/kalman.py`
3. 创建 `perception/ultrasonic.py`
4. 测试滤波效果

### Phase 2: 传感器融合
1. 创建 `perception/fusion.py`
2. 摄像头-超声波坐标对齐
3. 融合距离估计

### Phase 3: 世界模型
1. 创建 `perception/world_model.py`
2. 物体追踪
3. 障碍物方向检测

### Phase 4: 集成
1. 更新 API 端点
2. 黄色圆柱追踪测试
3. 性能优化

---

## 测试命令

### 测试超声波滤波
```python
# SSH 到 Pi 后运行
import sys
sys.path.insert(0, "/home/<user>/robot-v3/runtime")

from perception.ultrasonic import FilteredUltrasonic
import time

sensor = FilteredUltrasonic()

print("Raw(cm)\tFiltered(cm)")
for _ in range(50):
    raw, filtered = sensor.get_both()
    print(f"{raw:.1f}\t{filtered:.1f}")
    time.sleep(0.1)
```

### 预期效果
- 原始读数: 跳跃大 (±10cm)
- 滤波后: 平滑 (±2cm)

---

## 参考资料

- [Kalman Filter for Ultrasonic](https://github.com/NagarajSMurthy/Kalman-estimation-of-ultrasonic-sensor)
- [PythonRobotics - Localization](https://atsushisakai.github.io/PythonRobotics/)
- [Camera Coordinate Transform](https://automaticaddison.com/how-to-convert-camera-pixels-to-robot-base-frame-coordinates/)
- [FilterPy Library](https://filterpy.readthedocs.io/)

---

*最后更新: 2026-02-10*
