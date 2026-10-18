
import math
import statistics
from dataclasses import dataclass


LEFT_WHEELS = (
    "front_left_wheel_joint",
    "middle_left_wheel_joint",
    "rear_left_wheel_joint",
)

RIGHT_WHEELS = (
    "front_right_wheel_joint",
    "middle_right_wheel_joint",
    "rear_right_wheel_joint",
)


@dataclass
class RobotVelocity:
    linear_x: float
    angular_z: float


class SixWheelEstimator:

    def __init__(self, wheel_radius=0.04,
                 wheel_separation=0.22):

        if wheel_radius <= 0 or wheel_separation <= 0:
            raise ValueError("Invalid robot dimensions")

        self.radius = wheel_radius
        self.separation = wheel_separation

    def estimate(self, wheel_speeds, method="mean"):

        if method not in ("mean", "median"):
            raise ValueError("Unsupported method")

        required = LEFT_WHEELS + RIGHT_WHEELS

        for joint in required:
            if joint not in wheel_speeds:
                raise ValueError(f"Missing wheel: {joint}")

            if not math.isfinite(wheel_speeds[joint]):
                raise ValueError(f"Invalid value: {joint}")

        left = [
            self.radius * wheel_speeds[j]
            for j in LEFT_WHEELS
        ]

        right = [
            self.radius * wheel_speeds[j]
            for j in RIGHT_WHEELS
        ]

        aggregation = (
            statistics.mean if method == "mean"
            else statistics.median
        )

        v_left = aggregation(left)
        v_right = aggregation(right)

        linear_x = (v_left + v_right) / 2.0

        angular_z = (
            v_right - v_left
        ) / self.separation

        return RobotVelocity(linear_x, angular_z)
