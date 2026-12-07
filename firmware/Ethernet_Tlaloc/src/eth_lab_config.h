/*
 * eth_lab_config.h — Parámetros comunes de la práctica Ethernet (M03–M05)
 * Módulo 4 Comunicaciones Digitales — S32K344 + lwIP
 *
 * Un solo plan de direcciones para los tres módulos. El PDF usa
 * 192.168.10.0/24 en M04 pero manda la telemetría UDP de M03 a 192.0.2.20,
 * que queda FUERA de esa subred: lwIP la enrutaría al gateway 192.168.10.1,
 * que no existe en un enlace aislado PC <-> tarjeta, y el datagrama nunca sale.
 * Aquí todo vive en 192.168.10.0/24.
 */
#ifndef ETH_LAB_CONFIG_H
#define ETH_LAB_CONFIG_H

/* Tarjeta (S32K344) */
#define LAB_BOARD_IP   192, 168, 10, 20
#define LAB_NETMASK    255, 255, 255, 0
#define LAB_GATEWAY    192, 168, 10, 1
#define LAB_NETWORK    192, 168, 10, 0

/* PC de laboratorio (configurar IP estática en el adaptador Ethernet) */
#define LAB_PC_IP_STR  "192.168.10.70"
#define LAB_PC_IP      192, 168, 10, 70

/* Puertos de M03 */
#define LAB_TCP_ECHO_PORT  5000U
/* El PDF usa 5001, pero en la laptop de Rodrigo ese puerto UDP lo ocupa
 * lktsrv.exe (servicio de Lenovo): el receptor en la PC no podría abrirlo. */
#define LAB_UDP_TELEM_PORT 5005U

#endif /* ETH_LAB_CONFIG_H */
