# ROS 2 drone fault testing

[![tests](https://github.com/quietsolder/ros2-drone-fault-testing/actions/workflows/tests.yml/badge.svg)](https://github.com/quietsolder/ros2-drone-fault-testing/actions/workflows/tests.yml)

A ROS 2 node flies a waypoint mission on a simulated ArduPilot drone. Automated tests then
break something in mid-flight and check that the drone ends up safe on the ground.

| Test | Fault injected in flight | Expected result |
|---|---|---|
| `nominal_mission` | none | visits every waypoint within 1 m, lands, disarms |
| `gps_loss_lands` | GPS switched off | autopilot switches to LAND, drone lands |
| `low_battery` | battery voltage drops to 10.2 V | autopilot returns home and lands within 1.5 m |
| `link_loss` | MAVROS process killed | autopilot returns home and lands within 1.5 m |

In every fault test the mission node must also **let go of the controls**: no setpoint may be
sent after the failsafe takes over.

## How it works

```mermaid
flowchart LR
  M[mission_node] -- "setpoints, arm, mode" --> R[MAVROS]
  R -- "state, position" --> M
  R <-- MAVLink --> A[ArduPilot SITL]
  A <-. optional .-> G[Gazebo]
  T[test rig] -- "faults" --> A
  A -- "independent telemetry" --> T
  M -- "/mission/state" --> T
```

- `src/drone_mission`: the mission. The decisions are in `mission_logic.py`, a state machine
  with no ROS code, unit-tested in milliseconds. `mission_node.py` connects it to ROS 2.
- `src/drone_fault_tests`: the test rig. It watches the autopilot over its own MAVLink
  connection, so the software under test cannot hide its own mistakes.
- `src/drone_exercises`: guided ROS 2 exercises, in progress and not part of the test run.

The tests use ArduPilot's built-in physics, which needs no graphics card. Gazebo is there for
the 3D view.

## Run it

Ubuntu 24.04, ROS 2 Jazzy, ArduCopter 4.7.3, Gazebo Harmonic.

```bash
./scripts/setup_ubuntu.sh --gazebo
source env.sh
python -m pytest -v src/drone_fault_tests/test        # about 6 minutes
ros2 launch drone_mission sim.launch.py gazebo:=true  # watch the mission in 3D
```

Italian guides: [installazione](docs/installazione.md), [esercizi](docs/esercizi.md).

## Limits

This is simulation only. The failsafe values in `config/copter.parm` are chosen for these
tests and must be reviewed before any real flight.
