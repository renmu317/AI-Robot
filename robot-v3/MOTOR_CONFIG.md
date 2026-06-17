# BLONWINER 2in1 机器人电机配置

## 更新日期: 2026-02-10

## 电机引脚定义

| 电机 | 功能 | Pin 1 (正转) | Pin 2 (反转) |
|------|------|-------------|-------------|
| **MF** | 前轮（两个前轮一起） | GPIO 26 | GPIO 21 |
| **MB** | 后轮（两个后轮一起） | GPIO 18 | GPIO 27 |
| **MR** | 转向电机 | GPIO 4 (左转) | GPIO 17 (右转) |

## 电机结构说明

这是**前后轴驱动**机器人，不是左右轮驱动：
- MF 控制两个前轮（前轴）
- MB 控制两个后轮（后轴）
- MR 是独立的转向机构

```
    [前轮左] ====== [前轮右]
         \   MF   /
          \     /
           [MR] ← 转向电机
          /     \
         /   MB  \
    [后轮左] ====== [后轮右]
```

## 运动控制

### 前进
```python
# MF 和 MB 的 Pin1 同时输出
pwm_MF1.ChangeDutyCycle(duty)  # GPIO 26
pwm_MB1.ChangeDutyCycle(duty)  # GPIO 18
```

### 后退
```python
# MF 和 MB 的 Pin2 同时输出
pwm_MF2.ChangeDutyCycle(duty)  # GPIO 21
pwm_MB2.ChangeDutyCycle(duty)  # GPIO 27
```

### 转向（重要！）

**转向必须同时前进才能生效**，类似汽车转弯。

最佳参数：
- 前进速度: **30%** (慢速)
- 转向力度: **100%** (最大)

#### 左转
```python
# 前进（慢）
pwm_MF1.ChangeDutyCycle(30)
pwm_MB1.ChangeDutyCycle(30)
# 转向（快）
pwm_MR1.ChangeDutyCycle(100)  # GPIO 4
```

#### 右转
```python
# 前进（慢）
pwm_MF1.ChangeDutyCycle(30)
pwm_MB1.ChangeDutyCycle(30)
# 转向（快）
pwm_MR2.ChangeDutyCycle(100)  # GPIO 17
```

## 停止电机

必须同时设置 PWM 为 0 并拉低 GPIO：

```python
def stop(self):
    # 设置 PWM 占空比为 0
    for pwm in [pwm_MF1, pwm_MF2, pwm_MB1, pwm_MB2, pwm_MR1, pwm_MR2]:
        pwm.ChangeDutyCycle(0)
    # 拉低 GPIO 确保停止
    for pin in [26, 21, 18, 27, 4, 17]:
        GPIO.output(pin, GPIO.LOW)
```

## 注意事项

1. **不支持原地转向**：MF 和 MB 不能一个正转一个反转（会报警）
2. **转向需要前进**：单独运行 MR 电机不会使机器人转弯
3. **PWM 频率**：使用 1000 Hz
4. **自动停止**：move() 和 turn() 函数带 duration 参数，会自动停止

## 代码文件

- 电机控制类: `/home/<user>/robot-v3/runtime/motion/base.py`
- 舵机控制类: `/home/<user>/robot-v3/runtime/motion/arm.py`

## 舵机配置（参考）

| 舵机 | PCA9685 通道 |
|------|-------------|
| 夹爪 (gripper) | 10 |
| 手腕 (wrist) | 11 |
| 手肘 (elbow) | 12 |
| 肩膀 (shoulder) | 13 |
| 底座 (base) | 14 |
