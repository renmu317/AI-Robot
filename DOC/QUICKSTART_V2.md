# 🚀 Robot Control V2 - 快速开始指南

## ⏱️ 30分钟快速上手

本指南将带您从零开始，30分钟内完成V2系统的基础部署和测试。

---

## 📋 前置检查清单

### ✅ 您应该已有

- [ ] 树莓派 4B (4GB推荐)
- [ ] BLONWINER Robot Car (已组装)
- [ ] Pi Camera Module
- [ ] microSD卡 (32GB+，已安装Raspberry Pi OS)
- [ ] 您的电脑 (macOS/Windows/Linux)
- [ ] WiFi网络

### ⚠️ 需要购买

- [ ] **RPLIDAR A1M8** - $99-119 ([购买链接](https://www.adafruit.com/product/4010))

### 🔑 需要的API密钥

- [ ] Claude API (claude.ai账号)
- [ ] Gemini API (Google AI Studio免费获取)

---

## 第一步：硬件连接 (10分钟)

### 1.1 连接激光雷达

```
RPLIDAR A1M8
    │
    ↓ 自带USB转接器
树莓派USB口
```

**操作步骤：**
1. 将RPLIDAR的USB线插入树莓派任意USB口
2. 雷达应该开始旋转（红色激光）
3. 在树莓派终端检查：
   ```bash
   ls /dev/ttyUSB*
   # 应该看到: /dev/ttyUSB0
   ```

### 1.2 连接摄像头

```bash
# 确认摄像头连接
libcamera-hello
# 应该看到摄像头预览窗口
```

### 1.3 硬件布局

```
         [摄像头]
             ↓
      ┌─────────────┐
      │  RPLIDAR    │ ← 顶部，旋转部分
      │  (正中央)   │
      └─────────────┘
           │
      机器人车身
      ├─ 树莓派 (内部)
      ├─ 电池
      └─ 电机驱动
```

**固定雷达：**
- 使用3D打印支架或
- 临时用胶带固定（测试阶段）

---

## 第二步：后端部署 (树莓派) (10分钟)

### 2.1 创建项目目录

SSH登录到树莓派：
```bash
ssh <user>@raspberrypi.local
# Use your configured password
```

创建项目：
```bash
cd ~
mkdir -p robot-control-v2/backend
cd robot-control-v2/backend
```

### 2.2 安装依赖

```bash
# 更新系统
sudo apt-get update
sudo apt-get upgrade -y

# 安装Python依赖
pip3 install flask==2.3.0
pip3 install flask-cors==4.0.0
pip3 install opencv-python==4.8.0
pip3 install numpy==1.24.3
pip3 install picamera2==0.3.12
pip3 install RPi.GPIO==0.7.1

# 关键：安装雷达和Gemini
pip3 install adafruit-circuitpython-rplidar
pip3 install google-generativeai
pip3 install Pillow
```

### 2.3 创建最小可运行后端

创建 `server.py`:
```python
from flask import Flask, jsonify, request
from flask_cors import CORS
import os

app = Flask(__name__)
CORS(app)

# Gemini API密钥
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'YOUR_KEY_HERE')

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "version": "2.0.0"})

@app.route('/api/robot/sense_scene', methods=['POST'])
def sense_scene():
    data = request.get_json()
    query = data.get('query', '描述场景')
    
    # TODO: 集成Gemini
    return jsonify({
        "objects": [],
        "scene_description": "Gemini集成中...",
        "query": query
    })

@app.route('/api/robot/detect_smart', methods=['POST'])
def detect_smart():
    data = request.get_json()
    
    # TODO: 融合视觉和雷达
    return jsonify({
        "detections": [],
        "status": "融合算法集成中..."
    })

if __name__ == '__main__':
    print("🤖 Robot Control V2 Backend")
    print("监听端口: 5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
```

### 2.4 获取Gemini API密钥

1. 访问: https://makersuite.google.com/app/apikey
2. 点击 "Create API Key"
3. 复制密钥
4. 在树莓派设置环境变量：
   ```bash
   echo 'export GEMINI_API_KEY="你的密钥"' >> ~/.bashrc
   source ~/.bashrc
   ```

### 2.5 启动后端

```bash
python3 server.py
```

看到：
```
🤖 Robot Control V2 Backend
监听端口: 5000
 * Running on http://0.0.0.0:5000
```

✅ 成功！保持这个终端运行。

### 2.6 测试后端

在另一个终端（或您的电脑）：
```bash
curl http://树莓派IP:5000/api/health
# 应该返回: {"status":"ok","version":"2.0.0"}
```

---

## 第三步：MCP Server部署 (您的电脑) (5分钟)

### 3.1 创建项目目录

```bash
cd ~/Documents  # 或任何位置
mkdir robot-control-v2-mcp
cd robot-control-v2-mcp
```

### 3.2 初始化Node.js项目

```bash
npm init -y
npm install @modelcontextprotocol/sdk axios
npm install -D typescript tsx @types/node
```

### 3.3 创建配置文件

创建 `tsconfig.json`:
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "Node16",
    "moduleResolution": "Node16",
    "outDir": "./build",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true
  }
}
```

### 3.4 创建MCP Server

创建 `src/index.ts`:
```typescript
#!/usr/bin/env node
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import axios from "axios";

