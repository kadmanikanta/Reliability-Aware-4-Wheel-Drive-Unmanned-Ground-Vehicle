# Reliability-Aware Autonomous 6WD Off-Road UGV

## Beginner Engineering README — From Zero Knowledge to Full System

This README explains the complete workflow for the **Reliability-Aware Autonomous 6WD Off-Road UGV** project. It is intentionally written for a beginner. Every important concept, command, file, and code block is explained in plain language.

---

## 1. What We Are Building

The project is a six-wheel-drive skid-steer unmanned ground vehicle.

Final system:

```text
6 driven wheels
      |
      v
wheel encoders
      |
      v
robust wheel odometry
      |
      +----------------------+
      |                      |
      v                      v
wheel slip              wheel health
      |                      |
      +----------+-----------+
                 |
                 v
          reliability manager
                 |
      +----------+----------+
      |          |          |
      v          v          v
     IMU       LiDAR       GNSS
      |          |          |
      +----------+----------+
                 |
                 v
          adaptive EKF
                 |
                 v
         /odometry/fused
                 |
                 v
            SLAM / Nav2
                 |
                 v
             /cmd_vel
                 |
                 v
            6WD robot
```

The project stack is:

- ROS 2 Jazzy
- Gazebo Harmonic / gz-sim 8.5.x
- RViz
- Xacro / URDF
- TF2
- six-wheel skid-steer control
- wheel encoders
- IMU
- 2D LiDAR
- GNSS
- wheel odometry
- EKF
- SLAM
- Nav2
- fault injection
- wheel/sensor health estimation
- reliability-aware adaptive localization

---

## 2. Engineering Workflow

Use this sequence for every feature:

```text
REQUIREMENT
    ↓
DESIGN
    ↓
IMPLEMENT
    ↓
BUILD
    ↓
RUN
    ↓
VERIFY
    ↓
DEBUG
    ↓
DOCUMENT
    ↓
GIT COMMIT
```

Do not build five features at once.

Use:

```text
one small change
→ build
→ run
→ verify
→ commit
```

This makes debugging much easier.

---

## 3. Current Environment

Workspace:

```bash
~/robotics/reliability_aware_robot/ros2_ws
```

ROS:

```text
ROS 2 Jazzy
```

Gazebo:

```text
Gazebo Harmonic
gz-sim 8.5.x
```

Confirmed ROS-Gazebo packages:

```text
ros_gz_bridge
ros_gz_image
ros_gz_interfaces
ros_gz_sim
```

---

## 4. Workspace Structure

Target structure:

```text
reliability_aware_robot/
├── README.md
├── docs/
├── experiments/
├── results/
├── scripts/
└── ros2_ws/
    ├── src/
    │   ├── robot_description/
    │   │   ├── urdf/
    │   │   │   ├── robot.urdf.xacro
    │   │   │   ├── chassis.xacro
    │   │   │   ├── wheels.xacro
    │   │   │   └── sensors.xacro
    │   │   ├── launch/
    │   │   ├── rviz/
    │   │   ├── config/
    │   │   ├── package.xml
    │   │   ├── setup.py
    │   │   └── setup.cfg
    │   ├── robot_simulation/
    │   ├── robot_bringup/
    │   ├── robot_control/
    │   ├── wheel_odometry/
    │   ├── sensor_drivers/
    │   ├── sensor_health/
    │   ├── robot_localization/
    │   ├── fault_injection/
    │   └── navigation/
    ├── build/
    ├── install/
    └── log/
```

`src/` contains source code.

`build/` contains temporary build products created by `colcon`.

`install/` contains the installed version of packages after building.

`log/` contains build logs.

Do not manually edit `build/`, `install/`, or `log/`.

---

## 5. First ROS Concepts

### Node

A node is one running ROS program.

Examples:

```text
robot_state_publisher
wheel_odometry
imu_driver
ekf_localization
```

### Topic

A topic is a communication channel between nodes.

Example:

```text
/cmd_vel
```

### Message

A message is the data sent through a topic.

`/cmd_vel` normally uses:

