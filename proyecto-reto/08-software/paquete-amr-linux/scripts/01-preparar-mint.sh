#!/usr/bin/env bash
# Prepara Linux Mint 22.x (base Ubuntu 24.04 "noble") para el AMR: ROS 2 Jazzy + Nav2 + herramientas.
# Uso:  bash scripts/01-preparar-mint.sh [--rviz]
# Mint 21.x (base jammy) NO sirve para Jazzy: usa Mint 22 o Ubuntu 24.04.
set -euo pipefail
cd "$(dirname "$0")/.."

. /etc/os-release
echo "Sistema: ${PRETTY_NAME:-?}  (base Ubuntu: ${UBUNTU_CODENAME:-?})"
if [ "${UBUNTU_CODENAME:-}" != "noble" ]; then
  echo "ERROR: Jazzy necesita base Ubuntu 24.04 (noble). Instala Mint 22.x."; exit 1
fi

# ROS 2 Jazzy + Nav2 (reusa el script del robot; usa UBUNTU_CODENAME, no VERSION_CODENAME de Mint)
bash nuc/02-ros-jazzy.sh "${1:-}"

# Para compilar el firmware simulado, la consola/HMI y la puerta CAN
sudo apt install -y build-essential python3-serial python3-tk ros-jazzy-can-msgs

# Acceso al puerto serie de la FRDM (/dev/ttyACM0): grupo dialout
if ! id -nG "$USER" | grep -qw dialout; then
  sudo usermod -aG dialout "$USER"
  echo "Te agregue al grupo dialout: CIERRA SESION y vuelve a entrar para que surta efecto."
fi

# ModemManager de Mint/Ubuntu a veces "toma" los puertos ttyACM y los bloquea unos segundos
if systemctl is-active --quiet ModemManager; then
  echo "AVISO: ModemManager esta activo. Si /dev/ttyACM0 se ve 'ocupado', desactivalo: sudo systemctl disable --now ModemManager"
fi

echo
echo "Listo. Siguiente:  bash scripts/02-probar-sin-hardware.sh"
