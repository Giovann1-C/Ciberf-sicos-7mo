# AMR mecanum del Reto: integración NUC/ROS 2 ↔ FRDM-A-S32K344 (paquete para Linux)

Este paquete lo generó otro Claude en la PC Windows de Rodrigo (primera versión 2026-11-12, **actualizado 2026-11-17** con los motores ya montados en el chasis). Tú trabajas en su
**Linux Mint 22 (base Ubuntu 24.04 "noble")** y tu trabajo es ayudarle a avanzar la parte de la NUC.
Lee este archivo completo antes de tocar nada.

## Quién y cómo
- Rodrigo Herrera, Ingeniería Mecatrónica 7° semestre (Tec). **Habla en español**, directo, sin relleno.
  Prefiere ecuaciones, pasos concretos y comandos listos para copiar. Para su pronombre usa neutro si hace falta.
- Una acción a la vez; da cada comando en un bloque de código aparte.

## Reglas que NO se negocian
1. **Pide aprobación explícita antes de cualquier comando que mueva motores** (jog, duty, step, pid, un `/cmd_vel`
   hacia hardware real, `systemctl enable` del servicio). Con el firmware simulado no hace falta.
2. **Contraseñas y `sudo`: los escribe él.** Nunca los pidas por chat ni los guardes. Dile qué comando correr.
3. **No modifiques la configuración de la NUC de sus compañeros** (red, VNC, usuarios). Aquí solo se trabaja en esta
   máquina Mint; la NUC real se toca únicamente si Rodrigo lo pide.
4. El repo del equipo `Giovann1-C/Ciberf-sicos-7mo` es **público**. Nada de contraseñas, llaves ni datos personales
   en archivos que luego se suban. Rodrigo hace `git push` él mismo.
5. Sin hardware conectado no inventes resultados: di "no probado en el robot real".

## Qué es el sistema
```
 NUC / Mint ── ROS 2 Jazzy: Nav2, SLAM, LiDAR, amr_bridge
     │  USB (protocolo binario, 115200 baud en modo marcha)
 FRDM-A-S32K344 ── firmware C: PI por rueda, cinemática mecanum, watchdog, paro, CAN al brazo
     │  LPUART4 (0x80: FL, FR)        LPUART11 (0x81: RL, RR)    Packet Serial
 RoboClaw 2x45A ×2 ── 4 motores con encoder
```
- **La NUC solo manda velocidad del cuerpo** `(vx, vy, wz)` en `/cmd_vel` (`Twist`, marco del robot, m/s y rad/s;
  vx adelante, vy izquierda, wz antihorario). **El firmware hace la cinemática inversa y el PI por rueda.**
  La NUC hace la cinemática directa para `/odom`. Mismas fórmulas en `firmware/core/amr_app.c` y `amr_ws/src/amr_bridge/amr_bridge/kinematics.py`.
- Orden de ruedas siempre: **FL, FR, RL, RR** (0..3).
- Protocolo (`amr_ws/.../protocol.py` y `firmware/core/amr_proto.c`): `0xAA 0x55 | len | tipo | payload | CRC16-CCITT`.
  `CMD 0x01` NUC→MCU (seq, vx, vy, wz) a 50 Hz; `STATE 0x02` MCU→NUC (t_ms, w[4], ticks[4], flags, vbat);
  `CAN_TX 0x10` / `CAN_RX 0x11` para el brazo. **Watchdog del MCU: 250 ms sin CMD ⇒ frena.**
- Geometría **provisional**: `r = 0.0747 m`, `lx = 0.25 m`, `ly = 0.28 m` (en `firmware/core/amr_config.h`,
  `amr_ws/src/amr_bringup/config/amr.yaml` y el xacro; deben coincidir los tres). Se calibrarán con el robot armado
  (avanzar una distancia medida ⇒ `r`; girar 360° ⇒ `lx+ly`).
- Dos modos del firmware (`AMR_FIRMWARE_MODE` en `amr_config.h`): **BRING-UP** (consola de texto a 115200 por el USB
  de la placa; es el que se usa para HMI/consola) y **RUN** (protocolo binario con la NUC; probado con una sonda en Windows, falta con el puente ROS 2).

