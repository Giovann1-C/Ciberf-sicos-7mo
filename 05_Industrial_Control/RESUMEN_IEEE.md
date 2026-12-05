# Resumen técnico para IEEE — Automatización industrial

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

No se identificó un proyecto PLC, exportación Optix, programa Kinova/UR3 o configuración de riel independiente. El respaldo de la NUC del 5/12 sí contiene el puente MQTT de MoMA hacia Optix. La propuesta general y diagramas anteriores describen alimentación CNC. El alcance final informado por el equipo es inspección mediante UR3/Cognex y clasificación mediante Kinova/riel, coordinados con PLC Allen-Bradley y Optix. No trasladar la propuesta histórica como implementación.

**Pendiente:** programas autorizados, mapa de tags, estados, coordenadas, versiones, diagramas y logs de ciclo. Documentar interbloqueos; no afirmar que están validados.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [11_PMI/06-documentacion/diagrama-celda.html](../11_PMI/06-documentacion/diagrama-celda.html)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

El alcance final es transporte y entrega de piezas por MoMA para inspección UR3/Cognex y clasificación mediante Kinova sobre riel. El respaldo NUC contiene un puente MQTT hacia FactoryTalk Optix que recibe inicio/detención, ejecuta la rutina y publica estado y entrega. El programa de PLC y los controladores externos no están en los tres ZIP.

La alimentación directa CNC Haas fue excluida (CC-001); la integración industrial reportada no sustituye los registros de cada controlador ni la aceptación de la celda.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
