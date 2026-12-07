# Control remoto de MoMa (presentación) — runbook

**Objetivo:** que Rodrigo opere y muestre el robot desde otra ciudad, con un enlace que pueda fallar sin que haya un accidente.

**Software real del robot:** repo del equipo `OsmarGonzalez267/Sistemas-Ciber-Fisicos`, carpeta `MOMA_FILI/` (en la NUC: `~/MOMA_FILI`).
Robot = AMR mecanum + brazo de 4 GDL con gripper + LiDAR + cámara. (El workspace `amr_ws` de esta carpeta es el trabajo anterior de navegación; **no** es lo que corre en la demo.)

## Arquitectura

```
Laptop de Rodrigo ──Tailscale (WireGuard, directo o relay)──► NUC (amr-nuc, hotspot GalaxyGio)
   ssh + tmux ───────────────────► ~/MOMA_FILI: ./start.sh  y  ./ruta.sh
   Foxglove ──ws://amr-nuc:8765──► foxglove_bridge (solo lectura útil: mapa, scan, pose)
   VNC por túnel ssh ────────────► escritorio de la NUC (RViz de MoMa)
                                   └─ ROS 2 Jazzy ─► Nav2 + MoveIt ─UART─► Tlaloc ruedas / Tlaloc brazo ─► motores
```

- La IP del hotspot es privada y está tras CGNAT: nadie entra desde Internet. Tailscale funciona porque ambos extremos **salen** hacia el coordinador. No se abre ningún puerto.
- `tailscale0` es una interfaz virtual **adicional**; no cambia `wlan0`, la IP fija, NetworkManager ni el VNC.
- foxglove_bridge escucha **solo en la IP de Tailscale** y publica solo tópicos ligeros (sin cámara cruda ni costmaps).
- Usar la **app de escritorio** de Foxglove, no la web: la web (https) suele bloquear `ws://` hacia equipos que no son localhost.
- El descubrimiento DDS usa multicast y no cruza la VPN: no correr `rviz2` ni `ros2 topic` desde la laptop contra la NUC.

## Cómo se maneja MoMa de verdad (del repo)

| Qué | Cómo |
|---|---|
| Arrancar todo | `cd ~/MOMA_FILI && ./start.sh arm_port:=… wheel_port:=… camera_device:=… map_name:=mapa_laboratorio` — pide escribir `SI`, abre RViz a los 9 s, **no es un servicio**: se corre a mano |
| Rutina completa autónoma | `./ruta.sh` (ir a "recoger" → buscar y agarrar → ir a "dejar" → soltar → volver a "inicio"); pide `SI` |
| Si hay paro o falla | `./cobot.sh recover` (el paro es normalmente cerrado; también hay botón RECOVER físico) |
| Parar | `Ctrl+C` en `ruta.sh` cancela Nav2 y para el brazo; `./cobot.sh stop` frena y bloquea |

Por eso `amr-bringup` y `ROS_DOMAIN_ID=30` de mi primera versión **no aplican**: MoMa no tiene servicio systemd y usa el dominio por defecto.

## Scripts (carpeta `nuc/`)

| Script | Dónde | Qué hace |
|---|---|---|
| `07-acceso-remoto-tailscale.sh` | NUC, `sudo` | Instala Tailscale (`--ssh --accept-dns=false`, hostname `amr-nuc`) |
| `08-foxglove-servicio.sh` | NUC | Servicio `amr-foxglove` (arranca solo, ligado a la IP Tailscale, tópicos de MoMa, mismo `ROS_DOMAIN_ID` del entorno) |
| `09-chequeo-remoto.sh [--robot]` | NUC | Semáforo: Internet, Wi-Fi, Tailscale, visor, 3 puertos USB, cámara; con `--robot` también `/odom`, `/imu`, `/scan_filtered`, `/amcl_pose` |
| `chequeo-remoto-laptop.ps1 [-ConRobot]` | Laptop | Ruta (directa/relay), latencia, puertos 22/8765 y corre el chequeo de la NUC por SSH |

Estado (2026-12-01): solo sintaxis verificada; **ninguno corrido aún en la NUC real**.

## ⚠️ Seguridad: el brazo cambia las reglas

1. **El robot tiene brazo y se mueve solo.** Con `ruta.sh` dentro de `tmux`, si se cae tu enlace **la rutina sigue** (a diferencia del teleop, que frena en 0.5 s). Lo que detiene todo sin red es el **paro físico NC** (PTA17): si se presiona o se suelta el cable, el brazo se detiene.
2. **Persona presente, siempre.** `start.sh` y `ruta.sh` piden `SI` porque exigen verificar: brazo en GUARDADO, nadie en el alcance, paro a la mano. Quien escribe `SI` desde lejos debe **tener la confirmación verbal de Gio** primero.
3. La NXP del brazo se reinicia con el brazo en GUARDADO y la placa de ruedas se enciende con el robot quieto: eso solo se hace en persona, **antes** de que te vayas.
4. Velocidades iniciales de Nav2: 0.15 m/s y 0.5 rad/s. No subirlas para la demo remota.
5. foxglove_bridge no está expuesto al hotspot ni a Internet. No compartir la cuenta de Tailscale.
6. No poner claves ni la IP Tailscale en el repo público.

