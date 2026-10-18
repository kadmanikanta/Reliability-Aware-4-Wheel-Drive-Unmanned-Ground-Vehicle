# Duplicate ROS 2 nodes — repair report

Date: 14 October 2026 (Asia/Kolkata). Project: reliability_aware_robot.
Environment: WSL Ubuntu-24.04, ROS 2 Jazzy, Gazebo Harmonic 8, ROS domain 0.

**Result: PASS.** Both launch cycles, duplicate-start rejection, standalone-node
preflight, timestamp validation and complete shutdown passed. The final session
was stopped and its direct ROS graph was empty.

## Root cause and evidence before modification

The nodes were being started by overlapping launch/manual invocations without
single-instance ownership. The existing simulation source declared exactly one
clock bridge and one robot-state publisher; the conference entry point declared
one paired node and was not included by any current simulation launch.

- The historical launch log
  ~/.ros/log/2026-10-13-14-48-47-586893-Matthews-10220/launch.log records
  parameter_bridge PID 10224 and robot_state_publisher PID 10225.
- The later launch log
  ~/.ros/log/2026-10-13-15-08-12-647108-Matthews-13761/launch.log records
  Gazebo PID 13765, parameter_bridge PID 13766 and robot_state_publisher PID 13768.
- The two bridge process logs identify their node as clock_bridge.
- Both state publishers remained active in the same interval. PID 10225 logged
  time-reversal warnings from epoch 1791904095.049385885 through
  1791909834.442410609. PID 13768 initialized at 1791904093.429780646,
  logged the same warnings and received SIGINT at 1791909828.889204439.
  This is direct evidence of real overlap, not merely stale node names.
- The later controller spawners failed while existing controllers were present.
- Shell history records repeated simulation launches, manual paired_odometry
  starts and a standalone parameter_bridge invocation. Multiple odometry process
  logs also exist, including PIDs 9667 and 15025. The historical odometry PPIDs
  cannot be recovered after the reboot, so their exact former parent terminals
  are not asserted.
- A controlled second manual odometry start reproduced two /paired_odometry
  entries using direct discovery. It was then stopped. This independently
  verifies that repeated execution could create the reported duplicate.

No auto-launch commands were found in the inspected shell startup files,
systemd configuration, autostart configuration or project VS Code configuration;
the user's crontab was absent. .bashrc sources Jazzy but does not start nodes.

At the beginning of this audit the target distribution had no ROS/Gazebo
processes, an empty direct graph and no running ROS daemon. Historical processes
had already gone; none were guessed at or killed. The initially connected
distribution was Ubuntu, whose /home/mani and /opt/ros were absent; all robot
inspection and testing was performed in Ubuntu-24.04.

## Additional restart defects reproduced

The original ros_gz_sim launch used shell=True. Signalling our original launch
PID 3924 stopped the bridge and state publisher but left Gazebo supervisor
3952 and its server/GUI 4026/4027 running after the shell wrapper exited.
Sending SIGINT specifically to our supervisor 3952 then reaped them.

The original odometry shutdown raised:
  rcl_shutdown already called on the given context
after Ctrl+C/SIGINT. Both issues were fixed before the clean restart tests.

Only explicitly identified audit processes were signalled. No broad pkill,
file deletion, unrelated termination, robot recreation or PINN work was done.

## Exact file changes for this task

Modified:
1. ros2_ws/src/robot_simulation/launch/simulation.launch.py:
   atomic per-user/per-domain launch lock; direct-discovery preflight for
   already-running simulation nodes; direct gz process execution so launch
   signals reach the supervisor and it reaps its server/GUI.
2. 6wd_pinn_odometry/ros2_ws/src/conference_odometry/conference_odometry/odometry_node.py:
   lock before ROS node creation; handle ExternalShutdownException;
   use rclpy.try_shutdown() for idempotent cleanup.

