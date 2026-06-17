# 🤖 Robot V3 Optimus-Inspired Architecture

> **设计理念**: 借鉴Tesla Optimus的端到端思想，但保持可解释性和可控性
> **核心创新**: Claude决策 + Gemini视觉 + 开源数据训练 + MCP工具执行

---

## 🎯 设计原则

### 从Tesla Optimus学到的
```
✅ 采用: 统一的感知-决策-执行管道
✅ 采用: 视觉为主的感知系统
✅ 采用: 模仿学习的数据收集思路
✅ 采用: 技能库(Skill Library)概念

❌ 不采用: 完全黑盒的端到端
❌ 不采用: 依赖海量数据才能工作
❌ 不采用: 隐式的安全规则
```

### V3核心理念
```
Optimus: Photons → Neural Net → Actions (黑盒)
V3:      Sensors → Gemini理解 → Claude决策 → MCP执行 (白盒)
```

---

## 📐 系统架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         用户自然语言指令                                  │
│                    "去厨房拿桌上的红色杯子"                               │
└────────────────────────────────┬────────────────────────────────────────┘
                                 ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                     🧠 CLAUDE (决策大脑)                                 │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  任务理解 → 计划生成 → 工具选择 → 执行监控 → 结果验证           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  输入: 用户指令 + Gemini场景理解 + 传感器数据 + 执行反馈               │
│  输出: MCP工具调用序列                                                  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                     🔧 MCP TOOLS (执行接口)                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐       │
│  │   sense     │ │   move      │ │  manipulate │ │   query     │       │
│  │  (感知类)   │ │  (移动类)   │ │   (操作类)  │ │  (查询类)   │       │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘ └──────┬──────┘       │
└─────────┼───────────────┼───────────────┼───────────────┼───────────────┘
          ↓               ↓               ↓               ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                     🖥️ ROBOT RUNTIME (树莓派)                           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Unified Perception Engine                     │   │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐            │   │
│  │  │ Camera  │  │ LiDAR   │  │  IMU    │  │ Encoder │            │   │
│  │  │ 640x480 │  │ RPLIDAR │  │ MPU6050 │  │ Motor   │            │   │
│  │  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘            │   │
│  │       └────────────┴────────────┴────────────┘                  │   │
│  │                         ↓                                        │   │
│  │              Sensor Fusion (传感器融合)                          │   │
│  │                         ↓                                        │   │
│  │  ┌─────────────────────────────────────────────────────────┐    │   │
│  │  │              👁️ GEMINI VISION (视觉理解)                 │    │   │
│  │  │  - 物体识别: "红色杯子、白色盘子、木质桌子"              │    │   │
│  │  │  - 场景理解: "厨房环境，桌上有餐具"                     │    │   │
│  │  │  - 空间关系: "杯子在桌子中央，距离0.8米"               │    │   │
│  │  │  - 抓取建议: "从右侧接近，gripper开合70%"              │    │   │
│  │  └─────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Motion Controller                             │   │
│  │  Navigation │ Arm Control │ Gripper │ Safety Monitor            │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Data Collector (可选)                         │   │
│  │  记录: 感知数据 + 动作 + 结果 → LeRobot格式 → 后续训练          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 代码结构

