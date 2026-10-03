# Reliability-Aware 4-Wheel-Drive Unmanned Ground Vehicle

A ROS 2-based autonomous 4-wheel-drive skid-steer UGV designed for **reliable perception, sensor fusion, state estimation, navigation, and fault-aware autonomous operation**.

The project follows a **simulation-first and hardware-ready** approach, with Gazebo used for initial development and a Raspberry Pi 5 + ESP32-based platform targeted for physical deployment.

---

## About The Project

Autonomous mobile robots depend on multiple sensors and software components to understand their environment, estimate their state, and navigate safely.

In real-world conditions, sensors can experience:

* Noise
* Dropouts
* Delays
* Bias
* Stale measurements
* Communication failures
* Wheel slip
* Encoder errors

This project focuses on developing an autonomous UGV that can **monitor the reliability of its sensing and estimation pipeline and respond to degraded conditions**.

The robot combines:

**4WD skid-steer drive + wheel encoders + IMU + LiDAR + camera + GPS + sensor fusion + SLAM + Nav2 + reliability monitoring**

---

# Project Workflow

                                
                                                    ENVIRONMENT
                                                        │
                                        ┌────────────────┼────────────────┐
                                        │                │                │
                                    LiDAR            Camera            GPS
                                        │                │                │
                                        └────────────────┼────────────────┘
                                                        │
                                                Sensor Processing
                                                        │
                                        ┌────────────────┼────────────────┐
                                        │                │                │
                                    IMU        Wheel Encoders         GNSS
                                        │                │                │
                                        └────────────────┼────────────────┘
                                                        │
                                                State Estimation
                                                        │
                                                        ▼
                                                    Robot Pose
                                                        │
                                            ┌──────────┴──────────┐
                                            │                     │
                                            SLAM                  Nav2
                                            │                     │
                                            └──────────┬──────────┘
                                                        │
                                                    cmd_vel
                                                        │
                                                4WD Drive Control
                                                        │
                                                Motor Controller
                                                        │
                                                    Motors
                                                        │
                                                    4WD UGV
                                                        │
                                                Encoder Feedback
                                                        │
                                                        └──────────────►
                                

A reliability-management layer operates across the sensing, estimation, and navigation pipeline.

---

# Key Features

* 4-wheel-drive skid-steer robot model
* Wheel-encoder-based odometry
* ROS 2 robot description using URDF/Xacro
* TF2 coordinate-frame architecture
* LiDAR-based perception
* IMU integration
* GPS/GNSS integration
* Multi-sensor state estimation
* EKF-based localization
* SLAM
* Autonomous navigation using Nav2
* Sensor-health monitoring
* Fault injection
* Degraded-operation handling
* Simulation-to-real architecture
* Raspberry Pi 5 deployment target
* ESP32-based low-level motor/encoder interface
* Reproducible robotics experiments

---

# Hardware

## Computing

* Raspberry Pi 5
* ESP32

## Drive System

* 4WD robotic chassis
* 4 × geared DC motors
* Encoder-equipped motors
* TB6612FNG dual H-bridge motor driver

## Sensors

* Raspberry Pi Camera Module V2
* MPU-6050 IMU
* GPS module
* LiDAR

The final motor, battery, encoder, and driver configuration will be selected according to the verified electrical and mechanical specifications of the physical components.

---

# Software Stack

| Category            | Technology               |
| ------------------- | ------------------------ |
| Operating System    | Ubuntu 24.04 LTS         |
| Robotics Middleware | ROS 2 Jazzy              |
| Simulation          | Gazebo                   |
| Visualization       | RViz2                    |
| Robot Modeling      | URDF / Xacro             |
| Coordinate Frames   | TF2                      |
| Navigation          | Nav2                     |
| SLAM                | SLAM Toolbox             |
| State Estimation    | EKF / robot_localization |
| Programming         | Python, C++              |
| Build System        | colcon, CMake            |
| Version Control     | Git, GitHub              |
| Testing             | pytest                   |

---

# Robot Configuration

The platform uses a **4WD skid-steer configuration**.

```text
              FRONT

        FL                 FR
         O=================O
         │                 │
         │     CHASSIS     │
         │                 │
         O=================O
        RL                 RR

               REAR
```

Where:

* `FL` — Front Left
* `FR` — Front Right
* `RL` — Rear Left
* `RR` — Rear Right

The left wheels and right wheels are controlled as two velocity groups.

For the idealized skid-steer model:

```text
vL = v - (ωW / 2)

vR = v + (ωW / 2)
```

where:

* `v` = robot linear velocity
* `ω` = robot angular velocity
* `W` = effective track width

The actual robot will require calibration because skid-steer vehicles experience wheel slip and other non-ideal effects.

---

# ROS 2 Architecture

The high-level architecture is organized into independent ROS 2 components.

                                                
                                                robot_description
                                                        │
                                                        ▼
                                                robot_bringup
                                                        │
                                                        ├───────────────┐
                                                        ▼               ▼
                                                sensor_drivers    robot_controller
                                                        │               │
                                                        │               ▼
                                                        │          Wheel Odometry
                                                        │               │
                                                        └───────┬───────┘
                                                                ▼
                                                    robot_state_estimation
                                                                │
                                                                ▼
                                                            SLAM
                                                                │
                                                                ▼
                                                            Nav2
                                                                │
                                                                ▼
                                                            cmd_vel
                                                                │
                                                                ▼
                                                    4WD Drive Controller
                                                