Added:
3. 6wd_pinn_odometry/scripts/verify_singletons.py: reusable read-only live checker.
4. 6wd_pinn_odometry/README.md: numbered terminal startup/rebuild/shutdown procedure.
5. 6wd_pinn_odometry/docs/duplicate_nodes_report.md: this report.

Pre-existing changes to .gitignore, robot_simulation/package.xml and the
one-way clock bridge were preserved. The conference directory was already
untracked at the start; it was not newly recreated by this task.

The locks protect these entry points on the local host for the same Linux user
and ROS domain. Simulation preflight also catches discovered standalone
clock/state/controller nodes. Arbitrary standalone ROS binaries, other hosts
and other users can bypass local locks; follow the documented ownership and
verify before experiments. No distributed singleton guarantee is claimed.

## Validation results

| Check | Result |
|---|---|
| robot_simulation colcon build | PASS, 1 package finished |
| conference_odometry colcon build | PASS, 1 package finished |
| Python syntax and unchanged odometry class AST | PASS |
| First fixed launch: nodes/topics/wheels/timestamps | PASS |
| Second simulation invocation | PASS: exit 1, already running |
| Second odometry invocation | PASS: exit 1, already running |
| Existing standalone clock_bridge fixture | PASS: rejected before any child starts |
| First shutdown: complete owned process tree gone | PASS |
| Restart without deleting lock files | PASS |
| Restarted nodes/topics/wheels/timestamps | PASS |
| Second shutdown: complete owned process tree gone | PASS |
| Both controllers active | PASS |
| use_sim_time on state publisher, odometry, controller manager | PASS, all true |
| All pre-existing files except the two intended code edits | PASS, SHA-256 verified |
| Final direct ROS graph | PASS, empty |

Verification is stationary: no velocity command was needed or sent.
The daemon-backed CLI sometimes returned a partial graph during this audit.
Direct discovery with --no-daemon --spin-time 3 consistently showed the complete
running graph. This cache/discovery behavior does not explain the historical
overlapping process logs.

The live verifier uses rclpy directly. It checks exact node multiplicity,
one publisher per required topic with expected ownership, publisher GIDs,
strictly increasing message timestamps, and six finite wheel positions and
velocities. All sampled messages passed.

The existing estimator smoke check was also run unchanged:
  nominal mean/median: linear_x=0.2, angular_z=0.0
  single encoder fault mean: linear_x=0.25, angular_z=-0.4545454545454544
  single encoder fault median: linear_x=0.2, angular_z=0.0

## Process ancestry during the second verified run

| PID | PPID | Command |
|---|---|---|
| 5673 | 5637 | /usr/bin/python3 /opt/ros/jazzy/bin/ros2 launch robot_simulation simulation.launch.py |
| 5674 | 5637 | /usr/bin/python3 /opt/ros/jazzy/bin/ros2 run conference_odometry paired_odometry --ros-args -p use_sim_time:=true |
| 5683 | 5674 | /usr/bin/python3 /home/mani/robotics/reliability_aware_robot/6wd_pinn_odometry/ros2_ws/install/conference_odometry/lib/conference_odometry/paired_odometry --ros-args -p use_sim_time:=true |
| 5714 | 5673 | gz sim -r /home/mani/robotics/reliability_aware_robot/ros2_ws/install/robot_simulation/share/robot_simulation/worlds/empty.sdf |
| 5715 | 5673 | /opt/ros/jazzy/lib/ros_gz_bridge/parameter_bridge /world/empty_world/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock --ros-args -r __node:=clock_bridge -r /world/empty_world/clock:=/clock |
| 5716 | 5673 | /opt/ros/jazzy/lib/robot_state_publisher/robot_state_publisher --ros-args -r __node:=robot_state_publisher --params-file /tmp/launch_params_2us9cqjk |
| 5775 | 5714 | gz sim server |
| 5776 | 5714 | gz sim gui |

The bridge and state publisher share simulation launch parent 5673; paired
odometry has ros2 run parent 5674. Gazebo's server/GUI belong to supervisor 5714.

