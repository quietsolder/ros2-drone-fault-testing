"""Test rig: starts simulator, MAVROS and mission node, and injects faults."""

import math
import os
from pathlib import Path
import signal
import subprocess
import time

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from geometry_msgs.msg import PoseStamped
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String

from drone_fault_tests.observer import Observer
from drone_mission.sim_commands import mavros_command, sitl_command


class Rig:

    def __init__(self, log_dir):
        self.log_dir = Path(log_dir)
        self.processes = {}
        self.mission_states = []
        self.setpoint_times = []

    def start(self):
        self._spawn('sitl', sitl_command())
        self._spawn('mavros', mavros_command())
        self.observer = Observer()

        rclpy.init()
        self.node = rclpy.create_node('test_rig')
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(self.node)
        latched = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.node.create_subscription(
            String, '/mission/state', lambda m: self.mission_states.append(m.data), latched)
        self.node.create_subscription(
            PoseStamped, '/mavros/setpoint_position/local',
            lambda m: self.setpoint_times.append(time.monotonic()), 10)

        mission = Path(get_package_share_directory('drone_mission')) / 'config/mission.yaml'
        node = Path(get_package_prefix('drone_mission')) / 'lib/drone_mission/mission_node'
        self._spawn('mission', [str(node), '--ros-args', '--params-file', str(mission)])

    def stop(self):
        if hasattr(self, 'observer'):
            self.observer.close()
        for name in reversed(list(self.processes)):
            self.kill(name, signal.SIGTERM)
        if hasattr(self, 'node'):
            self.executor.shutdown()
            self.node.destroy_node()
            rclpy.try_shutdown()

    # --- faults ---

    def lose_gps(self):
        self.observer.set_param('SIM_GPS1_ENABLE', 0)

    def drain_battery(self, volts=10.2):
        self.observer.set_param('SIM_BATT_VOLTAGE', volts)

    def cut_link(self):
        """Kill MAVROS without warning, as if the companion computer had crashed."""
        self.kill('mavros', signal.SIGKILL)

    # --- waiting and checking ---

    def wait_for(self, condition, timeout, what):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.executor.spin_once(timeout_sec=0.1)
            if condition():
                return
            crashed = self.processes['sitl'].poll()
            assert crashed is None, f'the simulator stopped (exit code {crashed})'
        raise AssertionError(
            f'timeout after {timeout} s waiting for: {what}\n'
            f'  mode={self.observer.mode} armed={self.observer.armed} '
            f'position={self.observer.position}\n'
            f'  mission states={self.mission_states}\n'
            f'  last autopilot messages={self.observer.texts[-8:]}\n'
            f'  logs in {self.log_dir}')

    def wait_until_flying(self):
        """Wait until the drone is well away from home, on its way between waypoints."""
        def away():
            return ('FLYING' in self.mission_states and self.observer.position is not None
                    and self.distance_from_home() > 6.0)
        self.wait_for(away, 120, 'drone flying the mission')

    def distance_from_home(self):
        return math.hypot(*self.observer.position[:2])

    def kill(self, name, sig):
        process = self.processes.pop(name)
        if process.poll() is None:
            os.killpg(process.pid, sig)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()

    def _spawn(self, name, command):
        with open(self.log_dir / f'{name}.log', 'w') as log:
            self.processes[name] = subprocess.Popen(
                command, cwd=self.log_dir, stdout=log, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, start_new_session=True)