```
robot-v3/
│
├── 📄 README.md                    # 项目说明
├── 📄 ARCHITECTURE.md              # 本文档
├── 📄 SKILL.md                     # Claude操作指南
│
├── 🔧 mcp-server/                  # MCP服务器 (你的电脑/云端)
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── index.ts                # 入口
│       ├── tools/
│       │   ├── sense.ts            # 感知工具
│       │   ├── move.ts             # 移动工具
│       │   ├── manipulate.ts       # 操作工具
│       │   └── query.ts            # 查询工具
│       └── utils/
│           ├── api-client.ts       # HTTP客户端
│           └── types.ts            # 类型定义
│
├── 🖥️ runtime/                     # 机器人运行时 (树莓派)
│   ├── requirements.txt
│   ├── config.yaml                 # 硬件配置
│   │
│   ├── main.py                     # 主入口
│   ├── server.py                   # HTTP API服务
│   │
│   ├── perception/                 # 感知模块
│   │   ├── __init__.py
│   │   ├── camera.py               # 摄像头驱动
│   │   ├── lidar.py                # 激光雷达
│   │   ├── imu.py                  # IMU传感器
│   │   ├── fusion.py               # 传感器融合
│   │   └── gemini_vision.py        # Gemini视觉理解
│   │
│   ├── motion/                     # 运动控制
│   │   ├── __init__.py
│   │   ├── base.py                 # 底盘控制
│   │   ├── arm.py                  # 机械臂控制
│   │   ├── gripper.py              # 夹爪控制
│   │   └── navigation.py           # 导航算法
│   │
│   ├── safety/                     # 安全模块
│   │   ├── __init__.py
│   │   ├── monitor.py              # 安全监控
│   │   ├── limits.py               # 限制参数
│   │   └── emergency.py            # 紧急停止
│   │
│   └── data/                       # 数据收集 (可选)
│       ├── __init__.py
│       ├── collector.py            # 数据采集
│       ├── lerobot_format.py       # LeRobot格式转换
│       └── replay.py               # 回放功能
│
└── 📊 training/                    # 模型训练 (可选，未来扩展)
    ├── datasets/                   # 数据集
    ├── models/                     # 模型定义
    └── scripts/                    # 训练脚本
```

---

## 🔧 MCP工具设计

### 工具分类 (共8个核心工具)

```yaml
感知类 (Sense):
  - robot_perceive      # 统一感知接口（融合所有传感器+Gemini）
  - robot_locate        # 定位查询

移动类 (Move):  
  - robot_move          # 基础移动
  - robot_navigate      # 智能导航

操作类 (Manipulate):
  - robot_grab          # 抓取物体
  - robot_place         # 放置物体
  - robot_arm_move      # 机械臂精细控制

查询类 (Query):
  - robot_status        # 系统状态查询
```

### 核心工具详细设计

#### 1. `robot_perceive` - 统一感知 ⭐最重要

```typescript
/**
 * 统一感知接口 - 融合所有传感器数据 + Gemini视觉理解
 * 
 * 这是V3的核心创新：不再分散调用多个感知工具，
 * 而是一次调用获得完整的世界理解
 */
{
  name: "robot_perceive",
  description: `
    获取机器人对当前环境的完整理解。
    
    返回数据包含三个层次:
    1. raw_sensors: 原始传感器数据（距离、角度、位置）
    2. scene_understanding: Gemini的场景理解（自然语言描述）
    3. actionable_info: 可执行信息（物体位置、抓取建议）
    
    这是开始任何任务前必须调用的工具。
  `,
  inputSchema: {
    type: "object",
    properties: {
      focus: {
        type: "string",
        description: "关注点，引导Gemini重点分析什么",
        examples: ["红色的物体", "可以抓取的东西", "障碍物"]
      },
      include_depth: {
        type: "boolean",
        default: true,
        description: "是否包含深度信息（需要LiDAR）"
      }
    }
  },
  outputSchema: {
    type: "object",
    properties: {
      raw_sensors: {
        type: "object",
        properties: {
          camera: { type: "string", description: "base64图像" },
          lidar: { type: "array", description: "点云数据" },
          imu: { type: "object", description: "姿态数据" },
          position: { type: "object", description: "当前位置" }
        }
      },
      scene_understanding: {
        type: "object",
        properties: {
          description: { type: "string", description: "场景自然语言描述" },
          objects: { type: "array", description: "检测到的物体列表" },
          spatial_relations: { type: "array", description: "空间关系" },
          hazards: { type: "array", description: "潜在危险" }
        }
      },
      actionable_info: {
        type: "object",
        properties: {
          targets: { type: "array", description: "可操作目标" },
          navigation_suggestions: { type: "array", description: "导航建议" },
          grasp_suggestions: { type: "array", description: "抓取建议" }
        }
      },
      timestamp: { type: "number" },
      confidence: { type: "number" }
    }
  }
}
```

#### 2. `robot_navigate` - 智能导航

