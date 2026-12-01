from setuptools import setup

paquete = 'moma_camera'

setup(
    name=paquete,
    version='0.1.0',
    packages=[paquete],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + paquete]),
        ('share/' + paquete, ['package.xml']),
        ('share/' + paquete + '/config', ['config/c270.yaml']),
        ('share/' + paquete + '/launch', ['launch/camera.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Samuel Vazquez',
    description='Camara del MoMa',
    license='MIT',
)
