"""
Motor Control for Autonomous Robot
Direct GPIO control using lgpio

Pin Layout (tested 2026-02-12):
- MF: Front wheels (GPIO 26 forward, GPIO 21 backward)
- MB: Back wheels (GPIO 18 forward, GPIO 27 backward)
- MR: Steering (GPIO 4 left, GPIO 17 right)
"""

import lgpio
import time
import logging

log = logging.getLogger(__name__)


class BaseController:
    """Robot Base Motor Controller using lgpio

    Key findings:
    - Steering must use direct GPIO, NOT PWM
    - Must delay after steering before forward motion
    - Left/Right turns are asymmetric (battery on right side)
    """

    # Drive motor pins
    Motor_MF_Pin1 = 26  # Front wheel forward
    Motor_MF_Pin2 = 21  # Front wheel backward
    Motor_MB_Pin1 = 18  # Back wheel forward
    Motor_MB_Pin2 = 27  # Back wheel backward

    # Steering motor pins (MR)
    Motor_MR_Left = 4   # Left turn
    Motor_MR_Right = 17 # Right turn

    PWM_FREQ = 1000

    def __init__(self):
        self.h = lgpio.gpiochip_open(0)

        self.drive_pins = [
            self.Motor_MF_Pin1, self.Motor_MF_Pin2,
            self.Motor_MB_Pin1, self.Motor_MB_Pin2
        ]
        self.steer_pins = [self.Motor_MR_Left, self.Motor_MR_Right]

        for pin in self.drive_pins + self.steer_pins:
            lgpio.gpio_claim_output(self.h, pin)

        self.stop()
        log.info("BaseController initialized")

    def _set_pwm(self, pin, duty):
        """Set PWM duty cycle (0-100)"""
        if duty > 0:
            lgpio.tx_pwm(self.h, pin, self.PWM_FREQ, duty)
        else:
            lgpio.tx_pwm(self.h, pin, self.PWM_FREQ, 0)
            lgpio.gpio_write(self.h, pin, 0)

    def stop(self):
        """Stop all motors"""
        for pin in self.drive_pins:
            lgpio.tx_pwm(self.h, pin, self.PWM_FREQ, 0)
            lgpio.gpio_write(self.h, pin, 0)
        for pin in self.steer_pins:
            lgpio.gpio_write(self.h, pin, 0)
        return {"status": "success", "action": "stop"}

    def move(self, speed=0.5, duration=1.0):
        """Move forward/backward

        Args:
            speed: -1.0 to 1.0 (negative = backward)
            duration: seconds (0 = don't stop automatically)
        """
        speed = max(-1.0, min(1.0, speed))
        duty = abs(speed) * 100

        if speed > 0:
            # Forward
            self._set_pwm(self.Motor_MF_Pin1, duty)
            self._set_pwm(self.Motor_MF_Pin2, 0)
            self._set_pwm(self.Motor_MB_Pin1, duty)
            self._set_pwm(self.Motor_MB_Pin2, 0)
        else:
            # Backward
            self._set_pwm(self.Motor_MF_Pin1, 0)
            self._set_pwm(self.Motor_MF_Pin2, duty)
            self._set_pwm(self.Motor_MB_Pin1, 0)
            self._set_pwm(self.Motor_MB_Pin2, duty)

        if duration > 0:
            time.sleep(duration)
            self.stop()

        return {"status": "success", "speed": speed, "duration": duration}

    def move_with_steering(self, duration=2.0, direction="left", speed=1.0,
                           steer_delay=None):
        """Move forward while steering

        Tested working pattern (2026-02-12):
        1. Reset all GPIO
        2. Set steering GPIO HIGH
        3. Delay for steering to engage
        4. Set forward GPIO HIGH
        5. Keep both for duration
        6. Stop all

        Args:
            duration: seconds of forward motion
            direction: "left" or "right"
            speed: (ignored for steering, used for forward)
            steer_delay: custom delay (default: left=0.1s, right=0.5s)
        """
        # Left turns more responsive, right needs more delay (battery on right)
        if steer_delay is not None:
            delay = steer_delay
        elif direction == "left":
            delay = 0.1
        else:
            delay = 0.5

        # Step 1: Reset all GPIO
        for pin in self.steer_pins + self.drive_pins:
            lgpio.gpio_write(self.h, pin, 0)

        # Step 2: Set steering GPIO HIGH
        if direction == "left":
            lgpio.gpio_write(self.h, self.Motor_MR_Left, 1)
        elif direction == "right":
            lgpio.gpio_write(self.h, self.Motor_MR_Right, 1)

        # Step 3: Delay for steering to engage
        time.sleep(delay)

        # Step 4: Set forward GPIO HIGH (direct GPIO for max power)
        lgpio.gpio_write(self.h, self.Motor_MF_Pin1, 1)
        lgpio.gpio_write(self.h, self.Motor_MB_Pin1, 1)

        # Step 5: Keep both for duration
        if duration > 0:
            time.sleep(duration)
            self.stop()

        return {
            "status": "success",
            "direction": direction,
            "duration": duration,
            "steer_delay": delay
        }

    def cleanup(self):
        """Cleanup GPIO resources"""
        self.stop()
        lgpio.gpiochip_close(self.h)
        log.info("BaseController cleanup complete")
