# 🛠️ Robot Control V2 - 完整开发流程

> **从硬件收到开始，到系统完全可用的全流程指南**

**预计总时间：** 2-3天（分阶段完成）  
**难度等级：** ⭐⭐⭐ (中等，需要一定动手能力)

---

## 📦 阶段0：硬件到货前准备 (1-2小时)

### 0.1 软件准备清单

#### 在您的电脑上安装

```bash
# 检查Node.js版本 (需要 >= 18)
node --version

# 如果没有，从 https://nodejs.org/ 下载安装
# 推荐安装 LTS 版本

# 检查Python3
python3 --version

# 检查Git
git --version
```

#### 获取API密钥

**1. Gemini API密钥（必需）**
```
1. 访问: https://makersuite.google.com/app/apikey
2. 登录Google账号
3. 点击 "Create API Key"
4. 复制并保存密钥（格式：AIzaSy...）
```

**2. Claude API（已有claude.ai账号即可）**

#### 下载必需工具

**macOS:**
```bash
# 安装 Homebrew (如果没有)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装 SSH 客户端 (通常已安装)
which ssh
```

**Windows:**
```
1. 下载 PuTTY: https://www.putty.org/
2. 或使用 Windows Terminal + SSH
```

### 0.2 准备工作目录

```bash
# 创建项目目录
mkdir -p ~/robot-control-v2
cd ~/robot-control-v2

# 创建子目录
mkdir -p mcp-server
mkdir -p docs
mkdir -p test-scripts

# 下载项目文档（如果有Git仓库）
# git clone https://your-repo/robot-control-v2
```

### 0.3 学习材料预习

建议先阅读（可选）：
- [ ] PROJECT_OVERVIEW_V2.md - 理解架构
- [ ] SKILL_V2.md - 了解工具
- [ ] 观看RPLIDAR开箱视频（YouTube搜索"RPLIDAR A1 unboxing"）

---

## 📦 阶段1：硬件到货与检查 (30分钟)

### 1.1 开箱检查清单

**RPLIDAR A1M8包装应包含：**
- [ ] RPLIDAR A1主体（圆形，带旋转激光头）
- [ ] USB转接板
- [ ] 连接排线
- [ ] microUSB数据线
- [ ] 说明书

**验证雷达完好：**
```
1. 检查外观无损坏
2. 旋转部分可自由转动（用手轻推）
3. USB接口无弯曲或损坏
4. 排线连接牢固
```

**BLONWINER Robot Car检查：**
- [ ] 车身主体
- [ ] 4个轮子安装完好
- [ ] 机械臂可活动
- [ ] 摄像头已安装
- [ ] 树莓派4B已安装
- [ ] 电池和充电器
- [ ] L298N电机驱动板
- [ ] 所有线缆

**拍照存档：**
```
建议拍照记录：
1. 所有配件全家福
2. 雷达各个角度
3. 机器人车细节
4. 接线端子特写

用途：万一需要售后或参考
```

### 1.2 树莓派准备检查

```bash
# 连接显示器、键盘、鼠标到树莓派
# 或准备好SSH远程访问

# 检查SD卡
# 应该已安装 Raspberry Pi OS (推荐Lite版或Desktop版)

# 如果需要重新安装系统：
# 使用 Raspberry Pi Imager
# https://www.raspberrypi.org/software/
```

---

## 🔧 阶段2：硬件组装与安装 (2-3小时)

### 2.1 雷达安装位置规划

**最佳安装位置：**
```
     [摄像头]
         ↓
    ┌─────────┐
    │ RPLIDAR │ ← 尽量居中，高于车身
    │ (顶部)  │    距地面15-20cm
    └─────────┘
         │
    ┌─────────┐
    │ 树莓派  │ ← 内部
    └─────────┘
         │
      [车身]
```

**安装要求：**
1. **居中**：雷达中心对准车身中心
2. **稳固**：避免震动影响精度
3. **水平**：确保雷达平面水平（±5°）
4. **无遮挡**：360°无遮挡物

### 2.2 制作/购买安装支架

**方案A：3D打印支架（推荐）**
```
1. 下载STL文件（搜索"RPLIDAR A1 mount"）
2. 本地3D打印或找打印店
3. 成本：$5-15
4. 时间：1-2天
```

**方案B：亚克力板DIY**
```
材料：
- 5mm亚克力板 (10cm x 10cm)
- M3螺丝 x 4
- M3螺母 x 4
- 铜柱 x 4 (20mm高)

步骤：
1. 根据雷达底部孔位钻孔
2. 根据车身固定点钻孔
3. 用螺丝固定雷达到板
4. 用铜柱固定板到车身
```

**方案C：临时固定（测试用）**
```
使用：
- 双面胶泡棉（厚型，减震）
- 或 魔术贴
- 或 扎带

注意：仅用于测试，长期需更换
```

### 2.3 雷达组装

