# Fixture de barrenado del chasis superior (MDF 10 mm)

[Inicio de MoMA](../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../README.md)

> **Contexto de la revisión del 5/12/2026:** Útil para la placa superior; las dimensiones y archivos de fabricación deben interpretarse según la revisión descrita en este documento.


Fecha: 2026-10-27. CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\Fixture_sup_MDF\`
(`Fixture_sup_MDF.SLDASM`, `MDF_sup_regleta`, `MDF_sup_puente`). Insertado en `Parte_Superior\Plataforma_Sup_Oct.SLDASM`.

## Qué se barrena
4 barrenos verticales Ø6 en los `Medios_L`, al centro de las uniones con los `Medios_M`:
x = 757.18 / 907.18 y z = 1295.06 / 1445.06. Forman un cuadro de 150 × 150 mm.

## Qué fallaba en la primera versión (`Fixture_arriba_agujeros` + 4 `Fixture_lateral_arriba`)
- Las laterales medían 130.95 mm, exactamente el hueco entre `Medios_L`, y sus puntas llegaban a las esquinas soldadas
  `Medios_M`–`Medios_L`. Con los cordones y el error de soldadura no entran.
- Las laterales encerraban cada `Medios_M` con 0 mm de juego en z.
- La placa se apoyaba plana justo sobre las uniones, donde están los cordones, y cojea.
- Guía Ø6 = broca Ø6: la broca se atora y quema el MDF.
- Área de piezas: unos 205 cm², con una placa de 169 × 189 mm.

## Diseño corregido
| Pieza (DXF) | Cant. | Tamaño (mm) | Función |
|---|---|---|---|
| `MDF_sup_regleta_x2` | 2 | 174 × 30.2 | Guía apoyada directo sobre el `Medios_L`: 2 barrenos Ø6.2 a 150 mm + 2 ranuras |
| `MDF_sup_puente_x2` | 2 | 191 × 37.1 | Ubica en x y z; sujeta la regleta por encima y la fija con una pestaña de 10 mm que baja por su ranura hasta el tubo |

- **Contacto (v2, 2026-10-27):** la regleta se apoya directamente en la cara superior del perfil para mayor precisión.
  La regleta derecha es la misma pieza girada 180°.
- **Antes de barrenar:** esmerila a ras cualquier cordón que sobresalga arriba en las 4 uniones `Medios_M`–`Medios_L`.
  La regleta pasa sobre ellas y cojearía.
- **Ubicación en x:** dedos exteriores contra las caras de fuera de los dos `Medios_L`, con **1 mm de juego por lado**
  para el error de soldadura en el ancho.
- **Ubicación en z:** un dedo central de cada puente baja junto a la cara interior de cada `Medios_M`, a media longitud, lejos de las esquinas.
  Juego de 0.25 mm por lado.
- **Patrón exacto:** las ranuras de las regletas son exactas, así que el patrón de 150 × 150 mm queda fijo por el corte.
- **Material:** área de piezas de unos 172 cm², 16 % menos. El juego completo cabe en **191 × 144 mm** (`Fixture_sup_CORTE_1_juego.dxf`).

## Verificación en CAD
- `Plataforma_Sup_Oct.SLDASM`: 0 interferencias del fixture contra el marco.
  La única interferencia que queda, `Medios_L-1`/`Medios_S-4` (0.7 mm³), ya estaba en el marco.
- Las 4 guías son coaxiales con los barrenos de los `Medios_L`.
- Tu placa y tus 4 laterales quedaron **suprimidas**, no borradas.

## Uso
1. Esmerila a ras los cordones de arriba en las 4 uniones. Mete las pestañas de los puentes en las ranuras de las regletas (con cola blanca si quieres que quede fijo).
2. Asienta el fixture con los dedos centrales entre los dos `Medios_M` y los exteriores por fuera de los `Medios_L`.
3. Centra a ojo el juego de 1 mm, sujeta con 2 prensas y barrena con broca de 6 mm.

DXF en mm, capa CORTE, sin compensación de kerf. Diseñado para MDF de 10.0 mm.
