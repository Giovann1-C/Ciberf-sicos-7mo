# Datos técnicos de FiLi (plataforma AMR + brazo) para el artículo

[Inicio de FiLi](../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../actualizacion-respaldos-2026-12-05.md)

> **Contexto de la revisión del 5/12/2026:** Síntesis técnica del artículo; contrastar parámetros y estados históricos con los respaldos incorporados el 5/12/2026. Los datos originales y la configuración ejecutada prevalecen sobre la síntesis.


> **Corrección de fabricación (30/11/2026, confirmación del equipo):** rodillos PETG, ejes de rodillo de aluminio y flechas motor–rueda de varilla hexagonal de aluminio. Las simulaciones y propuestas anteriores con TPU y acero se conservan como antecedentes; no representan una validación de los materiales finales.

Recopilado el 2026-11-30 del CAD `AMR_COMPLETO.SLDASM` (SolidWorks, medido por API) y de los documentos del repo.
Actualizado el mismo día con lo que corre en el robot real (software de la NUC y firmware de las dos FRDM).
**✅ = medido o documentado · ⚠️ = estimado · ⏳ = pendiente.**

## 1. Dimensiones (CAD)
| Medida | Valor |
|---|---|
| Largo total de la base (de rueda a rueda) | ✅ **684 mm** (distancia entre ejes 515 + Ø169) |
| Largo del chasis (bases MDF / cubiertas) | ✅ 600 mm / 610 mm |
| Ancho total (caras exteriores de las ruedas) | ✅ **465 mm** (chasis 400 mm; vía entre centros de rueda 399 mm) |
| Altura de la plataforma (piso → base superior) | ✅ **≈191 mm** |
| Altura con el brazo en la pose del CAD | ⚠️ ≈910 mm (caja envolvente; depende de la pose) |
| Despeje al piso (base MDF inferior) | ✅ ≈33 mm |
| Semidistancias para la cinemática mecanum | ✅ CAD: lx = 257.6 mm, ly = 199.3 mm, lx + ly = 457 mm. Calibrado en el piso (2026-11-28): ly = 201.4 mm, lx + ly = 459 mm |

## 2. Masa
- CAD: **22.3 kg**, pero **no es el peso real**: ~30 piezas no tienen material asignado (motores, LiDAR, MDF), la asignación CAD de los rodillos debe verificarse frente al PETG realmente fabricado y la batería, la NUC y los RoboClaw no están modelados.
- Desglose del CAD: chasis de acero 4.0 kg · 4 ruedas 4.25 kg (≈1.06 kg c/u) · brazo + gripper ≈7.5 kg · bases MDF 3.7 kg.
- Estimación de ingeniería (2026-10-01): ⚠️ **29.2 kg** sin pieza; 31–34 kg con pieza de 2–5 kg. El diseño usa **35 kg**.
- ⏳ Pesar el robot real.

## 3. Capacidad de carga
- Diseñado para un robot de **35 kg** en total, con una pieza de **2–5 kg** en el gripper (supuesto de diseño).
- Carga de diseño por rueda: **482 N** (factor dinámico K_d = 2.0, reparto desigual K_r = 1.33, brazo extendido 0.75 m).
- Capacidad estimada de las ruedas: ~36 kg en PETG desnudo y **>60 kg** para la hipótesis histórica de rodillos de TPU (cálculo, no prueba; no aplicable directamente al prototipo PETG).
- Vuelco: factor de seguridad **1.7** con 5 kg en el extremo del brazo → hay que limitar el alcance o la velocidad con carga.
- Pruebas: ⏳ **no hay pruebas de carga con pieza ni pesando el robot**. Pruebas hechas:
  - Motores en banco sin carga (2026-11-06/07).
  - Las 4 ruedas girando en el chasis sin apoyar (2026-11-16, fuente de 24 V).
  - Robot completo en el piso con su propio peso: calibración de la odometría (2026-11-28), mapeo del laboratorio
    y navegación con Nav2 (2026-11-30).

## 4. Materiales
| Elemento | Material |
|---|---|
| Chasis (bastidor inferior + superior + 6 columnas) | Tubular de **acero cal. 18** (1.214 mm), soldado. El cálculo usa PTR 3/4 in; en el CAD está asignado AISI 1045 |
| Bases inferior y superior | **MDF** (corte por DXF). ⏳ Confirmar el espesor real y si la superior es de acrílico (hay DXF `ACRILICO_SUPERIOR`) |
| Cubiertas frontal, trasera y laterales | Placa cortada por DXF. ⏳ Confirmar material |
| Cubiertas de la rueda mecanum (macho/hembra) | **PETG** impreso |
| Rodillos | **PETG** impreso (confirmado por el equipo) |
| Ejes de los rodillos | **Aluminio**; Ø6.35 mm y dos R4-ZZ por rodillo según diseño previo, verificar dimensiones físicas |
| Flecha motor–rueda | **Varilla hexagonal de aluminio**; 6061 y hexágono de 1/2 in según CAD, confirmar aleación y medida físicas |
| Eslabones del brazo | Aluminio **6061-T6** (solera de 1/4 × 6 in y 1/2 × 4 in), maquinado |
| Carcasas del brazo | ABS-PC (asignado en el CAD) |

