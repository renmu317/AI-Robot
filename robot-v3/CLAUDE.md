# Robot V3 - 项目记忆 (2026-02-12 重写)

## 项目概述

基于 Raspberry Pi 4B 的履带式机器人，通过 HTTP API 控制。

### 连接信息

| 项目 | 值 |
|------|-----|
| SSH | `ssh <user>@raspberrypi.local` |
| 密码 | (see local config) |
| API | `http://raspberrypi.local:5000` |
| IP | (see local config) |

### 硬件平台

| 组件 | 型号 |
|------|------|
| 机器人套件 | BLONWINER 2in1 Robot Kit (履带式) |
| 控制板 | Raspberry Pi 4B |
| 电机控制板 | 2in1 RPI Board (NOT L298N!) |
| TPU | Google Coral USB Accelerator |
| 摄像头 | Pi Camera Module v1 (OV5647) |

---

## 🔴 电机控制（2026-02-12 实测验证）

### GPIO 引脚定义

| 电机 | 功能 | Pin 1 (正向) | Pin 2 (反向) |
|------|------|-------------|-------------|
| MF | 前轮（两个前轮一起） | GPIO 26 | GPIO 21 |
| MB | 后轮（两个后轮一起） | GPIO 18 | GPIO 27 |
| MR | 转向电机 | GPIO 4 (左转) | GPIO 17 (右转) |

### 电机结构

```
    [前轮左] ====== [前轮右]
         \   MF   /
          \     /
           [MR] ← 转向电机（独立）
          /     \
         /   MB  \
    [后轮左] ====== [后轮右]

重心偏右（电池在右侧）
```

---

## 🔴 转向方法（关键！）

### 核心发现

1. **转向电机必须用 GPIO 直接控制，不能用 PWM**
2. **必须先启动转向，延迟后再加入前进**
3. **左右转向不对称**（电池在右侧导致重心偏右）

### 左转方法（正常工作）

```python
import lgpio
import time

h = lgpio.gpiochip_open(0)

# 初始化引脚
for pin in [4, 17, 26, 18]:
    lgpio.gpio_claim_output(h, pin)

# ========== 左转 ==========
# Step 1: 启动左转
lgpio.gpio_write(h, 4, 1)    # GPIO 4 = 左转 HIGH

# Step 2: 延迟 1 秒（关键！让转向机构到位）
time.sleep(1.0)

# Step 3: 启动前进 PWM 100%
lgpio.tx_pwm(h, 26, 1000, 100)  # 前轮 100%
lgpio.tx_pwm(h, 18, 1000, 100)  # 后轮 100%

# Step 4: 运行指定时间
time.sleep(2.0)  # duration

# Step 5: 停止所有
lgpio.tx_pwm(h, 26, 1000, 0)
lgpio.tx_pwm(h, 18, 1000, 0)
lgpio.gpio_write(h, 26, 0)
lgpio.gpio_write(h, 18, 0)
lgpio.gpio_write(h, 4, 0)

lgpio.gpiochip_close(h)
```

| 参数 | 值 |
|------|-----|
| 转向 GPIO | 4 (直接 HIGH) |
| 延迟 | **1.0 秒** |
| 前轮 | PWM 100% |
| 后轮 | PWM 100% |
| 效果 | ✅ 正常转弯，2秒约转 20-30° |

### 右转方法（困难 - 必须用速差）

**原因**：电池在右侧，重心偏右，右转需要对抗重心。

```python
import lgpio
import time

h = lgpio.gpiochip_open(0)

# 初始化引脚
for pin in [4, 17, 26, 18]:
    lgpio.gpio_claim_output(h, pin)

# ========== 右转（速差方法）==========
# Step 1: 启动右转
lgpio.gpio_write(h, 17, 1)   # GPIO 17 = 右转 HIGH

# Step 2: 延迟 0.5 秒
time.sleep(0.5)

# Step 3: 速差前进（前轮慢、后轮快）
lgpio.tx_pwm(h, 26, 1000, 80)   # 前轮 80% PWM
lgpio.gpio_write(h, 18, 1)       # 后轮 100% GPIO（直接高电平）

# Step 4: 运行指定时间
time.sleep(2.0)  # duration

# Step 5: 停止所有
lgpio.tx_pwm(h, 26, 1000, 0)
lgpio.gpio_write(h, 26, 0)
lgpio.gpio_write(h, 18, 0)
lgpio.gpio_write(h, 17, 0)

lgpio.gpiochip_close(h)
```

