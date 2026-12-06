# Mapa del laboratorio — FiLi

[Inicio](../../README.md) · [ROS 2](../README.md) · [Manual de navegación](../../MOMA_FILI/README.md)

<p align="center"><a href="mapa_laboratorio.png"><img src="mapa_laboratorio.png" alt="Mapa de ocupación del laboratorio" width="720"></a><br><sub>Mapa del laboratorio obtenido mediante SLAM Toolbox; imagen de referencia conservada sin modificar.</sub></p>

## Metadatos operativos

| Parámetro | Valor |
|---|---|
| Resolución | 0.050 m/píxel |
| Origen | (-2.166, -1.341, 0) |
| Extensión reportada | 11.8 × 7.4 m |
| Modo | trinary |
| Umbral de ocupación / libre | 0.65 / 0.196 |

El origen, resolución y umbrales provienen del YAML. La extensión corresponde a la documentación técnica. AMCL utiliza el par [mapa PGM](../../MOMA_FILI/maps/mapa_laboratorio.pgm) y [YAML](../../MOMA_FILI/maps/mapa_laboratorio.yaml), no la vista PNG.

## Estaciones configuradas

| Estación | X (m) | Y (m) | Yaw (°) |
|---|---:|---:|---:|
| inicio | 0.000 | 0.000 | 2.4 |
| recoger | 1.468 | -0.225 | 0.0 |
| dejar | 7.120 | 4.285 | 180.0 |

Fuente: [estaciones.yaml](../../MOMA_FILI/estaciones.yaml). Las poses no son mediciones de precisión. El mapa anterior room.pgm se conserva como antecedente, no como mapa operativo.

**Procedencia:** vista PNG del [repositorio complementario](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/docs/mapa_laboratorio.png). Confirmar condiciones, escala y autorización de publicación. Ver [integración y configuración ROS](../moma-integracion-moma-fili.md).
