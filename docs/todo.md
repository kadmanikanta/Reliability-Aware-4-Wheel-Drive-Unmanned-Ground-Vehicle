P1
RELIABILITY-AWARE 4WD AUTONOMOUS UGV
Engineering Project Foundation, System Architecture & Plan of Action

Industry-Oriented ROS 2 / Autonomous Systems Project

Document Item	Value
Project	P1 - Reliability-Aware 4WD Autonomous UGV
Primary Goal	Production-style autonomous mobile robot platform + Q2 journal-ready research baseline
Target Platform	4WD skid-steer UGV, Raspberry Pi 5, LiDAR, IMU, GNSS, wheel encoders
Primary Software	Ubuntu + ROS 2 Jazzy + Gazebo + RViz + Nav2 + SLAM Toolbox
Schedule	03 Oct 2026 - 07 Nov 2026
Document Owner	Project Engineer
Version	1.0
Status	Baseline / Controlled

Purpose: establish a professional engineering baseline before implementation so that mechanical, electrical, software, test, research, and delivery work remain traceable.
 
1. Document Control
Version	Date	Owner	Change Summary	Approval State
0.1	03 Oct 2026	Project Engineer	Initial skeleton	Draft
1.0	03 Oct 2026	Project Engineer	Mechanical, software, architecture, POA, quality and test baseline	Controlled Baseline

1.1 Document Set
ID	Document / Artifact	Purpose	Owner	Status
DOC-001	Engineering Project Foundation	Master engineering baseline	Project Engineer	This document
DOC-002	Mechanical Foundation & CAD Record	Dimensions, CoM, wheelbase, track, mounting, drawings	Mechanical	To produce
DOC-003	Electrical / Wiring Design	Power tree, interfaces, connectors, pinout	Electrical	To produce
DOC-004	Software Architecture Description	ROS 2 components, interfaces, runtime structure	Software	Contained here / extract later
DOC-005	Interface Control Document (ICD)	Topics, messages, frames, rates, ownership	Systems	Contained here / extract later
DOC-006	Verification & Validation Plan	Test cases and acceptance criteria	QA	Contained here / expand later
DOC-007	Experiment & Research Protocol	Baselines, faults, repetitions, metrics	Research	To finalize after stable platform
DOC-008	Operations / Bring-up Runbook	One-command setup, launch, diagnose, shutdown	DevOps	To produce during implementation

1.2 Engineering Governance
•	Requirements precede implementation. Each major feature must have a requirement ID, owner, acceptance test, and evidence.
•	Interfaces are versioned. Nodes communicate through defined ROS 2 messages, TF frames, services/actions, and parameters rather than hidden coupling.
•	Simulation is used for development and fault injection; physical validation is required for claims about real robot behavior.
•	Every meaningful change is committed to Git with a focused message and is build-tested before merge.
•	No research feature is allowed to destabilize the baseline autonomy stack; experimental logic is isolated behind clear interfaces.
2. Project Charter
2.1 Mission
Build an industry-style 4WD skid-steer autonomous ground robot that can localize, map, navigate, detect sensor degradation, tolerate wheel slip, and continue operation in controlled degraded modes. The same platform shall support a focused Q2-journal research contribution on adaptive reliability- and slip-aware localization.
2.2 Business / Portfolio Objective
•	Demonstrate end-to-end autonomous systems engineering rather than an isolated algorithm demo.
•	Show competence in ROS 2, Linux, C++/Python, TF, URDF/Xacro, sensor integration, state estimation, SLAM, Nav2, diagnostics, testing, Git and deployment.
•	Produce a physical flagship project suitable for Bengaluru/India robotics, autonomous systems, perception, embedded robotics and edge-AI interviews.
•	Generate reusable engineering evidence: code, architecture, test results, logs, demo video, benchmark tables and research manuscript artifacts.
2.3 Scope
In Scope	Out of Scope for Nov 7
4WD skid-steer physical robot and Gazebo digital twin	Custom PCB
LiDAR, IMU, GNSS, wheel encoders	Automotive-grade functional safety certification
Wheel odometry + EKF + SLAM + Nav2	Large-scale deep learning localization
Sensor-health diagnostics and fault injection	Full outdoor RTK benchmark unless hardware is available
Slip indicator and adaptive process uncertainty	Multi-robot coordination (handled in P5)
Real-time logs, rosbag, metrics, README, demo	Production manufacturing design

