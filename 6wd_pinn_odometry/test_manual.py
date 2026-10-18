
from conference_odometry.estimators import SixWheelEstimator

robot = SixWheelEstimator()

wheel_data = {
    "front_left_wheel_joint": 5.0,
    "middle_left_wheel_joint": 5.0,
    "rear_left_wheel_joint": 5.0,
    "front_right_wheel_joint": 5.0,
    "middle_right_wheel_joint": 5.0,
    "rear_right_wheel_joint": 5.0,
}

print("=== NOMINAL OPERATION ===")

for method in ("mean", "median"):
    result = robot.estimate(wheel_data, method)
    print(method, result)

print("\n=== SINGLE ENCODER FAULT ===")

wheel_data["rear_left_wheel_joint"] = 12.5

for method in ("mean", "median"):
    result = robot.estimate(wheel_data, method)
    print(method, result)
