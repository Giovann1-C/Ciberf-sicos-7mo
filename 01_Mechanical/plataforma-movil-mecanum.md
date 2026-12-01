# Plataforma móvil mecanum del MoMA — diseño mecánico

> Documentación técnica complementaria. Autor de la recopilación: Rodrigo Herrera (con asistencia de Claude), 2026-11-30.
> Fuentes: CAD `AMR_COMPLETO.SLDASM` medido por la API de SolidWorks el 2026-11-30 y documentos de
> [`proyecto-reto/04-fabricacion/`](../proyecto-reto/04-fabricacion/). Cada dato indica su estado y su procedencia.
>
> **Alcance:** solo la base móvil (chasis, ruedas y transmisión). El manipulador de 4 GDL, el gripper y los efectores
> los documenta su responsable. Aquí aparecen únicamente como carga y como masa del CAD.

## 1. Objetivo y descripción funcional
La base transporta el manipulador, la batería, la electrónica y el LiDAR, y se mueve en cualquier dirección del plano
(holonómica) para acercarse de costado a las estaciones de la celda. Tiene cuatro ruedas mecanum en configuración en "X"
(rodillos a 45°) [1], cada una movida por un motorreductor DC independiente.

## 2. Requisitos y restricciones de diseño
| Requisito | Valor | Estado / origen |
|---|---|---|
| Velocidad máxima de traslación | 1 m/s | DISEÑO PRELIMINAR (memoria de cargas, 2026-09-09) |
| Masa total de diseño (con brazo) | 35 kg | DISEÑO PRELIMINAR. No se ha medido |
| Pieza en el gripper | 2–5 kg | DISEÑO PRELIMINAR (supuesto del cálculo de capacidad). La pieza real está PENDIENTE DE CONFIRMACIÓN |
| Fabricación | Con recursos del equipo: soldadura, impresión 3D FDM, corte de placa | Restricción de presupuesto y tiempo |
| Piso | Concreto de taller, no perfectamente plano | Supuesto del factor K_r |

## 3. Dimensiones y masas (CAD, 2026-11-30)
Ejes del CAD: X a la izquierda, Y hacia arriba, Z hacia adelante.

| Magnitud | Valor | Estado |
|---|---|---|
| Largo total (de rueda a rueda) | 684 mm (= 515.2 entre ejes + Ø169) | Medido en CAD |
| Largo del chasis / de las cubiertas | 600 mm / 610 mm | Medido en CAD |
| Ancho total (caras exteriores de las ruedas) | 465 mm | Medido en CAD |
| Ancho del chasis | 400 mm | Medido en CAD |
| Vía entre centros de rueda, 2·l_y | 398.6 mm (l_y = 199.3 mm) | Medido en CAD |
| Distancia entre ejes, 2·l_x | 515.2 mm (l_x = 257.6 mm) | Medido en CAD |
| Altura del piso a la base superior | ≈191 mm | Medido en CAD |
| Altura con el brazo en la pose del CAD | ≈910 mm | Caja envolvente aproximada; depende de la pose |
| Despeje al piso (base MDF inferior) | ≈33 mm | Medido en CAD |
| Diámetro de la rueda v7 (envolvente de rodillos) | 169 mm (r = 84.5 mm); ancho 65.9 mm | Medido en CAD |

**Masa.** Según la API de SolidWorks, el ensamble pesa **22.34 kg**. **No es el peso real**:
- Unas 30 piezas no tienen material asignado (motores, LiDAR, bases de MDF) y toman la densidad por defecto.
- Los rodillos están como PET en el CAD (coincide con el PETG real), pero el CAD no incluye la funda termoencogible ni el tubo de aluminio de cada rodillo.
- La batería, la NUC y los drivers no están modelados.

| Grupo (CAD) | kg |
|---|---|
| Chasis de acero (bastidores inferior y superior, 6 columnas) | 4.02 |
| 4 ruedas v7 (≈1.06 kg c/u) | 4.25 |
| Brazo + gripper | ≈7.5 |
| Bases de MDF (sin material asignado) | 3.70 |