2.4 Success Criteria
Gate	Acceptance Criteria
G0 - Build	All selected ROS 2 packages build without errors from a clean workspace.
G1 - Robot Model	4WD robot visible in RViz/Gazebo; TF tree valid; no orphan frames.
G2 - Mobility	/cmd_vel produces predictable forward, reverse, left and right skid-steer motion.
G3 - Sensors	IMU, LiDAR, GNSS and wheel odometry publish at expected rates with timestamps and frames.
G4 - Localization	Fused odometry remains stable under nominal operation and improves on wheel-only baseline.
G5 - Autonomy	Robot maps/localizes and completes at least one Nav2 mission without manual steering.
G6 - Reliability	Injected sensor degradation changes health state and estimator weighting / mode as designed.
G7 - Portfolio	GitHub, architecture diagram, setup guide, demo video, benchmarks and limitations are complete.
G8 - Research	Baseline and proposed-method experiment protocol is reproducible and data is logged.

3. Mechanical Foundation
Mechanical geometry is a software dependency. Wheel radius, wheelbase, track width, sensor extrinsics and mass distribution directly affect odometry, TF, collision geometry, Gazebo physics, controller tuning and state estimation. These values must therefore be controlled engineering parameters, not informal constants scattered through code.
3.1 Baseline Vehicle Model
Parameter	Symbol / Name	Initial Value	Status / Action
Drive type	drive_model	4WD skid-steer	Frozen
Chassis length	L_body	0.40 m	Initial; verify physical chassis
Chassis width	W_body	0.28 m	Initial; verify physical chassis
Chassis height	H_body	0.10 m	Initial
Wheel radius	r_w	0.065 m	Must measure loaded radius
Wheel width	w_w	0.035 m	Initial
Front/rear axle x	±x_w	±0.14 m	Verify wheelbase
Left/right wheel y	±y_w	±0.16 m	Verify track
Base mass	m	TBD kg	Measure after electronics mounted
Centre of mass	CoM	TBD	Estimate then refine
Ground clearance	h_gc	TBD	Measure physical platform

3.2 Coordinate System
REP-103 convention
+X : forward
+Y : left
+Z : up

Primary frames
base_footprint : projection of robot base on ground plane
base_link      : body reference
wheel frames   : one frame per wheel
sensor frames  : rigidly attached to base_link
3.3 Mechanical Interface Rules
•	All sensor mounting positions are measured relative to base_link and stored once in Xacro/parameter configuration.
•	Sensor brackets must resist vibration; avoid flexible mounts for IMU and LiDAR.
•	IMU axes must be documented and aligned or transformed into the robot frame.
•	LiDAR must have an unobstructed scan plane and known mounting height.
•	GNSS antenna should be positioned away from motors, high-current wiring and major conductive obstructions where practical.
•	Encoder measurements must be tied to actual wheel rotation; gear ratio and counts-per-revolution must be documented.
3.4 Mechanical Deliverables
Artifact	Definition of Done
Dimension sheet	Measured wheel radius, wheelbase, track, chassis envelope, ground clearance
Sensor mounting sheet	x/y/z and roll/pitch/yaw of each sensor wrt base_link
Mass sheet	Robot mass and approximate CoM
CAD/assembly	At minimum a simplified model consistent with URDF
Photos	Top, side, front, sensor mounting and wiring views

