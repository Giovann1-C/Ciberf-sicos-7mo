# MEC-SOL-AL6061-025X4

[Inicio de FiLi](../../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../08-cierre/conciliacion-registros.md)

> **Contexto de la revisión del 5/12/2026:** Ficha de material de la línea base. No asumir que toda la solera adquirida corresponde a piezas instaladas en la configuración final.


> **DESCARTADO 2026-09-30.** Se eligió 6061-T6 de 1/4 × 6 in → **MEC-SOL-AL6061-025X6**.
> Cortes y programas CNC: `proyecto-reto/04-manufactura/cam-brazo/README.md`.

- **Descripcion:** Solera aluminio 6061-T6 1/4 x 4 in (6.35 x 101.6 mm), corte 1.2 m - eslabones Brazo_2, Brazo_3, Brazo4_1, Brazo1_1
- **Parte:** AL6061-025x4
- **Fabricante:** Generico
- **Costo unitario:** $600 MXN
- **Lead time:** 1 semanas
- **Proveedor:** POR DEFINIR
- **Subsistema:** Brazo

## Lista de corte (2026-09-29)
Fuente: CAD en `Documents\solid\Brazo_robotico_AMR\`, material en bruto = envolvente + 5 mm por lado.
Una pieza de cada una. Todas caben en el ancho de 4" (101.6 mm).

| Pieza | Envolvente (mm) | Tramo de solera (mm) | Volumen final |
|---|---|---|---|
| Brazo_2 | 83 x 369.5 | 380 | 135.7 cm3 |
| Brazo_3 | 83 x 319.5 | 330 | 113.7 cm3 |
| Brazo4_1 | 90 x 228 | 238 | 99.4 cm3 |
| Brazo1_1 | 160 x 90 (girada) | 170 | 69.5 cm3 |
| **Total** | | **1118 + 4 cortes x 3 = ~1130 -> pedir 1.2 m** | 418 cm3 = 1.13 kg |

Tramo de 1.2 m de 6061 1/4 x 4 in = ~2.1 kg. Costo en catalogo es **estimado**, falta cotizar.

## Ficha tecnica
_(deja aqui el PDF del datasheet)_

## Contacto del proveedor
- Empresa: Metales MarChina (metmar.com.mx). Matriz Revolucion 350 GDL **cerrada permanentemente**
- Sucursal Zapopan Norte: Juan Pablo II 593 · (33) 3633-7881 · ramon@metmar.com.mx
- Sucursal Zapopan Sur: Volcan Boqueron 1234 · (33) 3620-8794 · juanluis@metmar.com.mx
- Pedidos web: pedido.web@metmar.com.mx

## Cotizaciones
| Fecha | Proveedor | Precio | Lead time |
|---|---|---|---|
| 2026-09-30 | MarChina web, **1/4 x 6 in 6061-T6** (dado 17592, cod. A249cr) | $680.22 (al parecer por m; tramo 3.66 m) | stock |
| 2026-09-30 | MarChina web, 1/4 x 4 in **6063-T5** (dado 17591, cod. A248) — no es 6061 | $406.09 (al parecer por m; tramo 3.66 m) | stock |

Precios de la pagina, no cotizacion formal. Confirmar: unidad del precio (m o tramo),
si venden corte de 1.2 m o solo tramo completo, e IVA.
En 1/4 x 4 in la pagina solo ofrece 6063-T5; 6061-T6 en 1/4 aparece a partir de 6 in.
