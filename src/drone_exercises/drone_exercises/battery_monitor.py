"""Esercizio 1: un nodo che ascolta un topic e pubblica su un altro. Vedi docs/esercizi.md."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data  # noqa: F401  (ti servirà)
from sensor_msgs.msg import BatteryState  # noqa: F401
from std_msgs.msg import Bool  # noqa: F401


class BatteryMonitor(Node):

    def __init__(self):
        super().__init__('battery_monitor')
        # TODO 1: dichiara il parametro 'low_voltage', valore predefinito 10.5
        # TODO 2: crea un publisher di Bool sul topic '/battery/low'
        # TODO 3: iscriviti a '/mavros/battery' (tipo BatteryState), con
        #         qos_profile_sensor_data e self.on_battery come callback

    def on_battery(self, msg):
        # TODO 4: pubblica True se msg.voltage è sotto la soglia, altrimenti False
        pass


def main():
    rclpy.init()
    try:
        rclpy.spin(BatteryMonitor())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