| 参数 | 值 |
|------|-----|
| 转向 GPIO | 17 (直接 HIGH) |
| 延迟 | 0.5 秒 |
| 前轮 | **80% PWM** |
| 后轮 | **100% GPIO** |
| 效果 | ⚠️ 轻微转向，2秒约转 10-15° |

### 右转失败的方法（不要用！）

| 方法 | 结果 |
|------|------|
| 原地转向（前轮后退+后轮前进）| ❌ 完全不动 |
| 只用后轮 | ❌ 不行 |
| 前后轮都 100% PWM | ❌ 直线前进 |
| PWM 控制转向电机 | ❌ 转向必须用 GPIO |
| steer_delay 0.1-0.3 秒 | ❌ 太短，转向不到位 |

### 导航策略

| 场景 | 解决方案 |
|------|----------|
| 左转任意角度 | GPIO 方法（延迟 1 秒 + PWM 100%）|
| 右转小角度 | 速差方法多次（2-3 次累积）|
| 右转大角度 | **后退 + 左转绕过**（比直接右转更可靠）|
| 目标在右侧 | 优先考虑左转 270°，比右转 90° 更可靠 |

---

## 停止函数

```python
def stop_all(h):
    """停止所有电机 - PWM 和 GPIO 都要清零"""
    for pin in [26, 18]:
        lgpio.tx_pwm(h, pin, 1000, 0)
    for pin in [26, 18, 21, 27, 4, 17]:
        lgpio.gpio_write(h, pin, 0)
```

---

## 前进/后退

```python
# 前进
lgpio.tx_pwm(h, 26, 1000, 100)  # 前轮 GPIO 26
lgpio.tx_pwm(h, 18, 1000, 100)  # 后轮 GPIO 18
time.sleep(duration)
stop_all(h)

# 后退
lgpio.tx_pwm(h, 21, 1000, 100)  # 前轮后退 GPIO 21
lgpio.tx_pwm(h, 27, 1000, 100)  # 后轮后退 GPIO 27
time.sleep(duration)
stop_all(h)
```

**注意**：履带在地毯上需要 100% PWM 才能有效移动。

---

## 文件位置

### Mac 端
```
/path/to/robot-v3/mcp-server/
```

### Pi 端
```
/home/<user>/robot-v3/runtime/
├── server.py              # Flask HTTP 服务器
├── motion/
│   └── base.py            # 电机控制（需要按上述方法修改）
├── perception/
│   ├── camera.py
│   ├── gemini_vision.py
│   └── fusion.py
└── vision/
    └── detector.py        # TPU 检测
```

---

## 服务管理

```bash
# 启动服务
sudo systemctl start robot-v3

# 停止服务
sudo systemctl stop robot-v3

# 重启服务
sudo systemctl restart robot-v3

# 查看状态
sudo systemctl status robot-v3
```

---

## API 端点

| 端点 | 方法 | 用途 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/perceive` | POST | Gemini 视觉感知 |
| `/locate` | POST | 定位物体 |
| `/move` | POST | 前进/后退 |
| `/stop` | POST | 停止 |
| `/ultrasonic` | GET | 超声波距离 |
| `/test/move_with_steering` | POST | 转向测试 |

---

## Overlay 保护系统

```bash
# 查看状态
overlay-ctl status

# 禁用（修改文件前）
overlay-ctl disable && sudo reboot