```typescript
{
  name: "robot_navigate",
  description: `
    导航到指定目标。支持三种模式:
    1. coordinate: 导航到坐标点
    2. object: 导航到检测到的物体附近
    3. semantic: 导航到语义位置（如"厨房"、"桌子旁边"）
    
    自动避障，自动路径规划。
  `,
  inputSchema: {
    type: "object",
    properties: {
      mode: {
        type: "string",
        enum: ["coordinate", "object", "semantic"]
      },
      target: {
        type: "object",
        description: "根据mode不同，target格式不同",
        oneOf: [
          { properties: { x: {type: "number"}, y: {type: "number"} } },
          { properties: { object_id: {type: "string"} } },
          { properties: { location: {type: "string"} } }
        ]
      },
      approach_distance: {
        type: "number",
        default: 0.3,
        description: "接近目标的距离（米）"
      },
      speed: {
        type: "number",
        default: 0.5,
        minimum: 0.1,
        maximum: 1.0
      }
    },
    required: ["mode", "target"]
  }
}
```

#### 3. `robot_grab` - 智能抓取

```typescript
{
  name: "robot_grab",
  description: `
    抓取指定物体。
    
    流程:
    1. 验证目标在抓取范围内
    2. 调用Gemini获取最佳抓取姿态
    3. 移动机械臂到预抓取位置
    4. 执行抓取
    5. 验证抓取成功
    
    如果目标超出范围，返回建议的导航目标。
  `,
  inputSchema: {
    type: "object",
    properties: {
      target: {
        type: "object",
        properties: {
          object_id: { type: "string", description: "从perceive获得的物体ID" },
          description: { type: "string", description: "物体描述，用于Gemini确认" }
        }
      },
      grasp_type: {
        type: "string",
        enum: ["auto", "top", "side", "pinch"],
        default: "auto",
        description: "抓取方式，auto让Gemini决定"
      },
      force_limit: {
        type: "number",
        default: 0.5,
        description: "力限制（0-1）"
      }
    },
    required: ["target"]
  }
}
```

---

## 👁️ Gemini视觉模块设计

### 调用方式

```python
# runtime/perception/gemini_vision.py

import google.generativeai as genai
from dataclasses import dataclass
from typing import List, Optional
import base64

@dataclass
class DetectedObject:
    id: str
    name: str
    description: str
    position: dict  # {x, y, z, distance, angle}
    size: dict      # {width, height, depth}
    graspable: bool
    grasp_suggestion: Optional[str]
    confidence: float

@dataclass
class SceneUnderstanding:
    description: str
    objects: List[DetectedObject]
    spatial_relations: List[str]
    hazards: List[str]
    navigation_suggestions: List[str]

class GeminiVision:
    """Gemini视觉理解模块"""
    
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
    
    async def understand_scene(
        self, 
        image: bytes,
        depth_data: Optional[dict] = None,
        focus: Optional[str] = None
    ) -> SceneUnderstanding:
        """
        理解当前场景
        
        Args:
            image: 摄像头图像
            depth_data: LiDAR深度数据（可选，用于精确定位）
            focus: 关注点（如"红色物体"）
        
        Returns:
            SceneUnderstanding: 完整的场景理解
        """
        
        # 构建prompt
        prompt = self._build_perception_prompt(focus, depth_data)
        
        # 调用Gemini
        response = await self.model.generate_content_async([
            prompt,
            {"mime_type": "image/jpeg", "data": base64.b64encode(image).decode()}
        ])
        
        # 解析响应
        return self._parse_response(response.text, depth_data)
    
    def _build_perception_prompt(self, focus: str, depth_data: dict) -> str:
        """构建感知prompt"""
        
        base_prompt = """
        你是一个机器人视觉系统。分析这张图像并返回JSON格式的结果。
        
        要求:
        1. 识别所有可见物体
        2. 描述场景整体情况
        3. 分析物体之间的空间关系
        4. 识别潜在危险或障碍
        5. 对于每个可抓取的物体，给出抓取建议
        
        返回格式:
        {
            "description": "场景整体描述",
            "objects": [
                {
                    "id": "obj_1",
                    "name": "物体名称",
                    "description": "详细描述（颜色、材质等）",
                    "position": {
                        "relative": "图像中的位置（左/中/右，上/中/下）",
                        "estimated_distance": "估计距离（近/中/远）"
                    },
                    "size": "大小估计（小/中/大）",
                    "graspable": true/false,
                    "grasp_suggestion": "如果可抓取，建议的抓取方式"
                }
            ],
            "spatial_relations": ["物体A在物体B的左边", ...],
            "hazards": ["潜在危险描述"],
            "navigation_suggestions": ["建议的移动方向"]
        }
        """
        
        if focus:
            base_prompt += f"\n\n特别关注: {focus}"
        
        if depth_data:
            base_prompt += f"\n\n深度数据参考: {depth_data}"
        
        return base_prompt
    
    async def get_grasp_pose(
        self,
        image: bytes,
        target_object: str,
        gripper_width: float = 0.08
    ) -> dict:
        """
        获取最佳抓取姿态
        
        返回:
            {
                "approach_direction": "top" | "side" | "front",
                "gripper_rotation": float,  # 度
                "gripper_opening": float,   # 0-1
                "pre_grasp_offset": [x, y, z],
                "grasp_point": [x, y, z],
                "confidence": float
            }
        """
        prompt = f"""
        分析图像中的"{target_object}"，给出最佳抓取方案。
        
        机器人夹爪参数:
        - 最大开合宽度: {gripper_width * 100}cm
        - 类型: 二指平行夹爪
        
        返回JSON格式的抓取方案...
        """
        
        response = await self.model.generate_content_async([
            prompt,
            {"mime_type": "image/jpeg", "data": base64.b64encode(image).decode()}
        ])
        
        return self._parse_grasp_response(response.text)
```