## Estado a 2026-11-17 (lo que sí está probado)
| Qué | Estado |
|---|---|
| Firmware en C: pruebas del núcleo y de la consola | ✅ pasan en PC (`firmware/port/posix`) |
| Stack ROS 2 (`amr_bridge`, `amr_mission`) | ✅ 21 + 10 pruebas unitarias |
| Lazo completo sin hardware: `/cmd_vel` → puente → firmware simulado → `/odom` | ✅ `scripts/02-probar-sin-hardware.sh` |
| FRDM + 2 RoboClaw + **4 motores con ruedas en el chasis** (consola/HMI por USB J11, 115200) | ✅ **probado en Windows el 2026-11-16**: las 4 ruedas avanzan hacia adelante con referencia positiva y el PI las regula (1.5 rad/s, **25 s seguidos sin cortes**) |
| Firmware en modo RUN en la placa (CMD/STATE) | 🟡 probado con la sonda en Windows (2026-11-12). Falta con el puente ROS 2 desde Linux y con el robot moviéndose |
| Calibración de `r` y `lx+ly`, ticks por vuelta reales | ⬜ pendiente (los valores del CAD, lx .2576, ly .1993, r .0845, aún no están en el firmware) |
| LiDAR, SLAM, Nav2 con robot real, docking | ⬜ pendiente |

### Lo que se aprendió con los motores en el chasis (2026-11-16)
- **Signos fijados** en `AMR_WHEEL_MAP` (`firmware/core/amr_config.h`): FL `{0,1,-1,-1}`, FR `{0,2,+1,+1}`, RL `{1,2,-1,-1}`,
  RR `{1,1,+1,+1}`. Motor y encoder se invierten juntos. Confirmado a ojo por Rodrigo ("hacia adelante").
- **Ruedas traseras recableadas:** en el RoboClaw 0x81, **RR va en M1/EN1 y RL en M2/EN2**. El mapa ya lo refleja.
- **Ruido en el UART de los RoboClaw cuando giran los motores.** Con las 4 ruedas, el trasero (0x81) pierde ~7 % de las
  transacciones (timeout/crc) y el delantero ~0.1 %. Antes de este fix el firmware frenaba tras "un rato" porque 5 fallos seguidos
  detenían todo. Ahora hay **reintento inmediato (2 por ciclo, `AMR_RC_RETRIES_PER_CYCLE`) y `AMR_RC_MAX_FAILS = 10`**.
  El ruido NO está resuelto de raíz: faltan capacitores de 0.1 µF en los motores y revisar el cableado de señal/GND del trasero.
- **Comando `diag`** en la consola de bring-up: contadores por unidad (`ok timeout parcial crc nack`), el último error y cuántas
  transacciones salvó el reintento. `diag r` los pone en cero. Se imprime solo cuando una prueba se corta por "RoboClaw no contesta".
  Léelo antes de culpar al firmware: `timeout` = no llegó nada, `crc`/`parcial` = ruido en la línea.
- **Fuente de laboratorio de 24 V, no batería.** Si el voltaje que reporta `bat` sale de 22.5–26.5 V, los RoboClaw entran en alarma
  (LED rojo) y no mueven nada. Las pruebas automáticas deben negarse a mover motores fuera de ese rango.
- **LPUART del enlace = LPUART6 (el USB J11), TEMPORAL.** Otros equipos usan la 6; el destino es **LPUART13** por adaptador
  USB-UART (J2-18 TX, J2-20 RX, J2-13 GND); cambia solo tres líneas en `firmware/port/s32k3_rtd/amr_board.h`. En Linux el USB de la
  placa es `/dev/ttyACM0`; el adaptador sería `/dev/ttyUSB0` (usa `nuc/03-udev-mcu.sh` para `/dev/amr_mcu`).
- Si el firmware se queda mudo, revisa que se compiló en el modo correcto (BRING-UP para HMI/consola, RUN para la NUC):
  `AMR_FIRMWARE_MODE` en `amr_config.h`, y que no haya un `-DAMR_FIRMWARE_MODE=1` en el proyecto de S32DS.

## Pendientes conocidos de hardware (no los "arregles" desde aquí)
- **Ruido en el UART del RoboClaw trasero** (ver arriba): capacitores en los motores, GND de señal directo, cables de señal lejos de la potencia.
- **Serial Timeout en Motion Studio** de los dos RoboClaw (~0.2 s): si dejan de oír comandos siguen con el último duty. Importante en modo RUN.
- Encoders: un cable cortado o mal prensado da síntomas raros (cuenta ±1, o se mueve el contador de otra rueda). Prueba de oro con los
  motores **parados**: girar cada rueda a mano una vuelta y ver `enc`: deben salir ~4096 ticks en SU columna.
- Cables delgados y quick connectors: un falso contacto en GND/S1/S2 apaga las dos unidades a la vez.
- Calibrar `r` y `lx+ly` con el robot en el piso (avanzar una distancia medida ⇒ `r`; girar 360° ⇒ `lx+ly`).
- RoboClaw: 115200 baud, direcciones 0x80 (FL, FR) y 0x81 (RL, RR), Packet Serial.

