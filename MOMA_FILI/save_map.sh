#!/usr/bin/env bash
# MoMa - guarda el mapa que esta armando slam_toolbox (./start.sh ... map), con el robot todavia encendido.
#   ./save_map.sh nombre      ->  maps/nombre.yaml + maps/nombre.pgm
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NOMBRE="$1"
[ -n "$NOMBRE" ] || { echo "Uso: ./save_map.sh nombre"; exit 1; }
case "$NOMBRE" in */*|.*) echo "El nombre no puede llevar / ni empezar con punto"; exit 1 ;; esac
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
source "$WS/install/setup.bash"
mkdir -p "$WS/maps"
if [ -e "$WS/maps/$NOMBRE.yaml" ]; then
    read -r -p "Ya existe maps/$NOMBRE.yaml. Escribe SI para reemplazarlo: " R
    [ "$R" = "SI" ] || { echo "Cancelado."; exit 1; }
fi
ros2 topic list 2>/dev/null | grep -qx /map || { echo "No hay /map: arranca con ./start.sh ... map"; exit 1; }
ros2 run nav2_map_server map_saver_cli -f "$WS/maps/$NOMBRE" --ros-args -p save_map_timeout:=10.0 \
    && echo "Mapa guardado: maps/$NOMBRE.yaml + maps/$NOMBRE.pgm"
