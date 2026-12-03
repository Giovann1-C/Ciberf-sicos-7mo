# Organización de activos técnicos de MoMA — 3/12/2026

Corte central anterior: `c33dd5f50a9c586c9a74202b61a1ef0d0cc9ee6e`. Fuente complementaria fijada: [commit 87675ce](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/commit/87675cee9bb48816a8187f00e9e6896e8ef9e8df). Se compararon los árboles completos (1044 y 721 rutas de archivo, respectivamente); no se inspeccionó cada binario ni se ejecutó software.

## Traslados sin cambiar contenido
| Ruta anterior | Nueva ubicación | Git blob SHA |
|---|---|---|
| WhatsApp Video 2026-12-01 at 10.18.08 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.18.08 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.18.08%20PM.mp4) | `fe30c12eec0c3b64917daacd0f348525c3023b4a` |
| WhatsApp Video 2026-12-01 at 10.18.15 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.18.15 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.18.15%20PM.mp4) | `2eb205fa911e5dfe9631242d58afd87dd6b00024` |
| WhatsApp Video 2026-12-01 at 10.18.27 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.18.27 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.18.27%20PM.mp4) | `41e75c1d81d152a3341eed23cd4612b6b4ff4167` |
| WhatsApp Video 2026-12-01 at 10.25.45 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.25.45 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.25.45%20PM.mp4) | `e3a0866ca946a43eff2c476d0562f67e6dafaad5` |
| WhatsApp Video 2026-12-01 at 10.25.57 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.25.57 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.25.57%20PM.mp4) | `e644849b2dba74a75dbe47e58c808abc8d4fbbca` |
| WhatsApp Video 2026-12-01 at 10.26.00 PM.mp4 | [10_Evidence/Videos_Funcionamiento/WhatsApp Video 2026-12-01 at 10.26.00 PM.mp4](../10_Evidence/Videos_Funcionamiento/WhatsApp%20Video%202026-12-01%20at%2010.26.00%20PM.mp4) | `523a87111687071724b5cf52b4ac1782e949700b` |
| Diseño Chasis AGV.zip | [01_Mechanical/CAD/Diseno_Chasis_AGV.zip](../01_Mechanical/CAD/Diseno_Chasis_AGV.zip) | `d1e366d9fbe1e62c759d7e9d830bd222b3857705` |
| ROBOT_UR2.zip | [01_Mechanical/CAD/ROBOT_UR2.zip](../01_Mechanical/CAD/ROBOT_UR2.zip) | `39f3ada10d9581f8533cabcf5d4c2bce04f63879` |

## Recuperación desde fuente complementaria
| Origen | Destino | Git blob SHA |
|---|---|---|
| [cad/GIM8108-48-3D-Model.STEP_motor.SLDASM](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/cad/GIM8108-48-3D-Model.STEP_motor.SLDASM) | [01_Mechanical/CAD/GIM8108-48-3D-Model.STEP_motor.SLDASM](../01_Mechanical/CAD/GIM8108-48-3D-Model.STEP_motor.SLDASM) | `b279f45d962ab8733a6b7933e4154d1c32f1d0d9` |
| [docs/mapa_laboratorio.png](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/docs/mapa_laboratorio.png) | [04_ROS2/Mapas/mapa_laboratorio.png](../04_ROS2/Mapas/mapa_laboratorio.png) | `20b730a12d2c7ff293b104c73dfc295802279623` |

Los binarios importados fueron comparados por hash con los originales. El modelo de actuador tiene procedencia externa posible y requiere revisar licencia y dependencias antes de publicación. No se copiaron versiones anteriores de las dos presentaciones ya existentes en proyecto-reto/06-documentacion: presentan diferencias de contenido por hash y no se ha confirmado que sean mejoras. Tampoco se duplicaron los dos ZIP CAD, mallas, modelo ONNX, mapa PGM/YAML ni archivos de administración existentes. La fuente permanece inalterada.

## Estructura conservada
MOMA_FILI y firmware mantienen sus rutas funcionales; el mapa operativo continúa junto a su YAML. Los DXF, imágenes de fabricación, simulaciones, compras y tablero se conservan en proyecto-reto para mantener referencias internas. Los índices temáticos enlazan las fuentes sin duplicar. El .gitignore no cambia; evitar que los archivos de referencia provoquen falsas evidencias en el tablero basado en nombres. Los inventarios anteriores representan sus commits de corte; esta página documenta las rutas vigentes.

## Pendientes
Identificar el contenido de cada video; recuperar CAD completo mediante Pack and Go si hace falta; validar versiones y permisos; comprobar las referencias externas no visibles en GitHub y evaluar métricas del mapa. No se modificó software funcional ni se validó el robot.

> Actualización posterior: la gestión original se redistribuyó en las áreas técnicas y `11_PMI/`. Consultar el [registro de reorganización](reorganizacion-pmi.md). Las referencias anteriores describen el corte histórico de este documento.