## Preparación — con Gio presente (≥ 3 días antes)

1. [ ] Copiar `nuc/` a la NUC: `scp -r nuc usuario@IP_NUC:~/`.
2. [ ] `sudo bash ~/nuc/07-acceso-remoto-tailscale.sh` e iniciar sesión (cuenta personal). Laptop: `winget install Tailscale.Tailscale`, misma cuenta.
3. [ ] En el panel de Tailscale: **Disable key expiry** en `amr-nuc`.
4. [ ] **Averiguar cómo se corre MoMa hoy:** ¿con qué usuario de la NUC (`ciberfisicos3` o `nucvnc`) y desde qué terminal? El README pide una terminal del escritorio porque RViz no abre por SSH. Decidir entre (a) correr `start.sh` en el escritorio VNC y operar con `ruta.sh` por SSH, o (b) `DISPLAY` apuntando al VNC. Probarlo y dejar escrito el comando exacto.
5. [ ] `echo "${ROS_DOMAIN_ID:-0}"` en la terminal de `start.sh`; luego `bash ~/nuc/08-foxglove-servicio.sh` (toma ese valor).
6. [ ] Foxglove (escritorio) en la laptop → `ws://amr-nuc:8765`; confirmar `/tf`, `/scan_filtered`, `/odom`, `/amcl_pose` con el robot arrancado.
7. [ ] **Prueba en otra red:** laptop con tu propio hotspot → `chequeo-remoto-laptop.ps1 -ConRobot`.
8. [ ] **Reinicio en frío** de la NUC: volver a levantar todo remotamente sin tocarla (a mano está bien: lo importante es poder hacerlo por SSH/VNC).
9. [ ] **Prueba de corte de enlace** con el brazo quieto y Nav2 en una meta corta: confirmar qué hace el robot (la rutina sigue) y que el paro físico detiene todo.
10. [ ] Ensayar `./ruta.sh` completa varias veces **con Gio presente** y grabarla (rosbag + video): es el plan B.
11. [ ] Armar y exportar el layout de Foxglove.

## Día de la presentación

**T-30 min**
1. Gio confirma: celular cargando con hotspot, robot energizado, **brazo en GUARDADO**, NXP del brazo reiniciada, ruedas encendidas con el robot quieto, **nadie en el alcance** y el paro físico a la mano.
2. `ssh usuario@amr-nuc` → `tmux new -s demo`.
3. `bash ~/nuc/09-chequeo-remoto.sh` → sin fallas.
4. Arrancar MoMa (`start.sh … map_name:=mapa_laboratorio`) como se definió en el paso 4; confirmar con Gio el `SI`.
5. `bash ~/nuc/09-chequeo-remoto.sh --robot` → sin fallas. Verificar la pose en el mapa (2D Pose Estimate si hace falta) con Gio mirando al robot.

**Durante**
- `./ruta.sh` (rutina completa; ya ensayada). Gio, con la mano junto al paro, es quien dice "libre" antes del `SI`.
- Si algo sale mal: `Ctrl+C` en `ruta.sh` y luego `./cobot.sh recover`; el paro físico manda sobre todo.

**Si algo falla**
| Síntoma | Causa probable | Acción |
|---|---|---|
| Foxglove se desconecta, ssh vivo | foxglove caído | `sudo systemctl restart amr-foxglove` |
| Todo se corta y no vuelve | hotspot caído | Gio lo reactiva (la NUC se reconecta sola, ~30 s). **La rutina en tmux sigue**: Gio vigila el robot y usa el paro si hace falta |
| Brazo bloqueado tras paro/falla | NXP en STOP | `./cobot.sh recover` |
| `start.sh` no encuentra puertos | cables/by-id cambiaron | Gio revisa USB; el script lista los puertos disponibles |
| Pose del robot mal en el mapa | AMCL mal ubicado | `2D Pose Estimate` en RViz (por VNC) |
| Sin ssh ni Tailscale | NUC apagada/sin red | Gio ve la NUC; plan B: corrida grabada |

**Plan B obligatorio:** corrida completa grabada (rosbag + video).

## Qué pedirle a Gio
Celular cargando y con datos; hotspot sin ahorro de batería; celular fijo junto a la NUC; segundo celular con el mismo nombre y contraseña (`GalaxyGio`); presencia física junto al robot con el paro a la mano; y ser quien confirma verbalmente cada `SI`.

## Límites conocidos (decirlos, no esconderlos)
- Depende de un celular ajeno: punto único de falla.
- No se puede arrancar el robot ni reiniciar sus placas a distancia: eso exige a alguien en persona.
- Con el brazo, una rutina autónoma continúa si se pierde el enlace; la seguridad es el paro físico y quien lo vigila.
- Los scripts no se han corrido en la NUC real hasta completar la preparación.
