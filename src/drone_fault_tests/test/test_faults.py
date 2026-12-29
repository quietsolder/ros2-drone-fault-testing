"""
System tests. Each one flies the real mission in simulation and checks the outcome.

Pattern: fly, inject one fault, then check (1) the reaction of the autopilot,
(2) that the mission node lets go of the controls, (3) that the drone ends up safe.
"""

import time

import pytest

WAYPOINTS = [(10, 0, 5), (10, 10, 5), (0, 10, 5), (0, 0, 5)]


def check_mission_let_go(rig):
    rig.wait_for(lambda: 'ABORTED' in rig.mission_states, 10, 'mission node ABORTED')
    aborted_at = time.monotonic()
    rig.wait_for(lambda: time.monotonic() > aborted_at + 3, 5, 'observation window')
    late = [t for t in rig.setpoint_times if t > aborted_at + 0.5]
    assert not late, f'{len(late)} setpoints sent after the abort'


def check_landed(rig, timeout=90):
    rig.wait_for(lambda: not rig.observer.armed, timeout, 'landed and disarmed')


def test_nominal_mission(rig):
    rig.wait_for(lambda: 'DONE' in rig.mission_states, 180, 'mission DONE')
    check_landed(rig, 5)
    for waypoint in WAYPOINTS:
        assert rig.observer.closest_approach(waypoint) < 1.0, f'missed {waypoint}'
    assert [m for _, m in rig.observer.modes][-2:] == ['GUIDED', 'LAND']


def test_gps_loss_lands(rig):
    rig.wait_until_flying()
    rig.lose_gps()
    rig.wait_for(lambda: rig.observer.mode == 'LAND', 30, 'LAND after GPS loss')
    check_mission_let_go(rig)
    check_landed(rig)


@pytest.mark.parametrize('fault, reaction_time', [
    pytest.param('drain_battery', 10, id='low_battery'),
    pytest.param('cut_link', 10, id='link_loss'),
])
def test_fault_returns_home(rig, fault, reaction_time):
    rig.wait_until_flying()
    getattr(rig, fault)()
    rig.wait_for(lambda: rig.observer.mode == 'RTL', reaction_time, f'RTL after {fault}')
    check_mission_let_go(rig)
    check_landed(rig)
    assert rig.distance_from_home() < 1.5
