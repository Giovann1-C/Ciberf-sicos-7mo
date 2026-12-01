# Datos experimentales y de simulación de la base móvil (índice trazable)

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude).
> **Los archivos originales no se movieron ni se copiaron:** se enlazan en su ubicación de `proyecto-reto/` para
> conservar la trazabilidad y no duplicar datos. Se conservan todos los ensayos, incluidos los fallidos.

## 1. Ensayos experimentales (hardware real)
| Fecha | Ensayo | Montaje | Archivos | Resultado | Estado |
|---|---|---|---|---|---|
| 2026-09-25 | Identificación a 12 V, 1 motor CHP 42GP-775, S32K312 + RoboClaw | Fuente de banco, límites de batería de 10–16 V | Act. 7.2 de M7 (entrega individual; **los CSV no están en el repositorio**) | 25/50/75/100 % de duty → 1042/2170/3293/4399 qpps (lineal). FOPDT: $G(s)=\dfrac{4400\,e^{-0.028s}}{0.104s+1}$ [qpps por fracción de duty]. PI por SIMC con τ_c = 0.05 s | CONFIGURACIÓN HISTÓRICA (S32K312) |
| 2026-10-03 | Laboratorio NXP + RoboClaw: telemetría y velocidad con el **PID interno del RoboClaw** | Batería del AMR a 23.6 V, 1 motor armado | [`ensayos/2026-10-03-laboratorio-nxp/`](../proyecto-reto/08-software/control/ensayos/2026-10-03-laboratorio-nxp/): `lectura_01/02.csv` (55 s), `ensayo_01/02.csv` (58 s), `ensayo_03.csv` (600 s) | Lecturas válidas. Consignas de 100/200/3000/5000 qpps; máximo medido de 5050 qpps; 362 428 cuentas acumuladas | IMPLEMENTADO Y VALIDADO (configuración histórica: PID del RoboClaw) |
| 2026-11-06 | Banco FRDM + 1 RoboClaw (0x80), 2 motores sin rueda, 24.4 V | LPUART4, *Swap Encoders* | [`datos/2026-11-06-banco-un-roboclaw/`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/): `step_w{0,1}_d{1500,2500,3500}.csv`, `pid_w{0,1}_ref0.8.csv` | K = 4.297e-4 / 4.298e-4; d₀ = 297 / 312; τ = 12 / 11 ms; θ = 29 ms. PI: t₉₀ = 70 ms, régimen de 0.800 rad/s | IMPLEMENTADO Y VALIDADO |
| 2026-11-07 | Banco con 2 RoboClaw: ruedas RL y RR sin rueda, 24 V | Unidad 1 en LPUART11 | [`datos/2026-11-07-banco-dos-roboclaw/`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/): `step_w{2,3}_d*.csv`, `pid_w{2,3}_ref0.8.csv`, `pid_w{2,3}_ref0.8_antiwindup.csv` | K = 4.26e-4 / 4.29e-4; d₀ ≈ 275 / 340; régimen a 3500: 1.37 / 1.36 rad/s. Sobrepaso: 53/72 % sin anti-windup por retardo y 17/21 % con él | IMPLEMENTADO Y VALIDADO |
| 2026-11-07 | **Fallos encontrados** | — | README del banco | GND del encoder de RL suelto (contaba 0); cable de la LPUART11 roto (0/8 en `loop 1`) | Registrado |
| 2026-11-16 | 4 ruedas montadas en el chasis, sin apoyar, fuente de 24 V | 2 RoboClaw | **Sin CSV**; registro en la bitácora del equipo | Signos del mapa de ruedas confirmados. Pérdida de transacciones de ~7 % (trasero) y ~0.1 % (delantero). 25 s sin corte con reintentos | IMPLEMENTADO, PENDIENTE DE VALIDACIÓN (sin datos crudos guardados) |
| 2026-10-15 | **Ensayo fallido de impresión:** 12 rodillos de TPU de pie | Bambu X2D y P2S | [`impresion-rodillos-tpu.md`](../proyecto-reto/04-fabricacion/impresion-rodillos-tpu.md) | Fallan a ~20 % de la altura (z ≈ 13 mm) | Registrado. Después los rodillos se hicieron de PETG con termofit texturizado (CONFIGURACIÓN HISTÓRICA del TPU) |
| 2026-10 | Banco de tolerancias PETG | — | [`banco-tolerancias.md`](../proyecto-reto/04-fabricacion/banco-tolerancias.md) | Impreso; **resultados sin registrar** | PENDIENTE |

