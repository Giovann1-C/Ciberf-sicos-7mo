# Diagnóstico

[Inicio de FiLi](../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../firmware/Motores_AMR_IMU/README.md)

> **Contexto de la revisión del 5/12/2026:** Utilidades de diagnóstico de las etapas de banco del AMR, conservadas por trazabilidad. Verificar protocolo, versión y puertos antes de utilizarlas.


## Alcance
Registro de eventos, telemetría, detección de fallas, autoprueba al arranque y tablero de estado de la celda.

## Regla de diseño
Ningún módulo escribe en consola directamente: todos registran a través de aquí.

## Tecnología
Python · C

## Responsable
⬜ _por asignar_

## Estado
Carpeta creada el 2026-09-04. Sin código aún.

## Convenciones
- Nombres de archivo en `kebab-case`, sin acentos ni espacios.
- Cada entrega de código incluye su prueba mínima y una nota de cómo ejecutarla.
- Las dependencias externas se declaran en el README de este módulo, no se asumen.
