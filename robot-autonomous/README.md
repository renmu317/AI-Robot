# Autonomous Robot

Self-contained robot that boots and runs autonomously on Raspberry Pi 4B.
No MCP, no external control - pure local decision making.

## Performance

| Metric | MCP Architecture | Autonomous |
|--------|------------------|------------|
| Latency | 2.2-3.5s/step | **0.3-0.5s/step** |
| FPS | 0.3-0.45 | **2-3** |
| Network | Required | **None** |
| Gemini API | 2 calls/step | **0** |

## Architecture

```
┌─────────────────────────────────┐
│     main.py (systemd)           │
│   Boot auto-start, infinite     │
└──────────────┬──────────────────┘
               │
    ┌──────────┼──────────┐
    ▼          ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐
│Perceive│ │ Brain  │ │ Motion │
│TPU+US  │ │  FSM   │ │  GPIO  │
└────────┘ └────────┘ └────────┘
```

## Files

```
robot-autonomous/
├── main.py           # Entry point
├── perceive.py       # Sensor fusion (TPU + ultrasonic)
├── brain.py          # State machine decision
├── motion/
│   └── base.py       # Motor control
├── vision/           # Copy from robot-v3
│   ├── detector.py
│   └── tpu_detector.py
├── perception/       # Copy from robot-v3
│   └── ultrasonic.py
└── models/           # Copy from robot-v3
    ├── ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite
    └── coco_labels.txt
```

## Setup

### 1. Copy files to Pi

```bash
scp -r /path/to/robot-autonomous <user>@raspberrypi.local:/home/<user>/
```

### 2. Copy dependencies from robot-v3

```bash
ssh <user>@raspberrypi.local

cd /home/<user>/robot-autonomous

# Copy vision module
cp -r /home/<user>/robot-v3/runtime/vision/* vision/

# Copy perception module
cp -r /home/<user>/robot-v3/runtime/perception/ultrasonic.py perception/

# Copy models
cp -r /home/<user>/robot-v3/runtime/models .
```

### 3. Install systemd service

```bash
sudo cp robot-autonomous.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable robot-autonomous
sudo systemctl start robot-autonomous
```

### 4. Check status

```bash
# Service status
sudo systemctl status robot-autonomous

# Live logs
journalctl -u robot-autonomous -f
```

## Configuration

Edit `brain.py` to change behavior:

```python
self.goal_distance = 15.0       # cm - stop when this close
self.obstacle_threshold = 25.0  # cm - avoid obstacles closer
self.target_class = "orange"    # COCO class to track
```

## State Machine

```
SEARCHING  ──────────────────────────►  APPROACHING
    ▲        (target found)                  │
    │                                        │
    │                                        ▼
    │                                    REACHED
    │                                        │
    │                                        │
    └────────────────────────────────────────┘
              (target lost)

    ┌───────────────────────────────────────┐
    │              AVOIDING                  │
    │    (obstacle < 25cm, any state)       │
    └───────────────────────────────────────┘
```

## Debug

### Test motor control

```bash
cd /home/<user>/robot-autonomous
source ~/coral-env/bin/activate
python3 -c "from motion.base import BaseController; b=BaseController(); b.move(0.8, 1); b.cleanup()"
```

### Test TPU detection

```bash
python3 -c "from vision.detector import BallDetector; d=BallDetector(); print(d.detect())"
```

### Manual run (not as service)

```bash
sudo systemctl stop robot-autonomous
source ~/coral-env/bin/activate
python3 main.py
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| TPU not found | Check USB connection, `lsusb` |
| Motors don't move | Check GPIO permissions, run as root |
| No detection | Lower threshold in perceive.py |
| Robot stuck | Increase obstacle_threshold in brain.py |
