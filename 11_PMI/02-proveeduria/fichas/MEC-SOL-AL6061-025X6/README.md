# MEC-SOL-AL6061-025X6

[Inicio de MoMA](../../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../08-cierre/conciliacion-registros.md)

> **Contexto de la revisión del 5/12/2026:** Ficha de material de la línea base. Las dimensiones y cantidades de adquisición no reemplazan los planos del ensamble final.


- **Descripcion:** Solera aluminio 6061-T6 1/4 x 6 in (6.35 x 152.4 mm), corte 1.2 m - eslabones Brazo_2, Brazo_3, Brazo4_1, Brazo1_1 (MarChina A249cr)
- **Parte:** AL6061-025x6
- **Fabricante:** MarChina
- **Costo unitario:** $680.22 MXN
- **Lead time:** 1 semanas
- **Proveedor:** Metales MarChina
- **Subsistema:** Brazo

## Ficha tecnica
_(deja aqui el PDF del datasheet)_

## Contacto del proveedor
- Empresa:
- Atencion:
- Tel/Email:

## Cotizaciones
| Fecha | Proveedor | Precio | Lead time |
|---|---|---|---|
| 2026-09-30 | Metales MarChina (web, A249cr) | $680.22/m (sin confirmar) | 1 sem |
| 2026-10-10 | Metales MarChina (compra real) | $844.80/m (prorrateado) | inmediato |

## Compra (OC-2026-010, recibida)
Tramos comprados: **40 · 35 · 26 · 19 · 12 cm** = 1.32 m. Se pagó junto con 0.15 m de
1/2 × 4 in (`MEC-SOL-AL6061-050X4`): **$1,266.00 en total**. MarChina no desglosó el precio, así que
se repartió en proporción al precio web ($680.22/m y $809.87/m) → $844.80/m aquí y $1,005.76/m allá.
Sustituye a las OC-2026-005, -008 y -009 (canceladas).

Uso de los tramos: 40 → Brazo_2 · 35 → Brazo_3 · 26 → Brazo4_1 · 19 → Brazo1_1.
**Tramo de 12 cm: por confirmar.** Se usó en una pieza del brazo, pero no se sabe en cuál
(2026-10-10). Ninguna de las 5 piezas del CAM tiene un bruto de 1/4 × 6 in de ese largo.

## Lista de corte (2026-09-30)
Tramos de ancho completo (152.4): Brazo_2 379.5 · Brazo_3 329.5 · Brazo4_1 238 · Brazo1_1 170 mm = 1117 mm + cortes -> pedir 1.2 m.
Detalle y programas CNC: `proyecto-reto/04-manufactura/cam-brazo/README.md`.
Precio de pagina (MarChina A249cr, $680.22, al parecer por m): confirmar unidad, corte e IVA.