4. Electrical & Hardware Foundation
4.1 Functional Hardware Blocks
Subsystem	Role	Primary Interface	Critical Engineering Concern
Raspberry Pi 5	High-level autonomy computer	USB/UART/I2C/SPI/Ethernet	Power integrity, thermal limits, CPU load
Motor controller / MCU	Real-time motor/encoder loop	UART/CAN/USB	Watchdog and command timeout
TB6612FNG	Motor drive stage	PWM + direction	Current capability vs motor stall current
Wheel encoders	Wheel speed / odometry	GPIO / MCU	Counts/rev, missed pulses, direction
IMU	Angular velocity and acceleration	I2C/SPI	Bias, vibration, axes, timestamp
2D LiDAR	Scan matching / mapping / obstacle sensing	USB/UART/Ethernet	Frame rate, scan plane, sunlight/occlusion
GNSS	Absolute position aid	UART/USB	Update rate, indoor denial, multipath
Battery / regulators	Power source	DC	Brownout, noise, protection, grounding

4.2 Electrical Safety / Reliability Rules
•	Separate motor power and compute power regulation where practical; share a deliberate common ground.
•	Define a hardware or MCU-level command timeout so loss of ROS commands cannot leave motors running.
•	Log undervoltage/brownout symptoms and current-limit events.
•	Use keyed/labelled connectors for repeated teardown and testing.
•	Document every signal pin, voltage level and connector in the wiring document.
5. Software Engineering Framework
The project follows an iterative V-model style development process: system requirements are decomposed into subsystem requirements and components; every implementation level has a corresponding verification level. Short Agile-style sprints are used for execution, but architecture, interfaces and acceptance tests remain controlled.
5.1 Lifecycle
SYSTEM NEED
   v
SYSTEM REQUIREMENTS
   v
ARCHITECTURE
   v
COMPONENT / NODE DESIGN
   v
IMPLEMENTATION
   v
UNIT TEST
   v
INTEGRATION TEST
   v
SYSTEM TEST
   v
PHYSICAL VALIDATION
   v
RELEASE / PORTFOLIO / RESEARCH EVIDENCE
5.2 Sprint Rule
•	Understand only the theory required for the next implementation.
•	Implement the smallest testable slice.
•	Run and inspect real outputs/topics/logs.
•	Inject one failure where meaningful.
•	Fix root cause, not symptoms.
•	Add automated or repeatable verification.
•	Commit and document before moving to the next slice.
5.3 Definition of Ready
•	Requirement and acceptance criteria are known.
•	Input/output interfaces are defined.
•	Dependencies are available.
•	Test method is known.
5.4 Definition of Done
•	Code builds from a clean workspace.
•	Feature executes using documented command/launch file.
•	Expected ROS interfaces are observable.
•	No unexplained warnings/errors remain in the critical path.
•	Acceptance test is passed and evidence is stored.
•	README/engineering notes are updated.
•	Focused Git commit created.
6. System Architecture
6.1 Layered Architecture
+------------------------------------------------------+
| Mission / Navigation                                 |
| Nav2 • Behavior Trees • Recovery • Goal Management   |
+------------------------------------------------------┤
| Localization / Mapping                               |
| SLAM Toolbox • EKF • Reliability/Slip Adaptation     |
+------------------------------------------------------┤
| Perception / Sensor Processing                       |
| LiDAR scan • IMU • GNSS • Wheel odometry             |
+------------------------------------------------------┤
| Hardware Abstraction                                 |
| Sensor drivers • encoder interface • motor interface |
+------------------------------------------------------┤
| Real-Time Motion / Safety                            |
| MCU/PWM • PID • watchdog • emergency stop            |
+------------------------------------------------------┤
| Physical Platform                                    |
| 4WD chassis • motors • wheels • sensors • power      |
+------------------------------------------------------+
6.2 ROS 2 Package Architecture
ros2_ws/src/
+-- robot_description/      # Xacro, meshes, RViz, robot geometry
+-- robot_bringup/          # top-level launches and operating profiles
+-- motor_driver/           # cmd_vel / low-level drive interface
+-- sensor_drivers/         # IMU, GNSS, LiDAR, encoder interfaces
+-- wheel_odometry/         # skid-steer odometry + slip indicators
+-- localization/           # baseline EKF + adaptive/reliability estimator
+-- sensor_health/          # freshness, residuals, quality, diagnostics
+-- fault_injection/        # dropout, bias, noise, delay, slip test tools
+-- navigation/             # Nav2 configuration and launch
+-- experiment_manager/     # scenario, rosbag, metadata, run IDs
+-- evaluation/             # RMSE, ATE, RPE, plots, statistics
6.3 Runtime Data Flow
ENCODERS -------> wheel_odometry ---------------+
IMU --------------> imu_driver --------------------┤
GNSS -------------> gnss_driver -------------------┤
LiDAR ------------> lidar_driver / scan matching --┤
                                                   v
                                           sensor_health
                                                   |
                                      reliability / quality
                                                   |
                                      +------------+------------+
                                      v                         v
                                adaptive R                 slip-aware Q
                                      +------------+------------+
                                                   v
                                              localization
                                                   |
                                           /odometry/fused
                                                   |
                                +------------------+-------------+
                                v                                v
                            SLAM / AMCL                         Nav2
                                                                  |
                                                              /cmd_vel
                                                                  |
                                                           motor_driver