```text
geometry_msgs/msg/Twist
```

For our robot we mainly use:

```text
linear.x
angular.z
```

### Parameter

A parameter is configuration owned by a node.

Example:

```text
wheel_radius = 0.04
```

### Launch file

A launch file starts several ROS nodes together.

---

## 6. ROS Coordinate Convention

We use ROS REP-103:

```text
+X = forward
+Y = left
+Z = up
```

This convention must remain consistent everywhere.

---

## 7. TF Frame Architecture

Target tree:

```text
map
└── odom
    └── base_footprint
        └── base_link
            ├── front_left_wheel_link
            ├── middle_left_wheel_link
            ├── rear_left_wheel_link
            ├── front_right_wheel_link
            ├── middle_right_wheel_link
            ├── rear_right_wheel_link
            ├── imu_link
            ├── lidar_link
            └── gps_link
```

Ownership rule:

```text
map → odom
SLAM/localization owns it

odom → base_footprint
odometry/EKF owns it

base_footprint → base_link
robot description owns it

base_link → wheels/sensors
robot description owns them
```

Never let two nodes publish the same transform.

---

## 8. Current 6WD Geometry

Current simulation values:

```text
chassis length = 0.252 m
chassis width  = 0.230 m
chassis height = 0.025 m
chassis mass   = 2.0 kg

wheel radius   = 0.040 m
wheel width    = 0.042 m
wheel mass     = 0.20 kg

front X        = +0.085 m
middle X       =  0.000 m
rear X         = -0.085 m

left Y         = +0.110 m
right Y        = -0.110 m

wheel Z        = +0.040 m
```

These are simulation parameters. Before physical experiments, measure the real chassis.

---

# 9. `chassis.xacro`

Path:

```text
ros2_ws/src/robot_description/urdf/chassis.xacro
```

Example:

```xml
<?xml version="1.0"?>

<robot xmlns:xacro="http://www.ros.org/wiki/xacro">

  <xacro:property name="chassis_length" value="0.252"/>
  <xacro:property name="chassis_width" value="0.230"/>
  <xacro:property name="chassis_height" value="0.025"/>
  <xacro:property name="chassis_mass" value="2.0"/>

  <link name="base_footprint"/>

  <link name="base_link">

    <visual>
      <origin xyz="0 0 0.0525" rpy="0 0 0"/>

      <geometry>
        <box size="${chassis_length} ${chassis_width} ${chassis_height}"/>
      </geometry>

      <material name="blue">
        <color rgba="0.1 0.3 0.8 1.0"/>
      </material>
    </visual>

    <collision>
      <origin xyz="0 0 0.0525" rpy="0 0 0"/>

      <geometry>
        <box size="${chassis_length} ${chassis_width} ${chassis_height}"/>
      </geometry>
    </collision>

    <inertial>
      <origin xyz="0 0 0.0525" rpy="0 0 0"/>
      <mass value="${chassis_mass}"/>

      <inertia
        ixx="0.009"
        ixy="0.0"
        ixz="0.0"
        iyy="0.011"
        iyz="0.0"
        izz="0.018"/>
    </inertial>

  </link>

  <joint name="base_footprint_joint" type="fixed">
    <parent link="base_footprint"/>
    <child link="base_link"/>
    <origin xyz="0 0 0" rpy="0 0 0"/>
  </joint>

</robot>
```

## Line-by-line explanation

```xml
<?xml version="1.0"?>
```

Declares an XML document.

```xml
<robot xmlns:xacro="http://www.ros.org/wiki/xacro">
```

Starts the robot description and enables Xacro syntax.

```xml
<xacro:property name="chassis_length" value="0.252"/>
```

Creates a reusable variable called `chassis_length`.

You can later use it with:

```xml
${chassis_length}
```

This is similar to:

```python
chassis_length = 0.252
```

in Python.

```xml
<link name="base_footprint"/>
```

Creates a coordinate frame / rigid link called `base_footprint`.

It intentionally has no visible geometry.

```xml
<link name="base_link">
```

Creates the main robot body.

