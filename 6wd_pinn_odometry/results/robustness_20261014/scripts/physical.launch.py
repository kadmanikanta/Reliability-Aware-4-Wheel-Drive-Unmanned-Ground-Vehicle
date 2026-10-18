import importlib.util
import os
from pathlib import Path

# Reuse the original launch and singleton ownership; change only world path and GUI.
repository = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "preserved_robot_simulation", repository/"ros2_ws/src/robot_simulation/launch/simulation.launch.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
get_share = original.get_package_share_directory
execute = original.ExecuteProcess

def experiment_share(name):
    if name == "robot_simulation":
        root = Path(os.environ["SIXWD_EXPERIMENT_WORLD_ROOT"]).resolve()
        if not (root/"worlds/empty.sdf").is_file():
            raise RuntimeError("Missing configured experiment world")
        return str(root)
    return get_share(name)

def headless_process(*args, **kwargs):
    cmd = kwargs.get("cmd", [])
    if cmd[:2] == ["gz", "sim"]:
        kwargs["cmd"] = cmd[:2] + ["-s", "-v", "3"] + cmd[2:]
    return execute(*args, **kwargs)

original.get_package_share_directory = experiment_share
original.ExecuteProcess = headless_process

def generate_launch_description():
    return original.generate_launch_description()
