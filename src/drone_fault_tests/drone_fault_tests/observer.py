"""
Independent view of the drone, straight from the autopilot over MAVLink.

It uses its own connection (port 5762) and never goes through MAVROS or the mission
node. The software under test therefore cannot hide its own mistakes, and the observer
keeps working when a test kills MAVROS.
"""

import math
import os
import threading
import time

os.environ.setdefault('MAVLINK20', '1')
from pymavlink import mavutil  # noqa: E402

OBSERVER_ID = 250  # not 255: the link failsafe must not mistake us for the ground station


class Observer:

    def __init__(self, url='tcp:127.0.0.1:5762'):
        self.link = mavutil.mavlink_connection(url, source_system=OBSERVER_ID, retries=60)
        self.mode = None
        self.armed = False
        self.position = None   # east, north, up in metres
        self.track = []        # every position received
        self.modes = []        # (time, mode), one entry per change
        self.texts = []        # messages from the autopilot
        self.params = {}
        self._running = True
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self):
        last_request = 0.0
        while self._running:
            if time.monotonic() - last_request > 5.0:
                last_request = time.monotonic()
                self.link.mav.request_data_stream_send(
                    1, 1, mavutil.mavlink.MAV_DATA_STREAM_POSITION, 10, 1)
            msg = self.link.recv_match(blocking=True, timeout=0.5)
            if msg is None or msg.get_srcSystem() != 1:
                continue
            kind = msg.get_type()
            if kind == 'HEARTBEAT' and msg.get_srcComponent() == 1:
                self.armed = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
                mode = mavutil.mode_string_v10(msg)
                if mode != self.mode:
                    self.mode = mode
                    self.modes.append((time.monotonic(), mode))
            elif kind == 'LOCAL_POSITION_NED':
                self.position = (msg.y, msg.x, -msg.z)
                self.track.append(self.position)
            elif kind == 'STATUSTEXT':
                self.texts.append(msg.text)
            elif kind == 'PARAM_VALUE':
                self.params[msg.param_id] = msg.param_value

    def set_param(self, name, value, timeout=10.0):
        """Set a parameter and wait until the autopilot confirms it."""
        self.params.pop(name, None)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.link.mav.param_set_send(
                1, 1, name.encode(), value, mavutil.mavlink.MAV_PARAM_TYPE_REAL32)
            time.sleep(0.5)
            if math.isclose(self.params.get(name, math.nan), value, abs_tol=1e-3):
                return
        raise TimeoutError(f'{name} was not set to {value}')

    def closest_approach(self, point):
        return min(math.dist(p, point) for p in self.track)

    def close(self):
        self._running = False
        self._thread.join(timeout=2.0)
        self.link.close()