```xml
<visual>
```

Starts the geometry that RViz/Gazebo displays.

```xml
<origin xyz="0 0 0.0525" rpy="0 0 0"/>
```

Places the visual geometry relative to `base_link`.

`xyz` means X/Y/Z translation.

`rpy` means roll/pitch/yaw rotation.

```xml
<geometry>
```

Starts a geometry definition.

```xml
<box size="${chassis_length} ${chassis_width} ${chassis_height}"/>
```

Creates a rectangular chassis.

```xml
<material name="blue">
```

Defines a visual material.

```xml
<color rgba="0.1 0.3 0.8 1.0"/>
```

Defines red, green, blue, and alpha values.

Alpha `1.0` means fully opaque.

```xml
<collision>
```

Defines geometry used by the physics engine.

Visual geometry controls appearance.

Collision geometry controls physical contact.

```xml
<inertial>
```

Starts the physical mass/inertia description.

```xml
<mass value="${chassis_mass}"/>
```

Sets mass in kilograms.

```xml
<inertia ... />
```

Describes resistance to rotational acceleration around each axis.

Bad inertia can cause unstable Gazebo behavior.

```xml
<joint name="base_footprint_joint" type="fixed">
```

Connects two links permanently.

```xml
<parent link="base_footprint"/>
```

Sets the parent.

```xml
<child link="base_link"/>
```

Sets the child.

So the relationship is:

```text
base_footprint
      ↓
base_link
```

---

# 10. `wheels.xacro`

Path:

```text
ros2_ws/src/robot_description/urdf/wheels.xacro
```

Example:

```xml
<?xml version="1.0"?>

<robot xmlns:xacro="http://www.ros.org/wiki/xacro">

  <xacro:property name="wheel_radius" value="0.040"/>
  <xacro:property name="wheel_width" value="0.042"/>
  <xacro:property name="wheel_mass" value="0.20"/>

  <xacro:macro name="wheel" params="name parent x y z">

    <link name="${name}_link">

      <visual>
        <origin xyz="0 0 0" rpy="1.5708 0 0"/>

        <geometry>
          <cylinder radius="${wheel_radius}" length="${wheel_width}"/>
        </geometry>

        <material name="wheel_black">
          <color rgba="0.05 0.05 0.05 1.0"/>
        </material>
      </visual>

      <collision>
        <origin xyz="0 0 0" rpy="1.5708 0 0"/>

        <geometry>
          <cylinder radius="${wheel_radius}" length="${wheel_width}"/>
        </geometry>
      </collision>

      <inertial>
        <origin xyz="0 0 0" rpy="0 0 0"/>
        <mass value="${wheel_mass}"/>

        <inertia
          ixx="0.000232"
          ixy="0"
          ixz="0"
          iyy="0.000423"
          iyz="0"
          izz="0.000232"/>
      </inertial>

    </link>

    <joint name="${name}_joint" type="continuous">
      <parent link="${parent}"/>
      <child link="${name}_link"/>
      <origin xyz="${x} ${y} ${z}" rpy="0 0 0"/>
      <axis xyz="0 1 0"/>
    </joint>

  </xacro:macro>

</robot>
```

## Important lines

```xml
<xacro:macro name="wheel" params="name parent x y z">
```

Creates a reusable wheel template.

Think of it like a Python function:

```python
def wheel(name, parent, x, y, z):
    ...
```

```xml
<link name="${name}_link">
```

If `name="front_left_wheel"`, this becomes:

```text
front_left_wheel_link
```

```xml
<origin xyz="0 0 0" rpy="1.5708 0 0"/>
```

Rotates the cylinder by about 90 degrees.

A URDF cylinder is naturally aligned with Z.

Our wheel axle should run along Y.

```xml
<joint name="${name}_joint" type="continuous">
```

Creates an indefinitely rotating joint.

Wheel joints use `continuous` because wheels may rotate multiple revolutions.

```xml
<axis xyz="0 1 0"/>
```

Makes the wheel rotate around the Y axis.

---

# 11. `robot.urdf.xacro`

Path:

