# Robot V3 - Raspberry Pi Track Robot Control System

A Raspberry Pi 4B-based track robot with HTTP API control, featuring vision-guided navigation using Google Coral TPU.

## Hardware Platform

| Component | Model |
|-----------|-------|
| Robot Kit | BLONWINER 2in1 Robot Kit (Track type) |
| Controller | Raspberry Pi 4B |
| Motor Control | 2in1 RPI Board (NOT L298N!) |
| TPU | Google Coral USB Accelerator |
| Camera | Pi Camera Module v1 (OV5647) |

## Quick Start

### Connection

```bash
ssh antony0617@raspberrypi.local
# API Base: http://raspberrypi.local:5000
```

### Basic API Commands

```bash
# Health check
curl http://raspberrypi.local:5000/health

# Object detection
curl -X POST http://raspberrypi.local:5000/locate \
  -H "Content-Type: application/json" \
  -d '{"target":"yellow cylinder"}'

# Move forward
curl -X POST http://raspberrypi.local:5000/move \
  -H "Content-Type: application/json" \
  -d '{"speed":1.0,"duration":2}'

# Stop
curl -X POST http://raspberrypi.local:5000/stop
```

## Motor Control (Verified 2026-02-12)

### GPIO Pin Definitions

| Motor | Function | Pin 1 (Forward) | Pin 2 (Reverse) |
|-------|----------|-----------------|-----------------|
| MF | Front wheels (both) | GPIO 26 | GPIO 21 |
| MB | Rear wheels (both) | GPIO 18 | GPIO 27 |
| MR | Steering motor | GPIO 4 (Left) | GPIO 17 (Right) |

### Motor Structure

```
    [Front Left] ====== [Front Right]
         \     MF     /
          \         /
           [MR] ← Steering motor (independent)
          /         \
         /     MB    \
    [Rear Left] ====== [Rear Right]

Center of gravity shifted right (battery on right side)
```

## Steering Methods (Critical!)

### Key Findings

1. **Steering motor must use GPIO direct control, NOT PWM**
2. **Must start steering first, then add forward movement after delay**
3. **Left/Right steering is asymmetric** (battery weight shifts center of gravity right)

### Left Turn (Working Method)

```python
import lgpio
import time

h = lgpio.gpiochip_open(0)

# Initialize pins
for pin in [4, 17, 26, 18]:
    lgpio.gpio_claim_output(h, pin)

# ========== LEFT TURN ==========
# Step 1: Start left turn
lgpio.gpio_write(h, 4, 1)    # GPIO 4 = Left turn HIGH

# Step 2: Delay 1 second (critical! let steering mechanism engage)
time.sleep(1.0)

# Step 3: Start forward PWM 100%
lgpio.tx_pwm(h, 26, 1000, 100)  # Front wheels 100%
lgpio.tx_pwm(h, 18, 1000, 100)  # Rear wheels 100%

# Step 4: Run for specified duration
time.sleep(2.0)

# Step 5: Stop all
lgpio.tx_pwm(h, 26, 1000, 0)
lgpio.tx_pwm(h, 18, 1000, 0)
lgpio.gpio_write(h, 26, 0)
lgpio.gpio_write(h, 18, 0)
lgpio.gpio_write(h, 4, 0)

lgpio.gpiochip_close(h)
```

| Parameter | Value |
|-----------|-------|
| Steering GPIO | 4 (direct HIGH) |
| Steering delay | 1.0 second |
| Front wheels | PWM 100% |
| Rear wheels | PWM 100% |

### Right Turn (Working Method)

```python
# ========== RIGHT TURN ==========
# Step 1: Start right turn
lgpio.gpio_write(h, 17, 1)   # GPIO 17 = Right turn HIGH

# Step 2: Shorter delay (0.5s is enough for right turn)
time.sleep(0.5)

# Step 3: Different PWM ratio (compensate for weight imbalance)
lgpio.tx_pwm(h, 26, 1000, 80)   # Front wheels 80%
lgpio.gpio_write(h, 18, 1)       # Rear wheels GPIO 100%

# Step 4: Run
time.sleep(2.0)

# Step 5: Stop
lgpio.tx_pwm(h, 26, 1000, 0)
lgpio.gpio_write(h, 18, 0)
lgpio.gpio_write(h, 17, 0)
```

| Parameter | Value |
|-----------|-------|
| Steering GPIO | 17 + speed differential |
| Steering delay | 0.5 second |
| Front wheels | PWM 80% |
| Rear wheels | GPIO 100% |

**Why different?** Battery on right side shifts center of gravity right, making right turns harder.

## Turning Summary

| Direction | Method | Delay | Front Wheels | Rear Wheels |
|-----------|--------|-------|--------------|-------------|
| **Left** | GPIO 4 | 1.0s | PWM 100% | PWM 100% |
| **Right** | GPIO 17 + diff | 0.5s | PWM 80% | GPIO 100% |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/perceive` | POST | Capture image and detect objects |
| `/locate` | POST | Find specific target object |
| `/move` | POST | Move forward/backward |
| `/turn` | POST | Turn left/right |
| `/stop` | POST | Emergency stop |
| `/arm/move` | POST | Move robotic arm |
| `/arm/home` | POST | Return arm to home position |
| `/gripper/open` | POST | Open gripper |
| `/gripper/close` | POST | Close gripper |

## MCP Integration

This robot can be controlled via Claude Code MCP tools:

```bash
# Available MCP tools
robot_perceive    # Get camera view with object detection
robot_locate      # Find specific target
robot_move        # Move forward/backward
robot_turn        # Turn left/right
robot_stop        # Emergency stop
robot_grab        # Pick up object
robot_place       # Place object
robot_arm_move    # Move arm to position
robot_status      # Get robot status
robot_health      # Health check
```

## Project Structure

```
robot-v3/
├── mcp-server/           # MCP server for Claude Code integration
│   ├── src/
│   │   ├── index.ts      # MCP server entry
│   │   └── tools/        # Tool definitions
│   └── package.json
│
├── runtime/              # Raspberry Pi runtime (deployed on Pi)
│   ├── server.py         # Flask HTTP API server
│   ├── motor_control.py  # Motor control module
│   ├── camera.py         # Camera and vision module
│   └── arm_control.py    # Robotic arm control
│
├── CLAUDE.md             # Development documentation
├── MOTOR_CONFIG.md       # Motor configuration details
└── SENSOR_FUSION_PLAN.md # Sensor fusion roadmap
```

## Development

### Local (Mac)

```bash
cd mcp-server
npm install
npm run build
```

### Raspberry Pi

```bash
ssh antony0617@raspberrypi.local
cd ~/robot-v3/runtime
python3 server.py
```

## License

MIT License