6.4 Frame Architecture
map
+-- odom
    +-- base_footprint
        +-- base_link
            +-- front_left_wheel_link
            +-- front_right_wheel_link
            +-- rear_left_wheel_link
            +-- rear_right_wheel_link
            +-- imu_link
            +-- lidar_link
            +-- gnss_link
            +-- camera_link (future / optional)
7. System Requirements Baseline
ID	Requirement	Verification
SYS-001	The system shall support a 4WD skid-steer mobile base.	Inspection + drive test
SYS-002	The system shall expose a valid ROS 2 TF tree using REP-103 coordinate conventions.	TF graph + tf2_echo
SYS-003	The system shall accept velocity commands through /cmd_vel or a documented equivalent.	Topic command test
SYS-004	The system shall publish wheel odometry with timestamp, covariance and frame IDs.	Topic inspection + path test
SYS-005	The system shall publish IMU, LiDAR and GNSS data with documented frame IDs and rates.	ros2 topic hz / echo
SYS-006	The system shall provide fused localization from multiple sensors.	Trajectory comparison
SYS-007	The system shall support SLAM and autonomous Nav2 goal execution.	Mission test
SYS-008	The system shall detect stale or degraded selected sensor streams.	Fault injection
SYS-009	The system shall expose diagnostic / health state for localization-relevant sensors.	Diagnostics topic
SYS-010	The localization stack shall change uncertainty/weighting when configured degradation is detected.	Fault scenario log
SYS-011	The platform shall support controlled wheel-slip experiments.	Scenario test
SYS-012	All experiments shall be reproducibly logged with run ID and configuration.	rosbag + metadata

7.1 Non-Functional Requirements
ID	Requirement
NFR-001	Software shall be modular and parameterized; hardware-specific constants shall not be hard-coded across multiple nodes.
NFR-002	Critical node failures shall produce explicit logs/diagnostics rather than silent failure.
NFR-003	The baseline localization/navigation stack shall remain usable when research features are disabled.
NFR-004	Repository shall include reproducible setup, launch and validation instructions.
NFR-005	Experimental code shall record versions, parameters and scenario metadata.
NFR-006	Real-time performance indicators shall include update rate, latency/CPU and missed/stale messages where feasible.

8. Interface Control Baseline
8.1 Core Topics
Interface	Type	Producer	Consumer	Target Rate	Notes
/cmd_vel	geometry_msgs/Twist	Nav2 / teleop	motor_driver	10-20 Hz	Command timeout required
/joint_states	sensor_msgs/JointState	encoder/driver	robot_state_publisher	20-50 Hz	Wheel positions/velocities
/wheel/odom	nav_msgs/Odometry	wheel_odometry	localization	20-50 Hz	Covariance required
/imu/data	sensor_msgs/Imu	imu_driver	localization	50-100 Hz	Axes and covariance documented
/scan	sensor_msgs/LaserScan	lidar_driver	SLAM/Nav2	5-15 Hz	lidar_link
/gps/fix	sensor_msgs/NavSatFix	gnss_driver	GNSS transform/localization	1-10 Hz	May be unavailable indoors
/odometry/fused	nav_msgs/Odometry	localization	Nav2 / evaluation	20-50 Hz	Main local state estimate
/diagnostics	diagnostic_msgs/DiagnosticArray	health nodes	dashboard/operator	1-10 Hz	Health and fault states

