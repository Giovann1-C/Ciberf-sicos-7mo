# Resumen técnico para IEEE — Diseño mecánico, CAD y manufactura

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

El CAD reporta 684 × 465 mm de envolvente de base, chasis de 600 × 400 mm, altura de plataforma ≈191 mm y despeje ≈33 mm. Masa CAD incompleta 22.3 kg; estimación 29.2 kg sin pieza; diseño 35 kg totales, carga objetivo de 2–5 kg no probada. Chasis tubular acero cal. 18, eslabones de aluminio 6061-T6. Configuración física confirmada por el equipo el 30/11/2026: cubiertas y rodillos de PETG, ejes de los rodillos de aluminio y flechas motor–rueda fabricadas con varillas hexagonales de aluminio. Las menciones anteriores a rodillos de TPU 95A y ejes de acero corresponden a propuestas o documentación previa y no describen la fabricación final. Verificar dimensiones y aleaciones exactas.

La rueda V7 reduce el volumen de PETG de ≈590 a 397 cm³ por rueda respecto a V6; se reportan 12 rodillos de 52 mm tras rediseño, con rodamientos R4-ZZ. Diámetro reportado 169 mm, pendiente de confirmar físicamente. La FEA V6 (no V7) reporta FS local 3.9 en hub y ≈1.2 entre capas de la zona crítica; cálculo de vuelco FS 1.7 para la condición indicada. No equivalen a carga útil validada. Los resultados FEA corresponden a la geometría y materiales definidos en cada estudio histórico; no deben extrapolarse a la configuración física corregida.

**Pendiente:** pesar robot, confirmar versión fabricada, aleaciones, dimensiones y diámetro, verificar cálculo de 482 N, documentar gripper intercambiable y CAD completo con Pack and Go autorizado.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [01_Mechanical/Fabricacion/rueda-mecanum-v7.md](../01_Mechanical/Fabricacion/rueda-mecanum-v7.md)
- [01_Mechanical/Fabricacion/simulacion/rueda-mecanum-simulacion-fea.md](../01_Mechanical/Fabricacion/simulacion/rueda-mecanum-simulacion-fea.md)
- [01_Mechanical/Fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md](../01_Mechanical/Fabricacion/simulacion/rueda-mecanum-cargas-y-estudio-1.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Base mecanum con bastidor de tubular de acero calibre 18 y brazo de cuatro GDL con eslabones de aluminio 6061-T6. Cubiertas y rodillos PETG; ejes de rodillos y flechas hexagonales de aluminio. El CAD y FEA históricos se conservan por versión; el radio de rueda de 95.9 mm es un parámetro del controlador, no una medición del diámetro físico.

Las dimensiones, masa y capacidad de carga del prototipo requieren mediciones físicas; no extrapolar la FEA V6 a la rueda fabricada.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).
