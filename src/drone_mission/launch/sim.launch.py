"""Start the simulator, MAVROS and the mission. Add gazebo:=true for the 3D view."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from drone_mission.sim_commands import mavros_command, sitl_command


def start(context):
    gazebo = LaunchConfiguration('gazebo').perform(context).lower() == 'true'
    headless = LaunchConfiguration('headless').perform(context).lower() == 'true'
    mission = os.path.join(
        get_package_share_directory('drone_mission'), 'config', 'mission.yaml')
    actions = []
    if gazebo:
        cmd = ['gz', 'sim', '-r', 'iris_runway.sdf'] + (['-s'] if headless else [])
        actions.append(ExecuteProcess(cmd=cmd, output='screen'))
    actions += [
        ExecuteProcess(cmd=sitl_command(gazebo=gazebo), cwd='/tmp', output='screen'),
        ExecuteProcess(cmd=mavros_command(), output='log'),
        Node(package='drone_mission', executable='mission_node',
             parameters=[mission], output='screen'),
    ]
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gazebo', default_value='false', description='use Gazebo physics'),
        DeclareLaunchArgument('headless', default_value='false', description='Gazebo, no window'),
        OpaqueFunction(function=start),
    ])
