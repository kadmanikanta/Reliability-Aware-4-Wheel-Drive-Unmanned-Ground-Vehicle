import os

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command

from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    robot_description_share = get_package_share_directory(
        "robot_description"
    )

    robot_simulation_share = get_package_share_directory(
        "robot_simulation"
    )

    ros_gz_sim_share = get_package_share_directory(
        "ros_gz_sim"
    )

    xacro_file = os.path.join(
        robot_description_share,
        "urdf",
        "robot.urdf.xacro"
    )

    world_file = os.path.join(
        robot_simulation_share,
        "worlds",
        "empty.sdf"
    )

    robot_description = ParameterValue(
        Command([
            "xacro ",
            xacro_file
        ]),
        value_type=str
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                ros_gz_sim_share,
                "launch",
                "gz_sim.launch.py"
            )
        ),
        launch_arguments={
            "gz_args": f"-r {world_file}"
        }.items()
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description
            }
        ]
    )

    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-name",
            "reliability_aware_6wd_ugv",

            "-topic",
            "robot_description",

            "-x",
            "0",

            "-y",
            "0",

            "-z",
            "0.15"
        ],
        output="screen"
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_robot
    ])