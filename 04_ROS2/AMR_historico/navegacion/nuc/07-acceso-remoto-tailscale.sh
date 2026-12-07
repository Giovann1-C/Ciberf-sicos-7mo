#!/usr/bin/env bash
# Acceso remoto a la NUC por Tailscale (VPN mesh). Se corre EN la NUC, con sudo.
# NO toca NetworkManager, ni el hotspot GalaxyGio, ni TigerVNC: solo agrega una interfaz tailscale0.
# --accept-dns=false para que no cambie el DNS de la NUC.
# Uso:  sudo bash 07-acceso-remoto-tailscale.sh
set -eu

if ! command -v tailscale >/dev/null 2>&1; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi
systemctl enable --now tailscaled

# --ssh: SSH autenticado por Tailscale (sin llaves ni contrasenas expuestas).
# Imprime una URL: abrela en el navegador (por VNC en la NUC o en tu telefono) e inicia sesion
# con la cuenta PERSONAL de Rodrigo.
tailscale up --ssh --accept-dns=false --hostname=amr-nuc

echo
echo "IP Tailscale de la NUC:  $(tailscale ip -4)"
echo "Estado:"; tailscale status | head -5