## 5. Motores de las ruedas
- **CHP 42GP-775**: motorreductor DC de 24 V con caja planetaria de 42 mm, relación **i = 49**, **165 rpm** de salida y encoder de cuadratura. Son 4.
- Par de bloqueo ⚠️ ~10 N·m (100 kg·cm), dato genérico de la familia 42GP. ⏳ Confirmar con la ficha.
- Velocidad lineal teórica sin carga: 165 rpm × π × 0.169 m = **1.46 m/s**. El requisito es 1 m/s.
- En operación, Nav2 limita la velocidad a **0.15 m/s** (`vx_max` en `nav2_params.yaml`).
- Modelo identificado (FOPDT, banco sin rueda): K = 4.3×10⁻⁴ rad/s por unidad de duty, τ = 12 ms, retardo de 29 ms, zona muerta ≈300/32767.

## 6. Drivers
- **Basicmicro RoboClaw 2x45A** (catálogo: "RoboClaw ST 2x45A"), firmware 4.4.9. Son 2 unidades de 2 canales:
  - 0x80 → ruedas FL y FR.
  - 0x81 → ruedas RL y RR.
- Comunicación Packet Serial a 115200 baud con la **FRDM-A-S32K344 de las ruedas** (firmware Motores_AMR_IMU), que cierra
  un **PI por rueda a 100 Hz**. Esa misma tarjeta lee la IMU y el voltaje de la batería, y habla con la NUC por USB a
  230400 baud (odometría, IMU y velocidades).
- El paro de emergencia corta la potencia de los motores por hardware.

## 7. Encoders
- De **cuadratura**, integrados en el motorreductor; los lee el RoboClaw.
- Resolución: ⏳ **pendiente de medir** (ticks por vuelta de rueda). El firmware usa 4096 como valor provisional.
- En la prueba del 2026-10-03 se midieron hasta 5050 cuentas/s.
- Calibración en el piso (2026-11-28): al mandar 1 m avanzó **1.30 m** y al mandar 360° giró **540°**. Se compensó en el
  puente de ROS con un radio efectivo de **0.0959 m** (la rueda mide 0.0845 m). Lo más probable es que los ticks por
  vuelta reales no sean 4096. ⏳ Medirlos y corregirlos en el firmware.

## 8. Baterías y alimentación
- **LiFePO4 de 24 V y 20 Ah (480 Wh) con BMS integrado** (catálogo: RELiON, entregada por el socio formador). En banco medía 23.6–24.4 V.
- **Corrección 2026-12-06:** la presentación final del equipo (3/12/2026) reporta **24 V y 6 Ah** y una **masa de diseño de 37 kg**; esos son los valores vigentes. Los cálculos de cargas con 35 kg se conservan como memoria histórica.
- Distribución actual:
  - 24 V → paro de emergencia → 2 RoboClaw → 4 motores.
  - 24 V → convertidor DC-DC a 5 V para la lógica (MeanWell en el BOM, por cotizar); hay soporte de reguladores en el CAD.
  - Las 2 FRDM (ruedas y brazo) por USB desde la NUC.
- ⏳ Falta documentar cómo quedó la alimentación de la NUC y del brazo (4 actuadores GIM8108-48 + servo MG996 del
  gripper; ya funciona en el robot), el cargador y el diagrama eléctrico.
- Voltaje mínimo de operación: con **21 V en reposo** los RoboClaw marcaron error (LED rojo) al acelerar (2026-11-30).
  Con la batería cargada funcionó normal. Hay que cargarla antes de llegar a ~22 V en reposo.

## 9. Software
- **SolidWorks 2026** (CAD).
- **SolidWorks Simulation** (FEA de la rueda).
- **SolidWorks CAM 2026** (piezas del brazo, post `haas_vf3`).
- **Bambu Studio** (laminado de las piezas impresas).
- Firmware: **S32 Design Studio** (las 2 FRDM) y Motion Studio (configuración de los RoboClaw).
- Robot: **ROS 2 Jazzy** en Intel NUC con Ubuntu 24.04:
  - **MoveIt 2** para el brazo.
  - **Nav2** con controlador MPPI omnidireccional.
  - **EKF** (robot_localization) que junta la odometría de las ruedas y la IMU.
  - **slam_toolbox** para el mapa y **AMCL** para ubicarse en él.
  - **YOLO11n** (ONNX, en CPU) para detectar la pieza con la cámara.

## 10. Procesos de fabricación
1. **Soldadura** del chasis tubular (OF-2026-AGV-002, 2026-10-05 → 08). Barrenos de los soportes de motor con fixtures de MDF cortados por DXF.
2. **Impresión 3D FDM**:
   - Cubiertas en PETG.
   - Rodillos finales en PETG. Los parámetros previos de impresión TPU 95A (Bambu Lab X2D / P2S, capa 0.2 mm, 4 paredes, 60 % de relleno) son históricos; confirmar parámetros reales del PETG.
