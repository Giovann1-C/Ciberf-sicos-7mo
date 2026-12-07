# Simulaciones SolidWorks Simulation — rueda mecanum (V6 y v7)

Aquí van solo los archivos livianos: **imágenes de resultados, logs del solver y la biblioteca de materiales**.
Los modelos (`.SLDPRT/.SLDASM`) y los resultados (`.CWR`, 45–340 MB cada uno) no caben en git:
el `.gitignore` bloquea el CAD y GitHub rechaza archivos de más de 100 MB. Viven en Teams/SharePoint.

| Versión | Estudios | Resultados `.CWR` |
|---|---|---|
| V6 | `Sim_A_actual` y `Sim_B_cople_hex`, cada uno con 1 Estática (peso), 2 Torsión (motor), 3 Combinada, 4 Combinada con redondeo (8 estudios) | 8 archivos, 270–340 MB c/u |
| v7 | Estática (peso) y Torsión (motor) | 2 archivos, 46 MB c/u |

- `V6/imagenes`, `v7/imagenes`: comparaciones entre estudios y von Mises.
- `*/logs-solver`: benchmark del solver por estudio.
- Los reportes escritos están en la carpeta `simulacion/` (un nivel arriba).
