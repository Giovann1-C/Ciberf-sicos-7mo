from setuptools import setup

package_name = 'amr_bridge'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Rodrigo Herrera',
    maintainer_email='rodri121105@gmail.com',
    description='Puente serie ROS 2 <-> S32K312',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'bridge = amr_bridge.bridge_node:main',
            'fake_mcu = amr_bridge.fake_mcu:main',
        ],
    },
)