8.2 Interface Design Rules
•	Every message shall have a meaningful timestamp.
•	Every spatial message shall use an explicit, documented frame_id.
•	Sensor rates and timeout thresholds shall be parameters, not magic constants.
•	Research modules shall consume standard messages and publish standard or clearly documented custom messages.
•	Topic names shall be stable; remapping is preferred to source-code changes.
9. Software Quality & Repository Standards
9.1 Language Allocation
Use	Preferred Language	Reason
High-rate control / performance-critical ROS nodes	C++	Determinism, performance, common robotics industry practice
Experiment automation / analysis / rapid integration	Python	Fast iteration and tooling ecosystem
Configuration	YAML	Human-readable operational parameters
Robot model	Xacro/XML	ROS-native modular description
Build	CMake / setuptools	ROS 2 package conventions

9.2 Coding Rules
•	One responsibility per node; avoid monolithic 'god nodes'.
•	Configuration belongs in parameters/YAML, not duplicated constants.
•	Use explicit logging levels and actionable error messages.
•	Validate inputs and timestamps; reject stale data deliberately.
•	Use names that reflect physical meaning and units.
•	Avoid direct hardware assumptions in algorithm packages.
•	Prefer dependency injection / interfaces where hardware and simulation must share algorithms.
9.3 Git Workflow
main
 +-- stable, demonstrable integration baseline

feature/<short-name>
fix/<short-name>
docs/<short-name>
experiment/<short-name>

Commit examples
feat(robot_description): add modular 4WD Xacro model
feat(localization): add wheel odometry covariance handling
fix(tf): correct lidar frame orientation
test(faults): add GNSS dropout integration scenario
docs(bringup): add clean-start validation commands
9.4 Pull Request / Review Checklist
•	Build passes from clean workspace.
•	No unrelated files changed.
•	ROS interfaces documented if changed.
•	Launch/config defaults are safe.
•	At least one validation command or test is provided.
•	Logs do not contain unexplained critical warnings.
•	README or engineering note updated where needed.
10. Verification & Validation Strategy
10.1 Test Pyramid
            PHYSICAL SYSTEM TEST
          --------------------------
             INTEGRATION TESTS
        ------------------------------
          NODE / COMPONENT TESTS
     -----------------------------------
             STATIC CHECKS
   build • lint • xacro • URDF • configs
10.2 Engineering Gates
Milestone	Verification Evidence
M1 Robot description	xacro parse, check_urdf, RViz screenshot, TF graph
M2 Motion simulation	Gazebo run, /cmd_vel test, turning radius / direction evidence
M3 Wheel odometry	Straight/turn trajectories, rate, frame/covariance check
M4 Sensor bring-up	topic list, rates, static transforms, rosbag sample
M5 Baseline EKF	fused trajectory, covariance behavior, baseline metrics
M6 SLAM/Nav2	map, autonomous goal completion, recovery test
M7 Health/faults	fault injection log, diagnostics state transition
M8 Reliability/slip	fixed vs adaptive estimator comparison
M9 Physical integration	field/indoor run video, logs, issue list
M10 Release	README, architecture, metrics, demo, tagged release

10.3 Fault Scenarios
ID	Scenario	Expected System Behavior
F0	Nominal	All health states normal; baseline localization/navigation
F1	GNSS dropout	Stale/failure detected; GNSS update disabled/downweighted
F2	GNSS degraded/noisy	Health decreases; covariance/weight adapts
F3	LiDAR partial obstruction	Quality degradation detected; estimator remains bounded if alternatives available
F4	IMU bias/noise	Innovation/health metric changes; uncertainty increases or sensor is restricted
F5	Encoder dropout	Wheel source marked stale; estimator continues using remaining sensors
F6	Wheel slip	Slip indicator increases; wheel/process trust decreases
F7	GNSS + wheel slip	Compound degraded mode; navigation remains conservative or pauses if confidence insufficient

