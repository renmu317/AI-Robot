# 🧠 Robot Control - Complete SKILL Documentation

> **统一的机器人操作技能规范 - 涵盖V1/V2/V3所有版本**

---

## 📖 文档导航

- [版本选择指南](#版本选择指南)
- [核心架构](#核心架构)
- [工具清单](#工具清单)
- [模块详解](#模块详解)
  - [M1: 感知模块](#m1-感知模块)
  - [M2: 理解模块](#m2-理解模块)
  - [M3: 健康模块](#m3-健康模块-v3)
  - [M4: 控制模块](#m4-控制模块)
  - [M5: 验证模块](#m5-验证模块-v3)
  - [M6: 自动修复模块](#m6-自动修复模块-v3)
- [标准流程](#标准流程)
- [安全规则](#安全规则)
- [实战示例](#实战示例)

---

## 🎯 版本选择指南

### 三个版本定位

| 版本 | 定位 | 适用场景 | 学习时间 | 成功率 |
|------|------|---------|---------|--------|
| **V1** | 基础原型 | 单一任务、学习概念 | 1天 | 50-60% |
| **V2** | 实用系统 | 多步任务、实际应用 | 2-3天 | 70-80% |
| **V3** | 工业级 | 生产环境、无人值守 | 5-7天 | 85-95% |

### 快速决策

```
【我是新手】→ 从V1开始
【硬件刚到货】→ 用V2快速上手
【需要高可靠性】→ 用V3
【不确定】→ 先用V2
```

### 版本对比表

| 功能模块 | V1 | V2 | V3 | 说明 |
|---------|:--:|:--:|:--:|------|
| **M1: 感知** | ✅ | ✅ | ✅ | 基础传感器 |
| **M2: 理解** | ⚠️ | ✅ | ✅ | V1基础，V2+Gemini |
| **M3: 健康** | ❌ | ❌ | ✅ | V3独有 |
| **M4: 控制** | ✅ | ✅ | ✅ | V1基础，V2智能，V3受限 |
| **M5: 验证** | ❌ | ⚠️ | ✅ | V2手动，V3强制 |
| **M6: 修复** | ❌ | ❌ | ✅ | V3独有 |
| **工具数量** | 5 | 13 | 18 | - |
| **代码量** | 500行 | 1000行 | 2000行 | - |

---

## 🏗️ 核心架构

### 统一六层架构

```
┌─────────────────────────────────────────────┐
│  L0. 感知层 (Perception)                     │
│  版本: V1/V2/V3                              │
│  功能: 传感器数据采集（雷达、摄像头、IMU）    │
│  工具: robot_observe                         │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  L1. 理解层 (Understanding)                  │
│  版本: V2/V3 (V1简化版)                      │
│  功能: Gemini场景理解、物体识别、空间关系    │
│  工具: robot_sense_scene, robot_detect_smart │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  L2. 健康层 (Health) ⭐ V3新增              │
│  版本: V3                                    │
│  功能: 系统健康监控、风险评估、自动降级      │
│  工具: robot_health_check, robot_assess_risk │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  L3. 执行层 (Execution)                      │
│  版本: V1/V2/V3                              │
│  功能: 运动控制、路径规划、物体抓取          │
│  工具: robot_move, robot_navigate, robot_grab│
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  L4. 验证层 (Verification) ⭐ V3新增        │
│  版本: V3 (V2手动)                           │
│  功能: 动作验证、执行轨迹记录、审计追溯      │
│  工具: robot_verify_action, replay_trace     │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│  L5. 修复层 (Auto-Fix) ⭐ V3新增            │
│  版本: V3                                    │
│  功能: 参数自动调整、有界重试、门控机制      │
│  工具: robot_auto_tune, robot_bounded_retry  │
└─────────────────────────────────────────────┘
```

### 版本演进路径

```
V1 (MVP)
├── L0: 感知（基础）
├── L1: 理解（简化）
└── L3: 执行（基础）

V2 (实用)
├── L0: 感知（完整）
├── L1: 理解（Gemini）
└── L3: 执行（智能）

V3 (工业)
├── L0: 感知（完整）
├── L1: 理解（Gemini）
├── L2: 健康（新增）⭐
├── L3: 执行（受约束）
├── L4: 验证（新增）⭐
└── L5: 修复（新增）⭐
```

---

## 📋 工具清单

### 按模块分类

#### M1: 感知模块

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_observe` | ✅ | ✅ | ✅ | 基础观察 |
| `robot_sense_scene` | ❌ | ✅ | ✅ | Gemini场景理解 |

#### M2: 理解模块

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_detect` | ✅ | ✅ | ✅ | 基础检测 |
| `robot_detect_smart` | ❌ | ✅ | ✅ | 融合检测 |
| `robot_map_environment` | ❌ | ✅ | ✅ | 环境建图 |
| `robot_track_object` | ❌ | ✅ | ✅ | 物体追踪 |
| `robot_estimate_pose` | ❌ | ✅ | ✅ | 位姿估计 |

#### M3: 健康模块（V3独有）

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_health_check` | ❌ | ❌ | ✅ | 健康检查 |
| `robot_assess_risk` | ❌ | ❌ | ✅ | 风险评估 |
| `robot_update_health` | ❌ | ❌ | ✅ | 更新健康分数 |

#### M4: 控制模块

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_move` | ✅ | ✅ | ✅ | 基础移动 |
| `robot_navigate` | ❌ | ✅ | ✅ | 智能导航 |
| `robot_grab` | ✅ | ✅ | ✅ | 基础抓取 |
| `robot_grab_smart` | ❌ | ✅ | ✅ | 智能抓取 |
| `robot_plan_path` | ❌ | ✅ | ✅ | 路径规划 |

#### M5: 验证模块（V3独有）

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_verify_action` | ❌ | ❌ | ✅ | 动作验证 |
| `robot_get_replay_trace` | ❌ | ❌ | ✅ | 获取轨迹 |
| `robot_export_trace` | ❌ | ❌ | ✅ | 导出分析 |

#### M6: 自动修复模块（V3独有）

| 工具 | V1 | V2 | V3 | 说明 |
|------|:--:|:--:|:--:|------|
| `robot_auto_tune` | ❌ | ❌ | ✅ | 自动调参 |
| `robot_bounded_retry` | ❌ | ❌ | ✅ | 有界重试 |
| `robot_check_gate` | ❌ | ❌ | ✅ | 门控检查 |

### 版本统计

- **V1:** 5个工具
- **V2:** 13个工具
- **V3:** 18个工具

---

## 📦 模块详解

## M1: 感知模块

> **适用版本:** V1/V2/V3  
> **核心功能:** 环境感知、传感器数据采集

### 工具：robot_observe

**适用版本:** V1/V2/V3

**功能说明:**
```yaml
用途: 快速获取当前传感器状态
输入:
  includeCamera: boolean    # V1/V2/V3
  includeLidar: boolean     # V2/V3 (V1可选)
  includeIMU: boolean       # V2/V3

输出:
  timestamp: float
  camera: 
    image_path: string      # V2/V3
  lidar:
    obstacle_count: int     # V2/V3
    closest_obstacle: float # V2/V3
  imu:
    orientation: object     # V2/V3
```

**版本差异:**
```
V1: 仅支持基础摄像头
V2: 完整传感器支持
V3: 同V2 + 健康状态记录
```

**使用示例:**

<details>
<summary>V1示例</summary>

```javascript
// V1: 基础使用
{
  "tool": "robot_observe",
  "input": {
    "includeCamera": true
  }
}

// 返回简化数据
{
  "camera": {
    "image_captured": true
  }
}
```
</details>

<details>
<summary>V2示例</summary>

```javascript
// V2: 完整传感器
{
  "tool": "robot_observe",
  "input": {
    "includeCamera": true,
    "includeLidar": true,
    "includeIMU": true
  }
}

// 返回完整数据
{
  "camera": {"image_path": "/tmp/obs.jpg"},
  "lidar": {
    "obstacle_count": 5,
    "closest": 0.8
  },
  "imu": {
    "orientation": {"roll": 0, "pitch": 0, "yaw": 12}
  }
}
```
</details>

<details>
<summary>V3示例</summary>

```javascript
// V3: 自动健康更新
{
  "tool": "robot_observe",
  "input": {
    "includeCamera": true,
    "includeLidar": true
  }
}

// 返回 + 健康影响
{
  "data": {...},
  "health_impact": {
    "perception_confidence": 0.95,
    "health_delta": +1
  }
}
```
</details>

---

### 工具：robot_sense_scene

**适用版本:** V2/V3 ⭐ (V2核心功能)

**功能说明:**
```yaml
用途: Gemini场景理解，返回语义信息
输入:
  query: string            # 自然语言查询

输出:
  objects: array           # 识别的物体
    - name: string
    - color: string
    - location: string     # "桌面中央"
    - accessibility: string # "easy"
  scene_description: string
  spatial_relationships: array
  recommendations: string
```

**何时使用:**
- V2/V3的首选感知工具
- 需要理解"桌上"、"旁边"等语义
- 复杂场景分析
- 抓取前的场景评估

**使用示例:**

<details>
<summary>V2示例</summary>

```javascript
{
  "tool": "robot_sense_scene",
  "input": {
    "query": "描述场景中可以抓取的物体"
  }
}

// 返回
{
  "objects": [
    {
      "name": "红色的球",
      "color": "红色",
      "location": "桌面右侧",
      "size": "small",
      "accessibility": "easy"
    }
  ],
  "scene_description": "桌面上有一个红色的球和一个杯子",
  "spatial_relationships": [
    "球在杯子右侧约20cm"
  ],
  "recommendations": "建议从右侧接近抓取红球"
}
```
</details>

<details>
<summary>V3示例</summary>

```javascript
// V3: 同V2，但会记录到Replay Trace

{
  "tool": "robot_sense_scene",
  "input": {"query": "找可抓物体"}
}

// 内部自动执行：
// 1. Gemini分析
// 2. 记录到replay_trace
// 3. 更新perception_confidence_trend
// 4. 可能影响health_score
```
</details>

---

## M2: 理解模块

> **适用版本:** V1(基础)/V2(完整)/V3(完整)  
> **核心功能:** 物体检测、环境理解、位姿估计

### 工具：robot_detect

**适用版本:** V1/V2/V3

**功能说明:**
```yaml
用途: 基础颜色检测（OpenCV）
输入:
  color: string           # "red", "blue", "green"

输出: # V1
  found: boolean
  
输出: # V2/V3
  detections: array
    - object: string
    - confidence: float
    - position: object    # 像素坐标
```

**版本差异:**
```
V1: 简单颜色检测
V2: OpenCV + 置信度
V3: 同V2 + 置信度趋势追踪
```

---

### 工具：robot_detect_smart ⭐

**适用版本:** V2/V3 (V2核心功能)

**功能说明:**
```yaml
用途: 融合检测（摄像头 + 雷达 + Gemini）
输入:
  query: string           # "红色的球"

输出:
  detections: array
    - object:
        name: string
        gemini_description: object  # V2/V3
    - position:
        distance: float   # 雷达数据（米）
        angle: float      # 角度
        3d_coords:        # 3D坐标
          x: float
          y: float
        confidence: float # 0-1
```

**这是V2/V3的主力检测工具！**

**何时使用:**
- 需要精确位置（±2cm）
- 复杂物体识别
- 导航前定位目标
- V2/V3标准流程

**使用示例:**

<details>
<summary>V2示例</summary>

```javascript
{
  "tool": "robot_detect_smart",
  "input": {
    "query": "桌上的红球"
  }
}

// 返回
{
  "detections": [
    {
      "object": {
        "name": "红色的球",
        "color": "红色",
        "size": "直径约10cm"
      },
      "position": {
        "distance": 0.85,    // 雷达测距
        "angle": 12,
        "3d_coords": {
          "x": 0.83,
          "y": 0.18
        },
        "confidence": 0.92
      },
      "context": {
        "location": "桌面上",
        "accessibility": "容易抓取"
      }
    }
  ]
}
```
</details>

<details>
<summary>V3示例</summary>

```javascript
// V3: 检测后自动健康评估

{
  "tool": "robot_detect_smart",
  "input": {"query": "红球"}
}

// 内部逻辑：
if (confidence < 0.6) {
  health_score -= 5
  level = "CAUTION"
}

// 如果连续2次失败：
if (consecutive_failures >= 2) {
  health_score -= 10
  trigger_bounded_retry()
}
```
</details>

---

### 其他理解工具（V2/V3）

#### robot_map_environment

```yaml
用途: 创建环境地图
适用: 大空间导航、多目标任务
版本: V2/V3
```

#### robot_track_object

```yaml
用途: 连续追踪移动物体
适用: 动态目标、视觉伺服
版本: V2/V3
```

#### robot_estimate_pose

```yaml
用途: 估计机器人自身位姿
适用: 定位、导航校准
版本: V2/V3
```

---

## M3: 健康模块（V3）

> **适用版本:** V3独有 ⭐  
> **核心功能:** 系统健康监控、风险评估、自动降级

### 核心概念：系统健康状态

```yaml
system_health:
  score: 0-100            # 动态分数
  level: SAFE | CAUTION | DANGEROUS | ABORT
  
  # 影响因素
  factors:
    perception_confidence_trend   # 感知置信度趋势
    localization_stability        # 定位稳定性
    retry_count                   # 重试次数
    collision_risk                # 碰撞风险
```

### 健康等级定义

#### SAFE (80-100)
```yaml
行为:
  允许所有动作
  速度限制: 100%
  重试次数: 3次
  自动修复: 启用

典型场景:
  - 系统刚启动
  - 连续成功执行
  - 传感器状态良好
```

#### CAUTION (60-79)
```yaml
行为:
  禁止动作: [grab_smart]
  速度限制: 60%
  重试次数: 2次
  自动修复: 启用
  强制检查: 每次移动前检查障碍

典型场景:
  - 检测置信度下降
  - 1-2次导航重试
  - 出现小问题但可继续
```

#### DANGEROUS (40-59)
```yaml
行为:
  仅允许: [observe, sense_scene, move]
  速度限制: 30%
  重试次数: 1次
  自动修复: 禁用
  人类批准: 所有动作前需确认

典型场景:
  - 连续失败
  - 传感器异常
  - 频繁碰撞警告
```

#### ABORT (0-39)
```yaml
行为:
  仅允许: [observe, request_help]
  速度限制: 0%
  重试次数: 0次
  强制: 立即人类介入

典型场景:
  - 紧急停止触发
  - 检测到碰撞
  - 传感器失效
```

### 工具：robot_health_check

**功能说明:**
```yaml
用途: 检查系统健康状态，危险动作前必须调用
输入:
  action_type: "navigate" | "grab" | "move"
  context: optional

输出:
  health:
    score: 85
    level: "SAFE"
    allowed: true
    constraints:
      max_speed: 1.0
      retry_limit: 3
  recommendation: "proceed"
```

**使用示例:**

```javascript
// V3: 执行前强制检查
{
  "tool": "robot_health_check",
  "input": {
    "action_type": "navigate"
  }
}

// 返回
{
  "health": {
    "score": 65,
    "level": "CAUTION",
    "allowed": true,
    "constraints": {
      "max_speed": 0.6,
      "retry_limit": 2,
      "mandatory_checks": ["obstacle_check"]
    }
  },
  "recommendation": "降低速度，增强安全检查"
}

// Claude的决策：
// 1. 看到level=CAUTION
// 2. 通知用户："系统处于谨慎模式，将降低速度"
// 3. 调用navigate时设置speed=0.6
```

---

### 工具：robot_assess_risk

**功能说明:**
```yaml
用途: 评估特定动作的风险
输入:
  planned_action:
    type: "navigate"
    target: {distance: 2.0, obstacles: 3}

输出:
  risk_score: 15        # 0-100
  risk_level: "low"     # low/medium/high
  factors:
    - factor: "obstacle_density"
      contribution: 10
  proceed: true
```

**风险评估规则:**

```python
risk_score = 0

# 距离因素
if distance > 2.0:
    risk_score += 10

# 障碍物因素
risk_score += obstacle_count * 5

# 环境因素
if light_level < 0.3:
    risk_score += 15

# 历史因素
if recent_failures > 2:
    risk_score += 20

# 等级判定
if risk_score < 20: level = "low"
elif risk_score < 50: level = "medium"
else: level = "high"
```

---

### 健康分数自动更新规则

```yaml
# 减分事件
detection_confidence_low: -5        # <0.6
navigation_retry: -5
grasp_failed: -10
obstacle_too_close: -15            # <0.3m
consecutive_failures_2x: -10
emergency_stop_triggered: -30
collision_detected: -40
sensor_failure: -50

# 加分事件
successful_navigation: +2
high_confidence_detection: +1      # >0.9
task_completed: +5
human_intervention: reset_to_100
idle_recovery: +1 per 10s
```

**自动化示例:**

```javascript
// 场景：连续两次检测失败

step_1: robot_detect_smart
→ confidence: 0.55
→ health: 100 → 95 (-5)

step_2: robot_detect_smart (retry)
→ failed
→ consecutive_failures = 2
→ health: 95 → 85 (-10)

step_3: auto_decision
→ health = 85 (SAFE)
→ 允许继续
→ 但已接近CAUTION阈值

step_4: 如果再失败
→ health: 85 → 75 (CAUTION)
→ 速度降低到60%
→ 禁止抓取
```

---

## M4: 控制模块

> **适用版本:** V1(基础)/V2(智能)/V3(受约束)  
> **核心功能:** 运动控制、导航、抓取

### 工具：robot_move

**适用版本:** V1/V2/V3

**功能说明:**
```yaml
用途: 基础方向移动
输入:
  direction: "forward" | "backward" | "left" | "right"
  speed: 0-100         # 百分比
  duration: float      # 秒

输出: # V1
  status: "success"

输出: # V2/V3
  status: "success"
  actual_displacement: float
  obstacles_detected: int
```

**版本差异:**

```
V1: 盲目移动，无安全检查
V2: 雷达避障，自动停止
V3: 
  - 受健康状态约束
  - 速度受max_speed_limit限制
  - 持续监控，自动记录
```

**V3安全约束:**

```python
# V3执行前检查
if health.level == "ABORT":
    return "禁止移动"

if health.level == "DANGEROUS":
    speed = min(speed, 0.3)  # 强制30%

if health.level == "CAUTION":
    speed = min(speed, 0.6)  # 强制60%

# 执行中监控
while moving:
    if lidar.obstacle_distance < 0.3:
        emergency_stop()
        health_score -= 30
```

---

### 工具：robot_navigate ⭐

**适用版本:** V2/V3 (V2核心功能)

**功能说明:**
```yaml
用途: 智能导航到目标位置
输入:
  target:              # 来自detect_smart的结果
    distance: float
    angle: float
    confidence: float
  strategy: "direct" | "safe" | "optimal"

输出:
  status: "arrived" | "failed"
  final_position_error: float  # 米
  obstacles_avoided: int
  path_taken: array           # V2/V3轨迹
```

**导航策略:**

```yaml
direct:
  描述: 直线前往
  适用: 无障碍、近距离
  风险: 中

safe:
  描述: 绕行避障
  适用: 有障碍物
  风险: 低

optimal:
  描述: 平衡速度和安全
  适用: 默认选项
  风险: 低-中
```

**V3导航流程:**

```javascript
// V3强制流程
step_1: robot_health_check({action: "navigate"})
→ 检查是否允许

step_2: robot_assess_risk({
  planned_action: {
    type: "navigate",
    distance: 0.85,
    obstacles: 2
  }
})
→ 评估风险

step_3: if (risk > 50 or health < 60)
→ 降级策略或请求批准

step_4: robot_navigate(...)
→ 执行导航

step_5: robot_verify_action({
  action: "navigate",
  expected: {distance_to_target: "<0.1m"}
})
→ 验证是否到达
```

---

### 工具：robot_grab

**适用版本:** V1/V2/V3

**功能说明:**
```yaml
用途: 基础抓取
输入:
  target: object
  force: 0-100        # V2/V3，V1无

输出: # V1
  status: "success" | "failed"

输出: # V2/V3
  status: "success"
  grasp_confirmed: boolean
  force_reading: float
```

---

### 工具：robot_grab_smart ⭐

**适用版本:** V2/V3 (V2核心功能)

**功能说明:**
```yaml
用途: Gemini视觉伺服抓取
输入:
  target: object      # detect_smart结果
  strategy: "gentle" | "firm" | "auto"

输出:
  grasp_success: boolean
  alignment_iterations: int    # 对准次数
  final_force: float
  gemini_feedback: string     # 抓取评估
```

**抓取策略:**

```yaml
gentle:
  力度: 30-50%
  适用: 易碎物品、轻物体
  
firm:
  力度: 60-80%
  适用: 重物体、形状规则

auto:
  力度: Gemini动态建议
  适用: 默认，最智能
```

**V2/V3抓取流程（视觉伺服）:**

```javascript
// V2/V3内部流程
step_1: robot_sense_scene("gripper对准目标了吗？")
→ Gemini视觉分析

step_2: if (not_aligned)
  → adjust_position()
  → goto step_1
  
step_3: if (aligned)
  → close_gripper()
  → monitor_force()

step_4: robot_sense_scene("我抓住了吗？")
→ Gemini确认

step_5: if (confirmed)
  → lift_object()
  → verify_still_holding()
```

**V3额外约束:**

```python
# V3抓取前检查
if health.level == "CAUTION":
    return "CAUTION模式禁止抓取"

if health.level == "DANGEROUS":
    return "DANGEROUS模式禁止抓取"

# 抓取失败处理
if grasp_failed:
    health_score -= 10
    if retry_count >= 2:
        request_human_demonstration()
```

---

### 工具：robot_plan_path

**适用版本:** V2/V3

**功能说明:**
```yaml
用途: 规划从A到B的路径
输入:
  start: {x, y}
  goal: {x, y}
  obstacles: array

输出:
  path: array of waypoints
  estimated_time: float
  safety_score: float
```

---

## M5: 验证模块（V3）

> **适用版本:** V3独有 ⭐  
> **核心功能:** 动作验证、执行轨迹记录、完全可审计

### 核心概念：Replay Trace

**什么是Replay Trace？**

```yaml
定义: 完整的执行轨迹记录
目的:
  - 调试分析
  - 故障复现
  - 性能优化
  - 持续学习

记录内容:
  - 每一步的感知快照
  - 动作指令和Claude推理
  - 传感器反馈
  - 健康和风险判断
  - 验证结果
  - 异常信息
```

**Replay Trace结构:**

```python
trace_entry = {
    # 基础信息
    "timestamp": 1706580000,
    "step_number": 1,
    "trace_id": "uuid",
    
    # 感知快照（执行前）
    "perception_snapshot": {
        "lidar_scan": [...],
        "camera_image": "/tmp/step1.jpg",
        "gemini_scene": {...},
        "detected_objects": [...],
        "health_score": 85
    },
    
    # 动作指令
    "action_command": {
        "tool": "robot_navigate",
        "parameters": {"target": {...}},
        "claude_reasoning": "用户要求移动到红球"
    },
    
    # 传感器反馈（执行中）
    "sensor_feedback": {
        "lidar_during": [...],
        "imu_data": [...],
        "motor_current": [...]
    },
    
    # 判断决策
    "judge_decision": {
        "health_check": {
            "before": 85,
            "after": 83,
            "level": "SAFE"
        },
        "risk_assessment": {
            "score": 12,
            "level": "low"
        },
        "verification": {
            "success": True,
            "conditions_met": [...]
        }
    },
    
    # 结果
    "result": {
        "status": "success",
        "execution_time": 2.3,
        "side_effects": ["health: 85→83"]
    },
    
    # 异常（如果有）
    "exceptions": [],
    
    # 人类干预（如果有）
    "human_intervention": None
}
```

---

### 工具：robot_verify_action

**功能说明:**
```yaml
用途: 验证刚才执行的动作是否成功
输入:
  action: "navigate" | "grab" | "move"
  expected_outcome:
    distance_to_target: "<0.1m"
    object_in_gripper: true

输出:
  verified: boolean
  actual_outcome: object
  discrepancies: array
  replay_trace_updated: boolean
```

**验证规则表:**

```yaml
navigate:
  success_conditions:
    - distance_to_target < 0.1m
    - no_new_obstacles
    - health_score >= 80
  verification_method:
    - robot_observe
    - compare_position

grab_smart:
  success_conditions:
    - grasp_confirmed: true
    - target_lifted: true
    - no_damage_detected: true
  verification_method:
    - robot_sense_scene: "我抓住了吗？"
    - force_sensor_reading
    - camera_confirm

move:
  success_conditions:
    - no_collision
    - expected_displacement_achieved
  verification_method:
    - position_delta
    - lidar_scan_compare
```

**使用示例:**

```javascript
// V3: 导航后验证
step_1: robot_navigate({target: ball})
→ status: "arrived"

step_2: robot_verify_action({
  action: "navigate",
  expected_outcome: {
    distance_to_target: "<0.1m"
  }
})

// 返回
{
  "verified": true,
  "actual_outcome": {
    "distance_to_target": 0.08  // 实测
  },
  "discrepancies": [],  // 无差异
  "replay_trace_updated": true
}

// 如果失败
{
  "verified": false,
  "actual_outcome": {
    "distance_to_target": 0.35  // 超过0.1m
  },
  "discrepancies": [
    "distance超出预期"
  ],
  "recommendation": "建议重新导航或调整目标"
}
```

---

### 工具：robot_get_replay_trace

**功能说明:**
```yaml
用途: 获取最近N步的执行轨迹
输入:
  last_n_steps: 5

输出:
  trace: array of trace_entries
  summary:
    total_steps: 5
    successful: 3
    failed: 2
    average_health: 82
  patterns:
    - "连续2次低置信度检测"
```

**分析用途:**

```javascript
// 场景：任务失败，分析原因

Claude调用:
robot_get_replay_trace({last_n_steps: 10})

// 返回轨迹，Claude分析发现：
patterns: [
  "步骤3-5: 检测置信度持续下降 0.9→0.7→0.5",
  "步骤6: 导航重试",
  "步骤8: 健康分数降到65，进入CAUTION",
  "步骤10: 抓取失败（因为禁止抓取）"
]

// Claude给用户的解释：
"任务失败是因为光线不足导致检测置信度下降，
系统自动进入CAUTION模式禁止了抓取。
建议改善光线或降低置信度阈值。"
```

---

### 工具：robot_export_trace

**功能说明:**
```yaml
用途: 导出完整轨迹用于深度分析
输入:
  format: "json" | "csv"
  include_images: boolean

输出:
  file_path: string
  metadata:
    trace_id: string
    session_duration: float
    total_actions: int
    success_rate: float
```

**导出文件示例:**

```json
{
  "metadata": {
    "trace_id": "trace_20250130_001",
    "start_time": "2025-01-30T10:00:00Z",
    "end_time": "2025-01-30T10:05:23Z",
    "total_steps": 15,
    "final_health": 78,
    "task_status": "PARTIAL_SUCCESS"
  },
  "timeline": [...],
  "statistics": {
    "success_rate": 0.8,
    "average_health": 84,
    "total_retries": 3,
    "perception_avg_confidence": 0.85
  },
  "failure_patterns": [
    {
      "pattern": "low_light_detection",
      "occurrences": 2,
      "severity": "medium"
    }
  ]
}
```

---

## M6: 自动修复模块（V3）

> **适用版本:** V3独有 ⭐  
> **核心功能:** 参数自动调整、有界重试、门控安全

### 核心概念：白名单/黑名单

**白名单（允许自动调整）:**

```yaml
navigation:
  speed:
    range: [0.1, 1.0]
    current: 0.5
    reason: "性能优化"
  
  obstacle_distance_threshold:
    range: [0.3, 2.0]
    current: 0.5
    reason: "环境适应"

detection:
  confidence_threshold:
    range: [0.5, 0.95]
    current: 0.7
    reason: "光线适应"

grasp:
  gripper_force:
    range: [10, 80]  # %
    current: 50
    constraint: "需要力传感器"
```

**黑名单（绝对禁止修改）:**

```yaml
safety_critical:
  - emergency_stop_threshold: 0.3m
  - max_speed_limit: 1.0 m/s
  - max_force_limit: 100%
  - tilt_angle_limit: 30°

control_structure:
  - health_score_calculation
  - risk_assessment_algorithm
  - verification_rules

emergency_policy:
  - collision_response
  - sensor_failure_handling
  - lost_localization_protocol
```

---

### 工具：robot_auto_tune

**功能说明:**
```yaml
用途: 在白名单范围内自动调整参数
输入:
  problem: "low_detection_confidence"
  target_parameter: "confidence_threshold"

输出:
  allowed: boolean
  old_value: 0.7
  new_value: 0.6
  gate_checks_passed: array
  applied: boolean
```

**门控条件（6个必须全部满足）:**

```python
1. health_score >= 60
2. parameter in whitelist
3. problem in known_patterns
4. replay_trace.complete()
5. auto_fix_attempts < 3
6. time_since_last_fix > 60s
```

**使用示例:**

```javascript
// 场景：连续低置信度检测

step_1: robot_detect_smart
→ confidence: 0.55 (低于0.6)
→ health: 95

step_2: robot_detect_smart (retry)
→ confidence: 0.52
→ health: 90
→ 触发auto_tune逻辑

step_3: robot_check_gate({
  parameter: "confidence_threshold",
  proposed_change: 0.7 → 0.6
})

// 检查结果
{
  "gate_checks": {
    "health_ok": true,        // 90 >= 60
    "in_whitelist": true,     // ✅
    "known_pattern": true,    // ✅ 
    "trace_complete": true,   // ✅
    "retry_limit_ok": true,   // 0 < 3
    "cooldown_ok": true       // ✅
  },
  "allowed": true
}

step_4: robot_auto_tune({
  problem: "low_confidence",
  target: "confidence_threshold"
})

// 应用
{
  "old_value": 0.7,
  "new_value": 0.6,
  "applied": true,
  "reason": "适应低光环境"
}

step_5: robot_detect_smart (retry)
→ confidence: 0.65
→ SUCCESS!
```

---

### 工具：robot_bounded_retry

**功能说明:**
```yaml
用途: 根据预定义策略智能重试
输入:
  failure_type: "navigation_failed"
  attempt_number: 1

输出:
  should_retry: boolean
  strategy: "retry_same_path"
  modifications: object
  health_penalty: -5
  max_attempts: 3
```

**重试策略表:**

```yaml
navigation_failed:
  max_attempts: 3
  strategies:
    attempt_1:
      action: "retry_same_path"
      modifications: {speed: 0.7}
    attempt_2:
      action: "try_different_path"
      modifications: {obstacle_distance: 0.8}
    attempt_3:
      action: "request_human_help"
  health_penalty: -5 per retry

detection_failed:
  max_attempts: 3
  strategies:
    attempt_1:
      action: "retry_better_angle"
      modifications: {rotate: 15}
    attempt_2:
      action: "lower_threshold"
      modifications: {confidence: 0.6}
    attempt_3:
      action: "request_manual_position"

grasp_failed:
  max_attempts: 2  # 更严格
  strategies:
    attempt_1:
      action: "adjust_force"
      modifications: {force: 60}
    attempt_2:
      action: "request_demonstration"
  health_penalty: -10 per retry
```

**使用示例:**

```javascript
// 场景：导航失败

step_1: robot_navigate(target)
→ status: "failed"
→ reason: "obstacle_blocking"

step_2: robot_bounded_retry({
  failure_type: "navigation_failed",
  attempt_number: 1
})

// 返回
{
  "should_retry": true,
  "strategy": "retry_same_path",
  "modifications": {
    "speed": 0.7  // 降速重试
  },
  "health_penalty": -5,
  "max_attempts": 3
}

step_3: robot_navigate(target, speed=0.7)
→ SUCCESS

// 如果仍失败
step_4: robot_bounded_retry({
  failure_type: "navigation_failed",
  attempt_number: 2
})

{
  "should_retry": true,
  "strategy": "try_different_path",
  "modifications": {
    "obstacle_distance": 0.8  // 绕行
  }
}

// 如果2次都失败
step_5: robot_bounded_retry({
  failure_type: "navigation_failed",
  attempt_number: 3
})

{
  "should_retry": false,
  "strategy": "request_human_help",
  "reason": "达到最大重试次数"
}
```

---

### 工具：robot_check_gate

**功能说明:**
```yaml
用途: 检查是否满足门控条件
输入:
  parameter: "confidence_threshold"
  proposed_change: {from: 0.7, to: 0.6}

输出:
  allowed: boolean
  checks: object
  reason: string
```

**门控检查详解:**

```python
def check_gate(parameter, proposed_change):
    checks = {}
    
    # 检查1：健康状态
    checks["health_ok"] = (health_score >= 60)
    
    # 检查2：白名单
    checks["in_whitelist"] = (parameter in WHITELIST)
    checks["in_blacklist"] = (parameter not in BLACKLIST)
    
    # 检查3：已知模式
    checks["known_pattern"] = (problem_type in KNOWN_PATTERNS)
    
    # 检查4：轨迹完整
    checks["trace_complete"] = replay_trace.is_complete()
    
    # 检查5：重试限制
    checks["retry_limit_ok"] = (auto_fix_attempts < 3)
    
    # 检查6：冷却时间
    time_since_last = time.now() - last_fix_time
    checks["cooldown_ok"] = (time_since_last > 60)
    
    # 综合判断
    allowed = all(checks.values())
    
    return {
        "allowed": allowed,
        "checks": checks,
        "reason": explain_decision(checks)
    }
```

---

## 📋 标准流程

### V1标准流程（简单任务）

```yaml
任务: "移动到红色物体"

流程:
  1. robot_observe(includeCamera=true)
     → 获取环境
  
  2. robot_detect(color="red")
     → 找到红色
  
  3. robot_move(direction="forward", duration=2)
     → 移动
  
  4. 完成
```

**特点:**
- 简单直接
- 无智能理解
- 无验证
- 适合学习

---

### V2标准流程（智能任务）

```yaml
任务: "去拿桌上的红球"

Phase 1: 场景理解
  step_1: robot_sense_scene
    query: "描述桌面物体，特别是红色的球"
    → 获得语义理解
  
  step_2: robot_detect_smart
    query: "桌上的红球"
    → 获得精确位置（0.85m, 12°）

Phase 2: 导航
  step_3: robot_navigate
    target: detected_ball
    strategy: "optimal"
    → 到达目标位置（误差<0.1m）

Phase 3: 抓取
  step_4: robot_grab_smart
    target: ball
    strategy: "auto"
    → Gemini视觉伺服
    → 成功抓取

Phase 4: 验证（可选）
  step_5: robot_sense_scene
    query: "我成功抓住球了吗？"
    → Gemini确认
```

**特点:**
- Gemini场景理解
- 融合检测定位
- 智能视觉伺服
- 高成功率（70-80%）

---

### V3标准流程（工业级）

```yaml
任务: "去拿桌上的红球"

Phase 0: 健康检查
  step_0: robot_health_check
    action_type: "complex_task"
    
  decision:
    if level == "ABORT":
      → STOP, request_help
    if level == "DANGEROUS":
      → 降级模式
    else:
      → 继续

Phase 1: 场景理解
  step_1: robot_sense_scene
    query: "描述桌面物体"
    → Gemini理解
    → 自动记录到replay_trace
    → 更新perception_confidence
  
  step_2: robot_detect_smart
    query: "红球"
    → 精确位置
    → if confidence < 0.6: health -= 5

Phase 2: 风险评估
  step_3: robot_assess_risk
    planned_action:
      type: "navigate_then_grasp"
      distance: 0.85
    → risk_score: 15 (low)
  
  step_4: robot_health_check
    action_type: "navigate"
    → 确认允许执行

Phase 3: 导航
  step_5: robot_navigate
    target: ball
    
  执行中监控:
    - 持续雷达扫描
    - if obstacle < 0.3m: emergency_stop
  
  step_6: robot_verify_action
    action: "navigate"
    expected: {distance < 0.1m}
    → 验证到达
    → 记录到replay_trace

Phase 4: 抓取前准备
  step_7: robot_health_check
    action_type: "grab_smart"
    
  if health.level == "CAUTION":
    → "谨慎模式禁止抓取"
    → 请求人类决定

Phase 5: 抓取
  step_8: robot_grab_smart
    target: ball
    strategy: "auto"
    
  内部步骤:
    - Gemini对准检查
    - 逐步接近
    - 闭合gripper
    - 力度监控
  
  step_9: robot_verify_action
    action: "grab_smart"
    expected: {object_in_gripper: true}

Phase 6: 最终验证
  step_10: robot_sense_scene
    query: "确认抓住了红球？"
    → Gemini二次确认
  
  step_11: 自动更新
    - update_health: +2
    - record_success_pattern
    - export_replay_trace

结果:
  status: "SUCCESS"
  final_health: 92
  total_time: 8.5s
  replay_trace: 可审计
```

**特点:**
- 完整健康监控
- 风险评估
- 强制验证
- 完全可审计
- 自动降级
- 高成功率（85-95%）

---

## 🛡️ 安全规则

### V1安全规则（基础）

```yaml
红线（绝对禁止）:
  - 速度超过100%
  - 持续时间超过10秒
  - 无观察盲目移动

黄金规则（应该遵守）:
  - 移动前先观察
  - 检测失败询问用户
  - 抓取前确认位置
```

---

### V2安全规则（智能）

```yaml
红线（绝对禁止）:
  - 速度超过70%（除非明确要求）
  - 雷达检测到障碍<0.3m时移动
  - 未检测到目标就导航
  - 抓取力度超过80%（无力传感器）

黄金规则（必须遵守）:
  - 先sense_scene理解场景
  - 用detect_smart精确定位
  - 导航用optimal策略
  - 抓取用auto策略（Gemini指导）
  - 失败重试最多3次

优先级规则:
  - sense_scene > detect_smart > navigate > grab_smart
  - 复杂任务分解为简单步骤
  - 每步验证成功再继续
```

---

### V3安全规则（工业级）

```yaml
一级规则（健康优先）:
  执行任何动作前:
    IF health == "ABORT":
      → 只能observe或request_help
      → 所有执行工具禁用
    
    IF health == "DANGEROUS":
      → 需要人类明确批准
      → 速度≤30%
      → 禁止抓取
    
    IF health == "CAUTION":
      → 禁止抓取
      → 速度≤60%
      → 增强验证

二级规则（验证强制）:
  危险动作（navigate, grab_smart）:
    → 必须调用robot_verify_action
    → 失败自动降health
    → 记录到replay_trace
  
  重试:
    → 使用robot_bounded_retry
    → 每次重试扣health
    → 最多3次（抓取2次）

三级规则（自动修复门控）:
  Auto-tune前:
    → robot_check_gate验证
    → 参数必须在白名单
    → health >= 60
    → 记录修改历史
  
  黑名单参数:
    → 绝对禁止修改
    → 任何尝试→ABORT

四级规则（审计要求）:
  每个动作:
    → 记录完整replay_trace
    → 包含感知、决策、结果
    → 可导出分析

五级规则（人类权威）:
  系统降级:
    → health < 60: 谨慎模式
    → health < 40: 人类批准
    → health < 20: 立即停止
  
  人类干预:
    → 可随时覆盖决策
    → 干预后health重置100
    → 记录干预原因
```

---

## 💡 实战示例

### 示例1：简单移动（V1）

<details>
<summary>V1实现</summary>

```
用户: "前进1秒"

Claude:
step_1: robot_move
  input: {
    direction: "forward",
    speed: 50,
    duration: 1.0
  }

output: {status: "success"}

回复: "已前进1秒"
```

**特点:** 简单直接，无验证
</details>

---

### 示例2：找物体（V2）

<details>
<summary>V2实现</summary>

```
用户: "找到红色的球"

Claude:

step_1: robot_sense_scene
  input: {query: "场景中的物体"}
  output: {
    objects: [
      {name: "红色的球", location: "桌面右侧"}
    ]
  }

step_2: robot_detect_smart
  input: {query: "红球"}
  output: {
    position: {
      distance: 0.85,
      angle: 12,
      confidence: 0.92
    }
  }

回复: "我找到了红球，位置在前方0.85米，偏右12度"
```

**特点:** 
- Gemini理解场景
- 精确定位
- 高置信度
</details>

---

### 示例3：完整抓取任务（V3）

<details>
<summary>V3实现</summary>

```
用户: "去拿桌上的红球"

Claude:

=== Phase 0: 健康检查 ===
step_0: robot_health_check
  input: {action_type: "complex_task"}
  output: {
    health: {score: 100, level: "SAFE"},
    allowed: true
  }

=== Phase 1: 理解场景 ===
step_1: robot_sense_scene
  input: {query: "描述桌面物体"}
  output: {
    objects: [{
      name: "红色的球",
      location: "桌面中央",
      accessibility: "easy"
    }],
    recommendations: "从前方接近"
  }
  
  [自动]: 
    - 记录到replay_trace
    - perception_confidence = 0.95
    - health +1 → 101 (保持100)

step_2: robot_detect_smart
  input: {query: "红球"}
  output: {
    position: {
      distance: 0.85,
      angle: 12,
      3d: {x: 0.83, y: 0.18},
      confidence: 0.92
    }
  }
  
  [自动]:
    - confidence > 0.9: health +1

=== Phase 2: 风险评估 ===
step_3: robot_assess_risk
  input: {
    planned_action: {
      type: "navigate_then_grasp",
      distance: 0.85
    }
  }
  output: {
    risk_score: 15,
    risk_level: "low",
    proceed: true
  }

step_4: robot_health_check
  input: {action_type: "navigate"}
  output: {
    health: {score: 100, level: "SAFE"},
    constraints: {max_speed: 1.0},
    allowed: true
  }

=== Phase 3: 导航 ===
step_5: robot_navigate
  input: {target: ball_position}
  
  [执行中监控]:
    - 雷达扫描正常
    - 无障碍物<0.3m
  
  output: {
    status: "arrived",
    position_error: 0.08
  }

step_6: robot_verify_action
  input: {
    action: "navigate",
    expected: {distance_to_target: "<0.1m"}
  }
  output: {
    verified: true,
    actual: {distance: 0.08},
    replay_trace_updated: true
  }

回复用户: "已导航到红球附近（误差8cm），准备抓取"

=== Phase 4: 抓取检查 ===
step_7: robot_health_check
  input: {action_type: "grab_smart"}
  output: {
    health: {score: 98, level: "SAFE"},
    allowed: true
  }

=== Phase 5: 抓取 ===
step_8: robot_grab_smart
  input: {target: ball, strategy: "auto"}
  
  [内部Gemini视觉伺服]:
    - 对准检查: aligned
    - 接近
    - 闭合gripper (force: 45%)
    - 提升
  
  output: {
    grasp_success: true,
    force: 45,
    gemini_feedback: "成功抓住球"
  }

step_9: robot_verify_action
  input: {
    action: "grab_smart",
    expected: {object_in_gripper: true}
  }
  output: {verified: true}

=== Phase 6: 最终确认 ===
step_10: robot_sense_scene
  input: {query: "确认抓住了红球？"}
  output: {
    confirmation: "是的，gripper中有红球"
  }

[自动更新]:
  - health +2 → 100
  - record_success_pattern
  - export_replay_trace

最终回复:
"✅ 任务完成！我已成功抓住桌上的红球。

执行摘要:
- 导航精度: 8cm
- 抓取成功: ✓
- 最终健康: 100 (SAFE)
- 总耗时: 8.5秒

[replay_trace已保存，可用于分析]"
```

**特点:**
- 完整的6个阶段
- 每步都有验证
- 自动健康管理
- 完全可审计
- 成功率接近100%（理想环境）
</details>

---

### 示例4：失败处理（V3）

<details>
<summary>V3失败场景</summary>

```
用户: "去拿红球"

=== 执行开始 ===
step_1: robot_sense_scene
  output: {objects: [{name: "红球"}]}
  health: 100

step_2: robot_detect_smart
  output: {
    position: {confidence: 0.55}  # 低！
  }
  
  [自动]:
    - confidence < 0.6
    - health -5 → 95

Claude思考: "置信度较低，重试一次"

step_3: robot_bounded_retry
  input: {
    failure_type: "low_confidence",
    attempt: 1
  }
  output: {
    should_retry: true,
    strategy: "adjust_angle"
  }

step_4: robot_detect_smart (retry)
  output: {confidence: 0.52}  # 更低
  
  [自动]:
    - consecutive_failures = 2
    - health -10 → 85

Claude思考: "连续失败，检查是否可以自动调整"

step_5: robot_check_gate
  input: {
    parameter: "confidence_threshold",
    change: {from: 0.7, to: 0.6}
  }
  output: {
    allowed: true,  # health=85 > 60
    checks: {
      health_ok: true,
      in_whitelist: true,
      ...
    }
  }

step_6: robot_auto_tune
  input: {
    problem: "low_confidence",
    target: "confidence_threshold"
  }
  output: {
    old: 0.7,
    new: 0.6,
    applied: true
  }

Claude通知用户: "检测置信度低，已自动降低阈值适应环境"

step_7: robot_detect_smart (retry 3)
  output: {
    position: {confidence: 0.65}  # 成功！
  }
  health: 85

step_8: robot_navigate...
  [继续执行]

最终:
  - 任务成功
  - health: 88 (降级但仍SAFE)
  - 自动适应了环境
  - 完整记录了调优过程
```

**V3优势体现:**
1. 自动检测问题
2. 有界智能重试
3. 门控自动调优
4. 完整记录过程
5. 成功恢复执行
</details>

---

### 示例5：健康降级（V3）

<details>
<summary>V3降级场景</summary>

```
用户: "连续执行5个抓取任务"

=== 初始状态 ===
health: 100 (SAFE)

=== 任务1 ===
执行: 成功
health: 100

=== 任务2 ===
检测失败: confidence 0.55
health: 95
重试: 成功
health: 93

=== 任务3 ===
导航重试
health: 88
抓取成功
health: 90

=== 任务4 ===
检测失败 x2
health: 80 → 70  # 进入CAUTION！

Claude检测到:
step: robot_health_check
output: {
  health: {
    score: 70,
    level: "CAUTION"
  },
  constraints: {
    max_speed: 0.6,
    禁止抓取: true
  }
}

Claude通知用户:
"⚠️ 系统健康降至CAUTION模式（分数:70）
由于连续失败，系统已自动：
- 降低移动速度到60%
- 暂时禁止抓取动作

建议：
1. 检查环境光线
2. 确认传感器状态
3. 或选择继续观察模式"

用户: "改善光线后继续"

[用户改善环境]

step: robot_sense_scene
output: {高置信度场景}
health: 72

step: robot_detect_smart
output: {confidence: 0.88}
health: 75

Claude: "检测恢复正常，但仍在CAUTION模式，继续观察..."

=== 任务5 ===
step: robot_detect_smart
output: {confidence: 0.92}
health: 78

step: robot_navigate
output: {success}
health: 80  # 回到SAFE！

Claude: 
"✅ 系统健康已恢复到SAFE模式（分数:80）
现在可以继续完整任务"

step: robot_grab_smart
output: {success}
health: 85

最终:
  - 5个任务: 4成功 1降级
  - 自动降级保护系统
  - 恢复后自动解除限制
  - 完整记录在replay_trace
```

**V3安全机制体现:**
1. 自动检测健康下降
2. 主动降级保护
3. 清晰通知用户
4. 自动恢复机制
5. 全程可审计
</details>

---

## 📊 版本选择决策树

```
开始使用
  ↓
【是否第一次使用机器人？】
  │
  ├─ 是 → V1（1天快速上手）
  │      ↓
  │   【学习1-2天后】
  │      ↓
  │   升级到V2
  │
  └─ 否 → 【任务复杂度？】
           │
           ├─ 简单（单一动作）→ V1
           │
           ├─ 中等（多步骤）→ V2
           │
           └─ 复杂（生产级）→ 【是否需要无人值守？】
                               │
                               ├─ 否 → V2（人工监督）
                               │
                               └─ 是 → V3（完全自动化）

【使用一段时间后评估】
  ↓
【是否频繁遇到以下问题？】
  - 不知道为什么失败
  - 需要反复调试
  - 成功率不稳定
  - 无法追溯问题
  │
  ├─ 否 → 继续当前版本
  │
  └─ 是 → 升级到下一版本
           (V1→V2→V3)
```

---

## 🎓 学习路径建议

### 路径1：新手（推荐）

```
Week 1: V1基础
├─ 理解5个基础工具
├─ 完成简单任务
├─ 熟悉工具调用
└─ 了解限制

Week 2: V2进阶
├─ 学习Gemini理解
├─ 掌握融合检测
├─ 理解智能导航
└─ 练习复杂任务

Week 3-4: 评估是否需要V3
├─ 如果需要高可靠性 → V3
├─ 如果V2够用 → 继续V2
└─ 积累使用经验
```

---

### 路径2：进阶用户

```
Week 1: 快速通过V1/V2
├─ 2天掌握V2
├─ 理解系统限制
└─ 识别改进点

Week 2: 直接V3
├─ 理解健康系统
├─ 掌握验证机制
├─ 学习自动修复
└─ 实施工业级系统
```

---

## 📚 相关文档

- **V2详细文档:** `SKILL_V2.md`
- **V3提案:** `SKILL_V3_PROPOSAL.md`
- **版本对比:** `V2_VS_V3_GUIDE.md`
- **完整开发指南:** `COMPLETE_DEVELOPMENT_GUIDE.md`
- **硬件安装:** `HARDWARE_INSTALLATION_GUIDE.md`

---

## 🎯 快速开始

### 如果你是新手
1. 阅读本文档的"版本选择指南"
2. 从V1或V2开始（推荐V2）
3. 参考`QUICKSTART_V2.md`快速部署
4. 按需升级到V3

### 如果你需要V3
1. 确保已掌握V2
2. 阅读`SKILL_V3_PROPOSAL.md`理解设计
3. 实施健康、验证、修复模块
4. 逐步启用V3功能

---

## ✅ 版本兼容性

**向后兼容:**
- V2完全兼容V1工具
- V3完全兼容V2工具
- 可以混合使用（V2工具 + V3验证）

**渐进式采用:**
- 可以先用V2，只启用部分V3功能
- 例如：V2 + 健康检查
- 或：V2 + Replay Trace

---

## 📝 总结

### V1：快速原型
- ✅ 5个基础工具
- ✅ 简单直接
- ✅ 1天上手
- ✅ 适合学习

### V2：实用系统
- ✅ 13个智能工具
- ✅ Gemini场景理解
- ✅ 融合精确检测
- ✅ 70-80%成功率
- ✅ 适合大多数应用

### V3：工业级
- ✅ 18个完整工具
- ✅ 自动健康管理
- ✅ 强制验证审计
- ✅ 有界自动修复
- ✅ 85-95%成功率
- ✅ 适合生产环境

**选择建议:**
- 🟢 学习/原型 → V1或V2
- 🟡 实际应用 → V2
- 🔴 生产/无人值守 → V3

---

**文档版本:** 1.0.0-unified  
**涵盖版本:** V1 + V2 + V3  
**最后更新:** 2025-01-30  
**状态:** 完整统一文档

---

**Happy Building!** 🤖🚀
