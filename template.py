from pathlib import Path


PROJECT_ROOT = Path.home() / "robotics" / "reliability_aware_robot"


DIRECTORIES = [
    # Documentation
    "docs/architecture",
    "docs/mechanical",
    "docs/electrical",
    "docs/test",
    "docs/research",
    "docs/runbooks",

    # Experiments
    "experiments/config",
    "experiments/scenarios",
    "experiments/scripts",

    # Results / data
    "results/plots",
    "results/tables",
    "results/logs",
    "data/bags",
    "data/raw",
    "data/processed",

    # Utility scripts
    "scripts",

    # Docker / deployment
    "docker",

    # ROS 2 workspace
    "ros2_ws/src/robot_description/config",
    "ros2_ws/src/robot_description/launch",
    "ros2_ws/src/robot_description/meshes",
    "ros2_ws/src/robot_description/rviz",
    "ros2_ws/src/robot_description/urdf",

    "ros2_ws/src/robot_bringup/launch",
    "ros2_ws/src/robot_bringup/config",

    "ros2_ws/src/motor_driver/motor_driver",
    "ros2_ws/src/motor_driver/config",
    "ros2_ws/src/motor_driver/launch",

    "ros2_ws/src/sensor_drivers/sensor_drivers",
    "ros2_ws/src/sensor_drivers/config",
    "ros2_ws/src/sensor_drivers/launch",

    "ros2_ws/src/wheel_odometry/wheel_odometry",
    "ros2_ws/src/wheel_odometry/config",
    "ros2_ws/src/wheel_odometry/launch",

    "ros2_ws/src/localization/localization",
    "ros2_ws/src/localization/config",
    "ros2_ws/src/localization/launch",

    "ros2_ws/src/sensor_health/sensor_health",
    "ros2_ws/src/sensor_health/config",
    "ros2_ws/src/sensor_health/launch",

    "ros2_ws/src/fault_injection/fault_injection",
    "ros2_ws/src/fault_injection/config",
    "ros2_ws/src/fault_injection/launch",

    "ros2_ws/src/navigation/config",
    "ros2_ws/src/navigation/launch",

    "ros2_ws/src/experiment_manager/experiment_manager",
    "ros2_ws/src/experiment_manager/config",

    "ros2_ws/src/evaluation/evaluation",
]