11. Research Track (Q2 Journal)
11.1 Frozen Working Topic
Adaptive Reliability- and Slip-Aware Multi-Sensor Localization for a 4WD Skid-Steer Unmanned Ground Vehicle
11.2 Engineering-to-Research Separation
Production Baseline	Research Extension
Stable wheel odometry + fixed covariance EKF	Online sensor-health / reliability scoring
Standard process/measurement covariance	Reliability-adaptive measurement covariance
Nominal skid-steer model	Slip-aware process uncertainty
Normal navigation	Controlled degraded sensor/wheel scenarios
Standard logs	Repeated runs, metrics, statistics and ablation

11.3 Baseline Comparison Plan
1.	Wheel odometry only.
2.	Fixed-covariance EKF.
3.	Innovation-based adaptive EKF.
4.	Reliability-aware EKF.
5.	Reliability + slip-aware EKF (proposed full method).
11.4 Core Metrics
•	Position RMSE.
•	Absolute Trajectory Error (ATE).
•	Relative Pose Error (RPE).
•	Yaw RMSE.
•	Maximum localization error.
•	Localization availability / continuity.
•	Recovery time after fault.
•	CPU, memory, update rate and runtime latency where feasible.
12. Risk Register
Risk	Probability	Impact	Mitigation
ROS/Gazebo integration consumes schedule	Medium	High	Freeze interfaces; use minimal plugins; validate one layer at a time
Physical sensor unavailable / delayed	Medium	High	Keep simulation source-compatible; use mock/replay data
Wheel encoders not available	Medium	High	Add encoders early; if delayed, simulate encoder path but do not claim physical wheel-odometry results
TB6612FNG insufficient for motor current	Medium	High	Verify motor stall current before physical drive tests
TF/frame errors block SLAM/Nav2	High	High	Treat TF as an explicit milestone with graph validation
Journal scope grows	High	Medium	Freeze four contributions; no extra ML unless baseline proves insufficient
Five-project deadline causes context switching	High	High	P1 gets depth; P2-P5 use scoped demonstrators and shared engineering patterns
No independent ground truth	Medium	Medium	Use calibrated overhead AprilTag/ArUco system for indoor experiments if RTK unavailable

13. Plan of Action (03 Oct - 07 Nov 2026)
P1 is the flagship and receives the most depth. The schedule uses hard engineering gates: no advanced localization or reliability work begins while the robot model, TF, motion and sensor interfaces are unstable.
Date Window	Engineering Goal	Primary Output	Gate
03-05 Oct	Project foundation + robot description	Xacro, TF, RViz, document baseline	M1
06-08 Oct	Gazebo 4WD mobility	Drive model, /cmd_vel, physics	M2
09-10 Oct	Encoder/wheel odometry	/wheel/odom, covariance, tests	M3
11-12 Oct	IMU + LiDAR + GNSS interfaces	Topics, frames, rates, rosbag	M4
13-14 Oct	Baseline localization	Fixed EKF + plots	M5
15-16 Oct	SLAM + Nav2	Autonomous mapping/goal run	M6
17-18 Oct	Fault-injection framework	Dropout/noise/bias/slip scenarios	M7
19-20 Oct	Sensor health	Freshness/residual/quality diagnostics	M7
21-22 Oct	Reliability + slip-aware fusion	Adaptive R/Q, ablation logs	M8
23-25 Oct	Physical integration	Pi/sensors/motors, first robot run	M9
26-28 Oct	Physical validation + fixes	Repeatable autonomy run	M9
29 Oct-01 Nov	Research experiments	Baseline/proposed result set	Research
02-03 Nov	Metrics + plots + journal skeleton	Tables/figures/draft methods	Research
04-05 Nov	Portfolio hardening	README, diagrams, launch/runbook	M10
06 Nov	Demo capture	Video + screenshots + benchmark summary	M10
07 Nov	Release	GitHub tag + portfolio-ready package	Release

