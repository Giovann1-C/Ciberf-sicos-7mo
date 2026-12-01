# MoMa - red de ROS 2. Lo cargan TODOS los .sh (source "$WS/red.sh").
# ROS 2 no pide contrasena: cualquiera en el mismo WiFi con el mismo dominio ve los topics y puede publicar
# en /cmd_vel. Con LOCALHOST, los nodos solo se descubren dentro de la NUC; desde fuera se entra por
# WireGuard + SSH / foxglove_bridge (ver remoto/README.md).
# Para usar 'ros2 topic list' a mano en otra terminal: source ~/MOMA_FILI/red.sh
export ROS_DOMAIN_ID=17
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
unset ROS_LOCALHOST_ONLY ROS_STATIC_PEERS
