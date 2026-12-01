# Filiberto — modelo mecánico y articular

Manipulador de cuatro articulaciones rotacionales, cuatro GIM8108-48-D y eslabones de aluminio 6061-T6 mecanizados. Carcasas ABS-PC asignadas en CAD, sin confirmar material físico. El CAD inicial COMPA_FILI contiene base fija y link1–link4. El equipo reporta herramienta intercambiable, dedos flexibles, servo MG996 y sensor resistivo MF01. La alternativa neumática/de vacío quedó como propuesta por costo.

## Coordenadas y límites
URDF final reportado con Z hacia arriba y gripper fijo. Verificar ejes, offsets y transformaciones con el URDF real.

| Articulación | Guardado físico reportado (°) | Inferior URDF reportado (°) | Superior (°) |
|---|---:|---:|---:|
| M1 / Joint_0 | 0 | -200 | 200 |
| M2 / Joint_1 | -107.41 | -107.41 | 105.65 |
| M3 / Joint_2 | 152.47 | -157.24 | 152.10 |
| M4 / Joint_3 | -126.565 | -126.565 | 125 |

La postura de guardado se adoptó el 19/11. La configuración vertical de ceros era de pruebas; no utilizarla como referencia física de arranque. M3 de guardado excede 0.37° el límite superior URDF: discrepancia conocida que exige contrastar modelo, calibración y topes; no ampliar límites sin revisión. Los límites del puente no son necesariamente los físicos. Las longitudes MDH preliminares no son dimensiones finales. La cinemática directa debe derivarse del CAD/URDF real; documentar el solver de inversa empleado. Cuatro GDL no garantizan una pose cartesiana arbitraria.

## Pendientes
CAD completo, planos, masas, centros de masa, tensores de inercia, longitudes entre ejes, ejes reales, análisis de torque, estabilidad y carga. Documentar interfaz de herramientas, rigidez, repetibilidad y cambio medido. Calibrar sensor y verificar agarres.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