Estimación de ingeniería del 2026-10-01: **29.2 kg sin pieza** (con supuestos de catálogo para la batería y los motores).
**Masa real: PENDIENTE DE CONFIRMACIÓN (pesar el robot).**

## 4. Componentes y materiales
| Elemento | Material / componente | Estado |
|---|---|---|
| Bastidor inferior y superior + 6 columnas de 110 mm | Tubular de acero cal. 18 (1.214 mm), soldado (OF-2026-AGV-002). El cálculo supone PTR de 3/4 in; el CAD asigna AISI 1045 | IMPLEMENTADO (fabricado del 2026-10-05 al 2026-10-08). Inspección dimensional pendiente |
| Base inferior y base superior | MDF, cortado de DXF. El espesor real y si la superior es de acrílico (hay DXF `ACRILICO_SUPERIOR`) están PENDIENTES DE CONFIRMACIÓN | PENDIENTE DE CONFIRMACIÓN |
| Cubiertas frontal, trasera y laterales | Placa cortada de DXF; material PENDIENTE DE CONFIRMACIÓN | PENDIENTE DE CONFIRMACIÓN |
| Motorreductores | 4 × CHP 42GP-775, 24 V, i = 49, 165 rpm a la salida, con encoder (ver [02_Electronics](../02_Electronics/electronica-potencia-y-actuadores.md)) | IMPLEMENTADO, PENDIENTE DE VALIDACIÓN con carga |
| Flecha motor–rueda | Aluminio 6061 (CAD), hexágono de 1/2 in | IMPLEMENTADO |
| Rueda mecanum v7 | Cubiertas macho/hembra de PETG. 12 rodillos de **PETG** con **funda termoencogible (termofit) texturizada** para tracción. Cada rodillo gira sobre un **tubo de aluminio**. 2 rodamientos R4-ZZ por rodillo según el CAD (uso real PENDIENTE DE CONFIRMACIÓN). Diámetro y espesor del tubo: PENDIENTE DE CONFIRMACIÓN | DISEÑO vigente; fabricación en curso (ver §7). Rodillos de PETG con funda termoencogible (termofit) texturizada y tubo de aluminio por rodillo (aclaración de Rodrigo, 2026-11-30) |

## 5. Justificación de las decisiones de ingeniería
1. **Ruedas mecanum.** Dan tres grados de libertad en el plano (v_x, v_y, ω_z) sin maniobrar, lo que permite
   acercarse de costado a las estaciones [1], [2].
2. **Chasis de tubular de acero soldado en lugar de perfil de aluminio 40×40.** El perfil quedó "descartado" en el
   catálogo de materiales y el chasis se hizo de tubular (OF-2026-AGV-002). Costos registrados: tubular, lote de $366 MXN;
   perfil, $420 MXN/m. *El motivo exacto (costo, disponibilidad o soldabilidad) está PENDIENTE DE CONFIRMACIÓN con el equipo.*
3. **Ruedas fabricadas en casa.** Permiten fijar el diámetro, el número de rodillos y los materiales según la carga
   calculada. El catálogo registra la rueda comercial de referencia en $1,800 MXN/pieza.
   - **Rodillos de PETG con termofit texturizado:** la funda da la tracción y protege el contacto rodillo–piso. El cálculo de Hertz con PETG desnudo quedaba al límite (§6.3). Antes se planeaba TPU 95A (CONFIGURACIÓN HISTÓRICA: se intentó imprimir y el lote falló, §9).
   - **Tubo de aluminio por rodillo** en lugar del eje de acero Ø6.35 de los cálculos. Motivo PENDIENTE DE CONFIRMACIÓN.
   - **PETG en las cubiertas:** da rigidez.
   - **Rodamientos R4-ZZ en lugar de bujes de PETG:** la FEA mostró que los bujes fallaban (§6.4).
4. **Rueda v7 sin pieza central.** Reduce el PETG por rueda de ~590 a 397 cm³ (−33 %) y pasa de 4 a 2 piezas impresas.
   El cilindro de Ø100 que respaldaba los rodillos pasa a una pared de 4 mm en cada cubierta, con un traslape de 12 mm
   ([`rueda-mecanum-v7.md`](../proyecto-reto/04-fabricacion/rueda-mecanum-v7.md)).
