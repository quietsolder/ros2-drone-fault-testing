import os
import signal
import subprocess
import time

import pytest
import rclpy


class Bench:
    """Start ROS 2 programs and wait for things to happen."""

    def __init__(self):
        rclpy.init()
        self.node = rclpy.create_node('exercise_check')
        self.processes = []

    def run(self, *command):
        self.processes.append(subprocess.Popen(command, start_new_session=True))

    def wait_for(self, condition, what, timeout=10.0, each_time=lambda: None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            each_time()
            rclpy.spin_once(self.node, timeout_sec=0.1)
            if condition():
                return
        pytest.fail(f'non è successo entro {timeout:.0f} s: {what}')

    def close(self):
        for p in self.processes:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGINT)
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
        self.node.destroy_node()
        rclpy.try_shutdown()


@pytest.fixture
def bench():
    b = Bench()
    yield b
    b.close()