```text
ros2_ws/src/robot_description/urdf/robot.urdf.xacro
```

Example:

```xml
<?xml version="1.0"?>

<robot xmlns:xacro="http://www.ros.org/wiki/xacro"
       name="reliability_aware_6wd_ugv">

  <xacro:include filename="$(find robot_description)/urdf/chassis.xacro"/>
  <xacro:include filename="$(find robot_description)/urdf/wheels.xacro"/>

  <xacro:wheel
      name="front_left_wheel"
      parent="base_link"
      x="0.085"
      y="0.110"
      z="0.040"/>

  <xacro:wheel
      name="front_right_wheel"
      parent="base_link"
      x="0.085"
      y="-0.110"
      z="0.040"/>

  <xacro:wheel
      name="middle_left_wheel"
      parent="base_link"
      x="0.000"
      y="0.110"
      z="0.040"/>

  <xacro:wheel
      name="middle_right_wheel"
      parent="base_link"
      x="0.000"
      y="-0.110"
      z="0.040"/>

  <xacro:wheel
      name="rear_left_wheel"
      parent="base_link"
      x="-0.085"
      y="0.110"
      z="0.040"/>

  <xacro:wheel
      name="rear_right_wheel"
      parent="base_link"
      x="-0.085"
      y="-0.110"
      z="0.040"/>

</robot>
```

## Explanation

```xml
name="reliability_aware_6wd_ugv"
```

Names the complete robot.

```xml
<xacro:include filename="...chassis.xacro"/>
```

Imports the chassis code.

```xml
<xacro:include filename="...wheels.xacro"/>
```

Imports the wheel macro.

Each:

```xml
<xacro:wheel .../>
```

calls that macro once.

Six calls create six links and six wheel joints.

Position logic:

```text
front  X positive
middle X zero
rear   X negative

left   Y positive
right  Y negative
```

---

# 12. Validate Xacro

Enter the workspace:

```bash
cd ~/robotics/reliability_aware_robot/ros2_ws
```

Load ROS:

```bash
source /opt/ros/jazzy/setup.bash
```

Generate ordinary URDF:

```bash
xacro src/robot_description/urdf/robot.urdf.xacro > /tmp/robot.urdf
```

Meaning:

```text
xacro input.xacro > output.urdf
```

Validate:

```bash
check_urdf /tmp/robot.urdf
```

Expected connected tree:

```text
base_footprint
└── base_link
    ├── front_left_wheel_link
    ├── front_right_wheel_link
    ├── middle_left_wheel_link
    ├── middle_right_wheel_link
    ├── rear_left_wheel_link
    └── rear_right_wheel_link
```

---

# 13. Inspect Generated Links

Run:

```bash
grep -E 'link name=' /tmp/robot.urdf
```

Expected 8 links:

```text
base_footprint
base_link
front_left_wheel_link
front_right_wheel_link
middle_left_wheel_link
middle_right_wheel_link
rear_left_wheel_link
rear_right_wheel_link
```

---

# 14. Inspect Generated Joints

```bash
grep -E 'joint name=' /tmp/robot.urdf
```

Expected:

```text
base_footprint_joint
front_left_wheel_joint
front_right_wheel_joint
middle_left_wheel_joint
middle_right_wheel_joint
rear_left_wheel_joint
rear_right_wheel_joint
```

---

# 15. Build the Package

```bash
cd ~/robotics/reliability_aware_robot/ros2_ws
```

```bash
source /opt/ros/jazzy/setup.bash
```

```bash
colcon build   --packages-select robot_description   --symlink-install
```

`colcon build` builds ROS packages.

`--packages-select robot_description` builds only that package.

`--symlink-install` is convenient during development.

After build:

```bash
source install/setup.bash
```

This makes the newly built workspace visible to the current terminal.

---

# 16. `robot_state_publisher`

The node:

```text
robot_state_publisher
```

takes:

```text
robot description
+
joint states
```

and produces TF transforms.

Conceptually:

```text
URDF/Xacro
    +
/joint_states
    |
    v
robot_state_publisher
    |
    v
/tf
```