5. **Fixtures de MDF para barrenar** los soportes de motor sobre el chasis ya soldado. El chasis se soldó a mano y con
   errores; el fixture garantiza que las 4 ruedas queden a la misma distancia
   ([`fixture-barrenos-mdf/`](../proyecto-reto/04-fabricacion/fixture-barrenos-mdf/)).

## 6. Fundamentos y cálculos
Variables: $m$ masa total [kg], $g = 9.81$ m/s², $K_d$ factor dinámico, $K_r$ factor de reparto, $r$ radio [m],
$\mu$ coeficiente de fricción, $T$ par [N·m].

### 6.1 Memoria de cargas — SIMULACIÓN / CÁLCULO (rev. B, 2026-09-09)
Esta revisión usa una rueda de 6 in (r = 76.2 mm) y 10 rodillos; la geometría vigente es otra (§3).

$$W = m g = 35 \cdot 9.81 = 343.4\ \text{N}, \qquad F_{rueda} = W/4 = 85.8\ \text{N}$$

$$F_{rod} = \frac{m g}{4} K_d K_r = 85.8 \cdot 2.0 \cdot 1.33 = 228\ \text{N}$$

- Límite de par por patinado: $T = \mu F_{rueda} r = 0.4 \cdot 85.8 \cdot 0.0762 = 2.62$ N·m.
- Par de diseño estructural: 3.0 N·m.
- A 1 m/s y r = 76.2 mm: $n = 125$ rpm. Frecuencia de paso de rodillos: 20.9 Hz.

Fuente: [`rueda-mecanum-cargas-y-estudio-1.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md).

### 6.2 Masa y carga con el brazo extendido — CÁLCULO (2026-10-01)
Supuestos: brazo extendido 0.75 m con la pieza, apuntando hacia una rueda; semivía de 0.25 m; un solo rodillo toma la carga.

| Caso | Rueda pareja | Brazo extendido (nominal) | Diseño (×K_d·K_r) |
|---|---|---|---|
| Pieza de 2 kg | 77 N | 130 N | 345 N |
| Pieza de 5 kg | 84 N | 181 N | **482 N** |

**Vuelco:** factor de seguridad **1.7** con 5 kg en el extremo del brazo. Conclusión del cálculo: hay que limitar el
alcance o la velocidad del brazo con carga.
Fuente: [`rueda-mecanum-capacidad-estimada.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-capacidad-estimada.md).

### 6.3 Capacidad por elemento — CÁLCULO (rueda V6, PETG)
Criterios del PETG: fluencia de 35 MPa en XY y 20 MPa entre capas; creep sostenido de ~10 MPa. Resultados principales:
- **Alojamiento del eje con 2 mm de profundidad:** 27–38 MPa a carga de diseño. Era el **eslabón débil**, por lo que se alargó a 6 mm (9.0–12.6 MPa, FS ≥ 2.8).
- **Eje de acero Ø6.35:** 41–57 MPa, FS > 6. ⚠️ El rodillo real usa **tubo de aluminio**: este FS no aplica y hay que recalcular la flexión con la sección y el material reales (PENDIENTE).
- **Contacto de Hertz rodillo PETG–concreto** [3]: 54–60 MPa contra un límite de ~56 MPa. Al límite. La solución planeada era una banda de TPU; la implementada es una funda termoencogible texturizada, **cuyo efecto en la presión de contacto no se ha calculado**.

Capacidad estimada:
- Diseño original: ~29 kg.
- Con el alojamiento de 6 mm: ~36 kg.
- Con banda de TPU: >60 kg, y entonces el límite pasa a ser el hexágono por par. ⚠️ No aplica a la configuración real (termofit + tubo de aluminio); capacidad real PENDIENTE.

**Es un cálculo; no hay prueba física de capacidad.**

### 6.4 FEA de la rueda V6 — SIMULACIÓN (SolidWorks Simulation, 2026-10-01)
Configuración:
- **Estudios:** 3 estáticos (peso F_y = 482 N, torsión 10 N·m y combinado) en dos variantes: A, par directo al hexágono, y B, cople de acero de 12 × 25 mm.
- **Malla:** ~318 000 nodos.
- **Validación:** la reacción suma −481.99 N.

