from setuptools import setup

package_name = 'amr_sim'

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
    description='LiDAR falso para pruebas de Nav2 sin hardware',
    license='MIT',
    entry_points={'console_scripts': ['fake_lidar = amr_sim.fake_lidar:main']},
)
