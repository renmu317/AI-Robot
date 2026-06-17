"""
RPLIDAR A1M8 Sensor Module
360-degree 2D laser scanner for obstacle detection

Hardware:
- RPLIDAR A1M8 (Slamtec)
- USB connection (typically /dev/ttyUSB0)
- 360° scan, 8000 samples/sec
- Range: 0.15m - 12m

Mount height: ~20cm (misses low obstacles - use ultrasonic for those)
"""

import time
import threading
from dataclasses import dataclass
from typing import Optional, List, Dict
import math


@dataclass
class LidarScan:
    """Processed LIDAR scan with sector distances"""
    timestamp: float = 0

    # Sector distances in cm (minimum distance in each sector)
    front: float = float('inf')        # -15° to +15°
    front_left: float = float('inf')   # +15° to +45°
    front_right: float = float('inf')  # -45° to -15°
    left: float = float('inf')         # +45° to +135°
    right: float = float('inf')        # -135° to -45°
    back: float = float('inf')         # +135° to -135° (behind)

    # Raw data for debugging
    point_count: int = 0
    scan_time_ms: float = 0


class RPLidarSensor:
    """
    RPLIDAR A1M8 sensor wrapper

    Provides sector-based obstacle distances for navigation.
    Runs continuous scanning in background thread.
    """

    # Sector definitions (angles in degrees, 0° = front)
    SECTORS = {
        'front':       (-15, 15),
        'front_right': (-45, -15),
        'front_left':  (15, 45),
        'right':       (-135, -45),
        'left':        (45, 135),
        'back':        (135, 180),  # Also includes -180 to -135
    }

    def __init__(self,
                 port: str = '/dev/ttyUSB0',
                 baudrate: int = 115200,
                 timeout: float = 3.0):
        """
        Initialize RPLIDAR sensor

        Args:
            port: Serial port (usually /dev/ttyUSB0 on Pi)
            baudrate: Serial baudrate (115200 for A1M8)
            timeout: Connection timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout

        self._lidar = None
        self._running = False
        self._thread = None
        self._latest_scan = LidarScan()
        self._lock = threading.Lock()

        # Try to connect
        self._connect()

    def _connect(self):
        """Connect to RPLIDAR"""
        try:
            from rplidar import RPLidar
            self._lidar = RPLidar(self.port, baudrate=self.baudrate, timeout=self.timeout)

            # Get device info
            info = self._lidar.get_info()
            print(f"[RPLIDAR] Connected: {info['model']} (firmware: {info['firmware']})")

            # Get health status
            health = self._lidar.get_health()
            print(f"[RPLIDAR] Health: {health[0]}")

            # Start background scanning
            self._start_scanning()

        except ImportError:
            print("[RPLIDAR] ERROR: rplidar library not installed")
            print("[RPLIDAR] Install with: pip install rplidar-roboticia")
            raise
        except Exception as e:
            print(f"[RPLIDAR] Connection failed: {e}")
            raise

    def _start_scanning(self):
        """Start background scanning thread"""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._scan_loop, daemon=True)
        self._thread.start()
        print("[RPLIDAR] Background scanning started")

    def _scan_loop(self):
        """Background thread for continuous scanning"""
        try:
            for scan in self._lidar.iter_scans():
                if not self._running:
                    break

                t0 = time.time()
                processed = self._process_scan(scan)
                processed.scan_time_ms = (time.time() - t0) * 1000

                with self._lock:
                    self._latest_scan = processed

        except Exception as e:
            print(f"[RPLIDAR] Scan error: {e}")
            self._running = False

    def _process_scan(self, raw_scan: List) -> LidarScan:
        """
        Process raw scan into sector distances

        Args:
            raw_scan: List of (quality, angle, distance) tuples
                     - quality: 0-15 (signal strength)
                     - angle: 0-360 degrees (0 = front, CW positive)
                     - distance: mm

        Returns:
            LidarScan with sector distances in cm
        """
        result = LidarScan(timestamp=time.time(), point_count=len(raw_scan))

        # Initialize sector minimums
        sector_mins = {name: float('inf') for name in self.SECTORS}

        for quality, angle, distance in raw_scan:
            # Skip invalid readings
            if quality < 5 or distance < 150:  # Min range 15cm
                continue

            # Convert to cm
            dist_cm = distance / 10.0

            # Normalize angle to -180 to +180 (0 = front)
            # RPLIDAR uses 0-360 CW, we need -180 to +180
            if angle > 180:
                angle = angle - 360

            # Find which sector this point belongs to
            for sector_name, (min_angle, max_angle) in self.SECTORS.items():
                if sector_name == 'back':
                    # Back sector wraps around ±180
                    if angle >= 135 or angle <= -135:
                        sector_mins['back'] = min(sector_mins['back'], dist_cm)
                elif min_angle <= angle <= max_angle:
                    sector_mins[sector_name] = min(sector_mins[sector_name], dist_cm)
                    break

        # Copy to result
        result.front = sector_mins['front']
        result.front_left = sector_mins['front_left']
        result.front_right = sector_mins['front_right']
        result.left = sector_mins['left']
        result.right = sector_mins['right']
        result.back = sector_mins['back']

        return result

    def read(self) -> LidarScan:
        """
        Get latest scan data

        Returns:
            LidarScan with sector distances
        """
        with self._lock:
            return self._latest_scan

    def get_front_distance(self) -> float:
        """Quick access to front distance in cm"""
        with self._lock:
            return self._latest_scan.front

    def get_all_distances(self) -> Dict[str, float]:
        """Get all sector distances as dict"""
        with self._lock:
            scan = self._latest_scan
            return {
                'front': scan.front,
                'front_left': scan.front_left,
                'front_right': scan.front_right,
                'left': scan.left,
                'right': scan.right,
                'back': scan.back,
            }

    def stop(self):
        """Stop scanning and disconnect"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)

        if self._lidar:
            try:
                self._lidar.stop()
                self._lidar.stop_motor()
                self._lidar.disconnect()
                print("[RPLIDAR] Disconnected")
            except:
                pass

    def __del__(self):
        self.stop()


# Test function
if __name__ == '__main__':
    print("Testing RPLIDAR A1M8...")

    try:
        lidar = RPLidarSensor()

        # Read a few scans
        for i in range(10):
            time.sleep(0.5)
            scan = lidar.read()
            print(f"\nScan {i+1} ({scan.point_count} points, {scan.scan_time_ms:.1f}ms):")
            print(f"  Front: {scan.front:.0f}cm")
            print(f"  Front-L: {scan.front_left:.0f}cm, Front-R: {scan.front_right:.0f}cm")
            print(f"  Left: {scan.left:.0f}cm, Right: {scan.right:.0f}cm")
            print(f"  Back: {scan.back:.0f}cm")

        lidar.stop()

    except Exception as e:
        print(f"Error: {e}")
