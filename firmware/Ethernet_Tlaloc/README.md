# Ethernet Tláloc — desarrollo de laboratorio

[Inicio](../../README.md) · [Firmware operativo de FiLi](../README.md)

Proyecto S32 Design Studio incorporado en el PR #25, separado de los firmwares que controlan el brazo y la base en la demostración final. Incluye configuración de GMAC, interfaz Ethernet, PHY KSZ8091 y una pila lwIP. Los módulos M03, M04 y M05 corresponden al desarrollo de comunicaciones del proyecto; su presencia no acredita una prueba de extremo a extremo ni su uso en el robot final.

| Recurso | Contenido |
|---|---|
| [src/main.c](src/main.c) | Entrada de la aplicación de laboratorio |
| [src/eth_lab_config.h](src/eth_lab_config.h) | Parámetros del proyecto |
| [src/ethernetif_gmac.c](src/ethernetif_gmac.c) | Interfaz de red GMAC |
| [src/eth_phy_ksz8091.c](src/eth_phy_ksz8091.c) | Interfaz PHY |
| [Ethernet_Tlaloc.mex](Ethernet_Tlaloc.mex) | Configuración S32DS |
| [lwIP COPYING](lwip/COPYING) | Licencia de lwIP |

Para reproducir, revisar el proyecto y las dependencias RTD compatibles con la placa. Conservar avisos y licencias de terceros; revisar permisos de redistribución de los archivos generados de NXP. No se realizó una compilación ni una prueba de red en esta revisión. La arquitectura operativa de FiLi conserva UART 115200 para brazo y UART 230400 para ruedas.
