#!/usr/bin/env bash
# MoMa - ver el robot desde fuera (en la NUC, con ./start.sh corriendo en OTRA terminal):
#   ./remoto/remoto.sh          foxglove_bridge SOLO en la IP del tunel, puerto 8765
#                               (Tailscale si esta arriba; si no, WireGuard 10.8.0.2)
# Desde la laptop (con el tunel arriba): Lichtblick o Foxglove -> Open connection -> ws://IP_DEL_TUNEL:8765
#
# Desde fuera solo se puede PUBLICAR /goal_pose (meta de Nav2) y /initialpose (ubicar en el mapa).
# No se puede mover el brazo, llamar servicios ni cambiar parametros: eso va por SSH con los .sh
# o por ./web.sh, y siempre con alguien junto al robot con el paro fisico.
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PUERTO=8765

ip_de() { ip -4 -o addr show dev "$1" 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -1; }
IP_TUNEL="$(ip_de tailscale0)"
[ -n "$IP_TUNEL" ] || IP_TUNEL="$(ip_de wg0)"
[ -n "$IP_TUNEL" ] || { echo "Ni Tailscale ni WireGuard estan arriba (sudo tailscale up / sudo systemctl start wg-quick@wg0)"; exit 1; }
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
ros2 pkg prefix foxglove_bridge >/dev/null 2>&1 \
    || { echo "Falta foxglove_bridge: sudo apt install ros-jazzy-foxglove-bridge"; exit 1; }

echo "foxglove_bridge en ws://$IP_TUNEL:$PUERTO (solo por el tunel). Salir: Ctrl+C"
exec ros2 run foxglove_bridge foxglove_bridge --ros-args \
    -p address:=$IP_TUNEL -p port:=$PUERTO \
    -p 'capabilities:=["clientPublish", "connectionGraph", "assets"]' \
    -p 'client_topic_whitelist:=["^/goal_pose$", "^/initialpose$"]'