## Qué hay en el paquete
```
CLAUDE.md            este archivo
LEEME.md             instrucciones cortas para Rodrigo
scripts/             01-preparar-mint.sh, 02-probar-sin-hardware.sh, 03-detectar-frdm.sh
amr_ws/              workspace ROS 2 (amr_bridge, amr_description, amr_bringup, amr_sim, amr_navigation, amr_mission)
firmware/            core/ (C portable), port/posix (simulador amr_fw_sim), tests/, tools/ (consola, HMI), docs/, datos/
nuc/                 00-diagnostico, 02-ros-jazzy, 03-udev-mcu, 04-servicio-systemd
docs/                guia-nuc-ros2.md (arquitectura y fases), seguimiento-fases.md
```
`firmware/port/s32k3_rtd/` solo trae `amr_board.h` (qué LPUART/pines usa) y `hal_s32k3.c`; el proyecto de S32 Design Studio vive en Windows y **no se compila aquí**.

## Primeros pasos (en orden)
1. `bash scripts/01-preparar-mint.sh --rviz`, luego cerrar sesión y entrar (grupo `dialout`). Rodrigo teclea el `sudo`.
2. `bash scripts/02-probar-sin-hardware.sh`. Debe terminar en "TODO BIEN". Si falla, el log queda en la ruta que imprime.
3. Con la FRDM por USB (J11): `bash scripts/03-detectar-frdm.sh`. Solo lee `ver`, `bat`, `map`; no mueve nada.
   En Linux aparece como `/dev/ttyACM0`. Si dice "permiso denegado": `dialout` o ModemManager.
4. Regla udev estable: `bash nuc/03-udev-mcu.sh --listar` y luego `bash nuc/03-udev-mcu.sh VID:PID SERIAL` ⇒ `/dev/amr_mcu`.
5. **Siguiente objetivo real:** probar el firmware en **modo RUN** con la placa. Eso exige que Rodrigo recompile y
   flashee en S32DS (Windows) con `AMR_FIRMWARE_MODE = AMR_MODE_RUN`. **Baud: 115200** (verificado en la placa el 2026-11-12: con RUN el firmware manda `STATE` limpio y acepta `CMD`; el yaml ya dice `baud: 115200`). Subir el baud por código (`AMR_NUC_BAUD`) no tuvo efecto y 921600 daría 3.6 % de error; no insistas sin leer `g_nuc_baud` con el depurador.
   y mirar `/diagnostics` y `/odom` **sin motores energizados** (RoboClaw sin potencia) antes de mover nada.
6. Los motores YA están en el chasis (el RR ya cuenta bien). Con el robot en el aire y aprobación de Rodrigo: prueba con el HMI
   (perfil "Adelante", magnitud baja) y mira `diag`. Luego calibrar `r` y `lx+ly` en el piso, bajar el ruido del UART trasero, y recién ahí Nav2 con LiDAR.

## Herramientas útiles
- Consola del firmware: `python3 firmware/tools/fwconsole.py /dev/ttyACM0` (comandos `ver bat enc encw duty step pid gains sign limit map scan loop jog diag`; cualquier tecla detiene una prueba).
- HMI de las ruedas (tkinter): `python3 firmware/tools/hmi_ruedas.py` (detecta la FRDM sola; o pasa el puerto) — sliders por rueda, perfiles de dirección
  (`perfiles_direccion.py`: adelante, atrás, laterales, giros, diagonales) y panel de cinemática (vx, vy, wz). Hombre muerto de 600 ms en el firmware. **Mueve motores: pide aprobación.**
- Simulador del firmware: `firmware/port/posix/amr_fw_sim --link /tmp/amr_mcu` (modo marcha) o `--bringup` (consola). `touch /tmp/amr_estop` simula el paro.
- Servicio de arranque: `bash nuc/04-servicio-systemd.sh` lo instala **sin activar**; activarlo es decisión de Rodrigo.

## Trampas ya encontradas
- El `02-ros-jazzy.sh` usa `UBUNTU_CODENAME` (no `VERSION_CODENAME`): en Mint la segunda dice `wilma`, no `noble`.
- `source /opt/ros/jazzy/setup.bash` falla con `set -u`; hazlo con `set +u`.
- Con ruta que tenga espacios, S32DS rompe includes (ya resuelto del lado Windows).
- Un solo programa puede tener abierto el puerto serie: cierra HMI/consola antes de lanzar el puente.
- Si algo se vuelve a salir de lo probado, díselo a Rodrigo en vez de asumir.

## Cómo devolver trabajo a la PC Windows
Los cambios que hagas aquí no llegan solos al repo. Dile a Rodrigo qué archivos tocaste (lista corta + por qué) o
genera un `git diff`/zip de solo lo modificado; él lo copia al repo del Reto en `proyecto-reto/08-software/`.
