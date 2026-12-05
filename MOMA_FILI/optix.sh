#!/usr/bin/env bash
# MoMa - puente con Optix (MQTT): Optix manda EmpezarRutina = true y el robot hace la rutina REAL completa
# (recoger -> dejar -> regresar a inicio); al soltar la pieza publica PiezaEntregada = true.
#   ./optix.sh        con ./start.sh ... map_name:=mapa_laboratorio (o run) corriendo en OTRA terminal
# Ctrl+C cierra el puente (si hay una rutina en curso, la detiene; despues ./cobot.sh recover).
# NO correr al mismo tiempo que ~/amr1_puente/optix_bridge.py (usan los mismos topicos amr1/...).
# Detalles: tools/optix_rutina.py
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$WS/red.sh" ]; then
    source "$WS/red.sh"                       # ROS solo dentro de la NUC (dominio 17, LOCALHOST)
else
    export ROS_DOMAIN_ID=17 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
fi
if pgrep -f "amr1_puente/optix_bridge.py" > /dev/null; then
    echo "  ✖ Esta corriendo el puente viejo (~/amr1_puente/optix_bridge.py). Cierralo primero:"
    echo "      pkill -f amr1_puente/optix_bridge.py"
    exit 1
fi
python3 -c "import paho.mqtt.client" 2>/dev/null || { echo "  ✖ Falta paho-mqtt: sudo apt install python3-paho-mqtt"; exit 1; }
exec python3 -u "$WS/tools/optix_rutina.py" "$@"
