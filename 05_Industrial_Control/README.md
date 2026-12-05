# 05 — Automatización y coordinación industrial

## Alcance del área

El alcance final es transporte y entrega de piezas por MoMA para inspección UR3/Cognex y clasificación mediante Kinova sobre riel. El workspace NUC contiene un puente MQTT hacia FactoryTalk Optix que recibe inicio/detención, ejecuta la rutina y publica estado y entrega. El programa de PLC y los controladores externos no están en los tres ZIP.

## Guía de archivos

| Documento | Acceso |
|---|---|
| Puente Optix en NUC | [Código](../MOMA_FILI/tools/optix_rutina.py) |
| Contrato MQTT | [Abrir](../06_Communications/contrato-interfaces-moma.md) |
| Alcance y cambios | [Abrir](../09_Documentation/cambios-alcance-pmi.md) |
| Diseño CNC histórico | [Abrir](coordinacion-cnc-diseno-inicial.md) |
| Validación | [Abrir](../08_Experimental_Data/moma-evidencias-validacion.md) |
| Fuentes e inventario histórico | [Índice](INDICE_FUENTES.md) |
| Síntesis para el artículo | [IEEE](RESUMEN_IEEE.md) |

## Criterio de interpretación

La alimentación directa CNC Haas fue excluida (CC-001); la integración industrial reportada no sustituye los registros de cada controlador ni la aceptación de la celda.

[Inicio del repositorio](../README.md) · [Cierre documental del proyecto](../11_PMI/08-cierre/README.md)