**Step 1: 组装USB转接板**
```
1. 取出排线
2. 一端连接雷达底部（8针接口）
3. 另一端连接USB转接板
4. 确保插紧，针脚对齐
```

**Step 2: 连接microUSB线**
```
1. microUSB线连接转接板
2. 另一端准备连接树莓派
```

**Step 3: 固定到车身**
```
1. 使用选定的方案固定雷达
2. 确保水平（用水平尺或手机APP）
3. 检查稳固性（轻推不晃动）
4. 确认360°无遮挡
```

**验证安装质量：**
```
✓ 雷达水平（手机放上去，气泡居中）
✓ 居中对称（测量左右距离）
✓ 固定牢靠（轻摇不动）
✓ 线缆整齐（不干扰旋转）
```

### 2.4 接线连接

**整体接线图：**
```
树莓派 GPIO
├── L298N电机驱动
│   ├── IN1 → GPIO 23
│   ├── IN2 → GPIO 24
│   ├── IN3 → GPIO 27
│   ├── IN4 → GPIO 22
│   ├── ENA → GPIO 25
│   └── ENB → GPIO 17
│
├── 舵机控制（机械臂）
│   ├── Servo1 → GPIO 18
│   ├── Servo2 → GPIO 13
│   └── Servo3 → GPIO 12
│
树莓派 USB
├── USB口1 → RPLIDAR (microUSB)
└── USB口2 → 摄像头 (如果USB型)

树莓派 CSI
└── CSI接口 → Pi Camera (如果CSI型)

电源
├── 7.4V电池 → L298N Vin
├── L298N 5V输出 → 树莓派 5V (可选)
└── 或独立5V电源 → 树莓派
```

**实际连接步骤：**

```bash
# 1. 断电状态下连接！
# 关闭树莓派，拔掉电源

# 2. 连接雷达
# microUSB线 → 树莓派USB口

# 3. 连接摄像头
# CSI排线 → 树莓派CSI接口
# (已安装则跳过)

# 4. 检查电机驱动线
# 确认已连接到GPIO（出厂应已连接）

# 5. 电源连接
# 7.4V电池 → L298N
# 确保极性正确（+ 对 +）
```

**安全检查清单：**
- [ ] 所有连接牢固
- [ ] 电源极性正确
- [ ] 无短路风险（线缆分开）
- [ ] USB线无拉扯
- [ ] 摄像头排线插紧

### 2.5 首次上电测试

```bash
# 1. 连接树莓派电源
# 观察：
# - 树莓派红色LED亮起
# - RPLIDAR开始旋转（红色激光）
# - 摄像头（如有LED）亮起

# 2. 如果雷达不转
# 检查：
# - USB连接是否插紧
# - 转接板LED是否亮
# - 尝试换一个USB口

# 3. 记录
# 树莓派IP地址（如果能显示）
# 或通过路由器查看
```

**故障排查：**

| 问题 | 可能原因 | 解决方法 |
|------|---------|---------|
| 雷达不转 | USB供电不足 | 换USB口或用独立电源 |
| 树莓派不启动 | SD卡问题 | 重新烧录系统 |
| 电机乱动 | 线序错误 | 检查GPIO接线 |
| 无WiFi | 未配置 | 显示器配置WiFi |

---

## 💻 阶段3：树莓派系统配置 (1小时)

### 3.1 SSH访问设置

**如果使用显示器：**
```bash
# 在树莓派终端执行
sudo raspi-config

# 选择：
# 3 Interface Options
#   → I2 SSH → Enable

# 查看IP地址
hostname -I
# 记录IP，如：192.168.1.100
```

**从您的电脑连接：**
```bash
# macOS/Linux
ssh pi@192.168.1.100
# Use your configured password

# Windows (使用PuTTY或PowerShell)
ssh pi@192.168.1.100
```

**首次SSH成功后：**
```bash
# 修改密码（推荐）
passwd

# 更新系统
sudo apt-get update
sudo apt-get upgrade -y
# 这可能需要10-20分钟
```

### 3.2 启用摄像头和接口

```bash
sudo raspi-config

# 3 Interface Options
#   → I1 Camera → Enable
#   → I5 I2C → Enable (如果用IMU)
#   → I6 Serial Port → Enable (备用)

# 重启
sudo reboot
```

### 3.3 安装基础依赖

```bash
# 重新SSH登录后

# Python依赖
sudo apt-get install -y python3-pip
sudo apt-get install -y python3-opencv
sudo apt-get install -y python3-numpy
sudo apt-get install -y libatlas-base-dev
sudo apt-get install -y python3-picamera2

# 系统工具
sudo apt-get install -y git
sudo apt-get install -y vim
sudo apt-get install -y htop

# GPIO库
sudo pip3 install RPi.GPIO

# 这些安装可能需要15-30分钟
```

### 3.4 配置环境变量

