"""
Ultrasonic Sensor (HC-SR04)
GPIO 8: Echo
GPIO 11: Trigger

Mount position: Bumper level (< 10cm height)
This makes it PRIMARY for detecting low obstacles that LIDAR misses!
"""

import lgpio
import time


class UltrasonicSensor:
    TRIGGER_PIN = 11
    ECHO_PIN = 8

    def __init__(self):
        self.h = lgpio.gpiochip_open(0)
        lgpio.gpio_claim_output(self.h, self.TRIGGER_PIN)
        lgpio.gpio_claim_input(self.h, self.ECHO_PIN)
        lgpio.gpio_write(self.h, self.TRIGGER_PIN, 0)
        time.sleep(0.1)
        print(f"[ULTRASONIC] Initialized (Trigger=GPIO{self.TRIGGER_PIN}, Echo=GPIO{self.ECHO_PIN})")

    def read(self) -> float:
        """Read distance in cm"""
        # Send trigger pulse
        lgpio.gpio_write(self.h, self.TRIGGER_PIN, 1)
        time.sleep(0.00001)  # 10us pulse
        lgpio.gpio_write(self.h, self.TRIGGER_PIN, 0)

        # Wait for echo
        timeout = time.time() + 0.1
        while lgpio.gpio_read(self.h, self.ECHO_PIN) == 0:
            pulse_start = time.time()
            if pulse_start > timeout:
                return 999.0

        timeout = time.time() + 0.1
        while lgpio.gpio_read(self.h, self.ECHO_PIN) == 1:
            pulse_end = time.time()
            if pulse_end > timeout:
                return 999.0

        # Calculate distance
        pulse_duration = pulse_end - pulse_start
        distance = pulse_duration * 17150  # Speed of sound / 2
        return round(distance, 1)

    def cleanup(self):
        lgpio.gpiochip_close(self.h)