// ⚠️ 修改为您的树莓派IP
const BACKEND_URL = "http://192.168.1.100:5000";

const server = new Server(
  {
    name: "robot-control-v2",
    version: "2.0.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// 定义13个工具
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "robot_observe",
        description: "基础环境观察",
        inputSchema: {
          type: "object",
          properties: {
            includeCamera: { type: "boolean", default: false },
            includeLidar: { type: "boolean", default: false },
            includeIMU: { type: "boolean", default: false }
          }
        }
      },
      {
        name: "robot_sense_scene",
        description: "使用Gemini理解场景，返回物体、位置关系和建议",
        inputSchema: {
          type: "object",
          properties: {
            query: {
              type: "string",
              description: "自然语言查询，如'描述场景'、'找可抓取物体'"
            }
          },
          required: ["query"]
        }
      },
      {
        name: "robot_detect_smart",
        description: "融合视觉、雷达和Gemini的智能检测，返回精确3D位置",
        inputSchema: {
          type: "object",
          properties: {
            query: {
              type: "string",
              description: "要检测的目标，如'红色的球'、'桌上的杯子'"
            }
          },
          required: ["query"]
        }
      },
      {
        name: "robot_move",
        description: "基础移动控制",
        inputSchema: {
          type: "object",
          properties: {
            direction: {
              type: "string",
              enum: ["forward", "backward", "left", "right", "stop"]
            },
            speed: { type: "number", default: 50 },
            duration: { type: "number", default: 1.0 }
          },
          required: ["direction"]
        }
      },
      {
        name: "robot_navigate",
        description: "智能导航到目标位置，自动避障",
        inputSchema: {
          type: "object",
          properties: {
            target: {
              type: "object",
              description: "目标位置或检测到的物体"
            }
          },
          required: ["target"]
        }
      },
      {
        name: "robot_grab_smart",
        description: "Gemini视觉伺服的智能抓取",
        inputSchema: {
          type: "object",
          properties: {
            target: {
              type: "object",
              description: "要抓取的目标"
            },
            strategy: {
              type: "string",
              enum: ["gentle", "firm", "auto"],
              default: "auto"
            }
          },
          required: ["target"]
        }
      }
      // ... 其他工具
    ],
  };
});

// 工具调用处理
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    const endpoint = name.replace('robot_', '');
    const response = await axios.post(
      `${BACKEND_URL}/api/robot/${endpoint}`,
      args
    );

    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(response.data, null, 2),
        },
      ],
    };
  } catch (error: any) {
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}`,
        },
      ],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Robot Control V2 MCP Server running");
}

main();
```

### 3.5 编译

```bash
npx tsc
```

### 3.6 配置Claude Desktop

编辑配置文件：
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

