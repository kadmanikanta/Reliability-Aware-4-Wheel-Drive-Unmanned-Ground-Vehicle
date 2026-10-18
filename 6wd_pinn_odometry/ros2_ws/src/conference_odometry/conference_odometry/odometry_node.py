
import fcntl
import math
import os
from dataclasses import dataclass

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry

from conference_odometry.estimators import (
    SixWheelEstimator,
    LEFT_WHEELS,
    RIGHT_WHEELS,
)


@dataclass
class RobotPose:
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0


class PairedOdometryNode(Node):

    def __init__(self):
        super().__init__("paired_odometry")

        self.declare_parameter("wheel_radius", 0.04)
        self.declare_parameter("wheel_separation", 0.22)

        radius = self.get_parameter(
            "wheel_radius"
        ).value

        separation = self.get_parameter(
            "wheel_separation"
        ).value

        self.estimator = SixWheelEstimator(
            wheel_radius=radius,
            wheel_separation=separation,
        )

        self.states = {
            "mean": RobotPose(),
            "median": RobotPose(),
        }

        self.last_stamp_ns = None

        self.mean_pub = self.create_publisher(
            Odometry, "/odom/mean", 10
        )

        self.median_pub = self.create_publisher(
            Odometry, "/odom/median", 10
        )

        self.subscription = self.create_subscription(
            JointState,
            "/joint_states",
            self.joint_callback,
            qos_profile_sensor_data,
        )

        self.get_logger().info(
            "Paired six-wheel odometry node started"
        )

    def joint_callback(self, msg):

        if len(msg.name) != len(msg.velocity):
            self.get_logger().warning(
                "JointState names/velocities mismatch"
            )
            return

        wheels = dict(zip(msg.name, msg.velocity))

        required = LEFT_WHEELS + RIGHT_WHEELS

        if any(name not in wheels for name in required):
            return

        if any(
            not math.isfinite(wheels[name])
            for name in required
        ):
            return

        stamp_ns = (
            msg.header.stamp.sec * 1_000_000_000
            + msg.header.stamp.nanosec
        )

        if self.last_stamp_ns is None:
            self.last_stamp_ns = stamp_ns
            return

        dt = (stamp_ns - self.last_stamp_ns) * 1e-9
        self.last_stamp_ns = stamp_ns

        if dt <= 0.0 or dt > 0.5:
            return

        for method, publisher in (
            ("mean", self.mean_pub),
            ("median", self.median_pub),
        ):

            velocity = self.estimator.estimate(
                wheels, method
            )

            pose = self.states[method]

            midpoint_yaw = (
                pose.yaw
                + 0.5 * velocity.angular_z * dt
            )

            pose.x += (
                velocity.linear_x
                * math.cos(midpoint_yaw)
                * dt
            )

            pose.y += (
                velocity.linear_x
                * math.sin(midpoint_yaw)
                * dt
            )

            pose.yaw = math.atan2(
                math.sin(
                    pose.yaw + velocity.angular_z * dt
                ),
                math.cos(
                    pose.yaw + velocity.angular_z * dt
                ),
            )

            odom = Odometry()

            odom.header.stamp = msg.header.stamp
            odom.header.frame_id = "odom"
            odom.child_frame_id = "base_footprint"

            odom.pose.pose.position.x = pose.x
            odom.pose.pose.position.y = pose.y

            odom.pose.pose.orientation.z = math.sin(
                pose.yaw / 2.0
            )
            odom.pose.pose.orientation.w = math.cos(
                pose.yaw / 2.0
            )

            odom.twist.twist.linear.x = (
                velocity.linear_x
            )

            odom.twist.twist.angular.z = (
                velocity.angular_z
            )

            # Conservative placeholders, not calibrated
            # experimental covariance measurements.
            odom.pose.covariance[0] = 0.0625
            odom.pose.covariance[7] = 0.0625
            odom.pose.covariance[14] = 1e6
            odom.pose.covariance[21] = 1e6
            odom.pose.covariance[28] = 1e6
            odom.pose.covariance[35] = 0.1225

            odom.twist.covariance[0] = 0.0625
            odom.twist.covariance[7] = 1e6
            odom.twist.covariance[14] = 1e6
            odom.twist.covariance[21] = 1e6
            odom.twist.covariance[28] = 1e6
            odom.twist.covariance[35] = 0.1225

            publisher.publish(odom)


def main(args=None):
    # Hold an atomic, process-scoped lock before creating any ROS node.
    # The OS releases it on exit (including crashes); never unlink the file.
    domain = int(os.environ.get("ROS_DOMAIN_ID", "0"))
    lock_path = f"/tmp/reliability-6wd-{os.getuid()}-{domain}-paired-odometry.lock"
    with open(lock_path, "a+") as instance_lock:
        try:
            fcntl.flock(instance_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(
                f"Paired odometry already running for user {os.getuid()}, "
                f"ROS domain {domain}. Use the existing terminal or Ctrl+C first."
            ) from None

        rclpy.init(args=args)
        node = None
        try:
            node = PairedOdometryNode()
            rclpy.spin(node)
        except (KeyboardInterrupt, ExternalShutdownException):
            pass
        finally:
            if node is not None:
                node.destroy_node()
            rclpy.try_shutdown()


if __name__ == "__main__":
    main()
