"""Command lines for the simulator and MAVROS, shared by the launch file and the tests."""

import os
from pathlib import Path

from ament_index_python.packages import get_package_prefix, get_package_share_directory

HOME = '47.3977,8.5456,488,0'  # lat, lon, altitude (m), heading


def ardupilot_dir() -> Path:
    path = Path(os.environ.get('ARDUPILOT_HOME', '~/ardupilot')).expanduser()
    if not (path / 'build/sitl/bin/arducopter').exists():
        raise FileNotFoundError(
            f'arducopter not found in {path}: build it, or set ARDUPILOT_HOME (see docs)')
    return path


def sitl_command(gazebo=False):
    """ArduPilot SITL. Without Gazebo it uses its own built-in quadcopter physics."""
    ardupilot = ardupilot_dir()
    params = ardupilot / 'Tools/autotest/default_params'
    ours = Path(get_package_share_directory('drone_mission')) / 'config/copter.parm'
    defaults = [params / 'copter.parm']
    if gazebo:
        defaults.append(params / 'gazebo-iris.parm')
    defaults.append(ours)  # last file wins
    return [
        str(ardupilot / 'build/sitl/bin/arducopter'),
        '--model', 'JSON' if gazebo else 'quad',
        '--home', HOME,
        '--speedup', '1',
        '--defaults', ','.join(map(str, defaults)),
        '--wipe',
    ]


def mavros_command(fcu_url='tcp://127.0.0.1:5760'):
    launch_dir = Path(get_package_share_directory('mavros')) / 'launch'
    return [
        str(Path(get_package_prefix('mavros')) / 'lib/mavros/mavros_node'),
        '--ros-args',
        '--params-file', str(launch_dir / 'apm_pluginlists.yaml'),
        '--params-file', str(launch_dir / 'apm_config.yaml'),
        '-p', f'fcu_url:={fcu_url}',
        # ArduPilot's link failsafe only watches the ground station id, 255.
        '-p', 'system_id:=255',
    ]
