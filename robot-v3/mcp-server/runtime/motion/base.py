import lgpio
import time

class BaseController:
    """Robot Base Motor Controller using lgpio
    
    Pin directions tested 2026-02-11:
    - Pin1 (26, 18) = Forward
    - Pin2 (21, 27) = Backward
    - MR_Left (4) = Left turn
    - MR_Right (17) = Right turn
    
    Steering timing (tested 2026-02-12):
    - steer_delay = 0.1s → small turn
    - steer_delay = 0.3s → large turn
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
    
    # Steering delay presets (GPIO needs time to engage)
    SMALL_TURN_DELAY = 1.0   # Was 0.1, but GPIO steering needs longer
    LARGE_TURN_DELAY = 1.0   # Was 0.3, but GPIO steering needs longer
    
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
            lgpio.tx_pwm(self.h, pin, self.PWM_FREQ, 0)
            lgpio.gpio_write(self.h, pin, 0)
        return {"status": "success", "action": "stop"}
    
    def steer(self, direction, power=100):
        """Set steering direction with direct GPIO (not PWM)

        Note: Steering motor works better with direct HIGH/LOW
        instead of PWM control. Small delay added to ensure GPIO takes effect.
        """
        # Stop all steering PWM first
        lgpio.tx_pwm(self.h, self.Motor_MR_Left, self.PWM_FREQ, 0)
        lgpio.tx_pwm(self.h, self.Motor_MR_Right, self.PWM_FREQ, 0)
        lgpio.gpio_write(self.h, self.Motor_MR_Left, 0)
        lgpio.gpio_write(self.h, self.Motor_MR_Right, 0)

        time.sleep(0.05)  # Small delay to reset

        if direction == "left":
            lgpio.gpio_write(self.h, self.Motor_MR_Left, 1)
            lgpio.gpio_write(self.h, self.Motor_MR_Right, 0)
        elif direction == "right":
            lgpio.gpio_write(self.h, self.Motor_MR_Left, 0)
            lgpio.gpio_write(self.h, self.Motor_MR_Right, 1)
        # else: stay at 0,0 (no steering)

        time.sleep(0.05)  # Ensure GPIO takes effect
    
    def move(self, speed=0.5, duration=1.0):
        """Move forward/backward"""
        speed = max(-1.0, min(1.0, speed))
        duty = abs(speed) * 100
        
        if speed > 0:
            self._set_pwm(self.Motor_MF_Pin1, duty)
            self._set_pwm(self.Motor_MF_Pin2, 0)
            self._set_pwm(self.Motor_MB_Pin1, duty)
            self._set_pwm(self.Motor_MB_Pin2, 0)
        else:
            self._set_pwm(self.Motor_MF_Pin1, 0)
            self._set_pwm(self.Motor_MF_Pin2, duty)
            self._set_pwm(self.Motor_MB_Pin1, 0)
            self._set_pwm(self.Motor_MB_Pin2, duty)
        
        if duration > 0:
            time.sleep(duration)
            self.stop()
        
        return {"status": "success", "speed": speed, "duration": duration}
    
    def move_with_steering(self, speed=1.0, direction="left", duration=2.0,
                           steer_power=100, steer_delay=None, turn_size="small"):
        """Move forward while steering

        Tested working pattern (2026-02-12):
        1. Reset all GPIO to 0
        2. Set steering GPIO HIGH (direct GPIO)
        3. Delay for steering mechanism to engage
        4. Set forward GPIO HIGH (direct GPIO, NOT PWM)
        5. Keep BOTH steering + forward HIGH together
        6. Sleep duration
        7. Stop all

        Key findings:
        - Left turn: steering mechanism is more responsive, shorter delay OK
        - Right turn: needs longer delay, delay controls turn angle
        - ALL GPIO: both steering and forward use gpio_write, NOT PWM

        Args:
            speed: (ignored, using direct GPIO HIGH)
            direction: "left" or "right"
            duration: seconds of forward motion
            steer_power: (ignored, using direct GPIO)
            steer_delay: Delay before forward (default: left=0.1s, right=0.5s)
            turn_size: (ignored, using steer_delay)
        """
        # Determine steer delay (left is more responsive, right needs more delay)
        if steer_delay is not None:
            delay = steer_delay
        elif direction == "left":
            delay = 0.1  # Left turn is more responsive
        else:
            delay = 0.5  # Right turn needs more delay

        # Step 1: Reset all GPIO
        lgpio.gpio_write(self.h, self.Motor_MR_Left, 0)
        lgpio.gpio_write(self.h, self.Motor_MR_Right, 0)
        lgpio.gpio_write(self.h, self.Motor_MF_Pin1, 0)
        lgpio.gpio_write(self.h, self.Motor_MF_Pin2, 0)
        lgpio.gpio_write(self.h, self.Motor_MB_Pin1, 0)
        lgpio.gpio_write(self.h, self.Motor_MB_Pin2, 0)

        # Step 2: Set steering GPIO HIGH
        if direction == "left":
            lgpio.gpio_write(self.h, self.Motor_MR_Left, 1)
        elif direction == "right":
            lgpio.gpio_write(self.h, self.Motor_MR_Right, 1)

        # Step 3: Delay for steering to engage
        time.sleep(delay)

        # Step 4: Set forward GPIO HIGH (NOT PWM!)
        lgpio.gpio_write(self.h, self.Motor_MF_Pin1, 1)
        lgpio.gpio_write(self.h, self.Motor_MB_Pin1, 1)

        # Step 5: Keep BOTH steering + forward HIGH for duration
        if duration > 0:
            time.sleep(duration)
            # Step 6: Stop all
            self.stop()

        return {
            "status": "success",
            "action": "move_with_steering",
            "speed": 1.0,
            "direction": direction,
            "steer_power": steer_power,
            "duration": duration,
            "steer_delay": delay,
            "turn_size": turn_size
        }
    
    def turn(self, direction="left", speed=0.5, duration=0.5):
        """Turn using differential drive (legacy)"""
        duty = abs(speed) * 100
        
        if direction == "left":
            self._set_pwm(self.Motor_MF_Pin1, 0)
            self._set_pwm(self.Motor_MF_Pin2, duty)
            self._set_pwm(self.Motor_MB_Pin1, duty)
            self._set_pwm(self.Motor_MB_Pin2, 0)
        else:
            self._set_pwm(self.Motor_MF_Pin1, duty)
            self._set_pwm(self.Motor_MF_Pin2, 0)
            self._set_pwm(self.Motor_MB_Pin1, 0)
            self._set_pwm(self.Motor_MB_Pin2, duty)
        
        if duration > 0:
            time.sleep(duration)
            self.stop()
        
        return {"status": "success", "direction": direction, "duration": duration}
    
    def cleanup(self):
        """Cleanup GPIO"""
        self.stop()
        lgpio.gpiochip_close(self.h)