---

## 🖥️ Runtime模块设计

### 主入口

```python
# runtime/main.py

import asyncio
from server import create_app
from perception import PerceptionEngine
from motion import MotionController
from safety import SafetyMonitor
from config import load_config

async def main():
    # 加载配置
    config = load_config('config.yaml')
    
    # 初始化模块
    perception = PerceptionEngine(config.perception)
    motion = MotionController(config.motion)
    safety = SafetyMonitor(config.safety)
    
    # 注册安全回调
    safety.on_emergency(motion.emergency_stop)
    
    # 启动HTTP服务
    app = create_app(perception, motion, safety)
    
    # 运行
    await app.run(host='0.0.0.0', port=5000)

if __name__ == '__main__':
    asyncio.run(main())
```

### 感知引擎

```python
# runtime/perception/__init__.py

from dataclasses import dataclass
from typing import Optional
import asyncio

from .camera import Camera
from .lidar import LiDAR
from .imu import IMU
from .fusion import SensorFusion
from .gemini_vision import GeminiVision

@dataclass
class PerceptionResult:
    """统一感知结果"""
    timestamp: float
    
    # 原始数据
    image: bytes
    point_cloud: list
    pose: dict
    position: dict
    
    # Gemini理解
    scene: dict
    objects: list
    
    # 融合结果
    world_state: dict

class PerceptionEngine:
    """统一感知引擎 - V3核心"""
    
    def __init__(self, config):
        self.camera = Camera(config.camera)
        self.lidar = LiDAR(config.lidar) if config.lidar.enabled else None
        self.imu = IMU(config.imu)
        self.fusion = SensorFusion()
        self.gemini = GeminiVision(config.gemini_api_key)
    
    async def perceive(self, focus: Optional[str] = None) -> PerceptionResult:
        """
        执行一次完整感知
        
        流程:
        1. 并行获取所有传感器数据
        2. 传感器融合
        3. Gemini视觉理解
        4. 组装结果
        """
        # 并行获取传感器数据
        tasks = [
            self.camera.capture(),
            self.imu.read(),
        ]
        if self.lidar:
            tasks.append(self.lidar.scan())
        
        results = await asyncio.gather(*tasks)
        
        image = results[0]
        pose = results[1]
        point_cloud = results[2] if self.lidar else None
        
        # 传感器融合
        position = self.fusion.estimate_position(pose, point_cloud)
        depth_data = self.fusion.extract_depth(point_cloud) if point_cloud else None
        
        # Gemini理解
        scene = await self.gemini.understand_scene(image, depth_data, focus)
        
        # 组装结果
        return PerceptionResult(
            timestamp=time.time(),
            image=image,
            point_cloud=point_cloud,
            pose=pose,
            position=position,
            scene=scene.to_dict(),
            objects=[obj.to_dict() for obj in scene.objects],
            world_state=self._build_world_state(scene, position, point_cloud)
        )
    
    def _build_world_state(self, scene, position, point_cloud) -> dict:
        """构建世界状态表示"""
        return {
            "robot": {
                "position": position,
                "battery": self._get_battery(),
                "status": "ready"
            },
            "environment": {
                "description": scene.description,
                "hazards": scene.hazards
            },
            "objects": [
                {
                    **obj.to_dict(),
                    "world_position": self._to_world_coords(obj.position, position)
                }
                for obj in scene.objects
            ],
            "navigable_space": self._compute_navigable(point_cloud)
        }
```