### Análisis posterior (2026-11-30)
[`analisis_pid_banco.py`](analisis_pid_banco.py) lee los CSV de PI sin modificarlos y calcula las métricas. Salida:

| Archivo | n | Pico [rad/s] | Sobrepaso | t₉₀ | Régimen |
|---|---|---|---|---|---|
| `2026-11-06/pid_w0_ref0.8` (FL) | 320 | 1.045 | 31 % | 70 ms | 0.800 |
| `2026-11-06/pid_w1_ref0.8` (FR) | 320 | 1.030 | 29 % | 70 ms | 0.800 |
| `2026-11-07/pid_w2_ref0.8` (RL) | 320 | 1.221 | 53 % | 120 ms | 0.800 |
| `2026-11-07/pid_w2_ref0.8_antiwindup` (RL) | 320 | 0.934 | 17 % | 140 ms | 0.800 |
| `2026-11-07/pid_w3_ref0.8` (RR) | 320 | 1.379 | 72 % | 120 ms | 0.802 |
| `2026-11-07/pid_w3_ref0.8_antiwindup` (RR) | **203** | 0.970 | 21 % | 140 ms | 0.800 |

**Observaciones:**
- El archivo de RR con anti-windup tiene menos muestras (203 contra 320): la captura quedó más corta. Su régimen se calcula con menos datos.
- **Todas las rad/s usan 4096 ticks/vuelta provisionales.**

### Advertencia sobre la comparabilidad
El modelo del 2026-09-25 (τ = 104 ms, θ = 28 ms, en qpps por fracción de duty, a 12 V, S32K312) **no es comparable**
con el de noviembre (τ ≈ 12 ms, θ ≈ 29 ms, en rad/s por cuenta de duty, a 24 V, S32K344, con filtro de velocidad):
cambian la tensión, las unidades, el método y la cadena de medición. **La diferencia en τ no está explicada:
PENDIENTE DE CONFIRMACIÓN.** No deben mezclarse en una misma tabla del artículo sin aclararlo.

## 2. Resultados de simulación (no son mediciones)
| Fecha | Simulación | Archivos | Resultado |
|---|---|---|---|
| 2026-09-09 | Memoria de cargas de la rueda (cálculo) | [`rueda-mecanum-cargas-y-estudio-1.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md) | F_rod = 228 N (35 kg) |
| 2026-10-01 | Capacidad estimada (cálculo) | [`rueda-mecanum-capacidad-estimada.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-capacidad-estimada.md) | Diseño: 482 N; FS contra vuelco de 1.7 |
| 2026-10-01 | FEA de la rueda V6 (SolidWorks Simulation) | [`rueda-mecanum-simulacion-fea.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md), imágenes en [`imagenes-cad/`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/) | FS del hub de 3.9; raíz de la oreja ~1.2 entre capas |
| 2026-11-04 | Nav2 de lazo cerrado con MCU y LiDAR falsos | [`seguimiento-fases.md`](../proyecto-reto/08-software/navegacion/seguimiento-fases.md) | 5/5 (laptop) y 3/3 (NUC) llegadas; puente de 40 % → 19 % de CPU |
| 2026-11-05 | Firmware en PC (simulador POSIX) contra la NUC | [README del firmware](../proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md) | Sigue v_y = 0.201 m/s y ω_z = 0.502 rad/s; paro y watchdog frenan; 26 comprobaciones de bring-up |

## 3. Mediciones recomendadas (no realizadas)
1. **Ticks por vuelta de rueda.** Marcar la rueda, dar una vuelta y leer `enc`. Es prioritaria: sin ella ningún rad/s es absoluto.
2. **Radio efectivo y $k = l_x + l_y$.** Medir con una cinta de 3–5 m de recorrido y con un giro de 360°.
3. **Masa real** total y por subsistema.
4. **Reidentificación y PI con el robot apoyado**, con la batería y con carga de 0, 2 y 5 kg.
5. **Velocidad máxima real**, corriente por motor y autonomía de la batería.
6. **Error de odometría** en un cuadrado de 1 m (5 repeticiones).
7. **Frecuencia real del lazo** con 4 ruedas y tasa de errores CRC/UART con motores girando, guardando el CSV de `diag`.
8. **Latencia** CMD → rueda.
9. **Prueba de carga estática** de la plataforma.
