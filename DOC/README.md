# 🤖 Robot V3 - Optimus-Inspired Architecture

> **Claude决策 + Gemini视觉 + MCP执行**
>
> 借鉴Tesla Optimus的统一感知理念，但保持可解释性和可控性

---

## 🎯 核心特点

| 特性 | 说明 |
|------|------|
| **统一感知** | 一次 `robot_perceive` 调用获得完整世界理解 |
| **Gemini视觉** | 自然语言场景描述、物体识别、抓取建议 |
| **Claude决策** | 基于SKILL.md的智能任务规划 |
| **安全优先** | 内置安全监控、分级响应 |
| **数据就绪** | 支持LeRobot格式数据收集 |

---

## 📐 架构图

```
用户指令 → Claude(决策) → MCP工具 → Runtime(树莓派)
                                        ↓
                              [Camera + LiDAR + IMU]
                                        ↓
                                 Gemini Vision
                                        ↓
                              场景理解 + 抓取建议
```

---

## 📁 项目结构

```
robot-v3/
├── ARCHITECTURE.md         # 详细架构文档
├── SKILL.md                # Claude操作指南 ⭐
├── README.md               # 本文件
│
├── mcp-server/             # MCP服务器（你的电脑）
│   ├── src/index.ts        # 8个MCP工具
│   └── package.json
│
└── runtime/                # 机器人运行时（树莓派）
    ├── main.py             # 主入口
    ├── config.yaml         # 配置文件
    ├── routes.py           # HTTP API
    │
    └── perception/         # 感知模块
        ├── __init__.py     # 感知引擎
        └── gemini_vision.py # Gemini集成
```

---

## 🔧 8个MCP工具

| 工具 | 类型 | 用途 |
|------|------|------|
| `robot_perceive` | 感知 | **统一感知** - 传感器+Gemini理解 |
| `robot_locate` | 感知 | 位置查询 |
| `robot_move` | 移动 | 基础方向移动 |
| `robot_navigate` | 移动 | 智能导航（避障） |
| `robot_grab` | 操作 | 智能抓取 |
| `robot_place` | 操作 | 放置物体 |
| `robot_arm_move` | 操作 | 机械臂精细控制 |
| `robot_status` | 查询 | 系统状态 |

---

## 🚀 快速开始

### 1. 树莓派端

```bash
cd runtime
pip install -r requirements.txt
export GEMINI_API_KEY="your-api-key"
python main.py
```

### 2. 你的电脑

```bash
cd mcp-server
npm install
npm run build
```

### 3. 配置Claude Desktop

```json
{
  "mcpServers": {
    "robot-v3": {
      "command": "node",
      "args": ["/path/to/robot-v3/mcp-server/dist/index.js"],
      "env": {
        "ROBOT_BACKEND_URL": "http://raspberrypi.local:5000"
      }
    }
  }
}
```

### 4. 添加SKILL.md到Claude Project

---

## 💬 使用示例

```
用户: "帮我拿桌上的红杯子"

Claude:
1. robot_perceive(focus="红色杯子")
   → Gemini: "看到红色杯子在桌子中央，距离0.8米，可以从右侧接近"
   
2. robot_navigate(mode="object", target={object_id:"obj_1"})
   → 导航到杯子附近
   
3. robot_perceive()
   → 确认距离0.25米
   
4. robot_grab(target={object_id:"obj_1"})
   → Gemini计算最佳抓取姿态
   → 执行抓取
   
5. "我已经拿到了红色杯子"
```

---

## 🆚 与V2对比

| 维度 | V2 | V3 |
|------|----|----|
| 感知工具 | 3个独立 | 1个统一 |
| 视觉理解 | OpenCV颜色检测 | Gemini场景理解 |
| 场景描述 | JSON数据 | 自然语言+结构化 |
| 抓取规划 | 固定策略 | Gemini动态建议 |
| 数据收集 | 无 | LeRobot格式 |

---

## 📊 性能指标

| 指标 | 目标值 |
|------|--------|
| 感知延迟 | <1s |
| 导航精度 | ±5cm |
| 抓取成功率 | >80% |
| 安全响应 | <100ms |

---

## 🛣️ 路线图

- [x] V3.0: 核心架构
- [ ] V3.1: 真实硬件集成
- [ ] V3.2: 数据收集功能
- [ ] V3.3: 本地模型替代Gemini（可选）

---

## 📚 参考

- [Tesla Optimus](https://www.tesla.com/optimus) - 架构灵感
- [Open X-Embodiment](https://robotics-transformer-x.github.io/) - 开源数据集
- [LeRobot](https://github.com/huggingface/lerobot) - 数据格式
- [MCP Protocol](https://modelcontextprotocol.io/) - 工具协议

---

**Version:** 3.0.0  
**Architecture:** Optimus-Inspired  
**AI Stack:** Claude + Gemini
