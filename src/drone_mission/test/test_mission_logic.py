"""Fast tests of the decisions, with no ROS and no simulator."""

import pytest

from drone_mission.mission_logic import (
    Arm, GoTo, Mission, RequestTelemetry, SetMode, State, Takeoff, Telemetry)

WAYPOINTS = [(10.0, 0.0, 5.0), (0.0, 0.0, 5.0)]


def tm(mode='GUIDED', armed=True, position=(0.0, 0.0, 5.0), connected=True):
    return Telemetry(connected=connected, armed=armed, mode=mode, position=position)


@pytest.fixture
def mission():
    return Mission(WAYPOINTS, takeoff_altitude=5.0)


@pytest.fixture
def flying(mission):
    assert mission.update(tm(), 0.0) == GoTo(WAYPOINTS[0])
    assert mission.state is State.FLYING
    return mission


def test_asks_for_telemetry_until_a_position_arrives(mission):
    assert mission.update(tm(connected=False, position=None), 0.0) is None
    assert mission.update(tm(position=None), 0.1) == RequestTelemetry()
    assert mission.state is State.WAITING


def test_full_sequence(mission):
    ground = (0.0, 0.0, 0.0)
    assert mission.update(tm('STABILIZE', False, ground), 0.1) == SetMode('GUIDED')
    assert mission.update(tm('GUIDED', False, ground), 3.0) == Arm()
    assert mission.update(tm('GUIDED', True, ground), 6.0) == Takeoff(5.0)
    assert mission.update(tm(), 12.0) == GoTo(WAYPOINTS[0])
    assert mission.update(tm(position=WAYPOINTS[0]), 20.0) == GoTo(WAYPOINTS[1])
    assert mission.update(tm(position=WAYPOINTS[1]), 30.0) == SetMode('LAND')
    assert mission.update(tm('LAND'), 31.0) is None
    mission.update(tm('LAND', armed=False), 40.0)
    assert mission.state is State.DONE


def test_requests_are_not_spammed(mission):
    assert mission.update(tm('STABILIZE', False), 0.1) == SetMode('GUIDED')
    assert mission.update(tm('STABILIZE', False), 0.2) is None
    assert mission.update(tm('STABILIZE', False), 2.2) == SetMode('GUIDED')


@pytest.mark.parametrize('takeover', [
    tm('RTL'), tm('LAND'), tm('LOITER'), tm(connected=False), tm(armed=False)])
def test_gives_up_control_for_good(flying, takeover):
    assert flying.update(takeover, 1.0) is None
    assert flying.state is State.ABORTED
    # Even if GUIDED comes back, the mission must not restart on its own.
    assert flying.update(tm(), 2.0) is None
    assert flying.state is State.ABORTED


def test_failsafe_while_landing_aborts(flying):
    flying.update(tm(position=WAYPOINTS[0]), 1.0)
    flying.update(tm(position=WAYPOINTS[1]), 2.0)
    assert flying.state is State.LANDING
    flying.update(tm('RTL'), 3.0)
    assert flying.state is State.ABORTED


def test_rejects_empty_mission():
    with pytest.raises(ValueError):
        Mission([], takeoff_altitude=5.0)