---

## 📊 数据收集设计 (支持开源数据集格式)

### LeRobot格式兼容

```python
# runtime/data/lerobot_format.py

"""
LeRobot数据格式转换器

LeRobot格式说明:
- episodes/: 每个episode一个文件夹
- metadata.json: 数据集元数据
- 支持视频(MP4)和图像(PNG)两种模式

参考: https://github.com/huggingface/lerobot
"""

import json
import numpy as np
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List
import cv2

@dataclass
class Observation:
    """单帧观测"""
    timestamp: float
    image: np.ndarray           # (H, W, 3)
    state: np.ndarray           # 机器人状态向量
    action: np.ndarray          # 动作向量
    reward: float = 0.0
    done: bool = False

@dataclass 
class Episode:
    """一个完整的任务执行过程"""
    episode_id: str
    task_description: str
    observations: List[Observation]
    success: bool
    metadata: dict

class LeRobotDatasetWriter:
    """LeRobot格式数据写入器"""
    
    def __init__(self, dataset_path: str, robot_type: str = "blonwiner_v2"):
        self.path = Path(dataset_path)
        self.robot_type = robot_type
        self.episodes = []
        
        # 创建目录结构
        (self.path / "episodes").mkdir(parents=True, exist_ok=True)
        (self.path / "videos").mkdir(exist_ok=True)
    
    def add_episode(self, episode: Episode):
        """添加一个episode"""
        self.episodes.append(episode)
        self._write_episode(episode)
    
    def _write_episode(self, episode: Episode):
        """写入单个episode"""
        ep_dir = self.path / "episodes" / episode.episode_id
        ep_dir.mkdir(exist_ok=True)
        
        # 写入观测数据
        states = []
        actions = []
        timestamps = []
        
        for i, obs in enumerate(episode.observations):
            # 保存图像
            img_path = ep_dir / f"frame_{i:06d}.png"
            cv2.imwrite(str(img_path), obs.image)
            
            states.append(obs.state)
            actions.append(obs.action)
            timestamps.append(obs.timestamp)
        
        # 保存数值数据
        np.save(ep_dir / "states.npy", np.array(states))
        np.save(ep_dir / "actions.npy", np.array(actions))
        np.save(ep_dir / "timestamps.npy", np.array(timestamps))
        
        # 保存元数据
        meta = {
            "episode_id": episode.episode_id,
            "task": episode.task_description,
            "success": episode.success,
            "length": len(episode.observations),
            "robot_type": self.robot_type,
            **episode.metadata
        }
        with open(ep_dir / "metadata.json", 'w') as f:
            json.dump(meta, f, indent=2)
    
    def finalize(self):
        """完成数据集，写入全局元数据"""
        metadata = {
            "name": f"robot_v3_{self.robot_type}",
            "robot_type": self.robot_type,
            "num_episodes": len(self.episodes),
            "total_frames": sum(len(ep.observations) for ep in self.episodes),
            "success_rate": sum(ep.success for ep in self.episodes) / len(self.episodes),
            "state_dim": self.episodes[0].observations[0].state.shape[0],
            "action_dim": self.episodes[0].observations[0].action.shape[0],
            "image_size": self.episodes[0].observations[0].image.shape[:2],
            "format_version": "lerobot_v1"
        }
        
        with open(self.path / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)

class DataCollector:
    """数据收集器 - 在任务执行时自动记录"""
    
    def __init__(self, dataset_path: str, enabled: bool = True):
        self.enabled = enabled
        self.writer = LeRobotDatasetWriter(dataset_path) if enabled else None
        self.current_episode = None
        self.observations = []
    
    def start_episode(self, task: str):
        """开始记录一个新episode"""
        if not self.enabled:
            return
        
        import uuid
        self.current_episode = {
            "id": str(uuid.uuid4())[:8],
            "task": task,
            "start_time": time.time()
        }
        self.observations = []
    
    def record(self, image, state, action):
        """记录一帧"""
        if not self.enabled or self.current_episode is None:
            return
        
        self.observations.append(Observation(
            timestamp=time.time(),
            image=image,
            state=np.array(state),
            action=np.array(action)
        ))
    
    def end_episode(self, success: bool, metadata: dict = None):
        """结束当前episode"""
        if not self.enabled or self.current_episode is None:
            return
        
        episode = Episode(
            episode_id=self.current_episode["id"],
            task_description=self.current_episode["task"],
            observations=self.observations,
            success=success,
            metadata=metadata or {}
        )
        
        self.writer.add_episode(episode)
        self.current_episode = None
        self.observations = []
```