---

# 17. `joint_state_publisher_gui`

During early development there are no real encoders.

So:

```text
joint_state_publisher_gui
```

creates temporary joint values.

It publishes:

```text
/joint_states
```

Later, real controller/encoder data replaces it.

---

# 18. RViz vs Gazebo

RViz is for visualization.

RViz shows:

- robot model
- frames
- LiDAR
- map
- path
- odometry

Gazebo is a physics simulator.

Gazebo simulates:

- gravity
- contact
- friction
- motors
- collisions
- sensors

A model may look correct in RViz but still behave badly in Gazebo.

---

# 19. `display.launch.py`

Typical file:

```text
robot_description/launch/display.launch.py
```

Example:

```python
import os

from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    package_share = get_package_share_directory("robot_description")

    xacro_file = os.path.join(
        package_share,
        "urdf",
        "robot.urdf.xacro"
    )

    rviz_config = os.path.join(
        package_share,
        "rviz",
        "robot.rviz"
    )

    robot_description = ParameterValue(
        Command(["xacro ", xacro_file]),
        value_type=str
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {"robot_description": robot_description}
        ]
    )

    joint_state_publisher = Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        name="joint_state_publisher_gui",
        output="screen"
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", rviz_config]
    )

    return LaunchDescription([
        robot_state_publisher,
        joint_state_publisher,
        rviz
    ])
```

## Key lines

```python
import os
```

Loads Python path/file utilities.

```python
from launch import LaunchDescription
```

Imports the ROS launch description type.

```python
from launch_ros.actions import Node
```

Allows the launch file to start ROS nodes.

```python
get_package_share_directory("robot_description")
```

Finds the installed `robot_description` package.

```python
Command(["xacro ", xacro_file])
```

Runs Xacro during launch.

```python
{"robot_description": robot_description}
```

Passes generated URDF to `robot_state_publisher`.

```python
arguments=["-d", rviz_config]
```

Starts RViz using the saved RViz configuration.

---

# 20. Launch RViz

```bash
ros2 launch robot_description display.launch.py
```

Expected:

```text
RViz starts
fixed frame is valid
chassis appears
all six wheels appear
TF tree is connected
```

---

# 21. Important RViz Lesson From Our Debugging

We previously had visible TF frames but no visible chassis.

This means:

```text
TF working ≠ RobotModel rendering working
```

TF and RobotModel are separate displays.

If frames are visible but geometry is not:

- inspect RobotModel
- verify Description Source
- verify `/robot_description`
- verify Visual Enabled
- verify Alpha
- inspect generated URDF

For six wheels plus chassis:

```bash
grep -o "<visual>" /tmp/robot.urdf | wc -l
```

should normally report around:

```text
7
```

---

# 22. 6WD Skid-Steer Kinematics

The robot turns by changing the speed of the left and right wheel groups.

Left side:

```text
FL
ML
RL
```

Right side:

```text
FR
MR
RR
```

For commanded linear velocity `v`, angular velocity `ω`, and effective track width `W`:

```text
v_left  = v - ωW/2
v_right = v + ωW/2
```

Wheel angular velocity:

```text
ω_wheel = v_wheel / r
```

All left wheels receive the left command.

All right wheels receive the right command.

---

# 23. Motion Cases

Straight:

```text
left = +0.2
right = +0.2
```

Turn left:

```text
left = +0.1
right = +0.3
```

Turn right:

```text
left = +0.3
right = +0.1
```

Rotate in place:

```text
left = -0.2
right = +0.2
```

---

# 24. Why Real 6WD Motion Is Not Ideal

A real skid-steer robot experiences:

- lateral tire scrub
- wheel slip
- uneven wheel loading
- terrain deformation
- motor mismatch
- encoder disagreement

Therefore wheel odometry is imperfect.

That imperfection becomes part of the research contribution.

---

# 25. Six Encoder Measurements

Eventually we want:

```text
ω_FL
ω_ML
ω_RL
ω_FR
ω_MR
ω_RR
```

Convert each to linear velocity:

