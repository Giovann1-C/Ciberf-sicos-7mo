#!/usr/bin/env bash
# MoMa - rutina completa (con ./start.sh ... map_name:=mapa_laboratorio corriendo en OTRA terminal):
#   ./ruta.sh grabar NOMBRE   guardar donde esta el chasis en el mapa (estaciones.yaml)
#   ./ruta.sh ir NOMBRE       llevar el chasis a una estacion (prueba)
#   ./ruta.sh recoger         solo brazo: buscar y agarrar la pieza ahi mismo
#   ./ruta.sh dejar           solo brazo: dejar la pieza ahi mismo
#   ./ruta.sh lista           ver estaciones y que falta
#   ./ruta.sh                 RUTINA COMPLETA
# Ctrl+C cancela la navegacion y para el brazo (despues: ./cobot.sh recover).
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/tools/ruta.py" "$@"
