# Datos técnicos del MoMA (plataforma AMR + brazo) para el artículo

Recopilado el 2026-11-30 (rodillos corregidos el mismo día: PETG + termofit, tubo de aluminio) del CAD `AMR_COMPLETO.SLDASM` (SolidWorks, medido por API) y de los documentos del repo.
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
| Semidistancias para la cinemática mecanum | ✅ lx = 257.6 mm, ly = 199.3 mm, lx + ly = 457 mm |

## 2. Masa
- CAD: **22.3 kg**, pero **no es el peso real**: ~30 piezas no tienen material asignado (motores, LiDAR, MDF), el CAD no incluye la funda termoencogible ni los tubos de aluminio de los rodillos, y la batería, la NUC y los RoboClaw no están modelados.
- Desglose del CAD: chasis de acero 4.0 kg · 4 ruedas 4.25 kg (≈1.06 kg c/u) · brazo + gripper ≈7.5 kg · bases MDF 3.7 kg.
- Estimación de ingeniería (2026-10-01): ⚠️ **29.2 kg** sin pieza; 31–34 kg con pieza de 2–5 kg. El diseño usa **35 kg**.
- ⏳ Pesar el robot real.

## 3. Capacidad de carga
- Diseñado para un robot de **35 kg** en total, con una pieza de **2–5 kg** en el gripper (supuesto de diseño).
- Carga de diseño por rueda: **482 N** (factor dinámico K_d = 2.0, reparto desigual K_r = 1.33, brazo extendido 0.75 m).
- Capacidad estimada de las ruedas: ~36 kg en PETG desnudo (cálculo, no prueba). El cálculo de >60 kg suponía rodillos de TPU y ejes de acero, que **no es la configuración final**; ⏳ recalcular con PETG + termofit y tubo de aluminio.
- Vuelco: factor de seguridad **1.7** con 5 kg en el extremo del brazo → hay que limitar el alcance o la velocidad con carga.
- Pruebas: ⏳ **no hay pruebas de carga**. Solo hay pruebas de motores en banco sin carga (2026-11-06/07) y las 4 ruedas girando en el chasis sin apoyar (2026-11-16, fuente de 24 V).

## 4. Materiales
| Elemento | Material |
|---|---|
| Chasis (bastidor inferior + superior + 6 columnas) | Tubular de **acero cal. 18** (1.214 mm), soldado. El cálculo usa PTR 3/4 in; en el CAD está asignado AISI 1045 |
| Bases inferior y superior | **MDF** (corte por DXF). ⏳ Confirmar el espesor real y si la superior es de acrílico (hay DXF `ACRILICO_SUPERIOR`) |
| Cubiertas frontal, trasera y laterales | Placa cortada por DXF. ⏳ Confirmar material |
| Cubiertas de la rueda mecanum (macho/hembra) | **PETG** impreso |
| Rodillos | **PETG** impreso, con **funda termoencogible (termofit) texturizada** para tracción |
| Tubos de los rodillos | **Aluminio**. ⏳ Diámetro y espesor por confirmar. En el CAD: 2 rodamientos R4-ZZ por rodillo (uso real por confirmar) |
| Flecha motor–rueda | Aluminio 6061 (CAD), hexágono de 1/2 in |
| Eslabones del brazo | Aluminio **6061-T6** (solera de 1/4 × 6 in y 1/2 × 4 in), maquinado |
| Carcasas del brazo | ABS-PC (asignado en el CAD) |

## 5. Motores de las ruedas
- **CHP 42GP-775**: motorreductor DC de 24 V con caja planetaria de 42 mm, relación **i = 49**, **165 rpm** de salida y encoder de cuadratura. Son 4.
- Par de bloqueo ⚠️ ~10 N·m (100 kg·cm), dato genérico de la familia 42GP. ⏳ Confirmar con la ficha.
- Velocidad lineal teórica sin carga: 165 rpm × π × 0.169 m = **1.46 m/s**. El requisito es 1 m/s.
- Modelo identificado (FOPDT, banco sin rueda): K = 4.3×10⁻⁴ rad/s por unidad de duty, τ = 12 ms, retardo de 29 ms, zona muerta ≈300/32767.

## 6. Drivers
- **Basicmicro RoboClaw 2x45A** (catálogo: "RoboClaw ST 2x45A"), firmware 4.4.9. Son 2 unidades de 2 canales:
  - 0x80 → ruedas FL y FR.
  - 0x81 → ruedas RL y RR.
- Comunicación Packet Serial a 115200 baud con la **NXP FRDM-A-S32K344** (S32K344), que cierra un **PI por rueda a 100 Hz**.
- El paro de emergencia corta la potencia de los motores por hardware.