```text
v_i = r × ω_i
```

Then estimate left and right side velocity.

A robust first estimator is:

```text
v_left  = median(v_FL, v_ML, v_RL)
v_right = median(v_FR, v_MR, v_RR)
```

Why median?

Example:

```text
FL = 0.30
ML = 0.31
RL = 0.72
```

If RL is slipping:

```text
average = 0.443
median  = 0.31
```

Median is much more robust.

---

# 26. Planned ROS Topics

| Topic | Type | Purpose |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | robot motion command |
| `/joint_states` | `sensor_msgs/JointState` | wheel joint state |
| `/wheel/odom` | `nav_msgs/Odometry` | wheel odometry |
| `/imu/data` | `sensor_msgs/Imu` | IMU measurements |
| `/scan` | `sensor_msgs/LaserScan` | LiDAR |
| `/gps/fix` | `sensor_msgs/NavSatFix` | GNSS |
| `/odometry/fused` | `nav_msgs/Odometry` | fused localization |
| `/diagnostics` | `diagnostic_msgs/DiagnosticArray` | diagnostics |

Later research topics:

```text
/wheel_health
/sensor_health
/slip_estimate
/reliability
/fault_status
```

---

# 27. Next Package: `robot_simulation`

Create:

```bash
cd ~/robotics/reliability_aware_robot/ros2_ws/src
```

```bash
ros2 pkg create   --build-type ament_python   robot_simulation
```

Then:

```bash
cd robot_simulation
mkdir launch worlds config
```

Purpose:

```text
robot_description = what the robot is
robot_simulation  = how the robot behaves in simulation
```

Keep those responsibilities separate.

---

# 28. Gazebo Development Sequence

Do not immediately add everything.

Use:

```text
Step 1: spawn robot
Step 2: verify gravity
Step 3: verify wheel-ground contact
Step 4: verify stable inertial behavior
Step 5: add six-wheel control
Step 6: command /cmd_vel
Step 7: verify straight motion
Step 8: verify turning
Step 9: verify rotate-in-place
Step 10: publish odometry
```

---

# 29. Sensor Fusion Roadmap

After drive and odometry work:

```text
wheel odometry
      |
      +---- IMU
      |
      +---- GNSS
      |
      v
baseline EKF
      |
      v
/odometry/fused
```

Later:

```text
wheel health
IMU health
LiDAR health
GNSS health
      |
      v
reliability manager
      |
      v
adaptive covariance
      |
      v
reliability-aware EKF
```

---

# 30. Research Logic

A sensor reliability score:

```text
r_i(k) ∈ [0,1]
```

Example:

```text
1.0 = healthy
0.8 = mostly healthy
0.3 = strongly degraded
0.0 = unavailable
```

Adaptive measurement covariance concept:

```text
R_i(k) = R_i0 / max(r_i(k), ε)
```

Meaning:

```text
lower reliability
→ larger covariance
→ EKF trusts measurement less
```

Slip-aware process uncertainty:

```text
Q(k) = Q0 + α s(k)
```

Meaning:

```text
more slip
→ larger motion uncertainty
→ EKF becomes less confident in wheel motion model
```

---

# 31. Planned Experiments

Baselines:

```text
1. wheel odometry only
2. fixed EKF
3. adaptive EKF
4. reliability-aware EKF
5. reliability + slip-aware EKF
```

Fault scenarios:

```text
F0  nominal
F1  GNSS dropout
F2  GNSS degradation
F3  IMU bias
F4  LiDAR degradation
F5  encoder failure
F6  single-wheel slip
F7  left-side slip
F8  right-side slip
F9  multiple-wheel slip
F10 GNSS dropout + wheel slip
F11 encoder failure + IMU degradation
F12 compound degradation
```

Metrics:

```text
RMSE
ATE
RPE
yaw RMSE
maximum error
recovery time
localization availability
CPU usage
RAM usage
update frequency
```

---

# 32. Useful Terminal Commands

Current directory:

```bash
pwd
```

List files:

```bash
ls
```

Detailed list:

```bash
ls -la
```

Tree:

```bash
tree src/robot_description -L 3
```

ROS nodes:

```bash
ros2 node list
```

ROS topics:

```bash
ros2 topic list
```

Inspect a topic:

```bash
ros2 topic info /joint_states
```

Read one message:

```bash
ros2 topic echo /joint_states --once
```

---

# 33. TF Debugging

Example:

```bash
ros2 run tf2_ros tf2_echo   base_link   front_left_wheel_link
```

Expected approximately:

```text
x = +0.085
y = +0.110
z = +0.040
```

Generate frame diagram:

```bash
ros2 run tf2_tools view_frames
```

---

# 34. Common Errors

## Package not found

Usually means the workspace was not sourced.

Run:

```bash
cd ~/robotics/reliability_aware_robot/ros2_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

## Frames visible but robot invisible

Check:

```text
RobotModel
Description Source
Description Topic/File
Visual Enabled
Alpha
```

Also inspect generated URDF.

## Robot falls through ground

Check:

- collision geometry
- spawn height
- Gazebo physics
- model validity

## Robot shakes or explodes

Check:

- mass
- inertia
- overlapping collision geometry
- joint configuration
- controller gains

## Wheel turns wrong way

Check:

```xml
<axis xyz="0 1 0"/>
```

and the command sign convention.

Do not randomly flip axes without understanding the frame.

---

# 35. Git Workflow

Before changes:

```bash
git status
```

After a working change:

```bash
git add ros2_ws/src/robot_description
```

Commit:

```bash
git commit -m "feat(robot_description): add 6WD UGV model"
```

Use meaningful commit messages.

---

# 36. Milestones

```text
M1  6WD URDF + TF + RViz
M2  Gazebo physics
M3  six-wheel control + /cmd_vel
M4  six encoders + robust wheel odometry
M5  IMU + LiDAR + GNSS
M6  baseline EKF
M7  SLAM + Nav2
M8  wheel/sensor health
M9  fault injection
M10 reliability + slip-aware EKF
M11 physical 6WD integration
M12 experiments + paper + release
```

---

# 37. Current Foundation Acceptance Gate

Do not continue to higher layers until these pass:

```text
[ ] chassis geometry defined
[ ] six wheels defined
[ ] six continuous joints defined
[ ] Xacro compiles
[ ] check_urdf passes
[ ] all links visible
[ ] TF connected
[ ] RViz shows chassis
[ ] RViz shows six wheels
[ ] package builds cleanly
[ ] fresh launch works
[ ] Git commit created
```

---

# 38. Daily Working Routine

Use this every time:

```bash
cd ~/robotics/reliability_aware_robot/ros2_ws

source /opt/ros/jazzy/setup.bash

source install/setup.bash

git status
```

Then:

```text
make one change
build
run
verify
debug
document
commit
```

---

# 39. Beginner Checklist — Things You Should Eventually Be Able to Explain

You should understand:

- what ROS 2 is,
- what a node is,
- what a topic is,
- what a message is,
- what a parameter is,
- what URDF is,
- what Xacro adds to URDF,
- what a link is,
- what a joint is,
- why wheels use continuous joints,
- what TF is,
- what `base_link` means,
- what `base_footprint` means,
- why +X is forward,
- why +Y is left,
- why visual and collision geometry differ,
- what RViz does,
- what Gazebo does,
- what `colcon build` does,
- why `source install/setup.bash` is necessary,
- how `/cmd_vel` controls a mobile robot,
- how skid-steer turning works,
- why wheel odometry drifts,
- why six wheel measurements help detect slip,
- why sensor health matters to the EKF.

Do not worry if you cannot answer all of these today. This project is structured so each concept is learned when it becomes necessary.

---

# 40. Final Principle

Do not work like this:

```text
copy code
run code
hope
```

Work like this:

```text
understand requirement
      ↓
understand frames
      ↓
understand data flow
      ↓
write one small component
      ↓
build
      ↓
verify output
      ↓
debug root cause
      ↓
document evidence
      ↓
commit
```

That workflow is more important than memorizing ROS commands.