| Pieza | Resultado relevante (p99.9 de von Mises) | Límite |
|---|---|---|
| Hub PETG junto al hexágono (B) | 9.0 MPa → FS 3.9 a carga de diseño | 35 MPa |
| Raíz de la oreja de la cubierta | 42.6–48.1 MPa a carga de diseño; ~17 MPa en operación (FS ≈ 1.2 entre capas) | 35 / 20 MPa |
| Buje PETG del rodillo (B) | ~100 MPa → falla | 35 MPa |
| Cople de acero | 27.3 MPa, FS 13 | 351 MPa |

Acciones derivadas:
- Redondeo en la raíz de la oreja (iteración 2).
- Bujes cambiados por rodamientos R4-ZZ (6.35 × 12.7 × 4.76).
- La v7 usa rodamientos.

**La v7 no tiene FEA propia: PENDIENTE.** ⚠️ La FEA de la V6 modeló rodillos de **TPU 95A** y ejes de **AISI 1020**; los rodillos reales son de PETG con termofit y giran sobre tubos de aluminio. Los resultados de rodillo y eje **no representan la configuración final**.
Fuente: [`rueda-mecanum-simulacion-fea.md`](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md).
Imágenes en [`imagenes-cad/`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/) (`comparacion_estudio_1..3.png`).

### 6.5 Velocidad teórica
$$v_{max} = \frac{2\pi n}{60} r = \frac{2\pi \cdot 165}{60} \cdot 0.0845 = 1.46\ \text{m/s}$$

Es la velocidad sin carga a 24 V, con la rueda v7 y el dato nominal del motor. No se ha medido.

## 7. Diseño e implementación (fabricación)
| Proceso | Pieza | Parámetros / evidencia | Estado |
|---|---|---|---|
| Soldadura | Chasis tubular | OF-2026-AGV-002, hoja viajera en [`hojas-viajeras/`](../proyecto-reto/04-fabricacion/hojas-viajeras/) | IMPLEMENTADO. Escuadra y diagonales sin medir |
| Corte de MDF por DXF + barrenado | Fixtures de barrenado inferior y superior | MDF diseñado a 10.0 mm, hoja de 65 × 44 cm; [`fixture-barrenos-mdf/`](../proyecto-reto/04-fabricacion/fixture-barrenos-mdf/), [`fixture-barrenos-sup-mdf/`](../proyecto-reto/04-fabricacion/fixture-barrenos-sup-mdf/) | DISEÑO e insertado en el CAD; uso en taller PENDIENTE DE CONFIRMACIÓN |
| Impresión FDM, PETG | Cubiertas de la rueda | Holguras: hexágono 12.9 entre caras (flecha de 12.7), M5 de 5.15, eje de 6.5 mm | EN DESARROLLO |
| Impresión FDM, TPU 95A | Rodillos (intento) | Bambu Lab X2D / P2S, capa de 0.2 mm, 4 paredes, 60 % de relleno ([`impresion-rodillos-tpu.md`](../proyecto-reto/04-fabricacion/impresion-rodillos-tpu.md)) | CONFIGURACIÓN HISTÓRICA (ver §9) |
| Impresión FDM, PETG + funda termoencogible texturizada + tubo de aluminio | 48 rodillos | Parámetros de impresión, tipo de termofit y proceso de corte del tubo: PENDIENTE DE CONFIRMACIÓN | IMPLEMENTADO (aclaración de Rodrigo, 2026-11-30) |
| Banco de tolerancias PETG | Hexágono, M5, ejes | [`banco-tolerancias.md`](../proyecto-reto/04-fabricacion/banco-tolerancias.md) | Impreso; resultados fila por fila **sin registrar** |

El 2026-11-16, los motores con ruedas ya estaban montados en el chasis y giraron sin apoyar el robot
(ver [03_Embedded](../03_Embedded/firmware-tlaloc-control-ruedas.md)).

