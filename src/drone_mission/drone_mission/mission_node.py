"""ROS 2 node: connects the mission state machine to MAVROS topics and services."""

from geometry_msgs.msg import PoseStamped
from mavros_msgs.msg import State as MavrosState
from mavros_msgs.srv import CommandBool, CommandTOL, SetMode as SetModeSrv, StreamRate
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, qos_profile_sensor_data, QoSProfile
from std_msgs.msg import String

from drone_mission.mission_logic import (
    Arm, GoTo, Mission, RequestTelemetry, SetMode, Takeoff, Telemetry)


class MissionNode(Node):

    def __init__(self):
        super().__init__('mission_node')

        # Parameters: values that can be changed from a YAML file, without touching the code.
        flat = self.declare_parameter('waypoints', [0.0, 0.0, 5.0]).value
        takeoff_altitude = self.declare_parameter('takeoff_altitude', 5.0).value
        radius = self.declare_parameter('acceptance_radius', 0.7).value
        self.link_timeout = self.declare_parameter('link_timeout', 3.0).value
        if len(flat) % 3:
            raise ValueError('waypoints must be a flat list: x1, y1, z1, x2, y2, z2, ...')
        waypoints = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
        self.mission = Mission(waypoints, takeoff_altitude, radius)

        self.vehicle = MavrosState()
        self.position = None
        self.last_heard = None

        # Subscriptions: data coming in.
        self.create_subscription(MavrosState, '/mavros/state', self.on_state, 10)
        # MAVROS publishes the pose as "best effort", so the subscription must match.
        self.create_subscription(
            PoseStamped, '/mavros/local_position/pose', self.on_pose, qos_profile_sensor_data)

        # Publishers: data going out. "Transient local" lets late subscribers get the last state.
        self.setpoint_pub = self.create_publisher(
            PoseStamped, '/mavros/setpoint_position/local', 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.state_pub = self.create_publisher(String, '/mission/state', latched)

        # Service clients: requests that get an answer.
        self.mode_client = self.create_client(SetModeSrv, '/mavros/set_mode')
        self.arm_client = self.create_client(CommandBool, '/mavros/cmd/arming')
        self.takeoff_client = self.create_client(CommandTOL, '/mavros/cmd/takeoff')
        self.stream_client = self.create_client(StreamRate, '/mavros/set_stream_rate')

        self.published_state = None
        self.create_timer(0.1, self.tick)

    def on_state(self, msg):
        self.vehicle = msg
        self.last_heard = self.now()

    def on_pose(self, msg):
        p = msg.pose.position
        self.position = (p.x, p.y, p.z)
        self.last_heard = self.now()

    def tick(self):
        now = self.now()
        # If MAVROS itself dies nothing says "disconnected": the messages just stop.
        fresh = self.last_heard is not None and now - self.last_heard < self.link_timeout
        telemetry = Telemetry(
            connected=self.vehicle.connected and fresh,
            armed=self.vehicle.armed,
            mode=self.vehicle.mode,
            position=self.position,
        )
        command = self.mission.update(telemetry, now)
        if command is not None:
            self.send(command)
        self.publish_state()

    def send(self, command):
        if isinstance(command, GoTo):
            msg = PoseStamped()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'map'
            msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = command.target
            msg.pose.orientation.w = 1.0
            self.setpoint_pub.publish(msg)
        elif isinstance(command, RequestTelemetry):
            self.call(self.stream_client, StreamRate.Request(
                stream_id=StreamRate.Request.STREAM_ALL, message_rate=10, on_off=True))
        elif isinstance(command, SetMode):
            self.call(self.mode_client, SetModeSrv.Request(custom_mode=command.mode))
        elif isinstance(command, Arm):
            self.call(self.arm_client, CommandBool.Request(value=True))
        elif isinstance(command, Takeoff):
            self.call(self.takeoff_client, CommandTOL.Request(altitude=command.altitude))

    def call(self, client, request):
        # Never block here: a refused or lost request is retried by the state machine.
        if client.service_is_ready():
            self.get_logger().info(f'calling {client.srv_name}')
            client.call_async(request)
        else:
            self.get_logger().warning(f'{client.srv_name} is not available yet')

    def publish_state(self):
        state = self.mission.state.value
        if state == self.published_state:
            return
        self.published_state = state
        self.state_pub.publish(String(data=state))
        reason = f' ({self.mission.abort_reason})' if self.mission.abort_reason else ''
        self.get_logger().info(f'mission state: {state}{reason}')

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9


def main():
    rclpy.init()
    node = MissionNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
