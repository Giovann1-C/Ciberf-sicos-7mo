# Control de los motores con la FRDM-A-S32K344: etapa por etapa

Punto de partida (2026-11-05): dos RoboClaw 2x45A y 4 motores conectados entre sí, **nada conectado a la FRDM**.
Meta: PI de velocidad por rueda corriendo en la tarjeta, listo para que la NUC mande `cmd_vel`.

Cada etapa tiene una **prueba de aceptación**. No pases a la siguiente sin cumplirla.
Todo el código ya se probó contra un simulador de PC (ver README); lo que **no** se ha probado es la placa real.

```
        NUC ──USB──► FRDM-A-S32K344 ──UART 3.3 V──► RoboClaw 0x80 ──► motores FL, FR
       (más tarde)   (consola o protocolo)          RoboClaw 0x81 ──► motores RL, RR
                          │  CAN
                          └────────► brazo
```

## Etapa 0 · Seguridad y preparación (30 min)

1. **Robot en bloques**: las cuatro ruedas en el aire, sin tocar el piso ni nada.
2. **Paro de emergencia a la mano** y probado: debe cortar la potencia de los RoboClaw.
3. Alimenta primero solo la lógica y deja los motores libres. Si el paro corta la batería de potencia, pruébalo ahora con un motor girando desde Motion Studio.
4. Configura **cada RoboClaw con Motion Studio** (por USB, desde tu PC), uno por uno:
   - Modo de control: **Packet Serial**.
   - Dirección: **0x80** al primero y **0x81** al segundo (se distinguen por esto).
   - Baud: **115200**. A 38400 el ciclo de lectura de encoders no cabe en 10 ms.
   - Encoders: tipo **cuadratura**, uno por motor, y comprueba en Motion Studio que el contador sube al girar.
   - Límites: corriente máxima por motor y voltaje mínimo de batería para tu LiFePO4.
   - **Serial timeout**, si tu versión lo ofrece: 500 ms, para que el RoboClaw frene solo si deja de oír a la FRDM.
   - (Los nombres exactos de las pestañas cambian con la versión de Motion Studio.)
5. Anota qué rueda es cuál. Convención del proyecto: **FL, FR, RL, RR = ruedas 0, 1, 2, 3**, mirando al robot desde atrás, **x hacia adelante**.
   Asignación inicial: RoboClaw 0x80 → FL (M1) y FR (M2); RoboClaw 0x81 → RL (M1) y RR (M2).
   Si en tu robot es otra, cámbiala en `AMR_WHEEL_MAP` de `core/amr_config.h`.

**Aceptación:** con Motion Studio giras cada motor y el encoder cuenta; el paro corta la potencia.

## Etapa 1 · Conectar un solo RoboClaw (30 min)

Empieza con **solo el RoboClaw 0x80**. El segundo se conecta en la etapa 4.

| Señal | FRDM-A-S32K344 | RoboClaw |
|---|---|---|
| TX de la FRDM | **J2-7** (PTB16) | **S1** |
| RX de la FRDM | **J2-5** (PTB17) | **S2** |
| GND | **J2-13** | **GND del conector de señales** (junto a S1/S2; no el borne de potencia) |

- La lógica de la FRDM es de **3.3 V** (VDD_HV_A). La entrada S1 del RoboClaw acepta 3.3 V.
- **Mide la salida S2 antes de conectarla**: con el RoboClaw energizado, S2 en reposo (multímetro contra GND). Si lee **3.3 V o menos**, conéctala directo (así fue en tu proyecto RoboClaw-NXP). Si lee **~5 V**, pon un divisor (1 kΩ en serie y 2 kΩ a GND) antes de la FRDM, porque el pin de la FRDM no tolera 5 V.
- Pon una **resistencia de 1 kΩ en serie** en cada S2 aunque lea 3.3 V: protege la FRDM si se cruzan dos salidas al unir los dos RoboClaw.
- Comparte **un solo GND** entre la FRDM, la lógica de los RoboClaw y la batería. Sin GND común no hay comunicación fiable.
- **No conectes** 5 V entre las placas: la FRDM se alimenta por USB-C (J11).
- Verifica con la FRDM apagada que **PTB16 y PTB17 estén en J2-7 y J2-5** mirando la serigrafía de la placa (el manual los muestra en la figura 26).

