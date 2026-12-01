#!/usr/bin/env bash
# Escritorio remoto privado (RDP + XFCE) para el usuario que lo ejecuta.
# - xrdp escucha SOLO en 127.0.0.1: no se ve desde la red; se entra por tunel SSH.
# - Solo los usuarios del grupo tsusers pueden iniciar sesion.
# - No toca NetworkManager, ni el TigerVNC del equipo (:3 / nucvnc), ni GNOME.
# Uso (en la NUC, con tu usuario):  bash 05-xrdp-privado.sh
# Quitarlo:  sudo apt remove --purge xrdp xorgxrdp
set -euo pipefail

sudo apt update
sudo apt install -y --no-install-recommends xrdp xorgxrdp xfce4 xfce4-terminal dbus-x11

# Sesion XFCE solo para este usuario (GNOME no aguanta dos sesiones del mismo usuario)
echo "startxfce4" > "$HOME/.xsession"

# Escuchar solo en localhost
sudo cp -n /etc/xrdp/xrdp.ini /etc/xrdp/xrdp.ini.orig
sudo sed -i '0,/^port=.*/s//port=tcp:\/\/127.0.0.1:3389/' /etc/xrdp/xrdp.ini

# Solo el grupo tsusers puede entrar; nada de root
sudo cp -n /etc/xrdp/sesman.ini /etc/xrdp/sesman.ini.orig
sudo sed -i 's/^AllowRootLogin=.*/AllowRootLogin=false/; s/^AlwaysGroupCheck=.*/AlwaysGroupCheck=true/; s/^TerminalServerUsers=.*/TerminalServerUsers=tsusers/' /etc/xrdp/sesman.ini
getent group tsusers >/dev/null || sudo groupadd tsusers
sudo usermod -aG tsusers "$USER"
sudo adduser xrdp ssl-cert >/dev/null 2>&1 || true

# Bajo demanda: NO arranca al encender. Se enciende/apaga desde la laptop con
# sistema/nuc-escritorio.ps1. Para eso, el usuario puede iniciar/detener SOLO xrdp sin contrasena.
sudo systemctl disable --now xrdp xrdp-sesman
SUDOERS=/etc/sudoers.d/xrdp-bajo-demanda
echo "$USER ALL=(root) NOPASSWD: /usr/bin/systemctl start xrdp, /usr/bin/systemctl stop xrdp xrdp-sesman, /usr/bin/systemctl is-active xrdp" \
  | sudo tee "$SUDOERS" > /dev/null
sudo chmod 440 "$SUDOERS"
sudo visudo -cf "$SUDOERS" || { sudo rm -f "$SUDOERS"; echo "regla sudoers invalida, se quito"; exit 1; }

echo
echo "Instalado y APAGADO. Prueba de encendido:"
sudo -n /usr/bin/systemctl start xrdp && sleep 2
ss -tln | grep 3389 || echo "  (no aparece el 3389: revisa 'systemctl status xrdp')"
sudo -n /usr/bin/systemctl stop xrdp xrdp-sesman
echo "Debe haber dicho 127.0.0.1:3389. Ya esta apagado otra vez."
echo "Desde la laptop:  powershell -File sistema\\nuc-escritorio.ps1"
