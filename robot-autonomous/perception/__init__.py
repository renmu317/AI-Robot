# Perception module
# - Ultrasonic: Bumper-level sensor, primary for low obstacles
# - RPLIDAR: 360° coverage at 20cm height, misses low obstacles
# - Fusion: Combines both sensors, detects low obstacles via discrepancy

from .ultrasonic import UltrasonicSensor

# Optional imports (may not be available on all systems)
try:
    from .rplidar_sensor import RPLidarSensor, LidarScan
except ImportError:
    RPLidarSensor = None
    LidarScan = None

try:
    from .fusion import SensorFusion, FusedObstacles
except ImportError:
    SensorFusion = None
    FusedObstacles = None