**Aceptación:** cableado revisado dos veces; el voltaje de S2 en reposo anotado.

## Etapa 2 · Primer firmware: la consola de bring-up (1 h)

1. En **S32 Design Studio**: *New S32DS Application Project*, procesador **S32K344**, SDK RTD. Mejor en una ruta **sin espacios** (por ejemplo `C:\s32\amr_fw`).
2. Abre el `.mex` y configura (el README del firmware tiene el detalle):
   - **Lpuart_Uart** instancia **6**, 115200, 8N1: la consola por el USB-C del depurador (PTA15 RX / PTA16 TX, ya cableados en la placa).
   - **Lpuart_Uart** instancia **4**, 115200, 8N1: el RoboClaw (PTB16 TX / PTB17 RX). En *Pins*, comprueba que PTB16 ofrece `LPUART4_TX` y PTB17 `LPUART4_RX`. Si no, elige otro par de LPUART del conector J2 y cambia `amr_board.h`.
   - **Siul2_Dio**: pon Identifier a `LED_GREEN` (PTA30), `LED_BLUE` (PTA31), `LED_RED` (PTA29) como salidas, y `ESTOP_IN` como entrada con pull-up. Si todavía no vas a usar el CAN, pon `AMR_CAN_ENABLED 0` en `amr_board.h` para ahorrarte esa configuración hoy.
3. Copia `core/*` y `port/s32k3_rtd/*` a `src/`. En `amr_config.h` deja **`AMR_FIRMWARE_MODE = AMR_MODE_BRINGUP`** (es el valor por defecto).
4. Compila, flashea con el depurador por **J11 (USB-C)**.
5. Abre la consola: **Tera Term** o **PuTTY** en el COM de la placa, **115200 8N1**, "Receive: CR+LF". O con el cliente incluido:

```powershell
pip install pyserial
python tools\fwconsole.py COM5
```

6. Debe aparecer `== AMR bring-up (FRDM-A-S32K344) ==` y el prompt `>`. Escribe `help`.

**Aceptación:** ves el prompt y `help` responde. Si no hay texto, revisa el baud, que sea el COM de la placa, y que `JP11` esté en 1-2.

## Etapa 3 · Hablar con el RoboClaw, sin mover nada (15 min)

```
> ver
RoboClaw unidad 0 dir 0x80: RoboClaw ST 2x45A v4.x.x
RoboClaw unidad 1 dir 0x81: SIN RESPUESTA (...)      <- normal: aún no está conectado
> bat
RoboClaw unidad 0: 24.6 V
> enc
ticks FL FR RL RR: 0 0 0 0
```

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `SIN RESPUESTA` en la unidad 0 | TX/RX cruzados o sin GND | Intercambia S1/S2; confirma el GND común |
| Basura o `[CRC MALO]` | Baud distinto | El RoboClaw y el LPUART4 deben decir lo mismo |
| Responde solo a veces | Cable largo o ruido de los motores | Acorta, trenza TX con GND, aleja de los cables de potencia |
| `bat` da un voltaje raro | Mide la batería de potencia, no la lógica | Compáralo con un multímetro |
| La dirección no coincide | Motion Studio dice otra | Ponla en 0x80 o cambia `AMR_RC_ADDR_0` |

**Aceptación:** `ver` muestra el nombre del RoboClaw y `bat` coincide con tu multímetro (±0.3 V).

## Etapa 4 · Encoders y signos (45 min)

