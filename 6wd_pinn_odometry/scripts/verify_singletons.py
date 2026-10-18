#!/usr/bin/env python3
"""Check singleton nodes, publisher ownership and advancing simulation stamps."""
import argparse
from collections import Counter
import json
import math
import time

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock

WHEELS = {
    f"{position}_{side}_wheel_joint"
    for position in ("front", "middle", "rear")
    for side in ("left", "right")
}
OWNERS = {
    "/clock": "clock_bridge",
    "/joint_states": "joint_state_broadcaster",
    "/odom/mean": "paired_odometry",
    "/odom/median": "paired_odometry",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=5.0)
    args = parser.parse_args()
    if args.duration <= 0:
        parser.error("--duration must be positive")
    rclpy.init()
    node = rclpy.create_node("_verify_6wd_singletons")
    stats = {
        topic: {"samples": 0, "first_ns": None, "last_ns": None,
                "nonadvancing": 0, "invalid_samples": 0}
        for topic in OWNERS
    }

    def receive(topic, msg):
        item = stats[topic]
        stamp = msg.clock if topic == "/clock" else msg.header.stamp
        ns = stamp.sec * 1_000_000_000 + stamp.nanosec
        if item["last_ns"] is not None and ns <= item["last_ns"]:
            item["nonadvancing"] += 1
        if item["first_ns"] is None:
            item["first_ns"] = ns
        item["last_ns"] = ns
        item["samples"] += 1
        if topic == "/joint_states":
            item["wheel_names"] = sorted(msg.name)
            if (len(msg.name) != 6 or set(msg.name) != WHEELS
                    or len(msg.velocity) != 6 or len(msg.position) != 6
                    or not all(math.isfinite(x) for x in (*msg.velocity, *msg.position))):
                item["invalid_samples"] += 1

    try:
        for topic, msg_type in [
            ("/clock", Clock), ("/joint_states", JointState),
            ("/odom/mean", Odometry), ("/odom/median", Odometry),
        ]:
            node.create_subscription(
                msg_type, topic, lambda msg, topic=topic: receive(topic, msg),
                qos_profile_sensor_data,
            )
        deadline = time.monotonic() + args.duration
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        counts = Counter(
            namespace.rstrip("/") + "/" + name
            for name, namespace in node.get_node_names_and_namespaces()
        )
        targets = {name: counts[name] for name in (
            "/clock_bridge", "/robot_state_publisher", "/paired_odometry",
        )}
        passed = all(count == 1 for count in targets.values())
        for topic, item in stats.items():
            publishers = node.get_publishers_info_by_topic(topic)
            item["publishers"] = [
                {"name": p.node_name, "namespace": p.node_namespace,
                 "gid": bytes(p.endpoint_gid).hex()} for p in publishers
            ]
            item["pass"] = (
                len(publishers) == 1
                and publishers[0].node_name == OWNERS[topic]
                and item["samples"] >= 2
                and item["last_ns"] > item["first_ns"]
                and item["nonadvancing"] == 0
                and item["invalid_samples"] == 0
            )
            passed = passed and item["pass"]
        print(json.dumps({
            "result": "PASS" if passed else "FAIL",
            "node_counts": targets, "topics": stats,
        }, indent=2))
        return 0 if passed else 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