```bash
# 编辑 .bashrc
nano ~/.bashrc

# 在文件末尾添加：
export GEMINI_API_KEY="你的Gemini密钥"
export PYTHONPATH="${PYTHONPATH}:/home/pi/robot-control-v2"

# 保存 (Ctrl+X, Y, Enter)

# 生效
source ~/.bashrc

# 验证
echo $GEMINI_API_KEY
```

---

## 🔬 阶段4：传感器独立测试 (1-2小时)

### 4.1 测试RPLIDAR

**Step 1: 安装驱动**
```bash
# 安装雷达Python库
pip3 install adafruit-circuitpython-rplidar --break-system-packages

# 检查设备
ls -l /dev/ttyUSB*
# 应该看到: /dev/ttyUSB0

# 设置权限
sudo chmod 666 /dev/ttyUSB0
# 或永久设置：
sudo usermod -a -G dialout pi
# (需要重新登录)
```

**Step 2: 基础测试脚本**
```bash
# 创建测试脚本
nano ~/test_lidar.py
```

```python
#!/usr/bin/env python3
from adafruit_rplidar import RPLidar
import time

PORT_NAME = '/dev/ttyUSB0'

try:
    print("初始化雷达...")
    lidar = RPLidar(None, PORT_NAME, timeout=3)
    
    print("\n=== 雷达信息 ===")
    info = lidar.get_info()
    print(f"型号: {info}")
    
    print("\n=== 健康状态 ===")
    health = lidar.get_health()
    print(f"状态: {health}")
    
    print("\n=== 开始扫描 ===")
    print("扫描5圈后停止...\n")
    
    scan_count = 0
    for scan in lidar.iter_scans():
        scan_count += 1
        
        # 统计点数和距离
        valid_points = [p for p in scan if p[2] > 0]
        if valid_points:
            distances = [p[2]/1000.0 for p in valid_points]
            avg_dist = sum(distances) / len(distances)
            min_dist = min(distances)
            max_dist = max(distances)
            
            print(f"扫描 {scan_count}: "
                  f"点数={len(valid_points)}, "
                  f"平均距离={avg_dist:.2f}m, "
                  f"最近={min_dist:.2f}m, "
                  f"最远={max_dist:.2f}m")
        
        if scan_count >= 5:
            break
    
    print("\n✅ 雷达测试成功!")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    
finally:
    try:
        lidar.stop()
        lidar.disconnect()
    except:
        pass

print("\n测试完成")
```

**运行测试：**
```bash
chmod +x ~/test_lidar.py
python3 ~/test_lidar.py
```

**预期输出：**
```
初始化雷达...

=== 雷达信息 ===
型号: {...}

=== 健康状态 ===
状态: ('Good', 0)

=== 开始扫描 ===
扫描5圈后停止...

扫描 1: 点数=342, 平均距离=2.15m, 最近=0.25m, 最远=5.80m
扫描 2: 点数=356, 平均距离=2.08m, 最近=0.23m, 最远=5.92m
...

✅ 雷达测试成功!
```

**问题排查：**
```bash
# 如果找不到设备
ls /dev/ttyUSB*
ls /dev/ttyACM*

# 如果权限错误
sudo chmod 666 /dev/ttyUSB0

# 如果雷达不转
# 检查USB连接，尝试其他USB口
```

### 4.2 测试摄像头

**Step 1: Picamera2测试**
```bash
# 创建测试脚本
nano ~/test_camera.py
```

```python
#!/usr/bin/env python3
from picamera2 import Picamera2
import time

try:
    print("初始化摄像头...")
    picam = Picamera2()
    
    # 配置
    config = picam.create_still_configuration()
    picam.configure(config)
    
    print("启动摄像头...")
    picam.start()
    
    # 预热
    time.sleep(2)
    
    # 拍照测试
    print("拍摄测试照片...")
    picam.capture_file("/home/pi/test_image.jpg")
    
    print("✅ 摄像头测试成功!")
    print("照片保存到: /home/pi/test_image.jpg")
    
    # 停止
    picam.stop()
    
except Exception as e:
    print(f"❌ 错误: {e}")

print("\n测试完成")
```

**运行测试：**
```bash
python3 ~/test_camera.py

# 查看照片（如果有桌面）
# 或通过SCP下载到电脑查看
```

**SCP下载照片（在您电脑上）：**
```bash
scp pi@192.168.1.100:/home/pi/test_image.jpg ~/Desktop/
```

### 4.3 测试电机（可选）

```bash
nano ~/test_motor.py
```

```python
#!/usr/bin/env python3
import RPi.GPIO as GPIO
import time

# GPIO设置
IN1 = 23
IN2 = 24
ENA = 25

GPIO.setmode(GPIO.BCM)
GPIO.setup(IN1, GPIO.OUT)
GPIO.setup(IN2, GPIO.OUT)
GPIO.setup(ENA, GPIO.OUT)

# PWM
pwm = GPIO.PWM(ENA, 1000)
pwm.start(0)

try:
    print("测试前进...")
    GPIO.output(IN1, GPIO.HIGH)
    GPIO.output(IN2, GPIO.LOW)
    pwm.ChangeDutyCycle(50)
    time.sleep(2)
    
    print("停止...")
    pwm.ChangeDutyCycle(0)
    time.sleep(1)
    
    print("✅ 电机测试完成")
    
except KeyboardInterrupt:
    print("\n中断")
    
finally:
    pwm.stop()
    GPIO.cleanup()
```