添加：
```json
{
  "mcpServers": {
    "robot-control-v2": {
      "command": "node",
      "args": [
        "/Users/您的用户名/Documents/robot-control-v2-mcp/build/index.js"
      ]
    }
  }
}
```

**重启Claude Desktop**

---

## 第四步：首次测试 (5分钟)

### 4.1 测试雷达

在树莓派终端：
```python
python3 << EOF
from adafruit_rplidar import RPLidar

lidar = RPLidar(None, '/dev/ttyUSB0')
print("雷达信息:", lidar.get_info())
print("雷达健康:", lidar.get_health())

scan_count = 0
for scan in lidar.iter_scans():
    print(f"扫描 {scan_count}: 检测到 {len(scan)} 个点")
    scan_count += 1
    if scan_count >= 3:
        break

lidar.stop()
lidar.disconnect()
print("✅ 雷达测试成功！")
EOF
```

### 4.2 测试Gemini

```python
python3 << EOF
import google.generativeai as genai
import os

genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-2.0-flash-exp')

response = model.generate_content("Hello, 测试中文。")
print(response.text)
print("✅ Gemini测试成功！")
EOF
```

### 4.3 测试Claude连接

在Claude Desktop中输入：
```
robot_observe测试
```

Claude应该调用工具并返回结果。

---

## 🎉 恭喜！基础系统已就绪

现在您可以：
1. ✅ 雷达正常工作
2. ✅ Gemini API连接
3. ✅ MCP工具可用

---

## 下一步：完整功能

### 选项1：使用示例代码

我已经为您准备了完整的后端代码。在新的聊天中对我说：
```
"请给我完整的V2后端代码，包括传感器融合和Gemini集成"
```

### 选项2：查看SKILL文档

阅读 `SKILL_V2.md` 了解如何使用所有工具。

### 选项3：运行测试任务

```
对Claude说："请测试一下robot_sense_scene工具"
```

---

## 🐛 故障排查

### 问题1：雷达无法连接

```bash
# 检查设备
ls /dev/ttyUSB*

# 检查权限
sudo chmod 666 /dev/ttyUSB0

# 检查USB连接
lsusb  # 应该看到CP2102
```

### 问题2：Gemini API错误

```bash
# 检查密钥
echo $GEMINI_API_KEY

# 测试连接
curl https://generativelanguage.googleapis.com/v1/models \
  -H "x-goog-api-key: $GEMINI_API_KEY"
```

### 问题3：MCP工具不显示

1. 检查Claude Desktop配置路径是否正确
2. 确认Node.js版本 >= 18
3. 重启Claude Desktop
4. 查看Claude Desktop日志

### 问题4：后端无法连接

```bash
# 检查端口
netstat -an | grep 5000

# 检查防火墙
sudo ufw allow 5000

# 测试连接
curl http://localhost:5000/api/health
```

---

## 📚 推荐阅读顺序

1. ✅ 本文档（已完成）
2. → `SKILL_V2.md` - 学习如何使用工具
3. → `PROJECT_OVERVIEW_V2.md` - 了解整体架构
4. → `HARDWARE_GUIDE.md` - 详细硬件安装

---

## 💡 快速提示

**电池管理：**
```bash
# 在树莓派上添加电池监控
# 低于6.8V时提醒
```

**性能优化：**
```bash
# 给树莓派加散热风扇
# 降低摄像头分辨率（640x480足够）
# 限制雷达扫描频率（8Hz足够）
```

**安全使用：**
- 始终在空旷区域测试
- 准备物理急停按钮
- 低速开始（speed=30）

---

## 🎯 第一个任务建议

完成快速开始后，尝试：

```
对Claude说：
"请观察周围环境，告诉我你看到了什么。
使用robot_sense_scene工具。"
```

然后：
```
"如果你看到任何红色物体，
请用robot_detect_smart精确定位它。"
```

**循序渐进，从简单开始！** 🚀

---

**需要帮助？** 查看troubleshooting.md或在项目中询问我！