3. **Maquinado CNC** de 5 eslabones del brazo en una **Haas VF-3** (OF-2026-BRZ-001…005).
4. **Corte de placas** (MDF / acrílico) a partir de DXF.

## 11. Cálculos y simulaciones (archivos en `01_Mechanical/Fabricacion/simulacion/`)
- **Memoria de cargas.** W = 35·9.81 = 343 N. Por rueda: 85.8 N. En el peor rodillo: F = 85.8·K_d·K_r.
- **Par.** Límite por patinado T = μ·N·r = 0.4·85.8·0.0762 = 2.6 N·m. Par de diseño: 3.0 N·m.
- **Capacidad estimada por elemento.** Alojamiento del eje, flexión del eje, contacto de Hertz, PV del buje, hexágono y tornillos.
- **FEA en SolidWorks Simulation.** 3 estudios: peso de 482 N, torsión de 10 N·m y la combinación de ambos. Malla de ~318 000 nodos.
  - Hub con cople: FS 3.9.
  - Punto crítico: la raíz de la oreja de la cubierta (FS ≈ 1.2 entre capas en operación).
  - Consecuencias: se redondeó esa esquina y los bujes de PETG se cambiaron por rodamientos R4-ZZ.
- **Vuelco** con el brazo extendido: FS 1.7.
- **Identificación del motor y sintonía del PI** (SIMC / λ). Subida (t90) de 70 ms a 0.8 rad/s.

## 12. Justificación de las decisiones (lo documentado)
- **Ruedas mecanum:** dan movimiento omnidireccional para acercarse de lado a la mesa o a la CNC sin maniobrar.
  (El concepto inicial llevaba el brazo sobre un riel lineal; en el robot final va montado directo sobre el AGV.)
- **Ruedas fabricadas en casa** en lugar de comerciales (~$1,800 MXN c/u): el diámetro y el número de rodillos se ajustan a la carga.
  - **PETG** en los rodillos finales; la opción TPU por tracción y presión de contacto fue una decisión documentada previamente, no la configuración física final. Confirmar justificación del cambio.
  - **PETG** en las cubiertas, por rigidez.
  - **Rodamientos R4-ZZ**, porque la FEA mostró que los bujes de PETG fallaban.
  - **v7 sin pieza central:** 33 % menos PETG y 2 piezas por rueda.
- **Chasis de acero tubular soldado** en lugar de perfil de aluminio 40×40 (se descartó): ⚠️ costo y disponibilidad (lote de tubular a $366 contra $420/m de perfil). ⏳ Confirmar con el equipo.
- **RoboClaw 2x45A:** 2 canales por unidad, lectura de encoder integrada, Packet Serial y entrada de paro. Los entregó el socio formador.
- **FRDM-A-S32K344 + NUC:** el MCU hace el control en tiempo real y la NUC corre ROS 2, que el MCU no puede correr.
  Son 2 FRDM: una para las ruedas y otra para el brazo. La NUC prestada sustituyó a la Jetson del BOM (cambio CC-004).
- **LiFePO4 de 24 V:** es la tensión nominal de los motores y de los RoboClaw. La entregó el socio formador.

## 13. Archivos
- [CAD y FEA](../../10_Evidence/CAD_y_FEA/): 5 vistas del ensamble completo (isométrica, trimétrica, frente, lateral, planta), exportadas de SolidWorks.
- CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\AMR_COMPLETO.SLDASM`. Para compartirlo hay que hacer **Pack and Go** en SolidWorks (499 componentes).
- Planos: solo existen `Brazo4_1_fab.SLDDRW` y los DXF de corte (bases, cubiertas, soportes de la NUC y de los reguladores, fixtures). ⏳ No hay plano general ni del chasis.
- Simulación: `Mecanum_wheel\Simulacion_rueda_V6\imagenes\comparacion_estudio_1..3.png` y los .md de [simulaciones](../../01_Mechanical/Fabricacion/simulacion/).
- Fotos de fabricación: ⏳ no hay en el repo.
- Fichas técnicas: ⏳ no hay de motores, RoboClaw ni batería. Solo está el manual de la FRDM (UM12406).

## 14. Brazo, sensores y computadora (robot real)
- **Brazo** de 4 GDL con 4 actuadores **GIM8108-48** por CAN y gripper con servo y sensor de fuerza **MF01** (detecta
  si la pieza quedó agarrada).
- Lo controla la **FRDM-A-S32K344 del brazo** (firmware Tlaloc V3.1-NC): sigue las trayectorias de MoveIt 2, mueve el
  gripper, tiene paro de emergencia **normalmente cerrado** en PTA17 (si se corta el cable, también para) y botón
  RECOVER en PTB20. Habla con la NUC por USB a 115200 baud.
- **Sensores:**
  - LiDAR **RPLIDAR A1**: mapa, localización y obstáculos.
  - **IMU** en la FRDM de ruedas: giro del robot (se junta con la odometría en el EKF).
  - Cámara **Logitech C270** en el brazo: detectar la pieza y calcular su posición.
- **Computadora:** Intel NUC con Ubuntu 24.04 y ROS 2 Jazzy.
