from glob import glob

from setuptools import setup

package = 'moma_xbox'

setup(
    name=package,
    version='1.0.0',
    packages=[package],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package]),
        ('share/' + package, ['package.xml', 'README.md']),
        ('share/' + package + '/launch', glob('launch/*.launch.py')),
        ('share/' + package + '/config', glob('config/*.yaml')),
        ('share/' + package + '/udev', glob('udev/*.rules')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='wydrodrigo',
    description='Control de Xbox del MoMa: ruedas, brazo, gripper y STOP',
    license='MIT',
    entry_points={'console_scripts': ['xbox_teleop = moma_xbox.xbox_teleop:main']},
)
