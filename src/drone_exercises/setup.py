from glob import glob

from setuptools import setup

package_name = 'drone_exercises'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', [f'resource/{package_name}']),
        (f'share/{package_name}', ['package.xml']),
        (f'share/{package_name}/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='quietsolder',
    maintainer_email='50918147+quietsolder@users.noreply.github.com',
    description='Guided ROS 2 exercises, checked by tests.',
    license='TODO: License declaration',
    entry_points={'console_scripts': [
        'battery_monitor = drone_exercises.battery_monitor:main']},
)
