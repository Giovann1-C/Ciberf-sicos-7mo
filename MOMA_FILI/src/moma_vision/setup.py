from setuptools import setup

package = 'moma_vision'

setup(
    name=package,
    version='1.0.0',
    packages=[package],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package]),
        ('share/' + package, ['package.xml']),
        ('share/' + package + '/models', ['models/part_v1.onnx']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Samuel Vazquez',
    description='Detector de la pieza bajo pedido (/part/locate)',
    license='MIT',
    # onnxruntime va en el entorno vision_env/ de la raiz del workspace: moma.launch.py corre este nodo con ese python
    entry_points={'console_scripts': ['part_detector = moma_vision.part_detector:main']},
)
