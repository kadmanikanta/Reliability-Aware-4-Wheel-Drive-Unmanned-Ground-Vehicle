#!/usr/bin/env python3
"""Verify live controller state and configured geometry without the ROS CLI daemon."""
import json
import time
from pathlib import Path

import rclpy
from rcl_interfaces.srv import GetParameters
from controller_manager_msgs.srv import ListControllers
from sensor_msgs.msg import JointState
from rclpy.qos import qos_profile_sensor_data

rclpy.init()
node = rclpy.create_node("conference_final_live_audit")
result = {}
try:
    for name in ("paired_odometry", "diff_drive_controller"):
        client = node.create_client(GetParameters, "/" + name + "/get_parameters")
        if not client.wait_for_service(timeout_sec=15):
            raise RuntimeError("Missing parameter service for " + name)
        request = GetParameters.Request()
        request.names = ["wheel_radius","wheel_separation","use_sim_time"]
        future = client.call_async(request)
        rclpy.spin_until_future_complete(node,future,timeout_sec=15)
        if not future.done() or future.result() is None:
            raise RuntimeError("Parameter query timed out")
        values = future.result().values
        result[name] = dict(wheel_radius=values[0].double_value,
                            wheel_separation=values[1].double_value,
                            use_sim_time=values[2].bool_value)
        if abs(values[0].double_value-.04)>1e-12 or abs(values[1].double_value-.22)>1e-12 or not values[2].bool_value:
            raise RuntimeError("Unexpected runtime geometry or clock")
    client = node.create_client(ListControllers,"/controller_manager/list_controllers")
    if not client.wait_for_service(timeout_sec=15):
        raise RuntimeError("No controller manager")
    future = client.call_async(ListControllers.Request())
    rclpy.spin_until_future_complete(node,future,timeout_sec=15)
    result["controllers"] = {c.name:c.state for c in future.result().controller}
    for name in ("joint_state_broadcaster","diff_drive_controller"):
        if result["controllers"].get(name) != "active":
            raise RuntimeError("Inactive controller " + name)
    speeds = []
    node.create_subscription(JointState,"/joint_states",
                             lambda msg: speeds.extend(abs(v) for v in msg.velocity),
                             qos_profile_sensor_data)
    deadline = time.monotonic()+3
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.1)
    if not speeds:
        raise RuntimeError("No encoder samples")
    result["stationary_max_abs_wheel_speed_rad_s"] = max(speeds)
    if max(speeds) > .01:
        raise RuntimeError("Robot not stationary after collection")
    result["command_publishers_after_collection"] = node.count_publishers("/diff_drive_controller/cmd_vel")
    if result["command_publishers_after_collection"] != 0:
        raise RuntimeError("Unexpected remaining command publisher")
    result["status"] = "PASS"
    print(json.dumps(result,indent=2))
finally:
    node.destroy_node()
    rclpy.try_shutdown()
