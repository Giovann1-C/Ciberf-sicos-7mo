#!/usr/bin/env bash
# Solo lee, no cambia nada. Pega la salida completa a Claude si algo falla.
echo "== Equipo ==";   sudo dmidecode -s system-product-name 2>/dev/null; sudo dmidecode -s baseboard-product-name 2>/dev/null
echo "== SO ==";       . /etc/os-release; echo "$PRETTY_NAME ($UBUNTU_CODENAME)"; uname -r
echo "== CPU/RAM ==";  lscpu | grep -E "Model name|^CPU\(s\)"; free -h | sed -n 1,2p
echo "== Disco ==";    df -h / | tail -1
echo "== Red ==";      ip -br addr; echo "ruta:"; ip route | head -3
echo "== SSH ==";      systemctl is-active ssh 2>/dev/null || echo "ssh no instalado/activo"
echo "== Reloj ==";    timedatectl | grep -E "synchronized|Time zone"
echo "== USB ==";      lsusb
echo "== Seriales ==";  ls -l /dev/ttyUSB* /dev/ttyACM* /dev/amr_mcu 2>/dev/null || echo "ninguno"
echo "== Camaras ==";  ls /dev/video* 2>/dev/null || echo "ninguna"
echo "== Grupos ==";   id
echo "== ROS ==";      [ -f /opt/ros/jazzy/setup.bash ] && echo "Jazzy instalado" || echo "Jazzy no instalado"
echo "== Docker ==";   command -v docker >/dev/null && docker --version || echo "sin docker"