# 启用（修改完成后）
overlay-ctl enable && sudo reboot
```

**注意**：启用 overlay 后，重启会丢失所有修改。

---

## 已知问题

1. **右转困难**：电池在右侧导致重心偏右，右转效果差
2. **转向延迟**：必须 1 秒延迟，否则转向机构来不及到位
3. **地毯阻力大**：需要 100% PWM 才能移动

---

## 待办

- [ ] 修改 base.py 的 move_with_steering 方法，使用正确的转向逻辑
- [ ] 添加左右转向不对称的补偿算法
- [ ] 标定转向角度与时间的映射关系

---

---

## 🤖 MCP 工具完整参考

Robot V3 提供以下 MCP 工具供 Claude 使用。MCP 服务器位于 `/path/to/robot-v3/mcp-server/`。

### 感知工具 (Sense Tools)

| 工具 | 描述 |
|------|------|
| `robot_perceive` | 主感知工具：获取环境完整理解 |
| `robot_locate` | 定位特定物体 |

#### robot_perceive

获取机器人对环境的完整理解。结合：
- 摄像头图像捕获
- Gemini AI 场景理解
- 物体检测与识别
- 空间关系分析
- 危险识别
- 导航建议

**参数：**
```json
{
  "focus": "string (可选) - 聚焦提示，如 'red objects', 'obstacles'",
  "include_image": "boolean (默认 false) - 是否返回 base64 图像"
}
```

**返回：**
- `scene_description`: 场景自然语言描述
- `objects`: 检测到的物体列表（含位置、属性）
- `robot_position/orientation`: 当前机器人位姿
- `obstacles`: 障碍物及危险等级
- `hazards`: Gemini 识别的潜在危险
- `navigation_suggestions`: 建议的移动方向

#### robot_locate

定位环境中的特定物体。

**参数：**
```json
{
  "target": "string (必需) - 要定位的目标，如 'red cup', 'nearest chair'"
}
```

**返回：**
- `found`: 是否找到目标
- `matches`: 匹配物体列表及位置
- `approach_suggestions`: 接近建议

---

### 移动工具 (Move Tools)

| 工具 | 描述 |
|------|------|
| `robot_move` | 指定速度和转向移动 |
| `robot_navigate` | 导航到目标位置 |
| `robot_stop` | 立即停止 |
| `robot_turn` | 原地转向 |
| `robot_move_adaptive` | 自适应速度移动 |
| `robot_turn_adaptive` | 自适应转向 |
| `robot_execute_adaptive` | 执行自适应导航步骤 |
| `robot_get_adaptive_params` | 获取自适应参数 |
| `robot_reset_adaptive` | 重置自适应参数 |

#### robot_move

以指定速度和转向率移动。

**参数：**
```json
{
  "speed": "number (-1 到 1) - 正数前进，负数后退",
  "turn": "number (-1 到 1, 默认 0) - 负数左转，正数右转",
  "duration": "number (可选, 0-10秒) - 持续时间，省略则持续运行"
}
```

#### robot_navigate

导航到目标位置。支持三种模式：

**参数：**
```json
{
  "mode": "coordinate | object | semantic",
  "target": {
    "x": "number (coordinate 模式)",
    "y": "number (coordinate 模式)",
    "object_id": "string (object 模式 - 来自 robot_perceive)",
    "location": "string (semantic 模式 - 如 'kitchen', 'door')"
  },
  "approach_distance": "number (0.1-2米, 默认 0.3)",
  "speed": "number (0.1-1, 默认 0.5)"
}
```

#### robot_turn

原地转向。

**参数：**
```json
{
  "direction": "left | right (必需)",
  "speed": "number (0.1-1, 默认 0.5)",
  "degrees": "number (1-360, 可选) - 指定则转完后自动停止"
}
```

#### robot_move_adaptive ⭐ 推荐

使用自适应速度移动。根据地形反馈自动调整：
- 卡住（高摩擦地面如地毯）→ 增加速度
- 打滑（低摩擦地面）→ 降低速度

**参数：**
```json
{
  "duration": "number (0.1-10秒, 默认 1.0)"
}
```

#### robot_turn_adaptive ⭐ 推荐

使用自适应速度和时长转向。比 `robot_turn` 更适合地毯等高摩擦地面。
- 时长范围: 0.3s - 2.0s
- 速度范围: 0.6 - 1.0

**参数：**
```json
{
  "direction": "left | right (必需)"
}
```

#### robot_execute_adaptive ⭐ 最佳选择

执行一步自适应导航。**推荐的导航方法**：
1. 感知环境
2. 决定动作（移动/转向/停止）
3. 使用自适应参数执行
4. 测量结果并调整参数

**参数：** 无

**返回：**
- `command`: 执行的命令
- `distance_before/after`: 执行前后的距离
- `evaluation`: 评估结果
- `current_params`: 当前自适应参数

---

### 操作工具 (Manipulate Tools)

| 工具 | 描述 |
|------|------|
| `robot_grab` | 使用夹持器抓取物体 |
| `robot_place` | 放置物体 |
| `robot_arm_move` | 移动机械臂舵机 |
| `robot_arm_home` | 机械臂归位 |
| `robot_gripper_open` | 打开夹持器 |
| `robot_gripper_close` | 关闭夹持器 |

#### robot_grab

抓取目标物体。流程：
1. 感知环境定位目标
2. 验证目标可抓取
3. Gemini 决定最佳抓取方式
4. 执行抓取

**参数：**
```json
{
  "target": {
    "object_id": "string (来自 robot_perceive)",
    "description": "string (自然语言描述)"
  },
  "grasp_type": "auto | top | side | pinch (默认 auto)",
  "force_limit": "number (0-1, 默认 0.5)"
}
```

#### robot_place

放置持有的物体。

**参数：**
```json
{
  "location": {
    "x": "number",
    "y": "number",
    "description": "string (位置描述)"
  },
  "careful": "boolean (默认 false) - 小心放置（较慢）"
}
```

#### robot_arm_move

移动机械臂舵机到指定角度。

**参数：**
```json
{
  "angles": {
    "servo11": "number (0-180)",
    "servo12": "number (0-180)",
    "servo13": "number (0-180)",
    "servo14": "number (0-180)",
    "servo15": "number (0-180)"
  },
  "speed": "number (0.1-1, 默认 0.5)"
}
```

---

### 查询工具 (Query Tools)

| 工具 | 描述 |
|------|------|
| `robot_status` | 获取完整状态 |
| `robot_health` | 快速健康检查 |
| `robot_emergency_stop` | 紧急停止 |
| `robot_reset_emergency` | 重置紧急停止 |

#### robot_status

获取机器人完整状态：
- `running`: 是否运行中
- `emergency_stopped`: 紧急停止状态
- `safety`: 安全等级、分数、违规情况
- `base`: 电机初始化状态、当前速度
- `arm`: 舵机状态、当前角度
- `gripper`: 位置、宽度、是否持有物体

#### robot_health

快速健康检查：
- `connected`: 是否可连接
- `status`: 健康状态
- `running`: 运行时是否活动

#### robot_emergency_stop ⚠️

紧急停止所有运动。使用场景：
- 即将碰撞
- 意外行为
- 安全顾虑

使用后需调用 `robot_reset_emergency` 恢复。

---

## 🏗️ 系统架构

### 双 AI 架构

```
┌─────────────────────────────────────────────────────────────┐
│                         Claude                               │
│                    (决策层 - MCP Client)                      │
│   - 理解用户意图                                              │
│   - 任务规划                                                 │
│   - 调用 MCP 工具                                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ MCP Protocol (stdio)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    MCP Server (TypeScript)                   │
│               /path/to/robot-v3/mcp-server/     │
│   - 工具定义 (src/tools/*.ts)                                │
│   - API 客户端 (src/utils/api-client.ts)                     │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP API
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                Flask Backend (Raspberry Pi)                  │
│              /home/<user>/robot-v3/runtime/server.py     │
│   - 电机控制 (motion/base.py)                                │
│   - 传感器融合 (perception/fusion.py)                        │
│   - Gemini 视觉 (perception/gemini_vision.py)                │
│   - TPU 检测 (vision/detector.py)                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ lgpio / I2C / Camera
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        硬件层                                │
│   - 电机 (GPIO 26, 21, 18, 27, 4, 17)                        │
│   - Pi Camera v1                                            │
│   - Google Coral TPU                                         │
│   - 舵机 (servo11-15)                                        │
│   - 超声波传感器                                              │
│   - IMU                                                      │
└─────────────────────────────────────────────────────────────┘
```

### 文件结构

#### Mac 端 (MCP Server)
```
/path/to/robot-v3/mcp-server/
├── src/
│   ├── index.ts              # MCP 服务器入口
│   ├── tools/
│   │   ├── sense.ts          # 感知工具
│   │   ├── move.ts           # 移动工具
│   │   ├── manipulate.ts     # 操作工具
│   │   └── query.ts          # 查询工具
│   └── utils/
│       ├── api-client.ts     # HTTP API 客户端
│       └── types.ts          # TypeScript 类型定义
├── package.json
└── tsconfig.json
```

#### Pi 端 (Runtime)
```
/home/<user>/robot-v3/runtime/
├── server.py                 # Flask HTTP 服务器
├── motion/
│   └── base.py               # 电机控制 (BaseController)
├── perception/
│   ├── camera.py             # Pi Camera 接口
│   ├── gemini_vision.py      # Gemini AI 视觉
│   └── fusion.py             # 传感器融合
└── vision/
    └── detector.py           # TPU 物体检测
```

---

## 🔌 完整 API 端点

### 基本端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/status` | GET | 完整状态 |
| `/quick_look` | GET | 快速视觉检查 |

### 感知端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/perceive` | POST | Gemini 视觉感知 |
| `/locate` | POST | 定位物体 |

### 移动端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/move` | POST | 移动 (speed, turn) |
| `/forward` | POST | 前进 |
| `/backward` | POST | 后退 |
| `/turn` | POST | 转向 (direction, speed, duration) |
| `/stop` | POST | 停止 |

### 自适应导航端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/nav/adaptive_speed` | GET | 获取自适应速度 |
| `/nav/adaptive_speed/reset` | POST | 重置自适应速度 |
| `/nav/turn_params` | GET | 获取转向参数 |
| `/nav/evaluate_turn` | POST | 评估转向效果 |
| `/nav/execute_adaptive` | POST | 执行自适应导航 |

### 机械臂端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/arm` | POST | 设置舵机角度 |
| `/arm/home` | POST | 机械臂归位 |
| `/grab` | POST | 抓取 |
| `/release` | POST | 释放 |
| `/gripper` | POST | 设置夹持器宽度 |

### 安全端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/emergency_stop` | POST | 紧急停止 |
| `/reset_emergency` | POST | 重置紧急停止 |

### 测试端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/test/move_with_steering` | POST | 转向测试 |
| `/ultrasonic` | GET | 超声波距离 |

---

## 🔒 安全系统

### 安全等级

| 等级 | 描述 | 分数范围 |
|------|------|----------|
| `safe` | 安全 | 80-100 |
| `caution` | 注意 | 60-80 |
| `warning` | 警告 | 40-60 |
| `danger` | 危险 | 20-40 |
| `emergency` | 紧急 | 0-20 |

### 安全状态

```typescript
interface SafetyStatus {
  level: "safe" | "caution" | "warning" | "danger" | "emergency";
  score: number;           // 0-100
  can_move: boolean;       // 是否可以移动
  can_manipulate: boolean; // 是否可以操作
  violations: string[];    // 违规列表
  message: string;         // 安全消息
}
```

---

## 📊 类型定义

### 检测到的物体

```typescript
interface DetectedObject {
  id: string;              // 唯一 ID
  name: string;            // 物体名称
  description: string;     // 描述
  position: {
    relative: string;      // 相对位置 (如 "center-left")
    estimated_distance: string;  // 估计距离
    x?: number;
    y?: number;
    z?: number;
  };
  size: string;            // 大小描述
  graspable: boolean;      // 是否可抓取
  grasp_suggestion?: string;  // 抓取建议
  confidence: number;      // 置信度 0-1
}
```

### 障碍物

```typescript
interface Obstacle {
  direction: string;       // 方向 (如 "front", "left")
  distance: number;        // 距离 (米)
  danger: "high" | "medium" | "low";  // 危险等级
}
```

### 感知结果

```typescript
interface PerceptionResult {
  success: boolean;
  timestamp: number;
  scene: {
    description: string;
    objects: DetectedObject[];
    spatial_relations: string[];
    hazards: string[];
    navigation_suggestions: string[];
  } | null;
  objects: DetectedObject[];
  world_state: {
    robot: { position, orientation, status };
    environment: { description, hazards };
    objects: DetectedObject[];
    obstacles: Obstacle[];
    navigable: boolean;
  } | null;
  pose: { pitch, roll, yaw };
  position: { x, y, z };
  confidence: number;
  image_base64?: string;
}
```

---

## 🛠️ 常用命令速查

### 健康检查
```bash
curl http://raspberrypi.local:5000/health
```

### 感知环境
```bash
curl -X POST http://raspberrypi.local:5000/perceive \
  -H "Content-Type: application/json" \
  -d '{"focus":"obstacles"}'
```

### 定位物体
```bash
curl -X POST http://raspberrypi.local:5000/locate \
  -H "Content-Type: application/json" \
  -d '{"target":"yellow cylinder"}'
```

### 移动
```bash
# 前进 2 秒
curl -X POST http://raspberrypi.local:5000/move \
  -H "Content-Type: application/json" \
  -d '{"speed":1.0,"duration":2}'

# 停止
curl -X POST http://raspberrypi.local:5000/stop
```

### 转向（使用测试端点）
```bash
# 左转
curl -X POST http://raspberrypi.local:5000/test/move_with_steering \
  -H "Content-Type: application/json" \
  -d '{"direction":"left","duration":2,"steer_delay":1.0}'

# 右转（速差方法）
curl -X POST http://raspberrypi.local:5000/test/move_with_steering \
  -H "Content-Type: application/json" \
  -d '{"direction":"right","duration":2,"steer_delay":0.5}'
```

### 自适应导航
```bash
# 获取当前参数
curl http://raspberrypi.local:5000/nav/adaptive_speed
curl http://raspberrypi.local:5000/nav/turn_params

# 执行自适应导航步骤
curl -X POST http://raspberrypi.local:5000/nav/execute_adaptive

# 重置参数
curl -X POST http://raspberrypi.local:5000/nav/adaptive_speed/reset
```

### 机械臂
```bash
# 设置舵机角度
curl -X POST http://raspberrypi.local:5000/arm \
  -H "Content-Type: application/json" \
  -d '{"angles":{"servo11":90,"servo12":45}}'

# 归位
curl -X POST http://raspberrypi.local:5000/arm/home

# 抓取
curl -X POST http://raspberrypi.local:5000/grab \
  -H "Content-Type: application/json" \
  -d '{"force":0.5}'

# 释放
curl -X POST http://raspberrypi.local:5000/release
```

### 紧急控制
```bash
# 紧急停止
curl -X POST http://raspberrypi.local:5000/emergency_stop

# 重置
curl -X POST http://raspberrypi.local:5000/reset_emergency
```

---

## 📝 MCP Server 配置

在 Claude 桌面应用中添加以下配置：

```json
{
  "mcpServers": {
    "robot-v3": {
      "command": "node",
      "args": ["/path/to/robot-v3/mcp-server/dist/index.js"],
      "env": {
        "ROBOT_URL": "http://raspberrypi.local:5000"
      }
    }
  }
}
```

构建 MCP Server：
```bash
cd "/path/to/robot-v3/mcp-server"
npm install
npm run build
```

---

*最后更新: 2026-02-12*
