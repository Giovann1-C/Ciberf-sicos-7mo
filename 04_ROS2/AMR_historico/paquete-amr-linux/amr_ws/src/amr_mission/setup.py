from setuptools import setup

package_name = 'amr_mission'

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
    description='Mision, docking y metas Nav2',
    license='MIT',
    entry_points={'console_scripts': ['go_to = amr_mission.go_to:main']},
)
