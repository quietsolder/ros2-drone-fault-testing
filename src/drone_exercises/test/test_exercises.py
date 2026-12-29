"""Verifica degli esercizi. All'inizio falliscono tutti: è normale."""

from rclpy.qos import DurabilityPolicy, qos_profile_sensor_data, QoSProfile
from sensor_msgs.msg import BatteryState
from std_msgs.msg import Bool, String
from std_srvs.srv import Trigger


def check_threshold(bench, safe, low):
    answers = []
    bench.node.create_subscription(Bool, '/battery/low', lambda m: answers.append(m.data), 10)
    battery = bench.node.create_publisher(
        BatteryState, '/mavros/battery', qos_profile_sensor_data)

    def feed(volts):
        return lambda: battery.publish(BatteryState(voltage=volts))

    bench.wait_for(lambda: answers and answers[-1] is False,
                   f'/battery/low = False a {safe} V', each_time=feed(safe))
    bench.wait_for(lambda: answers[-1] is True,
                   f'/battery/low = True a {low} V', each_time=feed(low))


def test_ex1_battery_monitor(bench):
    bench.run('ros2', 'run', 'drone_exercises', 'battery_monitor')
    check_threshold(bench, safe=12.0, low=10.0)


def test_ex2_abort_service(bench):
    states = []
    latched = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    bench.node.create_subscription(
        String, '/mission/state', lambda m: states.append(m.data), latched)
    bench.run('ros2', 'run', 'drone_mission', 'mission_node')
    client = bench.node.create_client(Trigger, '/mission/abort')
    bench.wait_for(client.service_is_ready, 'il servizio /mission/abort esiste')
    future = client.call_async(Trigger.Request())
    bench.wait_for(future.done, 'il servizio risponde')
    assert future.result().success
    bench.wait_for(lambda: 'ABORTED' in states, '/mission/state = ABORTED')


def test_ex3_launch_file(bench):
    bench.run('ros2', 'launch', 'drone_exercises', 'monitor.launch.py')
    check_threshold(bench, safe=11.5, low=10.8)