FILES = {
    # Root
    ".gitignore": "",
    "README.md": "# Reliability-Aware 4WD Autonomous UGV\n",
    "LICENSE": "",
    "requirements.txt": "",
    "todo.md": "# TODO\n",

    # Docs
    "docs/architecture/system_architecture.md": "# System Architecture\n",
    "docs/mechanical/mechanical_foundation.md": "# Mechanical Foundation\n",
    "docs/electrical/electrical_design.md": "# Electrical Design\n",
    "docs/test/verification_validation_plan.md": "# Verification & Validation Plan\n",
    "docs/research/research_protocol.md": "# Research Protocol\n",
    "docs/runbooks/bringup_runbook.md": "# Bring-up Runbook\n",

    # Robot description
    "ros2_ws/src/robot_description/urdf/robot.urdf.xacro": "",
    "ros2_ws/src/robot_description/urdf/chassis.xacro": "",
    "ros2_ws/src/robot_description/urdf/wheels.xacro": "",
    "ros2_ws/src/robot_description/urdf/sensors.xacro": "",
    "ros2_ws/src/robot_description/launch/display.launch.py": "",
    "ros2_ws/src/robot_description/launch/gazebo.launch.py": "",
    "ros2_ws/src/robot_description/rviz/robot.rviz": "",

    # Bringup
    "ros2_ws/src/robot_bringup/launch/bringup.launch.py": "",
    "ros2_ws/src/robot_bringup/config/robot_params.yaml": "",

    # Motor driver
    "ros2_ws/src/motor_driver/motor_driver/__init__.py": "",
    "ros2_ws/src/motor_driver/motor_driver/motor_controller.py": "",
    "ros2_ws/src/motor_driver/config/motor_params.yaml": "",
    "ros2_ws/src/motor_driver/launch/motor_driver.launch.py": "",

    # Sensor drivers
    "ros2_ws/src/sensor_drivers/sensor_drivers/__init__.py": "",
    "ros2_ws/src/sensor_drivers/sensor_drivers/imu_node.py": "",
    "ros2_ws/src/sensor_drivers/sensor_drivers/gps_node.py": "",
    "ros2_ws/src/sensor_drivers/sensor_drivers/lidar_node.py": "",
    "ros2_ws/src/sensor_drivers/sensor_drivers/encoder_node.py": "",
    "ros2_ws/src/sensor_drivers/config/sensor_params.yaml": "",
    "ros2_ws/src/sensor_drivers/launch/sensors.launch.py": "",

    # Wheel odometry
    "ros2_ws/src/wheel_odometry/wheel_odometry/__init__.py": "",
    "ros2_ws/src/wheel_odometry/wheel_odometry/skid_steer_odometry.py": "",
    "ros2_ws/src/wheel_odometry/wheel_odometry/slip_estimator.py": "",
    "ros2_ws/src/wheel_odometry/config/odometry_params.yaml": "",
    "ros2_ws/src/wheel_odometry/launch/wheel_odometry.launch.py": "",

    # Localization
    "ros2_ws/src/localization/localization/__init__.py": "",
    "ros2_ws/src/localization/localization/baseline_ekf.py": "",
    "ros2_ws/src/localization/localization/adaptive_ekf.py": "",
    "ros2_ws/src/localization/config/ekf.yaml": "",
    "ros2_ws/src/localization/config/adaptive_ekf.yaml": "",
    "ros2_ws/src/localization/launch/localization.launch.py": "",

    # Sensor health
    "ros2_ws/src/sensor_health/sensor_health/__init__.py": "",
    "ros2_ws/src/sensor_health/sensor_health/health_manager.py": "",
    "ros2_ws/src/sensor_health/sensor_health/imu_health.py": "",
    "ros2_ws/src/sensor_health/sensor_health/gps_health.py": "",
    "ros2_ws/src/sensor_health/sensor_health/lidar_health.py": "",
    "ros2_ws/src/sensor_health/sensor_health/wheel_health.py": "",
    "ros2_ws/src/sensor_health/config/health_params.yaml": "",
    "ros2_ws/src/sensor_health/launch/sensor_health.launch.py": "",

    # Fault injection
    "ros2_ws/src/fault_injection/fault_injection/__init__.py": "",
    "ros2_ws/src/fault_injection/fault_injection/sensor_dropout.py": "",
    "ros2_ws/src/fault_injection/fault_injection/noise_injector.py": "",
    "ros2_ws/src/fault_injection/fault_injection/bias_injector.py": "",
    "ros2_ws/src/fault_injection/fault_injection/latency_injector.py": "",
    "ros2_ws/src/fault_injection/fault_injection/wheel_slip.py": "",
    "ros2_ws/src/fault_injection/config/fault_scenarios.yaml": "",
    "ros2_ws/src/fault_injection/launch/fault_injection.launch.py": "",

    # Navigation
    "ros2_ws/src/navigation/config/nav2_params.yaml": "",
    "ros2_ws/src/navigation/config/slam_toolbox.yaml": "",
    "ros2_ws/src/navigation/launch/navigation.launch.py": "",
    "ros2_ws/src/navigation/launch/slam.launch.py": "",

    # Experiment manager
    "ros2_ws/src/experiment_manager/experiment_manager/__init__.py": "",
    "ros2_ws/src/experiment_manager/experiment_manager/scenario_runner.py": "",
    "ros2_ws/src/experiment_manager/experiment_manager/rosbag_recorder.py": "",
    "ros2_ws/src/experiment_manager/config/experiment.yaml": "",

    # Evaluation
    "ros2_ws/src/evaluation/evaluation/__init__.py": "",
    "ros2_ws/src/evaluation/evaluation/rmse.py": "",
    "ros2_ws/src/evaluation/evaluation/ate.py": "",
    "ros2_ws/src/evaluation/evaluation/rpe.py": "",
    "ros2_ws/src/evaluation/evaluation/statistics.py": "",

    # Experiment configs
    "experiments/config/baseline.yaml": "",
    "experiments/config/fault_tests.yaml": "",
    "experiments/scenarios/nominal.yaml": "",
    "experiments/scenarios/gnss_dropout.yaml": "",
    "experiments/scenarios/wheel_slip.yaml": "",
    "experiments/scenarios/lidar_degradation.yaml": "",

    # Scripts
    "scripts/build_ws.sh": "#!/usr/bin/env bash\n",
    "scripts/source_ws.sh": "#!/usr/bin/env bash\n",
    "scripts/run_p1.sh": "#!/usr/bin/env bash\n",
}


def create_directories():
    for directory in DIRECTORIES:
        path = PROJECT_ROOT / directory
        path.mkdir(parents=True, exist_ok=True)
        print(f"[DIR ] {path}")


def create_files():
    for relative_path, content in FILES.items():
        path = PROJECT_ROOT / relative_path

        path.parent.mkdir(parents=True, exist_ok=True)

        if path.exists():
            print(f"[SKIP] {path}")
            continue

        path.write_text(content, encoding="utf-8")
        print(f"[FILE] {path}")


def main():
    print(f"Creating project structure in:\n{PROJECT_ROOT}\n")

    create_directories()
    create_files()

    print("\nDone.")
    print("\nCheck with:")
    print(f"tree {PROJECT_ROOT} -L 4")


if __name__ == "__main__":
    main()
