#!/usr/bin/env bash
# MoMa - interfaz web estilo MiR (con ./start.sh ... map_name:=mapa_laboratorio corriendo en OTRA terminal):
#   ./web.sh        solo en la NUC y por los tuneles (WireGuard / Tailscale)
#   ./web.sh demo   ademas en el WiFi actual (hotspot de un telefono): ver remoto/modo_demo.sh
# Mapa con el robot, ir a estaciones o a un punto, rutina completa, poses del brazo, gripper y STOP.
# Ctrl+C cierra la interfaz (si hay una tarea en curso, detiene el robot). Detalles: tools/web.py
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/tools/web.py" "$@"
