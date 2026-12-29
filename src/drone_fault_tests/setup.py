from setuptools import setup

package_name = 'drone_fault_tests'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', [f'resource/{package_name}']),
        (f'share/{package_name}', ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='quietsolder',
    maintainer_email='50918147+quietsolder@users.noreply.github.com',
    description='Automated fault injection tests against ArduPilot SITL.',
    license='TODO: License declaration',
)
