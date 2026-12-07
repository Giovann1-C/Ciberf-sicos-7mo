# Tailscale: entrar a la NUC desde la red del Tec

El WiFi del Tec bloquea WireGuard (UDP) y SSH hacia fuera, así que el túnel del VPS no conecta desde ahí.
Tailscale también usa WireGuard, pero cuando el UDP está bloqueado **pasa por HTTPS**, que el Tec sí deja salir.
Es gratis para uso personal. No reemplaza al VPS: `web.sh`, `remoto.sh` y el firewall funcionan con los dos.

```
Laptop ──Tailscale──► NUC        (cada una recibe una IP 100.x.y.z y un nombre)
```

## 1. Instalar (una vez, en la NUC y en la laptop)

En cada una, con internet:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

```bash
sudo tailscale up
```

Imprime un enlace `https://login.tailscale.com/a/...`: abrirlo en el navegador e **iniciar sesión con la misma cuenta
en las dos** (por ejemplo, con Google). Al terminar, en la terminal:

```bash
tailscale ip -4
```

Anotar la IP de la NUC (`100.x.y.z`). También se ve con `tailscale status`, que lista las dos máquinas.

> La NUC queda conectada a Tailscale aunque se reinicie. Para quitarla: `sudo tailscale down`.

## 2. Probar desde la laptop

```bash
tailscale status
```

```bash
ping -c 3 IP_TAILSCALE_NUC
```

```bash
ssh nucvnc@IP_TAILSCALE_NUC
```

Si `tailscale status` dice `relay "..."` en la NUC, va por HTTPS (más lento, pero funciona en el Tec).

## 3. Firewall de la NUC (una vez)

Ya incluye Tailscale: deja entrar la interfaz web (8090) y foxglove (8765) solo por `wg0` y `tailscale0`.

```bash
cd ~/MOMA_FILI && sudo ./remoto/firewall_nuc.sh
```

## 4. Usarlo

En la NUC (por SSH o en su escritorio), con `./start.sh ... map_name:=mapa_laboratorio` corriendo:

```bash
cd ~/MOMA_FILI && ./web.sh
```

Al arrancar dice en qué direcciones quedó, por ejemplo `Interfaz web en http://100.101.102.103:8090`.
Abrir esa dirección en la laptop o el celular (el celular también necesita la app de Tailscale con la misma cuenta).

Lichtblick (opcional): `./remoto/remoto.sh` en la NUC → en la laptop `ws://IP_TAILSCALE_NUC:8765`.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `tailscale up` no da enlace o se queda esperando | Revisar internet en esa máquina (`curl -I https://tailscale.com`) |
| `tailscale status` no muestra la otra máquina | No iniciaste sesión con la misma cuenta en las dos |
| `ping` responde pero la página no abre | `./web.sh` no está corriendo, o falta correr `firewall_nuc.sh` con la versión nueva |
| `web.sh` dice "Ni WireGuard ni Tailscale están arriba" | `sudo tailscale up` en la NUC y volver a abrir `./web.sh` |
