# Mando PC

**[Probar la demo en el navegador](https://alvaro1783.github.io/mando-pc/)** (no controla ningún PC, es una simulación)

Convierte el móvil en el mando de tu ordenador. Pensado para ver series con el portátil conectado por HDMI a una tele que no es smart, sin levantarse del sofá.

![Mando en el móvil](docs/captura.png)

## Qué hace

- **Mando:** pausa, volumen, avanzar, pantalla completa y panel táctil para el ratón.
- **Abrir:** Netflix, Prime Video, YouTube, atresplayer, RTVE Play y Spotify.
- **Escribir:** el teclado del móvil escribe en el PC.
- **Dormir:** pausa y suspende el PC a los 30, 60 o 90 minutos.
- **Pantallas:** solo tele, solo PC o las dos.

El porqué de cada decisión, los problemas y lo que falta están en la [memoria del proyecto](MEMORIA.md).

## Cómo se usa

Necesita Windows 10 u 11, Python 3 y un PC que pueda crear una zona wifi.

1. Descarga el proyecto y abre `CONECTAR MOVIL.bat`.
2. Escanea el primer QR para unirte a la wifi del PC.
3. Escanea el segundo para abrir el mando y añádelo a la pantalla de inicio.

Si Windows pregunta por el firewall, permite el acceso. `ARRANQUE-AUTOMATICO.bat` hace que se abra al iniciar sesión; ejecutarlo otra vez lo quita.

## Cómo funciona

```
Móvil (navegador) ── HTTP por la wifi del PC ──> mando.py ──> API de Windows
```

- `mando.py`: servidor HTTP que usa solo la biblioteca estándar de Python y llama a `user32` con `ctypes`.
- `pagina.html`: interfaz del móvil, sin frameworks.
- `conectar.html` y `qr.js`: pantalla con los QR, visible solo desde el propio PC.
- `wifi.ps1`: enciende la zona wifi con la API de Windows.

## Seguridad

- Solo atiende a la red que crea el PC (`192.168.137.0/24`), no a la wifi de casa.
- Cada instalación genera su propia clave aleatoria. Tras 10 fallos seguidos, el aparato se bloquea 5 minutos.
- Solo ejecuta órdenes de una lista cerrada.
- **Limitación:** el tráfico va por HTTP. Lo protegen la contraseña de la wifi y la clave, pero no hay cifrado propio. Quien tenga las dos cosas puede manejar el PC.

## Pruebas

```
python -m unittest discover tests
```

Simulan las llamadas a Windows, así que funcionan en cualquier sistema.

## Créditos

Desarrollado con ayuda de Claude. El QR se genera con [qrcode-generator](https://www.npmjs.com/package/qrcode-generator), de Kazuhiko Arase (MIT).