## First fixed launch: exact verification output

```json
{
  "result": "PASS",
  "node_counts": {
    "/clock_bridge": 1,
    "/robot_state_publisher": 1,
    "/paired_odometry": 1
  },
  "topics": {
    "/clock": {
      "samples": 4427,
      "first_ns": 7586000000,
      "last_ns": 12012000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "clock_bridge",
          "namespace": "/",
          "gid": "010f11f40b14dfa60000000000001403"
        }
      ],
      "pass": true
    },
    "/joint_states": {
      "samples": 444,
      "first_ns": 7580000000,
      "last_ns": 12009000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "wheel_names": [
        "front_left_wheel_joint",
        "front_right_wheel_joint",
        "middle_left_wheel_joint",
        "middle_right_wheel_joint",
        "rear_left_wheel_joint",
        "rear_right_wheel_joint"
      ],
      "publishers": [
        {
          "name": "joint_state_broadcaster",
          "namespace": "/",
          "gid": "010f11f44714b3620000000000007b03"
        }
      ],
      "pass": true
    },
    "/odom/mean": {
      "samples": 443,
      "first_ns": 7590000000,
      "last_ns": 12009000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "paired_odometry",
          "namespace": "/",
          "gid": "010f11f4eb1360590000000000001403"
        }
      ],
      "pass": true
    },
    "/odom/median": {
      "samples": 443,
      "first_ns": 7590000000,
      "last_ns": 12009000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "paired_odometry",
          "namespace": "/",
          "gid": "010f11f4eb1360590000000000001503"
        }
      ],
      "pass": true
    }
  }
}
```

## Restart: exact verification output

```json
{
  "result": "PASS",
  "node_counts": {
    "/clock_bridge": 1,
    "/robot_state_publisher": 1,
    "/paired_odometry": 1
  },
  "topics": {
    "/clock": {
      "samples": 4470,
      "first_ns": 15662000000,
      "last_ns": 20131000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "clock_bridge",
          "namespace": "/",
          "gid": "010f11f453161f9c0000000000001403"
        }
      ],
      "pass": true
    },
    "/joint_states": {
      "samples": 447,
      "first_ns": 15670000000,
      "last_ns": 20129000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "wheel_names": [
        "front_left_wheel_joint",
        "front_right_wheel_joint",
        "middle_left_wheel_joint",
        "middle_right_wheel_joint",
        "rear_left_wheel_joint",
        "rear_right_wheel_joint"
      ],
      "publishers": [
        {
          "name": "joint_state_broadcaster",
          "namespace": "/",
          "gid": "010f11f48f1690260000000000006003"
        }
      ],
      "pass": true
    },
    "/odom/mean": {
      "samples": 407,
      "first_ns": 16070000000,
      "last_ns": 20129000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "paired_odometry",
          "namespace": "/",
          "gid": "010f11f43316053a0000000000001403"
        }
      ],
      "pass": true
    },
    "/odom/median": {
      "samples": 407,
      "first_ns": 16070000000,
      "last_ns": 20129000000,
      "nonadvancing": 0,
      "invalid_samples": 0,
      "publishers": [
        {
          "name": "paired_odometry",
          "namespace": "/",
          "gid": "010f11f43316053a0000000000001503"
        }
      ],
      "pass": true
    }
  }
}
```

## First shutdown

```json
{
  "remaining_owned_processes": [],
  "graph_after_stop": "",
  "result": "PASS"
}
```

## Final shutdown

```json
{
  "remaining_owned_processes": [],
  "graph_after_stop": "",
  "result": "PASS"
}
```

## Preservation check

```json
{
  "baseline_files": 193,
  "unchanged_files": 191,
  "changed_files": [
    "ros2_ws/src/robot_simulation/launch/simulation.launch.py",
    "6wd_pinn_odometry/ros2_ws/src/conference_odometry/conference_odometry/odometry_node.py"
  ],
  "missing_files": []
}
```