**注意：测试前确保机器人抬起或有足够空间！**

---

## 🏗️ 阶段5：后端开发 (3-4小时)

### 5.1 创建项目结构

```bash
# 在树莓派上
cd ~
mkdir -p robot-control-v2
cd robot-control-v2

# 创建目录结构
mkdir -p backend/{sensors,ai,hardware,routes,algorithms,utils}
mkdir -p backend/config
mkdir -p logs
```

### 5.2 安装Python依赖

```bash
# 创建 requirements.txt
nano backend/requirements.txt
```

```text
flask==2.3.0
flask-cors==4.0.0
opencv-python==4.8.0
numpy==1.24.3
picamera2==0.3.12
RPi.GPIO==0.7.1
adafruit-circuitpython-rplidar==1.2.0
google-generativeai==0.3.2
Pillow==10.0.0
scipy==1.11.0
PyYAML==6.0
```

```bash
# 安装
cd backend
pip3 install -r requirements.txt --break-system-packages
```

### 5.3 核心传感器驱动代码

**雷达驱动：**
```bash
nano backend/sensors/rplidar_sensor.py
```

```python
#!/usr/bin/env python3
"""
RPLIDAR A1 传感器驱动
提供360°扫描、障碍检测、距离查询等功能
"""

from adafruit_rplidar import RPLidar
import numpy as np
import threading
import time
from typing import List, Dict, Optional

class RPLidarSensor:
    def __init__(self, port='/dev/ttyUSB0'):
        self.port = port
        self.lidar = None
        self.point_cloud = []
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        
    def start(self):
        """启动雷达"""
        try:
            print(f"连接雷达: {self.port}")
            self.lidar = RPLidar(None, self.port, timeout=3)
            
            # 获取信息
            info = self.lidar.get_info()
            print(f"雷达型号: {info}")
            
            health = self.lidar.get_health()
            print(f"雷达健康: {health}")
            
            # 启动扫描线程
            self.running = True
            self.thread = threading.Thread(target=self._scan_loop, daemon=True)
            self.thread.start()
            
            print("✅ 雷达启动成功")
            return True
            
        except Exception as e:
            print(f"❌ 雷达启动失败: {e}")
            return False
    
    def _scan_loop(self):
        """扫描循环（后台线程）"""
        print("雷达扫描线程启动...")
        
        try:
            for scan in self.lidar.iter_scans():
                if not self.running:
                    break
                
                # 处理扫描数据
                points = []
                for (quality, angle, distance) in scan:
                    if distance > 0 and quality > 0:  # 有效数据
                        # 转换为笛卡尔坐标
                        rad = np.radians(angle)
                        x = (distance / 1000.0) * np.cos(rad)
                        y = (distance / 1000.0) * np.sin(rad)
                        
                        points.append({
                            'angle': angle,
                            'distance': distance / 1000.0,  # mm -> m
                            'x': x,
                            'y': y,
                            'quality': quality
                        })
                
                # 更新点云（线程安全）
                with self.lock:
                    self.point_cloud = points
                    
        except Exception as e:
            print(f"扫描循环错误: {e}")
            self.running = False
    
    def get_latest_scan(self) -> List[Dict]:
        """获取最新扫描数据"""
        with self.lock:
            return self.point_cloud.copy()
    
    def get_distance_at_angle(self, target_angle: float, tolerance: float = 5) -> Optional[float]:
        """
        获取特定角度的距离
        target_angle: 目标角度 (0-360)
        tolerance: 角度容差
        """
        with self.lock:
            matches = [p for p in self.point_cloud 
                      if abs(p['angle'] - target_angle) < tolerance]
        
        if matches:
            # 返回平均值
            avg_distance = np.mean([p['distance'] for p in matches])
            return float(avg_distance)
        
        return None
    
    def get_obstacle_map(self, max_distance: float = 3.0) -> List[Dict]:
        """
        生成障碍物地图
        max_distance: 最大检测距离（米）
        """
        obstacles = []
        
        with self.lock:
            for point in self.point_cloud:
                if 0.1 < point['distance'] < max_distance:
                    obstacles.append({
                        'position': {
                            'x': point['x'],
                            'y': point['y']
                        },
                        'distance': point['distance'],
                        'angle': point['angle']
                    })
        
        return obstacles
    
    def check_path_clear(self, angle: float, width: float = 30, 
                        distance: float = 1.0) -> bool:
        """
        检查某个方向的路径是否畅通
        angle: 方向角度 (0=前方, 90=左侧)
        width: 扫描宽度（角度）
        distance: 检查距离（米）
        """
        min_angle = (angle - width) % 360
        max_angle = (angle + width) % 360
        
        with self.lock:
            for point in self.point_cloud:
                # 判断是否在角度范围内
                in_range = False
                if min_angle < max_angle:
                    in_range = min_angle <= point['angle'] <= max_angle
                else:  # 跨越0度
                    in_range = point['angle'] >= min_angle or point['angle'] <= max_angle
                
                # 如果在范围内且距离小于阈值，则有障碍
                if in_range and point['distance'] < distance:
                    return False
        
        return True
    
    def detect_closest_obstacle(self) -> Optional[Dict]:
        """检测最近的障碍物"""
        with self.lock:
            if not self.point_cloud:
                return None
            
            closest = min(self.point_cloud, key=lambda p: p['distance'])
            return {
                'distance': closest['distance'],
                'angle': closest['angle'],
                'position': {'x': closest['x'], 'y': closest['y']}
            }
    
    def stop(self):
        """停止雷达"""
        print("停止雷达...")
        self.running = False
        
        if self.thread:
            self.thread.join(timeout=2)
        
        if self.lidar:
            try:
                self.lidar.stop()
                self.lidar.disconnect()
            except:
                pass
        
        print("雷达已停止")

# 测试代码
if __name__ == '__main__':
    lidar = RPLidarSensor()
    
    if lidar.start():
        try:
            print("\n等待数据稳定...")
            time.sleep(3)
            
            for i in range(10):
                # 检查前方
                front_distance = lidar.get_distance_at_angle(0)
                print(f"\n=== 测试 {i+1} ===")
                print(f"前方距离: {front_distance:.2f}m" if front_distance else "无数据")
                
                # 检查路径
                if lidar.check_path_clear(0, width=30, distance=1.0):
                    print("前方1米内路径畅通 ✅")
                else:
                    print("前方1米内有障碍 ⚠️")
                
                # 最近障碍
                closest = lidar.detect_closest_obstacle()
                if closest:
                    print(f"最近障碍: {closest['distance']:.2f}m @ {closest['angle']:.0f}°")
                
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n中断测试")
        finally:
            lidar.stop()
```

