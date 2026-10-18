#!/usr/bin/env python3
"""Record real Gazebo model ground truth and ROS measurements during safe trials."""
import argparse
import csv
import fcntl
import json
import math
from pathlib import Path
import threading
import time

import rclpy
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import TwistStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
from gz.transport13 import Node as GzNode
from gz.msgs10.pose_v_pb2 import Pose_V

WHEELS = [f"{p}_{s}_wheel_joint" for s in ("left", "right")
          for p in ("front", "middle", "rear")]


def ns(stamp):
    return stamp.sec * 1000000000 + (stamp.nanosec if hasattr(stamp, "nanosec") else stamp.nsec)


def yaw(q):
    return math.atan2(2 * (q.w*q.z + q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


class Recorder:
    def __init__(self, config, out):
        self.config, self.out = config, out
        self.node = rclpy.create_node(
            "conference_experiment_recorder",
            parameter_overrides=[Parameter("use_sim_time", value=True)])
        self.pub = self.node.create_publisher(TwistStamped, config["command_topic"], 10)
        self.buffers = {k: [] for k in ("gt", "encoders", "mean", "median", "commands")}
        self.mutex = threading.Lock()
        self.model_id = None
        self.error = None
        self.node.create_subscription(JointState, "/joint_states", self.joints, qos_profile_sensor_data)
        for method in ("mean", "median"):
            self.node.create_subscription(
                Odometry, "/odom/" + method,
                lambda m, method=method: self.odom(m, method), qos_profile_sensor_data)
        self.gz = GzNode()
        self.gz.subscribe(Pose_V, config["ground_truth_topic"], self.ground_truth)
        self.last_pub = -1
        self.last_progress = time.monotonic()

    def ground_truth(self, msg):
        matches = [p for p in msg.pose if p.name == self.config["model_name"]]
        if len(matches) != 1:
            self.error = f"Expected one exact model name, got {len(matches)}"
            return
        p = matches[0]
        if self.model_id is not None and self.model_id != p.id:
            self.error = "Gazebo model ID changed during recording"
            return
        self.model_id = p.id
        q = p.orientation
        row = [ns(msg.header.stamp), p.id, p.position.x, p.position.y,
               p.position.z, q.x, q.y, q.z, q.w, yaw(q)]
        with self.mutex:
            self.buffers["gt"].append(row)

    def joints(self, msg):
        if len(msg.name) != len(msg.velocity) or len(msg.name) != len(msg.position):
            self.error = "Encoder array lengths disagree"
            return
        v, p = dict(zip(msg.name, msg.velocity)), dict(zip(msg.name, msg.position))
        if not all(n in v and n in p for n in WHEELS):
            self.error = "Required wheel missing"
            return
        values = [v[n] for n in WHEELS] + [p[n] for n in WHEELS]
        if not all(math.isfinite(x) for x in values):
            self.error = "Nonfinite encoder"
            return
        self.buffers["encoders"].append([ns(msg.header.stamp)] + values)

    def odom(self, msg, method):
        p = msg.pose.pose
        self.buffers[method].append([ns(msg.header.stamp), p.position.x,
                                    p.position.y, yaw(p.orientation),
                                    msg.twist.twist.linear.x, msg.twist.twist.angular.z])

    def command(self, v, w):
        if abs(v) > 0.25 or abs(w) > 0.6:
            raise RuntimeError("Command exceeds experiment safety envelope")
        m = TwistStamped()
        m.header.stamp = self.node.get_clock().now().to_msg()
        m.header.frame_id = "base_footprint"
        m.twist.linear.x, m.twist.angular.z = float(v), float(w)
        self.pub.publish(m)
        self.buffers["commands"].append([ns(m.header.stamp), v, w])

    def wait_ready(self):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.05)
            if all(self.buffers[k] for k in ("gt", "encoders", "mean", "median")):
                break
        else:
            raise RuntimeError("Missing ground truth / encoders / odometry")
        if self.node.count_publishers(self.config["command_topic"]) != 1:
            raise RuntimeError("Another command publisher exists; refusing motion")
        for topic in ("/clock", "/joint_states", "/odom/mean", "/odom/median"):
            if self.node.count_publishers(topic) != 1:
                raise RuntimeError("Expected one publisher on " + topic)

    def execute(self, segments):
        start = self.node.get_clock().now().nanoseconds
        total = sum(s[0] for s in segments)
        deadline = time.monotonic() + max(60, total * 8)
        last_sim, stalled = start, time.monotonic()
        while rclpy.ok():
            rclpy.spin_once(self.node, timeout_sec=0.005)
            now = self.node.get_clock().now().nanoseconds
            if now < last_sim:
                raise RuntimeError("Simulation time moved backwards")
            if now > last_sim:
                stalled, last_sim = time.monotonic(), now
            if time.monotonic() - stalled > 5 or time.monotonic() > deadline:
                raise RuntimeError("Simulation stalled or exceeded wall-time budget")
            if self.error:
                raise RuntimeError(self.error)
            elapsed = (now-start) * 1e-9
            if elapsed >= total:
                self.command(0, 0)
                return start, now
            cumulative = 0
            for duration, v, w in segments:
                cumulative += duration
                if elapsed < cumulative:
                    break
            if now - self.last_pub >= 40000000:
                self.command(v, w)
                self.last_pub = now

    def save(self, trial, start, end):
        folder = self.out / "data" / trial["id"]
        folder.mkdir(parents=True, exist_ok=False)
        headers = {
            "gt": ["stamp_ns", "model_id", "x", "y", "z", "qx", "qy", "qz", "qw", "yaw"],
            "encoders": ["stamp_ns"] + ["vel_" + n for n in WHEELS] + ["pos_" + n for n in WHEELS],
            "mean": ["stamp_ns", "x", "y", "yaw", "v", "w"],
            "median": ["stamp_ns", "x", "y", "yaw", "v", "w"],
            "commands": ["stamp_ns", "v", "w"],
        }
        counts = {}
        with self.mutex:
            for key, rows in self.buffers.items():
                selected = [r for r in rows if start - 200000000 <= r[0] <= end + 200000000]
                with (folder / (key + ".csv")).open("w") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers[key])
                    writer.writerows(selected)
                counts[key] = len(selected)
        metadata = dict(trial, start_ns=start, end_ns=end, counts=counts,
                        model_id=self.model_id, ground_truth_frame="empty_world",
                        source=self.config["ground_truth_topic"],
                        ground_truth_entity=self.config["model_name"],
                        fault_application=self.config.get("recording_description", "offline encoder velocity corruption; no physical intervention"),
                        physical_intervention=self.config.get("physical_intervention"))
        (folder / "metadata.json").write_text(json.dumps(metadata, indent=2))
        print(json.dumps(metadata), flush=True)
        # Keep bracketing samples for the next trial, with bounded memory.
        with self.mutex:
            for k in self.buffers:
                self.buffers[k] = [r for r in self.buffers[k] if r[0] >= end - 1000000000]

    def stop(self):
        for _ in range(5):
            self.command(0, 0)
            rclpy.spin_once(self.node, timeout_sec=0.02)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", help="Comma-separated trial IDs")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    rclpy.init()
    recorder = None
    with open("/tmp/reliability-6wd-experiment-recorder.lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            recorder = Recorder(config, args.out)
            recorder.wait_ready()
            trials = config["trials"]
            if args.only:
                trials = [t for t in trials if t["id"] in args.only.split(",")]
                if len(trials) != len(args.only.split(",")):
                    raise ValueError("Unknown or repeated trial ID")
            for trial in trials:
                if (args.out / "data" / trial["id"]).exists():
                    raise FileExistsError("Preserving existing trial " + trial["id"])
                recorder.execute([[2, 0, 0]])
                start, end = recorder.execute(trial["segments"])
                recorder.execute([[0.5, 0, 0]])
                recorder.save(trial, start, end)
        finally:
            if recorder:
                recorder.stop()
                recorder.node.destroy_node()
            rclpy.try_shutdown()


if __name__ == "__main__":
    main()
