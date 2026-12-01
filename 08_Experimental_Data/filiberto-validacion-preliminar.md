# Filiberto — validación preliminar

## Lecturas cuantitativas recuperadas
Memoria técnica del 7/11: dos desplazamientos individuales M2 ordenados desde ROS 2 y confirmados por encoder.

| Ensayo | Inicio (°) | Referencia (°) | Lectura final (°) | Error medida−referencia (°) |
|---|---:|---:|---:|---:|
| M2-01 | -40 | -30 | -30.06 | -0.06 |
| M2-02 | -30 | -20 | -20.15 | -0.15 |

Errores absolutos 0.06° y 0.15°. Dos lecturas aisladas no caracterizan precisión cartesiana, repetibilidad ni otros motores. No hay serie temporal, medida externa o incertidumbre recuperada. No se generan CSV artificiales.

## Registro cualitativo
| Fecha | Observación | Estado |
|---|---|---|
| 7–9/11 | PING/PONG, STATUS, control individual M1–M4 ROS 2 | Reportado probado |
| 12/11 | Plan/Execute MoveIt propio | Reportado en ROS |
| 16/11 | URDF con gripper orientado en RViz | Visualización |
| 21/11 | Lectura guardado M1=0, M2=-107.41, M3=152.47, M4=-126.56°; ERR=0, REF=1, FCAN=0, RPM100=0, SYNC BLOQ=0 | Reporte de estado |
| 21/11 | Ejecución física, detención a mitad del movimiento y recuperación seguida de nueva ejecución | Confirmación cualitativa |
| 29/11 | Tópicos JointState con ceros | Diagnóstico, no movimiento |

## Plan de ensayos propuesto
Definir versión, carga, instrumento, condiciones y criterios antes de probar. Registrar referencia y medición por articulación con tiempos para error final, RMSE, dispersión, tasa de éxito. Medir pose cartesiana externamente si se reclama exactitud del efector. Caracterizar sincronización, tiempo y paro con protocolo supervisado. Evaluar agarre e intercambio con carga autorizada y evaluación de estabilidad. Conservar logs y videos originales, incluidos fallos.

No se acredita ciclo integrado ni se presenta simulación como prueba física.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
