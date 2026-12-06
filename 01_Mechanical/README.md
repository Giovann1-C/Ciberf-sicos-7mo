# 01 · Diseño mecánico y manufactura

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

La base mecanum emplea un bastidor soldado de tubular de acero cal. 18. El brazo de 4 GDL incorpora actuadores GIM8108 y eslabones de aluminio 6061-T6 documentados. Las cubiertas y rodillos de las ruedas son PETG, con ejes y flechas de aluminio. Las propuestas con TPU para rodillos y perfil de aluminio para chasis corresponden a versiones históricas.

<p align="center"><img src="../10_Evidence/CAD_y_FEA/moma_isometrica.png" width="570" alt="Ensamble CAD de MoMA"></p>

## Configuración y datos relevantes

| Parámetro | Valor documentado |
|---|---|
| Base (envolvente CAD) | 684 × 465 mm |
| Chasis CAD | 600 × 400 mm |
| Plataforma / despeje | 191 / 33 mm aprox. |
| Masa de diseño / estimación sin pieza | 35 / 29.2 kg; no pesaje |
| Rueda V7 | Reducción de volumen CAD de 590 a 397 cm³ por rueda |
| Control de brazo | 4 GDL; M1 base, M2 hombro, M3 codo, M4 muñeca |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [CAD y ensamblajes](CAD) | Modelos y archivos de referencia, procedencia y restricciones. |
| [Fabricación](Fabricacion) | DXF, fixtures, tolerancias, rueda V7 y simulaciones. |
| [Modelo del brazo](brazo-moma-modelo-mecanico.md) | Articulaciones, referencias físicas y límites URDF. |
| [Diseño inicial de base](cinematica-mecanum-diseno-inicial.md) | Antecedentes de cinemática. |
| [Vistas y estudios](../10_Evidence/CAD_y_FEA) | Renders del ensamble y FEA históricos. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

No extrapolar el factor de seguridad FEA V6 a la rueda física final. Masa, carga, aleaciones y dimensiones requieren verificación. Las referencias mecánicas de GUARDADO y las poses de software son distintas.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