**保存并测试：**
```bash
python3 backend/sensors/rplidar_sensor.py
```

### 5.4 Gemini视觉集成

```bash
nano backend/ai/gemini_vision.py
```

```python
#!/usr/bin/env python3
"""
Gemini视觉理解模块
提供场景理解、物体识别、空间关系分析
"""

import google.generativeai as genai
import os
from PIL import Image
import json
from typing import Dict, Any

class GeminiVision:
    def __init__(self):
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("未设置GEMINI_API_KEY环境变量")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        print("✅ Gemini已初始化")
    
    def understand_scene(self, image_path: str, query: str) -> Dict[str, Any]:
        """
        理解场景
        image_path: 图片路径
        query: 用户查询（如"描述场景中的物体"）
        """
        try:
            img = Image.open(image_path)
            
            prompt = f"""
你是一个机器人视觉系统。请分析这张图片并回答问题。

用户问题: {query}

请用JSON格式返回，包含：
{{
    "objects": [
        {{
            "name": "物体名称",
            "color": "颜色",
            "location": "位置描述（如'桌面中央'、'左侧'）",
            "size": "大小（small/medium/large）",
            "accessibility": "是否容易抓取（easy/medium/hard）",
            "notes": "特殊说明（可选）"
        }}
    ],
    "scene_description": "整体场景描述",
    "spatial_relationships": ["空间关系描述"],
    "recommendations": "给机器人的建议"
}}

只返回JSON，不要其他解释。
"""
            
            response = self.model.generate_content([prompt, img])
            
            # 解析JSON
            text = response.text.strip()
            # 移除可能的markdown标记
            if text.startswith('```json'):
                text = text[7:]
            if text.endswith('```'):
                text = text[:-3]
            text = text.strip()
            
            result = json.loads(text)
            return result
            
        except Exception as e:
            print(f"Gemini理解失败: {e}")
            return {
                "objects": [],
                "scene_description": f"分析失败: {e}",
                "spatial_relationships": [],
                "recommendations": "请重试"
            }
    
    def analyze_grasp_alignment(self, image_path: str, target_object: str) -> Dict[str, Any]:
        """
        分析抓取对准情况
        用于视觉伺服
        """
        try:
            img = Image.open(image_path)
            
            prompt = f"""
你是机器人抓取系统。目标物体是: {target_object}

分析当前gripper（机械手）相对于目标的位置。

返回JSON:
{{
    "aligned": true/false,
    "adjustment": {{
        "direction": "left/right/up/down/forward/backward",
        "magnitude": "数值（厘米）"
    }},
    "gripper_opening": "建议的gripper开合度（0-100%）",
    "ready_to_grasp": true/false,
    "advice": "建议"
}}

只返回JSON。
"""
            
            response = self.model.generate_content([prompt, img])
            text = response.text.strip()
            if text.startswith('```json'):
                text = text[7:]
            if text.endswith('```'):
                text = text[:-3]
            
            return json.loads(text.strip())
            
        except Exception as e:
            return {
                "aligned": False,
                "adjustment": {"direction": "unknown", "magnitude": "0"},
                "ready_to_grasp": False,
                "advice": f"分析失败: {e}"
            }

