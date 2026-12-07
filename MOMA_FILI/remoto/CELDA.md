# Conectar el FiLi a la red de la celda sin perder el control remoto

En la celda hay un **módem** al que están conectados el UR, el Kinova y el riel. La NUC tiene que entrar a esa red
para hablar con ellos, **sin** que eso le quite el internet ni el acceso remoto (interfaz web por Headscale).

```
                      ┌──────────── NUC ────────────┐
 Módem de la celda ───┤ eno1 (cable): SOLO red local │  UR · Kinova · riel
 (UR, Kinova, riel)   │   nunca salida a internet    │
                      │                              │
 Hotspot / WiFi ──────┤ wlp58s0: internet + Headscale├──► VPS ──► tu iPhone / laptop
                      └──────────────────────────────┘
```

- **Cable al módem** (`eno1`, o el adaptador USB `enx00e04c362cb6`): por ahí la NUC ve los equipos de la celda.
  Esa conexión se marca como **red local** (`never-default`): aunque el módem no tenga internet, o tenga, la NUC
  **no** cambia su salida y el acceso remoto sigue igual.
- **WiFi** (hotspot de un teléfono con datos, o el WiFi que haya): internet, Headscale y la interfaz web desde fuera.
- **Firewall:** en el cable de la celda solo entran los puertos que necesita el UR para *External Control*
  (50001–50004 del `ur_robot_driver`). El Kinova y el riel los abre la NUC hacia ellos: no necesitan reglas.

Si no hay cable y la celda es solo WiFi: la NUC tiene **una** tarjeta WiFi, así que tendría que dejar el hotspot y
su internet dependería del módem. Alternativas: un **adaptador WiFi USB** (dos WiFi a la vez) o **internet del
teléfono por cable USB** (Compartir Internet por USB) y el WiFi para la celda.

## Antes de ir (datos que hay que conseguir)

Llenar `remoto/celda.conf` (copia de `celda.conf.ejemplo`; no se sube a git):

| Dato | Para qué |
|---|---|
| ¿Cable o WiFi al módem? Si es WiFi: nombre y clave | cómo se conecta la NUC |
| Subred del módem (p. ej. 192.168.1.x) y si da IP por DHCP | `CELDA_IP=auto` o fija |
| IP del UR, del Kinova y del riel | `CELDA_EQUIPOS` (para revisar que se vean) |
| IP de la PC configurada en el URCap *External Control* del UR | la NUC debe tener esa IP fija |
| ¿El módem tiene internet? | solo informativo: la salida sigue siendo el WiFi |
| Puertos que el riel o un PLC abren hacia la NUC (si hay), p. ej. MQTT 1883 | `CELDA_PUERTOS_TCP` |

Revisar que la subred del módem **no** sea `10.8.0.x`, `100.64–127.x` ni `172.17.x`: son redes del robot
(WireGuard, Headscale, Docker). `probar_red.sh` lo detecta.

## En la NUC (una vez, ~5 min)

```bash
cd ~/MOMA_FILI && cp remoto/celda.conf.ejemplo remoto/celda.conf && nano remoto/celda.conf
```

```bash
sudo ./remoto/celda.sh aplicar --simular
```

Revisa lo que va a hacer y, si está bien:

```bash
sudo ./remoto/celda.sh aplicar
```

Conectar el cable al módem (se activa solo) y revisar todo:

```bash
./remoto/probar_red.sh
```

Debe decir: sale a internet por el **WiFi**, el servidor Headscale responde, la red privada está conectada, la
conexión `celda` está activa y el UR, el Kinova y el riel responden.

Para deshacerlo: `sudo ./remoto/celda.sh quitar`.

## Si algo falla

| Síntoma | Qué pasa |
|---|---|
| "La salida a internet es la red de la celda" | La conexión `celda` no quedó como red local: `sudo ./remoto/celda.sh aplicar` otra vez |
| "No llega al servidor Headscale por HTTPS" | La red del WiFi bloquea el 443 o pide portal/proxy: usar el hotspot de un teléfono |
| "UDP bloqueado" | Normal en redes cerradas: el acceso remoto va por el relay del VPS, más lento pero funciona |
| El UR / Kinova / riel no responde | Cable, IP de la NUC en otra subred (`CELDA_IP`), o el equipo apagado |
| El UR no se conecta con *External Control* | La IP de la PC en el URCap no es la de la NUC, o faltan sus puertos en `CELDA_PUERTOS_TCP` |
