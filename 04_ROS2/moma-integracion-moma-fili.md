# Workspace integrado MOMA_FILI

El repositorio central contiene el workspace del robot completo, incluyendo modelos, mallas, MoveIt 2, Nav2, cámara, visión y puente de ruedas. Referencia de origen: [README 30/11](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/MOMA_FILI/README.md). La copia central [MOMA_FILI](../MOMA_FILI/README.md) incorpora además cambios de red e interfaz web, que no se reemplazan.

| Elemento | Archivo central |
|---|---|
| Lanzamiento general | [moma.launch.py](../MOMA_FILI/src/moma_bringup/launch/moma.launch.py) |
| Puente brazo TRJ | [arm_bridge.py](../MOMA_FILI/nodes/arm_bridge.py) |
| Cinemática horizontal | [moma_horizontal.py](../MOMA_FILI/nodes/moma_horizontal.py) |
| Nav2 | [nav2_params.yaml](../MOMA_FILI/src/moma_bringup/config/nav2_params.yaml) |
| Mapa guardado | [mapa_laboratorio.yaml](../MOMA_FILI/maps/mapa_laboratorio.yaml) |
| Rutina de misión | [ruta.py](../MOMA_FILI/tools/ruta.py) |

MPPI omnidireccional, NavFn, límites configurados 0.15 m/s longitudinal/lateral y 0.5 rad/s angular, tolerancias 0.05 m y 0.05 rad. Mapa 11.8 × 7.4 m según README, resolución 0.05 m/pixel según YAML. EKF para odom→base_footprint, slam_toolbox para mapeo, AMCL para localización en mapa y LiDAR filtrado. El README identifica IMU MPU-6500, con calibración inicial de 5 s; verificar placa física frente a documentación anterior. 

La rutina local automatiza navegación a estación de recogida, búsqueda, agarre, transporte, depósito y retorno; no equivale al ciclo industrial completo con UR3/Cognex, Kinova, PLC y MQTT. Conservar la configuración de red del destino. No se ejecutaron scripts ni pruebas físicas.

[Fuente e inventario](../09_Documentation/integracion-tecnica/README.md)
