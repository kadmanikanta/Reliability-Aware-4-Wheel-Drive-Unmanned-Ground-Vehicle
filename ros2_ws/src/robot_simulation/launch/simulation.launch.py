import fcntl
import os
import subprocess


from launch import LaunchDescription

from launch.actions import ExecuteProcess, OpaqueFunction

from launch.substitutions import Command

from launch_ros.actions import Node

from launch_ros.parameter_descriptions import ParameterValue

from ament_index_python.packages import (
    get_package_share_directory
)



# Keep the descriptor alive until launch has reaped its children. Never unlink
# a lock file: another process could otherwise lock a different inode.
_simulation_lock = None


def claim_simulation(context):
    """Reject repeated launches and already-running standalone publishers."""
    global _simulation_lock
    domain = int(os.environ.get("ROS_DOMAIN_ID", "0"))
    lock = open(f"/tmp/reliability-6wd-{os.getuid()}-{domain}-simulation.lock", "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Direct discovery avoids relying on a cached ROS CLI daemon graph.
        result = subprocess.run(
            ["ros2", "node", "list", "--no-daemon", "--spin-time", "2"],
            check=True, capture_output=True, text=True, timeout=15,
        )
        conflicts = set(result.stdout.splitlines()) & {
            "/clock_bridge", "/robot_state_publisher",
            "/controller_manager", "/gz_ros_control",
        }
        if conflicts:
            raise RuntimeError(
                "Simulation startup refused; existing nodes: "
                + ", ".join(sorted(conflicts))
                + ". Stop their owning launch before restarting."
            )
    except BlockingIOError:
        lock.close()
        raise RuntimeError(
            f"Simulation already running for user {os.getuid()}, ROS domain {domain}. "
            "Use the existing terminal or stop it with Ctrl+C."
        ) from None
    except BaseException:
        lock.close()
        raise
    _simulation_lock = lock
    return []


def generate_launch_description():

    # --------------------------------------------------------
    # Locate packages
    # --------------------------------------------------------

    robot_description_share = (
        get_package_share_directory(
            "robot_description"
        )
    )

    robot_simulation_share = (
        get_package_share_directory(
            "robot_simulation"
        )
    )

    # --------------------------------------------------------
    # Robot model
    # --------------------------------------------------------

    xacro_file = os.path.join(
        robot_description_share,
        "urdf",
        "robot.urdf.xacro"
    )


    # --------------------------------------------------------
    # Gazebo world
    # --------------------------------------------------------

    world_file = os.path.join(
        robot_simulation_share,
        "worlds",
        "empty.sdf"
    )


    # --------------------------------------------------------
    # Convert Xacro → URDF
    # --------------------------------------------------------

    robot_description = ParameterValue(

        Command(
            [
                "xacro ",
                xacro_file
            ]
        ),

        value_type=str
    )


    # --------------------------------------------------------
    # Start Gazebo Harmonic
    # --------------------------------------------------------

    # Launch Gazebo directly so SIGINT reaches its supervisor, which reaps
    # the server and GUI. The ros_gz_sim shell wrapper can leave them orphaned.
    gazebo = ExecuteProcess(
        cmd=["gz", "sim", "-r", world_file, "--force-version", "8"],
        output="screen",
    )


    # Bridge this world's simulation time into ROS. A one-way bridge
    # avoids advertising a Gazebo clock publisher and blocking its source.
    clock_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        name="clock_bridge",
        output="screen",
        arguments=[
            "/world/empty_world/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock"
        ],
        remappings=[("/world/empty_world/clock", "/clock")],
    )


    # --------------------------------------------------------
    # Robot State Publisher
    # --------------------------------------------------------

    robot_state_publisher = Node(

        package="robot_state_publisher",

        executable="robot_state_publisher",

        name="robot_state_publisher",

        output="screen",

        parameters=[

            {
                "robot_description":
                    robot_description,

                "use_sim_time":
                    True
            }
        ]
    )


    # --------------------------------------------------------
    # Spawn robot
    # --------------------------------------------------------

    spawn_robot = Node(

        package="ros_gz_sim",

        executable="create",

        name="spawn_6wd_robot",

        output="screen",

        arguments=[

            "-name",
            "reliability_aware_6wd_ugv",

            "-topic",
            "robot_description",

            "-x",
            "0.0",

            "-y",
            "0.0",

            "-z",
            "0.15"
        ]
    )


    # --------------------------------------------------------
    # Joint State Broadcaster
    # --------------------------------------------------------

    joint_state_broadcaster_spawner = Node(

        package="controller_manager",

        executable="spawner",

        arguments=[

            "joint_state_broadcaster",

            "--controller-manager",
            "/controller_manager",

            "--controller-manager-timeout",
            "30"
        ],

        output="screen"
    )


    # --------------------------------------------------------
    # 6WD Diff Drive Controller
    # --------------------------------------------------------

    diff_drive_controller_spawner = Node(

        package="controller_manager",

        executable="spawner",

        arguments=[

            "diff_drive_controller",

            "--controller-manager",
            "/controller_manager",

            "--controller-manager-timeout",
            "30"
        ],

        output="screen"
    )


    return LaunchDescription(
        [

            OpaqueFunction(function=claim_simulation),

            gazebo,

            clock_bridge,

            robot_state_publisher,

            spawn_robot,

            joint_state_broadcaster_spawner,

            diff_drive_controller_spawner
        ]
    )