1. `encw 20` y **gira cada rueda a mano**, hacia adelante: los ticks de **esa** rueda deben **subir**.
2. Si bajan: `sign W 1 -1` (cambia el signo del encoder de la rueda W). Repite.
3. **Ticks por vuelta**: pon una marca en la rueda, gira **exactamente una vuelta** y lee los ticks. Anota el número y ponlo en `AMR_TICKS_PER_REV` (y `ticks/vuelta` de `map` lo confirma).
4. Conecta el segundo RoboClaw en el **mismo UART** (modo multi-unidad del fabricante):
   - En Motion Studio, a **los dos**: Packet Serial, 115200, **Multi-Unit Mode activado** (S2 pasa a drenador abierto
     y solo transmite la unidad a la que se le habla). Direcciones 128 (0x80) y 129 (0x81). Swap Encoders según cableado.
   - FRDM J2-7 (TX) → S1 de **los dos**. S2 de **los dos** unidos → J2-5 (RX), con **una** resistencia de pull-up de
     **2.2 kΩ a 3.3 V** de la FRDM (nunca a 5 V: el pin no lo tolera). GND de los dos RoboClaw y de la FRDM unidos.
   - En `amr_config.h`: `AMR_RC_ACTIVE_MASK 0x3u`. Con el segundo conectado, `ver` debe mostrar las dos unidades.
   - Alternativa sin multi-unidad: otro LPUART para la unidad 1 (cambia `AMR_RC1_*` en `amr_board.h`).

**Aceptación:** adelante = ticks positivos en las cuatro ruedas; `AMR_TICKS_PER_REV` medido.

## Etapa 5 · Mover los motores en lazo abierto (30 min)

Siempre con el robot en bloques y la mano cerca del paro. El tope de la consola es 4000 de 32767 (12 %).

```
> duty 0 800 1500        rueda 0 con duty 800 por 1.5 s; cualquier tecla la detiene
```

1. Sube el duty de 300 en 300 hasta que la rueda arranque: ese es el **duty mínimo** (zona muerta).
2. Con duty **positivo** la rueda debe girar **hacia adelante** y los ticks subir. Si gira al revés: `sign W -1 1`. Si gira bien pero los ticks bajan: `sign W 1 -1`.
3. Repite para las cuatro ruedas. `map` muestra los signos finales.
4. Prueba que `stop`, cualquier tecla y el paro de emergencia detienen la rueda.

**Aceptación:** las cuatro ruedas giran hacia adelante con duty positivo y reportan ticks positivos.

## Etapa 6 · Identificar el motor (45 min)

Para cada rueda, tres escalones a distinto duty (la consola registra y para sola):

```
> step 0 2000 1500       > step 0 3000 1500       > step 0 4000 1500
```

Guarda cada salida en un archivo (`paso_2000.csv`, ...; copia desde la terminal, o usa `fwconsole.py`) y corre:

```powershell
python tools\ident_pid.py paso_2000.csv paso_3000.csv paso_4000.csv
```

Te da `K` (rad/s por unidad de duty), `tau`, el retardo, la **zona muerta** y una línea lista:

```
gains 1488.8 14181.9 1488.8 600.3        (kp ki kff db)
```

Si los escalones no llegan a régimen, sube los milisegundos. Si el motor ya se mueve a 2000, usa duty más bajos (1500, 2000, 2500).
En el simulador, el mismo método recuperó K con 0.06 % de error y la zona muerta exacta.

**Aceptación:** `w_ss` crece con el duty de forma casi lineal (después de la zona muerta) y `tau` sale parecido en los tres.

## Etapa 7 · El PI en la tarjeta (1 h)

```
> gains 1488.8 14181.9 1488.8 600.3
> pid 0 2.0 2500           referencia 2 rad/s por 2.5 s; registra t,ref,w,duty,ticks
```

Criterios para dar por bueno el PI (ajusta `ref` a unos 30 a 50 % de la velocidad máxima de la rueda):