## 8. Software de diseño
- SolidWorks 2026 SP1.1: CAD, ensamble de 499 componentes.
- SolidWorks Simulation: FEA.
- Bambu Studio: laminado.
- Archivos CAD: fuera de git por el `.gitignore` (`*.SLDPRT`, `*.SLDASM`). La ruta de almacenamiento compartido (Teams/SharePoint) está PENDIENTE DE CONFIRMACIÓN.

## 9. Problemas encontrados y soluciones
| Fecha | Problema | Solución |
|---|---|---|
| 2026-10-01 | El alojamiento del eje del rodillo (2 mm) era el eslabón débil | Alojamiento de 6 mm. El rodillo se acortó de 65 a 57 mm, lo que hace que la rueda cabecee **0.52 mm**, 12 veces por vuelta |
| 2026-10-01 | Pico de esfuerzo en la raíz de la oreja (FEA) | Se eliminó la muesca del anillo de Ø14 y se agregó un redondeo |
| 2026-10-01 | Los bujes de PETG fallan en la FEA (caso B) | Rodamientos R4-ZZ |
| 2026-10-15 | **Ensayo fallido:** 12 rodillos de TPU impresos de pie fallaron a ~20 % de altura (z ≈ 13 mm) en la X2D y la P2S. Apoyaban en un anillo de 1 mm | Lote de 6 por placa en la P2S, z-hop de 0.4, sin fuzzy skin, brim de 9 (8.1 h, 98.5 g). Resultado PENDIENTE DE CONFIRMACIÓN |
| 2026-10-23 | Chasis soldado a mano con errores: no se puede barrenar por cota | Fixture de MDF de referencia (completo, medio y mínimo); el vigente es el mínimo |
| 2026-11-14 | El CAD da l_x, l_y y r distintos a los provisionales del firmware y de ROS 2 | Ver §11 y [04_ROS2](../04_ROS2/ros2-navegacion-amr.md) |

## 10. Limitaciones
- No hay masa real, ni pruebas de carga, ni verificación del factor de seguridad contra vuelco.
- La FEA se hizo sobre la V6; la v7 vigente no se ha simulado.
- No hay planos de fabricación del chasis ni plano general; solo DXF de corte y `Brazo4_1_fab.SLDDRW`.

## 11. Estado actual y configuraciones históricas
| Elemento | Vigente | Histórico (CONFIGURACIÓN HISTÓRICA) |
|---|---|---|
| Rueda | v7 (Ø169, 12 rodillos, 2 cubiertas, R4-ZZ) | V6: Ø149.38, pieza central y bujes. Rev. B: Ø152.4 (6 in), 10 rodillos |
| Radio de rueda en el firmware y en ROS 2 | **0.0747 m (V6) — sin actualizar** | Valor del CAD v7: 0.0845 m |
| l_x / l_y en el firmware y en ROS 2 | **0.25 / 0.28 m — provisionales** | Valores del CAD: 0.2576 / 0.1993 m |
| Estructura | Tubular de acero soldado | Perfil de aluminio 40×40 (descartado) |
| Nombre del robot | AMR / MoMA | "AGV" en documentos anteriores al 2026-10-15 y en los IDs `OF-2026-AGV-00x` |

## 12. Trabajo pendiente y mejoras
1. Pesar el robot completo y por subsistema.
2. Inspección dimensional del chasis: escuadra, diagonales y planitud.
3. FEA de la rueda v7 y prueba de carga estática (pesos conocidos sobre la plataforma).
4. Adoptar r, l_x y l_y del CAD **a la vez** en el firmware, `amr.yaml` y el xacro, y calibrar con cinta y giro de 360°.
5. Plano general y planos de fabricación; fotos del proceso (en [10_Evidence](../10_Evidence/)).
6. Registrar los resultados del banco de tolerancias y del lote de rodillos.

## 13. Referencias
[1] B. E. Ilon, "Wheels for a course stable selfpropelling vehicle movable in any desired direction on the ground or some other base," U.S. Patent 3 876 255, Apr. 8, 1975.
[2] K. M. Lynch and F. C. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge Univ. Press, 2017.
[3] K. L. Johnson, *Contact Mechanics*. Cambridge, U.K.: Cambridge Univ. Press, 1985.
