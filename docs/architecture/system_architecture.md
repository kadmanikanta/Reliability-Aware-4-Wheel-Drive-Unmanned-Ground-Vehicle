# System Architecture

# System Architecture

## 1. Purpose

This document defines the top-level architecture for P1: Reliability-Aware 4WD Autonomous UGV.

The architecture is structured to keep:

- hardware access,
- state estimation,
- navigation,
- health monitoring,
- fault injection,
- experiment control,

independent where possible.

The baseline autonomy stack must remain operational when research modules are disabled.

---

## 2. System Context

The vehicle is a 4WD skid-steer UGV running ROS 2 Jazzy.

Primary onboard functions:

- velocity control,
- wheel odometry,
- IMU integration,
- LiDAR processing,
- GNSS integration,
- localization,
- SLAM,
- Nav2,
- sensor-health monitoring,
- wheel-slip monitoring,
- fault injection,
- experiment logging.

---

## 3. Layered Architecture

```text
Mission / Navigation
        |
        v
Nav2 / Behavior Tree
        |
        v
Localization / Mapping
        |
        v
Sensor Processing
        |
        v
Hardware Abstraction
        |
        v
Motor / Safety Control
        |
        v
Physical 4WD Platform