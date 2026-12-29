from glob import glob

from setuptools import setup

package_name = 'drone_mission'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', [f'resource/{package_name}']),
        (f'share/{package_name}', ['package.xml']),
        (f'share/{package_name}/launch', glob('launch/*.launch.py')),
        (f'share/{package_name}/config', glob('config/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='quietsolder',
    maintainer_email='50918147+quietsolder@users.noreply.github.com',
    description='ROS 2 node that flies a waypoint mission through MAVROS.',
    license='TODO: License declaration',
    entry_points={'console_scripts': ['mission_node = drone_mission.mission_node:main']},
)
