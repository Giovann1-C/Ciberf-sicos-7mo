from setuptools import setup

package = 'moma_wheels'

setup(
    name=package,
    version='1.0.0',
    packages=[package],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package]),
        ('share/' + package, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Samuel Vazquez',
    description='Puente ROS 2 con la Tlaloc de ruedas del MoMa: odometria e IMU',
    license='MIT',
    entry_points={'console_scripts': ['wheel_bridge = moma_wheels.wheel_bridge:main']},
)