| Criterio | Meta |
|---|---|
| Error en régimen | < 5 % |
| Sobreimpulso | < 20 % |
| Tiempo al 90 % | < 400 ms |
| Sin oscilación sostenida | sí |

Ajuste fino a mano:
- **Oscila** o vibra: baja `kp` a la mitad, o sube `--lambda` en `ident_pid.py`.
- **Llega lento** o se queda corto: sube `ki`.
- **Se atora al arrancar**: sube `db` (zona muerta) de 50 en 50.
- **Sobreimpulso al subir la referencia**: en marcha la referencia sube con rampa de 40 rad/s²; en la consola `pid` es un escalón.

Haz la prueba a **dos o tres velocidades** y en **ambos sentidos** (ref negativa), y en **cada rueda**: es normal que las ruedas del lado derecho necesiten una zona muerta distinta. Si difieren mucho, anótalas; hoy hay un solo juego de ganancias para las cuatro.

**Aceptación:** los criterios se cumplen en las cuatro ruedas a dos velocidades distintas.

## Etapa 8 · Pasar a modo marcha con la NUC (1 h)

1. En `amr_config.h` pon los valores medidos: `AMR_PID_KP/KI/KFF/DEADBAND`, `AMR_TICKS_PER_REV`, `AMR_WHEEL_MAP` (signos de `map`), y el baud/direcciones si cambiaron.
2. Pon **`AMR_FIRMWARE_MODE = AMR_MODE_RUN`**, compila y flashea. La consola de texto desaparece: el mismo puerto habla el protocolo binario.
3. Conecta la FRDM a la NUC por USB. En la NUC:

```bash
~/nuc/03-udev-mcu.sh --listar
~/nuc/03-udev-mcu.sh VID:PID SERIAL
```

   Para esto copia primero la carpeta `firmware-frdm-s32k344` y `amr_ws` actualizados (ver README).

4. Ruedas todavía en el aire:

```bash
ros2 launch amr_bringup robot.launch.py
ros2 topic echo /diagnostics --field status          # debe decir 'ok'
ros2 topic pub -r 20 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1}}"
```

5. Comprueba: `vx>0` las cuatro adelante; `vy>0` FL y RR hacia atrás, FR y RL hacia adelante; `wz>0` las izquierdas atrás y las derechas adelante. Si algo está al revés, cambia el signo en `AMR_WHEEL_MAP`.
6. Corta los comandos (Ctrl+C del `topic pub`): a los 250 ms las ruedas deben frenar solas. Desconecta el USB: igual.

**Aceptación:** `/odom` sigue a `/cmd_vel`, el watchdog frena y el paro corta.

## Etapa 9 · Piso y calibración (después)

Con el robot en el piso: guía `navegacion/guia-nuc-ros2.md`, fase 3. Avanza 2 m medidos y ajusta `wheel_radius`; gira 360° y ajusta `lx + ly`.

## Cuando algo sale mal

| Síntoma | Qué mirar |
|---|---|
| La rueda da tirones | `kp` o `ki` altos; ruido de encoder; el baud de 38400 (ciclo > 10 ms) |
| `ERR roboclaw no confirmo el paro` | Se cayó la comunicación: usa el **paro físico** |
| `STOP (RoboClaw no contesta)` en una prueba | Cable, GND o ruido; la consola detuvo todo a propósito |
| Las dos ruedas del mismo RoboClaw giran juntas al mandar una | `AMR_WHEEL_MAP` repite la unidad/motor |
| Velocidad medida muy ruidosa | Pocas cuentas por ciclo: confirma `AMR_TICKS_PER_REV`; sube `AMR_SPEED_LPF_ALPHA` hacia 0.2 (más filtro) |
| El PI funciona a una velocidad y a otra no | La zona muerta cambia con el sentido: mide `db` por separado en cada sentido |
