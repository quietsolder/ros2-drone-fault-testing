"""Mission state machine. No ROS imports, so it can be unit-tested in milliseconds."""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Optional, Tuple

Point = Tuple[float, float, float]


class State(Enum):
    WAITING = 'WAITING'    # no usable telemetry yet
    ARMING = 'ARMING'      # asking for GUIDED mode, then for motors on
    TAKEOFF = 'TAKEOFF'
    FLYING = 'FLYING'      # visiting the waypoints
    LANDING = 'LANDING'
    DONE = 'DONE'
    ABORTED = 'ABORTED'    # the autopilot or the pilot took over: hands off


@dataclass(frozen=True)
class Telemetry:
    """What the node knows about the vehicle at one instant."""

    connected: bool = False
    armed: bool = False
    mode: str = ''
    position: Optional[Point] = None  # local ENU metres, None until received


@dataclass(frozen=True)
class RequestTelemetry:
    """ArduPilot sends its position only to those who ask for it."""


@dataclass(frozen=True)
class SetMode:
    mode: str


@dataclass(frozen=True)
class Arm:
    pass


@dataclass(frozen=True)
class Takeoff:
    altitude: float


@dataclass(frozen=True)
class GoTo:
    target: Point


class Mission:
    """
    Decide the next command from the latest telemetry.

    Safety rule: once airborne, any mode the mission did not ask for means that a
    failsafe or a pilot took control. The mission goes to ABORTED and never sends
    another command, so it cannot fight the failsafe.
    """

    def __init__(self, waypoints, takeoff_altitude, acceptance_radius=0.7, retry_period=2.0):
        if not waypoints:
            raise ValueError('the mission needs at least one waypoint')
        if takeoff_altitude <= 0:
            raise ValueError('takeoff_altitude must be positive')
        self.waypoints = list(waypoints)
        self.takeoff_altitude = takeoff_altitude
        self.acceptance_radius = acceptance_radius
        self.retry_period = retry_period
        self.state = State.WAITING
        self.waypoint_index = 0
        self.abort_reason = ''
        self._last_request = -math.inf

    def update(self, t: Telemetry, now: float):
        """Advance the state machine and return one command, or None."""
        if self.state in (State.DONE, State.ABORTED):
            return None

        if self.state is State.WAITING:
            if not t.connected:
                return None
            if t.position is None:
                return self._request(RequestTelemetry(), now)
            self._enter(State.ARMING)

        if self.state is State.ARMING:
            if not t.connected:
                self._enter(State.WAITING)
                return None
            if t.mode != 'GUIDED':
                return self._request(SetMode('GUIDED'), now)
            if not t.armed:
                return self._request(Arm(), now)
            self._enter(State.TAKEOFF)

        # From here on the vehicle is armed.
        if not t.connected:
            return self._abort('link lost')

        if self.state is State.LANDING:
            if not t.armed:
                self._enter(State.DONE)
                return None
            if t.mode == 'LAND':
                return None
            if t.mode == 'GUIDED':
                return self._request(SetMode('LAND'), now)
            return self._abort(f'mode changed to {t.mode}')

        if t.mode != 'GUIDED':
            return self._abort(f'mode changed to {t.mode}')
        if not t.armed:
            return self._abort('disarmed unexpectedly')

        if self.state is State.TAKEOFF:
            if t.position[2] >= self.takeoff_altitude - self.acceptance_radius:
                self._enter(State.FLYING)
            elif t.position[2] < 0.5:
                return self._request(Takeoff(self.takeoff_altitude), now)
            else:
                return None

        target = self.waypoints[self.waypoint_index]
        if math.dist(t.position, target) <= self.acceptance_radius:
            self.waypoint_index += 1
            if self.waypoint_index == len(self.waypoints):
                self._enter(State.LANDING)
                return self._request(SetMode('LAND'), now)
            target = self.waypoints[self.waypoint_index]
        return GoTo(target)

    def _enter(self, state):
        self.state = state
        self._last_request = -math.inf

    def _abort(self, reason):
        self.abort_reason = reason
        self._enter(State.ABORTED)
        return None

    def _request(self, command, now):
        """Return the command, but not more often than once per retry_period."""
        if now - self._last_request < self.retry_period:
            return None
        self._last_request = now
        return command
