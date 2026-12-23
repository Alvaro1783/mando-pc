# Mando PC

**[Probar la demo en el navegador](https://alvaroegeasanchez.github.io/mando-pc/)** (no controla ningún PC, es una simulación)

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

Necesitas un PC con Windows 10 u 11 que tenga wifi e internet, y cualquier móvil o tableta con cámara y navegador. No hay que instalar nada en ninguno de los dos.

1. En el PC, descarga **[MandoPC.exe](https://github.com/alvaroegeasanchez/mando-pc/releases/latest/download/MandoPC.exe)** y ábrelo. Aparece una página con dos QR, creados en ese momento para tu PC.
2. Con la cámara del móvil, escanea el primero para unirte a la wifi del PC.
3. Escanea el segundo para abrir el mando. Para tenerlo como una app, elige «Añadir a pantalla de inicio» en el menú del navegador o en el botón de compartir.

La próxima vez abre `MandoPC.exe`, conecta el móvil a la wifi del PC y toca el icono. Para cerrarlo, pulsa **Apagar el mando** en la página de los QR.

**Avisos de Windows, la primera vez:**

- **«Windows protegió su PC»:** sale porque el programa no está firmado. El código está aquí para revisarlo, y GitHub crea el `.exe` a partir de él. Si te fías, pulsa **Más información > Ejecutar de todas formas**.
- **Firewall:** permite el acceso, también en redes públicas. Sin eso, el móvil no puede llegar al PC.

**Si la wifi no se enciende sola,** actívala en Configuración > Red e Internet > Zona con cobertura inalámbrica móvil.

### Desde el código

Con [Python 3](https://www.python.org/downloads/) instalado, descarga el proyecto (**Code > Download ZIP**), extráelo y abre `CONECTAR MOVIL.bat`. `ARRANQUE-AUTOMATICO.bat` hace que se abra al iniciar sesión; ejecutarlo otra vez lo quita.

## Cómo funciona

```
Móvil (navegador) ── HTTP por la wifi del PC ──> mando.py ──> API de Windows
```

- `mando.py`: servidor HTTP que usa solo la biblioteca estándar de Python y llama a `user32` con `ctypes`.
- `pagina.html`: interfaz del móvil, sin frameworks.
- `conectar.html` y `qr.js`: pantalla con los QR, visible solo desde el propio PC.
- `wifi.ps1`: enciende la zona wifi con la API de Windows.
- `.github/workflows/exe.yml`: crea `MandoPC.exe` con PyInstaller, lo prueba en un Windows limpio y publica cada versión.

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

El QR se genera con [qrcode-generator](https://www.npmjs.com/package/qrcode-generator), de Kazuhiko Arase (MIT).