Reliability monitoring interacts with the relevant sensor, estimation, and control components.

---

# Reliability Monitoring

The central engineering component of the project is the reliability-management layer.

The system monitors properties such as:

### Sensor Frequency

Whether sensor messages are arriving at the expected rate.

### Timestamp Freshness

Whether measurements are sufficiently recent for state estimation and control.

### Latency

The delay between measurement generation and processing.

### Measurement Validity

Detection of invalid numerical values and malformed measurements.

### Covariance

Monitoring reported uncertainty from sensors and estimators.

### Noise

Detection of abnormal increases in measurement variation.

### Measurement Consistency

Comparison between different sensor sources and the estimated robot state.

### Dropout

Detection of missing or unavailable sensor measurements.

---

# Fault Injection

The system will support controlled fault injection for reliability experiments.

Planned fault conditions include:

```text
Sensor Dropout
      │
      ├── LiDAR
      ├── GPS
      ├── IMU
      └── Camera

Measurement Degradation
      │
      ├── Noise
      ├── Bias
      ├── Delay
      └── Stale Data

Drive-System Faults
      │
      ├── Encoder Failure
      ├── Wheel-Speed Mismatch
      └── Reduced Actuator Response
```

This allows the autonomous system to be evaluated under both normal and degraded conditions.

---

# Simulation First

Development starts in simulation before physical deployment.

                                                
                                                            Gazebo
                                                                │
                                                                ▼
                                                            Simulated Robot
                                                                │
                                                                ▼
                                                            ROS 2
                                                                │
                                                    ┌─────────┴─────────┐
                                                    │                   │
                                                Localization          Navigation
                                                    │                   │
                                                    └─────────┬─────────┘
                                                                │
                                                                ▼
                                                        Reliability
                                                            Testing
                                                                │
                                                                ▼
                                                        Physical Robot


# Getting Started

## 1. Clone the repository

```bash
git clone https://github.com/kadmanikanta/Reliability-Aware-4-Wheel-Drive-Unmanned-Ground-Vehicle.git
```

```bash
cd Reliability-Aware-4-Wheel-Drive-Unmanned-Ground-Vehicle
```

## 2. Start ROS 2

```bash
source /opt/ros/jazzy/setup.bash
```

## 3. Build the ROS 2 workspace

```bash
cd ros2_ws
colcon build
```

## 4. Source the workspace

```bash
source install/setup.bash
```

> Individual launch commands will be added as the corresponding ROS 2 subsystems are implemented.

---

# Development Approach

The project is developed as a sequence of independently testable robotics subsystems.

                                                
                                                Robot Model
                                                    ↓
                                                Motion
                                                    ↓
                                                Odometry
                                                    ↓
                                                Sensors
                                                    ↓
                                                State Estimation
                                                    ↓
                                                SLAM
                                                    ↓
                                                Navigation
                                                    ↓
                                                Reliability
                                                    ↓
                                                Fault Injection
                                                    ↓
                                                Physical Integration
                                                

Each subsystem is intended to have:

* defined ROS interfaces
* configuration files
* reproducible tests
* measurable outputs
* documented assumptions

---

# Experimental Evaluation

The final system will be evaluated under different operating conditions.

### Normal Operation

All required sensors and actuators operate normally.

### Sensor Degradation

Individual sensors are subjected to controlled degradation.

### Multiple Faults

Multiple sensing or motion faults are introduced simultaneously.

### Recovery

The system's ability to continue operating, adapt, or transition to a safe state is evaluated.

Planned metrics include:

* localization error
* trajectory error
* navigation success
* goal error
* collision count
* fault-detection latency
* recovery time
* CPU utilization
* memory utilization
* system latency

---

# Research Reference

The project is motivated by recent research in resilient localization and multi-sensor fusion.

Primary reference:

**Resilient localization for mobile robots using a multi-sensor fusion and hybrid learning-filtering framework — Scientific Reports, 2026.**

The project uses this research direction as a foundation while focusing on a broader 4WD UGV architecture involving:

* skid-steer motion
* wheel odometry
* multi-sensor state estimation
* SLAM
* autonomous navigation
* sensor-health monitoring
* actuator/motion reliability
* fault injection
* recovery behavior
* simulation-to-real deployment

The final research contribution will be determined from the implemented system and experimental results.

---

# Future Work

* Complete 4WD URDF/Xacro model
* Add simulated wheel encoders
* Implement wheel odometry
* Integrate IMU and GPS
* Integrate LiDAR
* Implement EKF state estimation
* Implement SLAM
* Configure Nav2
* Implement reliability monitoring
* Implement fault-injection framework
* Benchmark degraded conditions
* Integrate Raspberry Pi 5
* Integrate ESP32 motor/encoder controller
* Validate simulation-to-real transfer

---

# License

This project is intended for research, educational, and engineering development.

See [LICENSE](LICENSE) for details.
