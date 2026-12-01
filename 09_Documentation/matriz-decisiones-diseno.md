# Matriz de decisiones de diseño de la base móvil, con sus archivos de justificación

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude). Cada decisión enlaza a los archivos que la
> sustentan (cálculos, simulaciones, catálogo, control de cambios, ensayos y bitácoras). Los cambios **CC-00x** están
> registrados en el [plan PMBOK §cambios](../proyecto-reto/01-planeacion/pmi-plan-direccion-proyecto.md) y en el
> [resumen ejecutivo M3](../proyecto-reto/09-entregas/seguimiento-trazabilidad-m3/resumen-ejecutivo.md).
>
> **Tipo de justificación:**
> - **C:** cálculo.
> - **S:** simulación.
> - **E:** ensayo.
> - **K:** costo / plazo / disponibilidad.
> - **R:** requisito / rúbrica.
>
> Si una justificación no está documentada, se marca PENDIENTE DE CONFIRMACIÓN.
>
> Los archivos CAD (`.SLDPRT`, `.SLDASM`, `.SLDDRW`) **no están en git** por el `.gitignore`. Viven en la PC de Rodrigo
> (`Documents\CAD_y_Diseno\solid\7° semestre\AMR\`) y deben compartirse con Pack and Go por el almacenamiento del
> equipo (PENDIENTE DE CONFIRMACIÓN).

## Mecánica
| # | Decisión | Alternativa descartada | Justificación | Tipo | Archivos de soporte |
|---|---|---|---|---|---|
| M1 | Base holonómica con 4 ruedas mecanum en X | Diferencial | Movimiento lateral para acercarse de costado a las estaciones y hacer docking | R | [`carta-proyecto.md`](../proyecto-reto/01-planeacion/carta-proyecto.md), [`plan-de-trabajo.md`](../proyecto-reto/01-planeacion/plan-de-trabajo.md) |
| M2 | Ruedas mecanum de fabricación propia (CC-003, 2026-10-10) | Comprarlas (~$1,800 MXN/pieza en el catálogo) | No había proveedor en plazo; permite dimensionar según la carga | K, C | [`catalogo-materiales.csv`](../proyecto-reto/02-proveeduria/catalogo-materiales.csv) (`MEC-RUE-MECANUM-100`), [plan PMBOK](../proyecto-reto/01-planeacion/pmi-plan-direccion-proyecto.md) |
| M3 | Masa de diseño de 35 kg, K_d = 2.0, K_r = 1.33 | — | Estimación por subsistema (29.2 kg sin pieza) + margen | C | [`rueda-mecanum-cargas-y-estudio-1.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md), [`rueda-mecanum-capacidad-estimada.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-capacidad-estimada.md) |
| M4 | Alojamiento del eje del rodillo de 2 → 6 mm; rodillo de 65 → 57 mm | Mantener 2 mm | Era el eslabón débil (27–38 MPa contra 35 MPa) | C | [`rueda-mecanum-capacidad-estimada.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-capacidad-estimada.md) §3 y §5 |
| M5 | Rodillos de PETG con funda termoencogible (termofit) texturizada; tubo de aluminio por rodillo (aclarado el 2026-11-30) | PETG desnudo; TPU 95A impreso (planeado y luego abandonado); eje de acero Ø6.35 | El contacto de Hertz con PETG desnudo quedaba al límite (54–60 MPa contra ~56); la funda da la tracción. El TPU de pie falló al imprimir (M10). Por qué tubo de aluminio en lugar de acero: PENDIENTE DE CONFIRMACIÓN. **No hay cálculo de la configuración final** | C, E | Ídem §3; [`impresion-rodillos-tpu.md`](../proyecto-reto/04-fabricacion/impresion-rodillos-tpu.md) |
| M6 | Rodamientos R4-ZZ en lugar de bujes de PETG | Bujes de PETG | En la FEA, el buje llega a ~100 MPa en el caso B | S | [`rueda-mecanum-simulacion-fea.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md); imágenes [`comparacion_estudio_1..3.png`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/) |
| M7 | Redondeo en la raíz de la oreja de la cubierta | Esquina viva | Pico de 42–48 MPa en la FEA (FS ≈ 1.2 entre capas en operación) | S | [`rueda-mecanum-simulacion-fea.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md) (iteración 2) |
| M8 | Rueda v7 sin pieza central | V6 (pieza central + brida) | −33 % de PETG (590 → 397 cm³) y 2 piezas en lugar de 4; mismos rodillos y ejes | C, K | [`rueda-mecanum-v7.md`](../proyecto-reto/04-fabricacion/rueda-mecanum-v7.md), [`rueda-mecanum-v7-corte.png`](../proyecto-reto/04-fabricacion/rueda-mecanum-v7-corte.png) |
| M9 | Holguras de impresión (hexágono de 12.9, M5 de 5.15, eje de 6.5) | Cotas nominales | El FDM cierra los barrenos | E (pendiente de registrar) | [`banco-tolerancias.md`](../proyecto-reto/04-fabricacion/banco-tolerancias.md), [`registro-controles.md`](../proyecto-reto/05-calidad/registro-controles.md) |
| M10 | (CONFIGURACIÓN HISTÓRICA: rodillos de TPU) De 6 en 6 por placa, z-hop de 0.4, sin fuzzy skin | 12 de pie por placa | **Ensayo fallido** del 2026-10-15 | E | [`impresion-rodillos-tpu.md`](../proyecto-reto/04-fabricacion/impresion-rodillos-tpu.md) |
| M11 | Chasis de tubular de acero cal. 18 soldado | Perfil de aluminio 40×40 | El catálogo lo marca "descartado"; registra el tubular a $366 MXN el lote y el perfil a $420 MXN/m. **Motivo exacto PENDIENTE DE CONFIRMACIÓN** | K | [`catalogo-materiales.csv`](../proyecto-reto/02-proveeduria/catalogo-materiales.csv), [ficha `MEC-TUB-AC-CAL18-LOTE`](../proyecto-reto/02-proveeduria/fichas/MEC-TUB-AC-CAL18-LOTE/README.md), [`registro-of.csv`](../proyecto-reto/04-fabricacion/ordenes-fabricacion/registro-of.csv), [hoja viajera OF-2026-AGV-002](../proyecto-reto/04-fabricacion/hojas-viajeras/), [`registro-po.csv`](../proyecto-reto/03-compras/registro-po.csv), [OC-2026-006 (Marsa)](../proyecto-reto/03-compras/ordenes/) |
| M12 | Fixture de MDF (versión mínima) para barrenar los soportes de motor | Barrenar por cota | El chasis se soldó a mano con errores; garantiza que las 4 ruedas queden a la misma distancia y ahorra MDF | K | [`fixture-barrenos-mdf/README.md`](../proyecto-reto/04-fabricacion/fixture-barrenos-mdf/README.md) (+ DXF y PNG), [`fixture-barrenos-sup-mdf/README.md`](../proyecto-reto/04-fabricacion/fixture-barrenos-sup-mdf/README.md) |
| M13 | Dimensiones finales (684 × 465 × 191 mm, l_x = 257.6, l_y = 199.3) | — | Resultan del CAD; la razón de cada cota no está documentada | — | CAD `AMR_COMPLETO.SLDASM` (fuera de git), vistas en [`imagenes-cad/`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/), [`datos-moma-articulo/README.md`](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md), [`cad/README.md` del URDF](../proyecto-reto/08-software/navegacion/amr_ws/src/amr_description/cad/README.md) |