---

## 🛡️ 安全模块设计

```python
# runtime/safety/monitor.py

from dataclasses import dataclass
from typing import Callable, List
from enum import Enum
import asyncio

class SafetyLevel(Enum):
    SAFE = "safe"
    CAUTION = "caution"
    WARNING = "warning"
    DANGER = "danger"
    EMERGENCY = "emergency"

@dataclass
class SafetyState:
    level: SafetyLevel
    score: int  # 0-100
    violations: List[str]
    can_move: bool
    can_manipulate: bool
    message: str

class SafetyMonitor:
    """安全监控模块"""
    
    # 安全限制参数
    LIMITS = {
        "min_obstacle_distance": 0.15,    # 米
        "max_speed": 1.0,                  # m/s
        "min_battery": 10,                 # %
        "max_arm_force": 10,               # N
        "max_gripper_force": 5,            # N
        "max_tilt_angle": 30,              # 度
    }
    
    def __init__(self, config):
        self.config = config
        self.state = SafetyState(
            level=SafetyLevel.SAFE,
            score=100,
            violations=[],
            can_move=True,
            can_manipulate=True,
            message="System ready"
        )
        self.emergency_callbacks: List[Callable] = []
        self._monitoring = False
    
    def on_emergency(self, callback: Callable):
        """注册紧急停止回调"""
        self.emergency_callbacks.append(callback)
    
    async def start_monitoring(self, perception_engine):
        """启动持续监控"""
        self._monitoring = True
        while self._monitoring:
            await self._check_safety(perception_engine)
            await asyncio.sleep(0.1)  # 10Hz
    
    async def _check_safety(self, perception):
        """执行安全检查"""
        violations = []
        score = 100
        
        # 获取当前状态
        try:
            result = await perception.perceive()
        except Exception as e:
            self._trigger_emergency(f"Perception failed: {e}")
            return
        
        # 检查障碍物距离
        min_distance = self._get_min_obstacle_distance(result.point_cloud)
        if min_distance < self.LIMITS["min_obstacle_distance"]:
            violations.append(f"Obstacle too close: {min_distance:.2f}m")
            score -= 30
            if min_distance < 0.1:
                self._trigger_emergency("Collision imminent")
                return
        
        # 检查倾斜角度
        tilt = self._get_tilt_angle(result.pose)
        if tilt > self.LIMITS["max_tilt_angle"]:
            violations.append(f"Excessive tilt: {tilt:.1f}°")
            score -= 20
        
        # 检查电池
        battery = result.world_state["robot"]["battery"]
        if battery < self.LIMITS["min_battery"]:
            violations.append(f"Low battery: {battery}%")
            score -= 30
        
        # 检查Gemini识别的危险
        for hazard in result.scene.get("hazards", []):
            violations.append(f"Hazard: {hazard}")
            score -= 10
        
        # 更新状态
        self.state = SafetyState(
            level=self._score_to_level(score),
            score=max(0, score),
            violations=violations,
            can_move=score > 30 and min_distance > 0.1,
            can_manipulate=score > 50,
            message="; ".join(violations) if violations else "All clear"
        )
    
    def _trigger_emergency(self, reason: str):
        """触发紧急停止"""
        self.state = SafetyState(
            level=SafetyLevel.EMERGENCY,
            score=0,
            violations=[reason],
            can_move=False,
            can_manipulate=False,
            message=f"EMERGENCY: {reason}"
        )
        
        for callback in self.emergency_callbacks:
            try:
                callback()
            except Exception:
                pass
    
    def check_action_allowed(self, action_type: str, params: dict) -> tuple[bool, str]:
        """检查某个动作是否被允许"""
        
        if self.state.level == SafetyLevel.EMERGENCY:
            return False, "System in emergency state"
        
        if action_type == "move":
            if not self.state.can_move:
                return False, f"Movement blocked: {self.state.message}"
            if params.get("speed", 0) > self.LIMITS["max_speed"]:
                return False, f"Speed exceeds limit: {self.LIMITS['max_speed']}"
        
        elif action_type == "grab":
            if not self.state.can_manipulate:
                return False, f"Manipulation blocked: {self.state.message}"
            if params.get("force", 0) > self.LIMITS["max_gripper_force"]:
                return False, f"Force exceeds limit"
        
        return True, "OK"
    
    def _score_to_level(self, score: int) -> SafetyLevel:
        if score >= 80:
            return SafetyLevel.SAFE
        elif score >= 60:
            return SafetyLevel.CAUTION
        elif score >= 40:
            return SafetyLevel.WARNING
        elif score >= 20:
            return SafetyLevel.DANGER
        else:
            return SafetyLevel.EMERGENCY
```

