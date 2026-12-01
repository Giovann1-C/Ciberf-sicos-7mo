#!/usr/bin/env bash
# MoMa - ver el robot desde fuera (en la NUC, con ./start.sh corriendo en OTRA terminal):
#   ./remoto/remoto.sh          foxglove_bridge SOLO en la IP de WireGuard (10.8.0.2:8765)
# Desde la laptop (con WireGuard arriba): Lichtblick o Foxglove -> Open connection -> ws://10.8.0.2:8765
#
# Desde fuera solo se puede PUBLICAR /goal_pose (meta de Nav2) y /initialpose (ubicar en el mapa).
# No se puede mover el brazo, llamar servicios ni cambiar parametros: eso va por SSH con los .sh,
# y siempre con alguien junto al robot con el paro fisico.
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IP_WG="10.8.0.2"; PUERTO=8765

ip -4 addr show wg0 2>/dev/null | grep -q "inet $IP_WG/" \
    || { echo "WireGuard no esta arriba con $IP_WG (sudo systemctl start wg-quick@wg0)"; exit 1; }
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
ros2 pkg prefix foxglove_bridge >/dev/null 2>&1 \
    || { echo "Falta foxglove_bridge: sudo apt install ros-jazzy-foxglove-bridge"; exit 1; }

echo "foxglove_bridge en ws://$IP_WG:$PUERTO (solo por WireGuard). Salir: Ctrl+C"
exec ros2 run foxglove_bridge foxglove_bridge --ros-args \
    -p address:=$IP_WG -p port:=$PUERTO \
    -p 'capabilities:=["clientPublish", "connectionGraph", "assets"]' \
    -p 'client_topic_whitelist:=["^/goal_pose$", "^/initialpose$"]'