The preservation manifest covered 193 existing non-generated project files,
including robot descriptions, journal sources and experimental data. Build,
install, log, virtualenv, Git metadata and bytecode directories were excluded.
191 files remained byte-identical, only the two listed code files changed, and
no existing files were missing. New documentation and verification tooling are
additions. All odometry class definitions are AST-identical to the baseline.

## Exact simulation repair diff against the initial working tree

```diff
--- before/ros2_ws/src/robot_simulation/launch/simulation.launch.py
+++ after/ros2_ws/src/robot_simulation/launch/simulation.launch.py
@@ -1,12 +1,11 @@
+import fcntl
 import os
+import subprocess
+
 
 from launch import LaunchDescription
 
-from launch.actions import IncludeLaunchDescription
-
-from launch.launch_description_sources import (
-    PythonLaunchDescriptionSource
-)
+from launch.actions import ExecuteProcess, OpaqueFunction
 
 from launch.substitutions import Command
 
@@ -17,6 +16,47 @@
 from ament_index_python.packages import (
     get_package_share_directory
 )
+
+
+
+# Keep the descriptor alive until launch has reaped its children. Never unlink
+# a lock file: another process could otherwise lock a different inode.
+_simulation_lock = None
+
+
+def claim_simulation(context):
+    """Reject repeated launches and already-running standalone publishers."""
+    global _simulation_lock
+    domain = int(os.environ.get("ROS_DOMAIN_ID", "0"))
+    lock = open(f"/tmp/reliability-6wd-{os.getuid()}-{domain}-simulation.lock", "a+")
+    try:
+        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
+        # Direct discovery avoids relying on a cached ROS CLI daemon graph.
+        result = subprocess.run(
+            ["ros2", "node", "list", "--no-daemon", "--spin-time", "2"],
+            check=True, capture_output=True, text=True, timeout=15,
+        )
+        conflicts = set(result.stdout.splitlines()) & {
+            "/clock_bridge", "/robot_state_publisher",
+            "/controller_manager", "/gz_ros_control",
+        }
+        if conflicts:
+            raise RuntimeError(
+                "Simulation startup refused; existing nodes: "
+                + ", ".join(sorted(conflicts))
+                + ". Stop their owning launch before restarting."
+            )
+    except BlockingIOError:
+        lock.close()
+        raise RuntimeError(
+            f"Simulation already running for user {os.getuid()}, ROS domain {domain}. "
+            "Use the existing terminal or stop it with Ctrl+C."
+        ) from None
+    except BaseException:
+        lock.close()
+        raise
+    _simulation_lock = lock
+    return []
 
 
 def generate_launch_description():
@@ -36,13 +76,6 @@
             "robot_simulation"
         )
     )
-
-    ros_gz_sim_share = (
-        get_package_share_directory(
-            "ros_gz_sim"
-        )
-    )
-
 
     # --------------------------------------------------------
     # Robot model
@@ -87,23 +120,11 @@
     # Start Gazebo Harmonic
     # --------------------------------------------------------
 
-    gazebo = IncludeLaunchDescription(
-
-        PythonLaunchDescriptionSource(
-
-            os.path.join(
-                ros_gz_sim_share,
-                "launch",
-                "gz_sim.launch.py"
-            )
-        ),
-
-        launch_arguments={
-
-            "gz_args":
-                f"-r {world_file}"
-
-        }.items()
+    # Launch Gazebo directly so SIGINT reaches its supervisor, which reaps
+    # the server and GUI. The ros_gz_sim shell wrapper can leave them orphaned.
+    gazebo = ExecuteProcess(
+        cmd=["gz", "sim", "-r", world_file, "--force-version", "8"],
+        output="screen",
     )
 
 
@@ -235,6 +256,8 @@
     return LaunchDescription(
         [
 
+            OpaqueFunction(function=claim_simulation),
+
             gazebo,
 
             clock_bridge,
```