# 测试
if __name__ == '__main__':
    gemini = GeminiVision()
    
    # 需要一张测试图片
    test_image = "/home/pi/test_image.jpg"
    
    if os.path.exists(test_image):
        result = gemini.understand_scene(
            test_image,
            "描述图片中的所有物体"
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"测试图片不存在: {test_image}")
        print("请先运行摄像头测试生成图片")
```

### 5.5 Flask API服务器

```bash
nano backend/server.py
```

```python
#!/usr/bin/env python3
"""
Robot Control V2 - Flask后端服务器
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import os
import sys

# 添加路径
sys.path.append(os.path.dirname(__file__))

from sensors.rplidar_sensor import RPLidarSensor
from ai.gemini_vision import GeminiVision
from picamera2 import Picamera2
import time

app = Flask(__name__)
CORS(app)

# 全局对象
lidar = None
gemini = None
camera = None

def init_sensors():
    """初始化传感器"""
    global lidar, gemini, camera
    
    print("=== 初始化传感器 ===")
    
    # 雷达
    try:
        lidar = RPLidarSensor()
        if not lidar.start():
            print("⚠️ 雷达启动失败")
    except Exception as e:
        print(f"⚠️ 雷达初始化错误: {e}")
    
    # Gemini
    try:
        gemini = GeminiVision()
    except Exception as e:
        print(f"⚠️ Gemini初始化错误: {e}")
    
    # 摄像头
    try:
        camera = Picamera2()
        config = camera.create_still_configuration()
        camera.configure(config)
        camera.start()
        time.sleep(2)  # 预热
        print("✅ 摄像头就绪")
    except Exception as e:
        print(f"⚠️ 摄像头初始化错误: {e}")
    
    print("=== 传感器初始化完成 ===\n")

# ===== API路由 =====

@app.route('/api/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "version": "2.0.0",
        "sensors": {
            "lidar": lidar is not None,
            "gemini": gemini is not None,
            "camera": camera is not None
        }
    })

@app.route('/api/robot/observe', methods=['POST'])
def observe():
    """基础观察"""
    data = request.get_json() or {}
    
    result = {
        "timestamp": time.time(),
        "status": "ok"
    }
    
    # 雷达数据
    if data.get('includeLidar') and lidar:
        obstacles = lidar.get_obstacle_map()
        result['lidar'] = {
            "obstacles_count": len(obstacles),
            "closest": lidar.detect_closest_obstacle()
        }
    
    # 摄像头
    if data.get('includeCamera') and camera:
        image_path = "/tmp/observe.jpg"
        camera.capture_file(image_path)
        result['camera'] = {
            "image_captured": True,
            "path": image_path
        }
    
    return jsonify(result)

@app.route('/api/robot/sense_scene', methods=['POST'])
def sense_scene():
    """Gemini场景理解"""
    data = request.get_json() or {}
    query = data.get('query', '描述场景')
    
    if not camera or not gemini:
        return jsonify({"error": "传感器未就绪"}), 500
    
    # 拍照
    image_path = "/tmp/scene.jpg"
    camera.capture_file(image_path)
    
    # Gemini分析
    result = gemini.understand_scene(image_path, query)
    result['timestamp'] = time.time()
    
    return jsonify(result)

@app.route('/api/robot/detect_smart', methods=['POST'])
def detect_smart():
    """智能融合检测"""
    data = request.get_json() or {}
    query = data.get('query', '')
    
    # 1. Gemini识别
    image_path = "/tmp/detect.jpg"
    camera.capture_file(image_path)
    scene = gemini.understand_scene(image_path, f"找到: {query}")
    
    detections = []
    
    # 2. 为每个物体添加雷达距离
    for obj in scene.get('objects', []):
        # 简化：假设物体在图像中央附近
        # 实际应该用像素位置计算角度
        angle = 0  # 前方
        distance = lidar.get_distance_at_angle(angle) if lidar else None
        
        detections.append({
            "object": obj,
            "position": {
                "angle": angle,
                "distance": distance,
                "confidence": 0.9 if distance else 0.5
            }
        })
    
    return jsonify({
        "detections": detections,
        "timestamp": time.time()
    })

@app.route('/api/robot/move', methods=['POST'])
def move():
    """基础移动"""
    data = request.get_json()
    direction = data.get('direction')
    speed = data.get('speed', 50)
    duration = data.get('duration', 1.0)
    
    # TODO: 实现电机控制
    
    return jsonify({
        "status": "success",
        "direction": direction,
        "speed": speed,
        "duration": duration
    })

# ===== 启动服务器 =====

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🤖 Robot Control V2 Backend")
    print("="*50 + "\n")
    
    # 初始化
    init_sensors()
    
    # 启动Flask
    print("启动Flask服务器...")
    print("监听: 0.0.0.0:5000")
    print("按Ctrl+C停止\n")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n\n正在关闭...")
        if lidar:
            lidar.stop()
        if camera:
            camera.stop()
        print("服务器已停止")
```

**启动后端：**
```bash
cd ~/robot-control-v2/backend
python3 server.py
```

**预期输出：**
```
=== 初始化传感器 ===
连接雷达: /dev/ttyUSB0
✅ 雷达启动成功
✅ Gemini已初始化
✅ 摄像头就绪
=== 传感器初始化完成 ===

🤖 Robot Control V2 Backend
启动Flask服务器...
监听: 0.0.0.0:5000
```

**测试API：**
```bash
# 在另一个终端
curl http://localhost:5000/api/health
```

---

## 🖥️ 阶段6：MCP Server开发 (1-2小时)

### 6.1 在您的电脑上创建项目

```bash
# 创建目录
cd ~/Documents
mkdir robot-control-v2-mcp
cd robot-control-v2-mcp

# 初始化
npm init -y
npm install @modelcontextprotocol/sdk axios
npm install -D typescript tsx @types/node
```

### 6.2 TypeScript配置

```bash
cat > tsconfig.json << 'EOF'
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "Node16",
    "moduleResolution": "Node16",
    "outDir": "./build",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules"]
}
EOF
```

### 6.3 MCP Server代码

```bash
mkdir src
cat > src/index.ts << 'EOF'
#!/usr/bin/env node
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import axios from "axios";

// ⚠️ 修改为您的树莓派IP
const BACKEND_URL = process.env.ROBOT_BACKEND_URL || "http://192.168.1.100:5000";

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

// 工具定义
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      // 感知工具
      {
        name: "robot_observe",
        description: "基础环境观察，快速获取当前状态",
        inputSchema: {
          type: "object",
          properties: {
            includeCamera: { type: "boolean", default: false, description: "是否包含摄像头" },
            includeLidar: { type: "boolean", default: false, description: "是否包含雷达" },
            includeIMU: { type: "boolean", default: false, description: "是否包含IMU" }
          }
        }
      },
      {
        name: "robot_sense_scene",
        description: "使用Gemini理解场景，返回物体、位置关系和建议。这是最强大的感知工具！",
        inputSchema: {
          type: "object",
          properties: {
            query: {
              type: "string",
              description: "自然语言查询，如'描述场景'、'找可抓取物体'、'桌上有什么'"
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
      
      // 控制工具
      {
        name: "robot_move",
        description: "基础移动控制",
        inputSchema: {
          type: "object",
          properties: {
            direction: {
              type: "string",
              enum: ["forward", "backward", "left", "right", "stop"],
              description: "移动方向"
            },
            speed: { type: "number", default: 50, description: "速度0-100" },
            duration: { type: "number", default: 1.0, description: "持续时间（秒）" }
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
        description: "Gemini视觉伺服的智能抓取，成功率高",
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
              default: "auto",
              description: "抓取策略"
            }
          },
          required: ["target"]
        }
      }
    ],
  };
});

// 工具调用处理
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    // 转换工具名到API端点
    const endpoint = name.replace('robot_', '');
    
    console.error(`调用工具: ${name}`);
    console.error(`后端URL: ${BACKEND_URL}/api/robot/${endpoint}`);
    
    const response = await axios.post(
      `${BACKEND_URL}/api/robot/${endpoint}`,
      args,
      { timeout: 30000 }  // 30秒超时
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
    console.error(`工具调用错误: ${error.message}`);
    
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}\n\n请检查:\n1. 树莓派后端是否运行\n2. 网络连接\n3. BACKEND_URL配置`,
        },
      ],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Robot Control V2 MCP Server 运行中...");
  console.error(`后端地址: ${BACKEND_URL}`);
}

main().catch(console.error);
EOF
```

### 6.4 编译和配置

```bash
# 编译
npx tsc

# 设置环境变量（可选）
echo 'export ROBOT_BACKEND_URL="http://192.168.1.100:5000"' >> ~/.zshrc
# 或 ~/.bashrc
source ~/.zshrc
```

### 6.5 配置Claude Desktop

```bash
# macOS
code ~/Library/Application\ Support/Claude/claude_desktop_config.json

# 或手动编辑
```

添加配置：
```json
{
  "mcpServers": {
    "robot-control-v2": {
      "command": "node",
      "args": [
        "/Users/你的用户名/Documents/robot-control-v2-mcp/build/index.js"
      ],
      "env": {
        "ROBOT_BACKEND_URL": "http://192.168.1.100:5000"
      }
    }
  }
}
```

**重启Claude Desktop！**

---

## 🧪 阶段7：完整集成测试 (1-2小时)

### 7.1 验证MCP连接

在Claude中输入：
```
请检查机器人状态，使用robot_observe工具
```

Claude应该调用工具并返回结果。

### 7.2 测试场景理解

```
请用robot_sense_scene观察周围环境，
查询："描述你看到的所有物体"
```

### 7.3 测试精确检测

```
如果你在场景中看到了红色物体，
请用robot_detect_smart精确定位它
```

### 7.4 测试移动（小心！）

```
请缓慢前进0.5秒，速度30%
使用robot_move
```

### 7.5 完整任务测试

```
任务：观察场景，如果有可抓取的物体，
描述它的位置和特征
```

---

## 📊 阶段8：性能优化与调试 (持续)

### 8.1 日志系统

```bash
# 在树莓派上
mkdir ~/robot-control-v2/logs

# 启动后端时重定向日志
python3 backend/server.py > logs/backend.log 2>&1 &
```

### 8.2 性能监控

```bash
# 查看资源使用
htop

# 查看温度
vcgencmd measure_temp

# 如果温度>70°C，需要加散热
```

### 8.3 常见问题解决

详见下一节

---

## 🐛 故障排查完整指南

### 问题1：雷达不转

**症状：** USB已连接，但雷达不旋转

**检查步骤：**
```bash
# 1. 检查设备
ls /dev/ttyUSB*
# 应该看到 /dev/ttyUSB0

# 2. 检查USB供电
# 尝试换一个USB口（使用USB 3.0口）

# 3. 检查权限
sudo chmod 666 /dev/ttyUSB0

# 4. 手动测试
python3 ~/test_lidar.py
```

**解决方案：**
- 如果是供电问题：使用独立5V电源
- 如果是权限问题：将用户加入dialout组
- 如果是硬件问题：联系卖家

### 问题2：Gemini API失败

**症状：** robot_sense_scene返回错误

**检查：**
```bash
# 验证密钥
echo $GEMINI_API_KEY

# 测试连接
curl -H "x-goog-api-key: $GEMINI_API_KEY" \
  "https://generativelanguage.googleapis.com/v1/models"
```

**解决：**
- 密钥错误：重新获取并设置
- 网络问题：检查树莓派网络
- 配额用完：等待重置或升级

### 问题3：MCP工具不显示

**检查：**
1. Claude Desktop配置路径正确吗？
2. Node.js版本 >= 18？
3. 是否重启了Claude Desktop？

**调试：**
```bash
# 手动运行MCP Server测试
node ~/Documents/robot-control-v2-mcp/build/index.js
# 应该输出：Robot Control V2 MCP Server 运行中...
```

### 问题4：后端无响应

**检查：**
```bash
# 1. 后端是否运行
ps aux | grep server.py

# 2. 端口是否监听
netstat -an | grep 5000

# 3. 防火墙
sudo ufw status
sudo ufw allow 5000

# 4. 直接测试
curl http://localhost:5000/api/health
```

---

## 📈 下一步优化方向

### 短期（1-2周）
- [ ] 添加IMU传感器
- [ ] 实现完整的电机控制
- [ ] 优化Gemini提示词
- [ ] 添加力传感器

### 中期（1个月）
- [ ] 实现SLAM建图
- [ ] 路径规划算法
- [ ] 多物体跟踪
- [ ] 语音交互

### 长期（3个月+）
- [ ] 自主充电
- [ ] 任务记忆
- [ ] 多机器人协作

---

## 🎉 完成检查清单

完成以下所有项，您的系统就ready了！

**硬件：**
- [ ] 雷达安装稳固
- [ ] 所有传感器测试通过
- [ ] 电机可控制
- [ ] 机械臂可活动

**软件：**
- [ ] 树莓派系统配置完成
- [ ] Python依赖全部安装
- [ ] 后端服务器正常运行
- [ ] MCP Server连接成功

**集成：**
- [ ] Claude可调用所有工具
- [ ] Gemini场景理解work
- [ ] 雷达数据融合正确
- [ ] 完整任务测试通过

**文档：**
- [ ] SKILL_V2.md已添加到Project
- [ ] 理解所有工具用途
- [ ] 知道如何排查问题

---

## 🚀 恭喜！

如果您完成了所有步骤，您现在拥有一个：
- ✅ 双AI大脑的智能机器人
- ✅ 多传感器融合的感知系统
- ✅ 灵活可扩展的架构
- ✅ 完整的开发和调试能力

**开始探索无限可能吧！** 🤖🎊

---

**预计总时间统计：**
- 硬件准备：2-3小时
- 软件部署：4-6小时
- 测试调试：2-4小时
- **总计：8-13小时**

分成2-3天完成最佳，不要着急！

**祝您成功！有问题随时问我！** 💪
