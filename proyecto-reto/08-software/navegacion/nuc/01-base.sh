#!/usr/bin/env bash
# Prepara la NUC: SSH, reloj, herramientas y permisos de dispositivos.
# Uso: bash 01-base.sh        (necesita internet y sudo)
set -euo pipefail

sudo apt update
sudo apt install -y openssh-server chrony git curl build-essential \
  usbutils v4l-utils net-tools htop tmux

sudo systemctl enable --now ssh
sudo systemctl enable --now chrony

# dialout: puertos serie (S32K312, LiDAR). video: camaras. plugdev: NCS1.
sudo usermod -aG dialout,video,plugdev "$USER"

echo
echo "Listo. Cierra sesion y vuelve a entrar para aplicar los grupos."
echo "IP de esta NUC:"; hostname -I
echo "Desde tu laptop:  ssh $USER@$(hostname -I | awk '{print $1}')"