13.1 80/20 Delivery Priorities
Must Have (80% value)	Defer Unless Time Remains
Correct TF and robot model	Detailed cosmetic CAD
Working /cmd_vel drive	Advanced suspension/contact model
Wheel odometry + IMU + LiDAR + GNSS	Camera localization branch
Fixed EKF baseline	Deep neural confidence estimator
SLAM + Nav2 mission	Custom global/local planner
Fault injection + diagnostics	Complex dashboard UI
Adaptive reliability/slip behavior	Protection-level integrity theory
Reproducible GitHub + demo + metrics	Polished product UI

14. Engineering Operating Procedure
14.1 Daily Work Loop
1. Pull / inspect git status
2. Source ROS environment
3. Run clean or targeted build
4. Run current smoke test
5. Implement ONE scoped requirement
6. Run node/component validation
7. Run integration validation
8. Inspect logs / topics / TF
9. Update notes / README
10. Commit with focused message
14.2 Debugging Order
When something does not work:

1. Is the process/node running?
2. Is the expected interface/topic present?
3. Is data actually flowing and at the right rate?
4. Are timestamps valid?
5. Are frame IDs correct?
6. Does TF connect producer and consumer?
7. Are parameters/config files loaded?
8. Is the input physically/plausibly correct?
9. Reproduce with the smallest isolated test.
10. Change one variable at a time.
14.3 Evidence to Save
•	Git commit hash.
•	Launch command and parameter file.
•	rosbag run ID.
•	RViz/Gazebo screenshot where useful.
•	Terminal log for failures/fixes.
•	Metric CSV/plot.
•	Short engineering note: problem, root cause, fix, verification.
15. Portfolio & Interview Mapping
What Recruiter Sees	Engineering Evidence
ROS 2 competence	Packages, launch, topics, services/actions, parameters, diagnostics
Robot modeling	URDF/Xacro, TF, inertials, collision geometry
Autonomy	SLAM Toolbox + Nav2 + behavior/recovery
State estimation	Wheel odometry, EKF, covariance, sensor quality
Systems debugging	Fault injection, logs, rosbag, root-cause notes
Hardware integration	Pi, motors, encoders, IMU, LiDAR, GNSS, watchdog
Software quality	Git history, tests, CI-ready structure, docs
Research rigor	Baselines, ablation, repeated trials, metrics and limitations

Appendix A. Initial Repository Target
reliability_aware_robot/
+-- docs/
|   +-- architecture/
|   +-- mechanical/
|   +-- electrical/
|   +-- test/
|   +-- research/
+-- ros2_ws/
|   +-- src/
|       +-- robot_description/
|       +-- robot_bringup/
|       +-- motor_driver/
|       +-- sensor_drivers/
|       +-- wheel_odometry/
|       +-- localization/
|       +-- sensor_health/
|       +-- fault_injection/
|       +-- navigation/
|       +-- experiment_manager/
|       +-- evaluation/
+-- scripts/
+-- docker/
+-- data/
|   +-- bags/
|   +-- results/
+-- README.md
+-- LICENSE
Appendix B. Immediate Next Work Package
WP-P1-M1: Implement and validate the modular 4WD robot description. Required outputs: chassis.xacro, wheels.xacro, robot.urdf.xacro, display.launch.py, RViz configuration, setup/package dependencies, successful xacro/check_urdf/colcon validation, and a clean TF tree. No Gazebo plugins, sensors, Nav2, EKF or reliability logic are added until this gate passes.
Appendix C. Change Request Rule
Any proposed feature that changes project scope after this baseline must answer: (1) Which requirement does it satisfy? (2) Which interface changes? (3) What is the acceptance test? (4) What schedule item moves? If those cannot be answered, the feature is deferred.
