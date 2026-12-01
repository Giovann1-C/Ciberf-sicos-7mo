#!/usr/bin/env bash
# MoMa - interfaz web estilo MiR (con ./start.sh ... map_name:=mapa_laboratorio corriendo en OTRA terminal):
#   ./web.sh      http://10.8.0.2:8090 (desde fuera, por WireGuard) y http://127.0.0.1:8090 (en la NUC)
# Mapa con el robot, ir a estaciones o a un punto, rutina completa, poses del brazo, gripper y STOP.
# Ctrl+C cierra la interfaz (si hay una tarea en curso, detiene el robot). Detalles: tools/web.py
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/tools/web.py" "$@"