## Exact odometry repair diff against the initial working tree

```diff
--- before/6wd_pinn_odometry/ros2_ws/src/conference_odometry/conference_odometry/odometry_node.py
+++ after/6wd_pinn_odometry/ros2_ws/src/conference_odometry/conference_odometry/odometry_node.py
@@ -1,8 +1,11 @@
 
+import fcntl
 import math
+import os
 from dataclasses import dataclass
 
 import rclpy
+from rclpy.executors import ExternalShutdownException
 from rclpy.node import Node
 from rclpy.qos import qos_profile_sensor_data
 
@@ -187,20 +190,30 @@
 
 
 def main(args=None):
-
-    rclpy.init(args=args)
-
-    node = PairedOdometryNode()
-
-    try:
-        rclpy.spin(node)
-
-    except KeyboardInterrupt:
-        pass
-
-    finally:
-        node.destroy_node()
-        rclpy.shutdown()
+    # Hold an atomic, process-scoped lock before creating any ROS node.
+    # The OS releases it on exit (including crashes); never unlink the file.
+    domain = int(os.environ.get("ROS_DOMAIN_ID", "0"))
+    lock_path = f"/tmp/reliability-6wd-{os.getuid()}-{domain}-paired-odometry.lock"
+    with open(lock_path, "a+") as instance_lock:
+        try:
+            fcntl.flock(instance_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
+        except BlockingIOError:
+            raise SystemExit(
+                f"Paired odometry already running for user {os.getuid()}, "
+                f"ROS domain {domain}. Use the existing terminal or Ctrl+C first."
+            ) from None
+
+        rclpy.init(args=args)
+        node = None
+        try:
+            node = PairedOdometryNode()
+            rclpy.spin(node)
+        except (KeyboardInterrupt, ExternalShutdownException):
+            pass
+        finally:
+            if node is not None:
+                node.destroy_node()
+            rclpy.try_shutdown()
 
 
 if __name__ == "__main__":
```

## Future sessions

Follow [the numbered terminal procedure](../README.md). Both workspaces were
already rebuilt. Test launch logs and baseline snapshots are additionally kept
in /tmp/6wd-node-audit-ehp4vm8p/; the essential outputs and exact code diffs are embedded above.

## Final review

PASS: the verifier correctly returned FAIL/exit 1 when run against the stopped session (zero target nodes), so missing data cannot produce a false PASS.

PASS: only the three listed new files were added. Python syntax and documented startup commands were checked. Existing CRLF endings were preserved; the CRLF-aware whitespace check passed using git -c core.whitespace=cr-at-eol diff --check. Plain git diff --check flags CRLF in both pre-existing edits and the preserved launch file; no global Git setting was changed.

Historical controller process logs independently confirm overlap: PIDs 13770 and 13771 reported Controller already loaded, skipping load_controller, followed by Failed to configure controller.

### duplicate-simulation-after.log

```text
[INFO] [launch]: All log files can be found below /home/mani/.ros/log/2026-10-14-03-08-58-602377-Matthews-5423
[INFO] [launch]: Default logging verbosity is set to INFO
[ERROR] [launch]: Caught exception in launch (see debug for traceback): Simulation already running for user 1000, ROS domain 0. Use the existing terminal or stop it with Ctrl+C.
```

### duplicate-odometry-after.log

```text
[ros2run]: Process exited with failure 1
Paired odometry already running for user 1000, ROS domain 0. Use the existing terminal or Ctrl+C first.
```

### preflight-conflict.log

```text
[INFO] [launch]: All log files can be found below /home/mani/.ros/log/2026-10-14-03-10-14-070593-Matthews-5602
[INFO] [launch]: Default logging verbosity is set to INFO
[ERROR] [launch]: Caught exception in launch (see debug for traceback): Simulation startup refused; existing nodes: /clock_bridge. Stop their owning launch before restarting.
```