## 7. Encoders
- De **cuadratura**, integrados en el motorreductor; los lee el RoboClaw.
- Resolución: ⏳ **pendiente de medir** (ticks por vuelta de rueda). El firmware usa 4096 como valor provisional.
- En la prueba del 2026-10-03 se midieron hasta 5050 cuentas/s.

## 8. Baterías y alimentación
- **LiFePO4 de 24 V y 20 Ah (480 Wh) con BMS integrado** (catálogo: RELiON, entregada por el socio formador). En banco medía 23.6–24.4 V.
- Distribución actual:
  - 24 V → paro de emergencia → 2 RoboClaw → 4 motores.
  - 24 V → convertidor DC-DC a 5 V para la lógica (MeanWell en el BOM, por cotizar); hay soporte de reguladores en el CAD.
  - FRDM por USB desde la NUC.
- ⏳ Falta definir: alimentación de la NUC y del brazo (4 actuadores GIM8108-48 + servo MG996 del gripper), cargador y diagrama eléctrico.

## 9. Software
- **SolidWorks 2026** (CAD).
- **SolidWorks Simulation** (FEA de la rueda).
- **SolidWorks CAM 2026** (piezas del brazo, post `haas_vf3`).
- **Bambu Studio** (laminado de las piezas impresas).
- Robot: S32 Design Studio (firmware), **ROS 2 Jazzy** en Intel NUC (Nav2, SLAM), Motion Studio (RoboClaw).

## 10. Procesos de fabricación
1. **Soldadura** del chasis tubular (OF-2026-AGV-002, 2026-10-05 → 08). Barrenos de los soportes de motor con fixtures de MDF cortados por DXF.
2. **Impresión 3D FDM**:
   - Cubiertas en PETG.
   - Rodillos en PETG con funda termoencogible texturizada. Antes se intentó TPU 95A en Bambu Lab X2D / P2S y el lote falló.
3. **Maquinado CNC** de 5 eslabones del brazo en una **Haas VF-3** (OF-2026-BRZ-001…005).
4. **Corte de placas** (MDF / acrílico) a partir de DXF.

## 11. Cálculos y simulaciones (archivos en `proyecto-reto/04-fabricacion/simulacion/`)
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
- **Ruedas mecanum:** dan movimiento omnidireccional para acercarse de lado a la CNC y al riel sin maniobrar.
- **Ruedas fabricadas en casa** en lugar de comerciales (~$1,800 MXN c/u): el diámetro y el número de rodillos se ajustan a la carga.
  - **Rodillos de PETG con termofit texturizado:** la funda da la tracción. El cálculo con PETG desnudo dejaba el contacto al límite. **Tubo de aluminio** por rodillo (⏳ motivo por confirmar).
  - **PETG** en las cubiertas, por rigidez.
  - **Rodamientos R4-ZZ**, porque la FEA mostró que los bujes de PETG fallaban.
  - **v7 sin pieza central:** 33 % menos PETG y 2 piezas por rueda.
- **Chasis de acero tubular soldado** en lugar de perfil de aluminio 40×40 (se descartó): ⚠️ costo y disponibilidad (lote de tubular a $366 contra $420/m de perfil). ⏳ Confirmar con el equipo.
- **RoboClaw 2x45A:** 2 canales por unidad, lectura de encoder integrada, Packet Serial y entrada de paro. Los entregó el socio formador.
- **FRDM-A-S32K344 + NUC:** el MCU hace el control en tiempo real y la NUC corre ROS 2, que el MCU no puede correr. La NUC prestada sustituyó a la Jetson del BOM (cambio CC-004).
- **LiFePO4 de 24 V:** es la tensión nominal de los motores y de los RoboClaw. La entregó el socio formador.

## 13. Archivos
- `imagenes-cad/`: 5 vistas del ensamble completo (isométrica, trimétrica, frente, lateral, planta), exportadas de SolidWorks.
- CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\AMR_COMPLETO.SLDASM`. Para compartirlo hay que hacer **Pack and Go** en SolidWorks (499 componentes).
- Planos: solo existen `Brazo4_1_fab.SLDDRW` y los DXF de corte (bases, cubiertas, soportes de la NUC y de los reguladores, fixtures). ⏳ No hay plano general ni del chasis.
- Simulación: `Mecanum_wheel\Simulacion_rueda_V6\imagenes\comparacion_estudio_1..3.png` y los .md de `04-fabricacion/simulacion/`.
- Fotos de fabricación: ⏳ no hay en el repo.
- Fichas técnicas: ⏳ no hay de motores, RoboClaw ni batería. Solo está el manual de la FRDM (UM12406).
