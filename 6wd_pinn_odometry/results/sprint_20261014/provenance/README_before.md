# 6WD conference odometry: single-instance startup

Use the existing robot in **Ubuntu-24.04**, where the project and ROS 2 Jazzy are
installed. From Windows, open each terminal with `wsl -d Ubuntu-24.04`.
The separate WSL distribution named `Ubuntu` does not contain this ROS workspace.

The simulation owns the clock bridge, robot-state publisher, Gazebo and
controllers. The conference process owns both mean and median odometry.
Start one of each using the following numbered procedure.

## 1. Terminal 1 — simulation

```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 launch robot_simulation simulation.launch.py
```

Wait for both `joint_state_broadcaster` and `diff_drive_controller` to activate.
Leave this terminal running. The launch already provides `/clock` and
`/robot_state_publisher`. Do not also start a manual clock bridge,
`robot_description display.launch.py`, another simulation launch, or a
standalone robot-state publisher in this domain.

## 2. Terminal 2 — paired conference odometry

```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
source 6wd_pinn_odometry/ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 run conference_odometry paired_odometry --ros-args -p use_sim_time:=true
```

One process publishes both `/odom/mean` and `/odom/median`. Leave it running.
Do not start one process per estimator.

## 3. Terminal 3 — read-only verification

```bash
cd /home/mani/robotics/reliability_aware_robot
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/local_setup.bash
source 6wd_pinn_odometry/ros2_ws/install/local_setup.bash
export ROS_DOMAIN_ID=0
ros2 node list --no-daemon --spin-time 3
python3 6wd_pinn_odometry/scripts/verify_singletons.py --duration 5
```

Expect `"result": "PASS"`: each target node appears exactly once; all four
topics have exactly one publisher and strictly advancing timestamps; all six
wheel joints have finite positions and velocities. This check reads live DDS
discovery and does not rely on the CLI daemon's cached graph. An idle robot
still produces advancing timestamps; motion commands are unnecessary.

## 4. Stop or restart

Press **Ctrl+C in Terminal 2**, then **Ctrl+C in Terminal 1**. Wait for both
commands to exit. In Terminal 3, run:

```bash
ros2 node list --no-daemon --spin-time 3
```

For this dedicated session, the graph should be empty. Repeat steps 1–3 for a
restart. If nodes remain, inspect `ps -eo pid,ppid,args --forest` and stop the
specific owning terminal/process only after identifying it. Do not use broad
process-kill commands.

Repeated starts through these entry points fail with an `already running`
message and exit code 1. Locks are atomic, scoped to Linux user and ROS domain,
and released automatically when their owning process exits. The empty lock
files under `/tmp/reliability-6wd-*` are intentional; never delete them to
bypass a live lock. Simulation startup also rejects existing discovered
clock/state/controller nodes before launching children.

These are local entry-point guards, not a distributed DDS singleton service.
Arbitrary standalone executables or other users/hosts can bypass the locks.
Keep the startup ownership above and use the verifier before collecting data.

## Rebuild after editing these packages

Stop the session first. The packages were already rebuilt during the repair.

```bash
cd /home/mani/robotics/reliability_aware_robot/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select robot_simulation
source install/local_setup.bash

cd ../6wd_pinn_odometry/ros2_ws
colcon build --symlink-install --packages-select conference_odometry
```

See [the repair report](docs/duplicate_nodes_report.md) for root-cause evidence,
exact repair diffs, process ancestry, and both verification runs.
