# Bring-up Runbook
# Debugging Runbook

## Standard Debug Order

When a subsystem fails:

1. Confirm the process/node exists.
2. Confirm the expected topic/service/action exists.
3. Confirm data is flowing.
4. Check message rate.
5. Check timestamps.
6. Check frame IDs.
7. Check TF connectivity.
8. Check parameters.
9. Check sensor plausibility.
10. Reproduce the issue with the smallest possible test.

---

## Common Commands

```bash
ros2 node list
ros2 topic list
ros2 topic echo <topic>
ros2 topic hz <topic>
ros2 param list <node>
ros2 run tf2_ros tf2_echo <frame_a> <frame_b>
ros2 run tf2_tools view_frames