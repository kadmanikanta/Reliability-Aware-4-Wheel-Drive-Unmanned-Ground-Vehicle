# Mechanical Foundations


That style looks much more like a real engineering repository.

For `docs/mechanical/mechanical_foundation.md`:

```md
# Mechanical Foundation

## 1. Vehicle Type

- Platform: 4WD skid-steer UGV
- Drive mode: left/right differential speed
- Steering mechanism: skid steering
- Primary operating surface: indoor/outdoor flat or mildly uneven ground

---

## 2. Coordinate Convention

ROS REP-103:

- +X: forward
- +Y: left
- +Z: up

Primary body frame:

`base_link`

Ground-projected frame:

`base_footprint`

---

## 3. Initial Geometry

| Parameter | Initial Value | Status |
|---|---:|---|
| Chassis length | 0.40 m | provisional |
| Chassis width | 0.28 m | provisional |
| Chassis height | 0.10 m | provisional |
| Wheel radius | 0.065 m | measure physically |
| Wheel width | 0.035 m | measure physically |
| Front wheel x | +0.14 m | provisional |
| Rear wheel x | -0.14 m | provisional |
| Left wheel y | +0.16 m | provisional |
| Right wheel y | -0.16 m | provisional |

---

## 4. Parameters Requiring Physical Measurement

Before physical odometry validation, measure:

- loaded wheel radius,
- wheelbase,
- track width,
- total mass,
- approximate center of mass,
- ground clearance,
- IMU mounting position,
- LiDAR mounting position,
- GNSS antenna position.

---

## 5. Engineering Note

Skid-steer vehicles experience lateral scrubbing during turning. Therefore, wheel odometry is expected to accumulate model error under:

- tight turns,
- low-friction surfaces,
- uneven terrain,
- asymmetric wheel loading.

This is treated as an explicit localization uncertainty source rather than assuming ideal differential-drive motion.