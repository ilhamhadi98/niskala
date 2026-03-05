"""
GPIO interface for Raspberry Pi.
Provides motor and servo control via GPIO pins.
Gracefully no-ops when not on a Raspberry Pi.
"""

import logging

logger = logging.getLogger("hardware.gpio")

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False
    logger.info("RPi.GPIO not available. GPIO control disabled.")


class GPIOController:
    """
    Simple motor and servo control via GPIO.
    All methods are no-ops if GPIO is not available.
    """

    # Default pin assignments (BCM numbering)
    MOTOR_LEFT_FWD = 17
    MOTOR_LEFT_BWD = 18
    MOTOR_RIGHT_FWD = 22
    MOTOR_RIGHT_BWD = 23
    SERVO_PIN = 12

    def __init__(self) -> None:
        self._initialized = False
        if GPIO_AVAILABLE:
            self._setup()

    def _setup(self) -> None:
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            pins = [
                self.MOTOR_LEFT_FWD, self.MOTOR_LEFT_BWD,
                self.MOTOR_RIGHT_FWD, self.MOTOR_RIGHT_BWD,
            ]
            GPIO.setup(pins, GPIO.OUT)
            self._pwm_servo = GPIO.PWM(self.SERVO_PIN, 50)
            self._pwm_servo.start(0)
            self._initialized = True
            logger.info("GPIO initialized.")
        except Exception as e:
            logger.error("GPIO setup failed: %s", e)

    def motor(self, left: int, right: int) -> None:
        """Set motor directions. Positive = forward, negative = backward."""
        if not self._initialized:
            logger.debug("[GPIO SIMULATED] motor left=%d right=%d", left, right)
            return
        GPIO.output(self.MOTOR_LEFT_FWD, left > 0)
        GPIO.output(self.MOTOR_LEFT_BWD, left < 0)
        GPIO.output(self.MOTOR_RIGHT_FWD, right > 0)
        GPIO.output(self.MOTOR_RIGHT_BWD, right < 0)

    def servo(self, angle: int) -> None:
        """Set servo angle (0-180 degrees)."""
        if not self._initialized:
            logger.debug("[GPIO SIMULATED] servo angle=%d", angle)
            return
        duty = 2 + (angle / 18)
        self._pwm_servo.ChangeDutyCycle(duty)

    def stop(self) -> None:
        if not self._initialized:
            return
        GPIO.output(
            [self.MOTOR_LEFT_FWD, self.MOTOR_LEFT_BWD,
             self.MOTOR_RIGHT_FWD, self.MOTOR_RIGHT_BWD],
            GPIO.LOW,
        )

    def cleanup(self) -> None:
        if GPIO_AVAILABLE and self._initialized:
            self.stop()
            self._pwm_servo.stop()
            GPIO.cleanup()
            logger.info("GPIO cleaned up.")
