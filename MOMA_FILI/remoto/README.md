# Control remoto del FiLi (WireGuard)

[Inicio de FiLi](../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../09_Documentation/actualizacion-respaldos-2026-12-05.md)

> **Contexto de la revisión del 5/12/2026:** Documentación de acceso remoto de la NUC. Antes de aplicar cualquier configuración, revisar el entorno de red, credenciales locales y permisos; no divulgar contraseñas ni claves privadas. La ejecución del robot requiere supervisión presencial.


Sirve para entrar a la NUC desde fuera del laboratorio sin dejar ROS expuesto en el WiFi.

**Primera vez con el robot:** seguir [`GUIA-PRIMERA-PRUEBA.md`](GUIA-PRIMERA-PRUEBA.md).

**Desde la red del Tec** (bloquea WireGuard y SSH hacia fuera): usar [`TAILSCALE.md`](TAILSCALE.md).

**Red de la celda** (módem con UR, Kinova y riel) sin perder el acceso remoto: [`CELDA.md`](CELDA.md).

```
Laptop (casa) ──WG──►  VPS con IP pública (10.8.0.1)  ◄──WG── NUC del FiLi (10.8.0.2)
   10.8.0.3                                          (la NUC se conecta sola, keepalive 25 s)
```

- **ROS no pasa por el túnel.** Con `red.sh`, ROS solo se descubre dentro de la NUC (`LOCALHOST`, dominio 17).
  WireGuard no transmite multicast, así que ROS por el túnel fallaría de todos modos.
- Por el túnel solo pasan **SSH** (los `.sh` de siempre), la **interfaz web** (`./web.sh`, controlar el robot desde
  el navegador) y **foxglove_bridge** (ver todos los tópicos con Lichtblick).
- WireGuard es gratis. Lo único que se paga es el VPS (o usar un free tier).

> ⚠️ El brazo sigue su trayectoria aunque se caiga la conexión, y `./cobot.sh stop` ya no te llega.
> **Siempre debe haber alguien junto al robot con el paro físico.** Pedir permiso a TI / al profesor antes de
> conectar una VPN a la red del Tec.

## Archivos

| Archivo | Dónde se corre | Para qué |
|---|---|---|
| `generar_wg.sh` | cualquier PC, una vez | crea las llaves y `claves/{vps,nuc,laptop}-wg0.conf` |
| `firewall_nuc.sh` | NUC, una vez (`sudo`) | ufw: entrada bloqueada salvo SSH; 8765, 8090 y 5903 (VNC) solo por `wg0` y `tailscale0` |
| `modo_demo.sh` | NUC, en una demo (`sudo`) | abre temporalmente la interfaz web en el WiFi (`on` / `off`) |
| `celda.sh` + `celda.conf.ejemplo` | NUC | conecta la NUC a la red de la celda sin perder el túnel (ver `CELDA.md`) |
| `explorar_celda.sh`, `probar_red.sh` | NUC | revisan la red de la celda y que no choque con las subredes del túnel |
| `../web.sh` | NUC, cada sesión | **interfaz web para controlar el robot** en `10.8.0.2:8090` (ver `../README.md`) |
| `remoto.sh` | NUC, cada sesión | foxglove_bridge solo en la IP del túnel (Tailscale o WireGuard), puerto 8765 |
| `../red.sh` | lo cargan todos los `.sh` | aísla ROS dentro de la NUC |
| `panel/instalar.sh` | laptop, al cambiar el panel | instala el panel de estado en el VPS |

`claves/` tiene llaves privadas: está en `.gitignore`. **No subirla ni mandarla por chat.**

## Instalación (una vez)

1. **VPS** con Ubuntu e IP pública. Abrir el puerto **UDP 443** en el firewall del proveedor.
   Se usa el 443 porque el WiFi del Tec suele bloquear el 51820 de WireGuard.
2. En las tres máquinas: `sudo apt install wireguard`
3. En cualquiera: `./remoto/generar_wg.sh IP_DEL_VPS`
4. Copiar cada archivo a su máquina como `/etc/wireguard/wg0.conf` (por `scp`, no por chat) y en cada una:
   ```bash
   sudo systemctl enable --now wg-quick@wg0
   ```
5. Probar desde la laptop: `ping 10.8.0.2` y `ssh usuario@10.8.0.2`
6. En la NUC: `sudo apt install ros-jazzy-foxglove-bridge` y `sudo ./remoto/firewall_nuc.sh`
7. En la laptop: instalar **Lichtblick** (libre) o **Foxglove** (pide cuenta).

Si el túnel no levanta (`sudo wg show` sin *latest handshake* en la NUC), el WiFi está bloqueando UDP.
En ese caso usar **Tailscale** o **Headscale** (también WireGuard, pero puede ir por HTTPS).

## Panel de estado

Con WireGuard activo, abrir **http://10.8.0.1:8080** en el navegador. Muestra en vivo (cada 3 s):

- si el **robot está en línea**, y el botón **Abrir control del robot** cuando `./web.sh` está corriendo;
- para la NUC y la laptop: conectado o no, último contacto, latencia, tráfico y desde qué IP pública se conectan.

"Conectado" = handshake de WireGuard en los últimos 3 min. Corre en el VPS como servicio `moma-panel`
(`panel/panel.py`, solo Python estándar) y escucha únicamente en `10.8.0.1`: desde internet no se ve.
Para actualizarlo después de cambiar `panel/`: `./remoto/panel/instalar.sh root@IP_DEL_VPS`.

## Cada sesión

Con alguien en el laboratorio que haga la lista de "Antes de cada sesión" y tenga el paro a la mano:

```bash
ssh usuario@10.8.0.2
cd ~/MOMA_FILI && ./start.sh arm_port:=... wheel_port:=... camera_device:=... map_name:=mapa_laboratorio
```

RViz no abre por SSH (no hay pantalla): sale un error de RViz y lo demás sigue corriendo.
En otra conexión SSH:

```bash
cd ~/MOMA_FILI && ./remoto/remoto.sh
```

En Lichtblick/Foxglove: *Open connection* → `ws://10.8.0.2:8765`. Ahí se ve el mapa, el LiDAR y la cámara, y se
pueden publicar solo `/initialpose` (ubicar el robot) y `/goal_pose` (meta de Nav2). El brazo y el gripper se
mueven por SSH con `./cobot.sh`, `./demo.sh`, `./vision.sh` y `./ruta.sh`.

Mejor mandar **metas de Nav2** que manejar con joystick: Nav2 aguanta la latencia de internet; si se pierde la
conexión, las ruedas frenan solas (0.5 s sin `/cmd_vel` en el puente, 250 ms en la placa).

## `ros2` a mano

Con `red.sh`, una terminal "pelona" ya no ve los nodos. Antes de `ros2 topic list`, etc.:

```bash
source /opt/ros/jazzy/setup.bash && source ~/MOMA_FILI/install/setup.bash && source ~/MOMA_FILI/red.sh
```