## Electrónica y control
| # | Decisión | Alternativa descartada | Justificación | Tipo | Archivos de soporte |
|---|---|---|---|---|---|
| E1 | 2 × RoboClaw 2x45A (CC-002, 2026-10-10) | "Driver 4CH" genérico | 2 canales por unidad, lectura de encoder integrada, Packet Serial y entrada de paro; los entregó el socio formador | K, R | [plan PMBOK](../proyecto-reto/01-planeacion/pmi-plan-direccion-proyecto.md), [`08-software/control/README.md`](../proyecto-reto/08-software/control/README.md) |
| E2 | PI propio en el MCU, no el PID del RoboClaw | PID interno del RoboClaw (usado el 2026-10-03) | La rúbrica evalúa el PI/PID propio | R | [`08-software/control/README.md`](../proyecto-reto/08-software/control/README.md) |
| E3 | MCU FRDM-A-S32K344 (desde el 2026-11-05) | S32K312 | Kit disponible con CAN (TJA1043), USB y Ethernet en la placa. **Motivo del cambio PENDIENTE DE CONFIRMACIÓN** | K | [ficha `INT-MIC-FRDM-S32K344`](../proyecto-reto/02-proveeduria/fichas/INT-MIC-FRDM-S32K344/README.md), [`hechos-frdm-a-s32k344.md`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/hechos-frdm-a-s32k344.md) |
| E4 | Lazo de 100 Hz y UART a 115 200 baud | 38 400 baud | Un ciclo de 54 B tarda ~14 ms a 38 400 y no cabe en 10 ms | C | [README del firmware](../proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md) (nota final) |
| E5 | Sintonía IMC/λ con prealimentación y zona muerta | SIMC del 2026-09-25 | Modelo identificado por rueda con zona muerta | C, E | [`ident_pid.py`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/tools/ident_pid.py), [banco del 2026-11-06](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/README.md) |
| E6 | Anti-windup por retardo | Solo anti-windup por saturación | Sobrepasos de 53/72 % en RL/RR, que bajaron a 17/21 % | E | [banco del 2026-11-07](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/README.md), [`analisis_pid_banco.py`](../08_Experimental_Data/analisis_pid_banco.py) |
| E7 | 2 reintentos por ciclo y falla a los 10 ciclos | 5 fallos y paro | ~7 % de transacciones perdidas con motores girando; con 5 fallos el robot se paraba | E | [02_Electronics §6](../02_Electronics/electronica-potencia-y-actuadores.md) |
| E8 | IMU MPU-6050 en LPI2C1 (PTC6/PTC7) | BNO055 (catálogo); PTA2/PTA3 | Es la IMU que tiene el equipo; PTA2/PTA3 no ofrecen LPI2C | K | [`imu-bno055.md`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/imu-bno055.md), [`amr_board.h`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/port/s32k3_rtd/amr_board.h) |
| E9 | Batería LiFePO4 de 24 V y 20 Ah | — | Coincide con la tensión de los motores y los drivers; la entregó el socio formador | K | [`catalogo-materiales.csv`](../proyecto-reto/02-proveeduria/catalogo-materiales.csv) (`POT-BAT-LIFEPO4`) |
| E10 | Motores CHP 42GP-775 (24 V, i = 49, 165 rpm) | — | Los entregó el socio formador. Par para el requisito: 3 N·m de diseño contra ~10 N·m de bloqueo (dato genérico) | K, C | [`catalogo-materiales.csv`](../proyecto-reto/02-proveeduria/catalogo-materiales.csv), [`rueda-mecanum-cargas-y-estudio-1.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md) |

## Software supervisor
| # | Decisión | Alternativa descartada | Justificación | Tipo | Archivos de soporte |
|---|---|---|---|---|---|
| S1 | Intel NUC prestada (CC-004, 2026-10-27) | SBC clase Jetson Orin Nano | Ahorra $12,000 MXN y 5 semanas; el MCU no puede correr ROS 2 | K | [ficha `INT-COM-SBC-ROS2`](../proyecto-reto/02-proveeduria/fichas/INT-COM-SBC-ROS2/README.md), [`guia-nuc-ros2.md`](../proyecto-reto/08-software/navegacion/guia-nuc-ros2.md) §7 |
| S2 | ROS 2 Jazzy | Humble | Ubuntu 24.04 | R | [`guia-nuc-ros2.md`](../proyecto-reto/08-software/navegacion/guia-nuc-ros2.md) §2 |
| S3 | AMCL omni + MPPI omni; `consider_footprint` en true; timeout de 500 ms | Valores por defecto | Simulación: atascos en 2 de 5 corridas y fallas al azar con los valores por defecto | S | [`seguimiento-fases.md`](../proyecto-reto/08-software/navegacion/seguimiento-fases.md), [`make_nav2_params.py`](../proyecto-reto/08-software/navegacion/amr_ws/tools/make_nav2_params.py) |
| S4 | Puente con hilo bloqueado en `read()` | Timer de 200 Hz | CPU de 40 % → 19 % | S | [`seguimiento-fases.md`](../proyecto-reto/08-software/navegacion/seguimiento-fases.md) |
| S5 | Protocolo binario con CRC-16 y watchdog de 250 ms | Texto / sin verificación | Robustez ante ruido; frenado seguro | R | [`amr_proto.h`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/core/amr_proto.h), [06_Communications](../06_Communications/protocolo-serie-nuc-tlaloc.md) |
| S6 | Integración con el CNC Haas fuera del alcance (CC-001, 2026-10-10) | MTConnect + SMB + códigos M | Restricción de tiempo; la celda cierra con inspección y clasificación | K | [plan PMBOK](../proyecto-reto/01-planeacion/pmi-plan-direccion-proyecto.md), [resumen ejecutivo M3](../proyecto-reto/09-entregas/seguimiento-trazabilidad-m3/resumen-ejecutivo.md) |