---

## 🚀 快速开始

### 1. 安装依赖

```bash
# 树莓派端
cd runtime
pip install -r requirements.txt

# 你的电脑
cd mcp-server
npm install
```

### 2. 配置

```yaml
# runtime/config.yaml
perception:
  camera:
    device: 0
    resolution: [640, 480]
  lidar:
    enabled: true
    port: /dev/ttyUSB0
    baudrate: 115200
  imu:
    i2c_address: 0x68
  gemini_api_key: ${GEMINI_API_KEY}

motion:
  base:
    max_speed: 0.8
    wheel_base: 0.18
  arm:
    enabled: true
    dof: 4
  gripper:
    max_width: 0.08

safety:
  enabled: true
  min_obstacle_distance: 0.15
  max_tilt_angle: 30

data_collection:
  enabled: false  # 需要时开启
  save_path: /home/pi/robot_data
```

### 3. 启动

```bash
# 树莓派
cd runtime
python main.py

# 你的电脑 - 配置Claude Desktop
# 在 claude_desktop_config.json 添加MCP server
```

### 4. 测试

```
用户: "看看周围有什么"

Claude:
1. 调用 robot_perceive()
2. 获得Gemini场景理解
3. 自然语言回复用户
```

---

## 📈 与V2对比

| 维度 | V2 | V3 | 改进 |
|------|----|----|------|
| 感知工具数量 | 3个独立工具 | 1个统一工具 | 简化，一致性更好 |
| 视觉理解 | 简单颜色检测 | Gemini深度理解 | 质的飞跃 |
| 场景描述 | JSON数据 | 自然语言+结构化 | Claude更容易理解 |
| 抓取规划 | 固定策略 | Gemini动态建议 | 适应性更强 |
| 安全机制 | 简单阈值 | 评分+分级 | 更细粒度控制 |
| 数据收集 | 无 | LeRobot格式 | 支持后续训练 |

---

## 🎯 下一步

1. **实现MCP Server** - 8个工具
2. **实现Runtime** - 感知/运动/安全
3. **Gemini集成** - 视觉理解
4. **测试验证** - 单元测试+集成测试
5. **数据收集** - 开始积累训练数据

**需要我继续实现具体的代码吗？**
