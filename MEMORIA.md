# Memoria del proyecto

## El problema

Conecto el portátil por HDMI a una tele que no es smart para ver series. Cada vez que quiero pausar, subir el volumen o avanzar tengo que levantarme hasta el PC. Quería hacerlo desde el móvil y sin instalar nada en él.

## La solución

Un programa en el PC abre una página web que solo se ve desde su propia red. El móvil la abre en el navegador y cada botón manda una orden. El PC la traduce en pulsaciones de teclado, movimientos de ratón o llamadas a Windows.

```
Botón del móvil → POST /hacer/pausa → comprobar red y clave → lista de órdenes → tecla en Windows
```

## Decisiones

| Decisión | Alternativa | Por qué |
|---|---|---|
| Página web | App para cada sistema | Sirve para cualquier móvil o tableta, no pasa por ninguna tienda de aplicaciones y se puede añadir a la pantalla de inicio. |
| Python sin librerías externas | Flask, pyautogui | No hay nada más que instalar y el `.exe` no arrastra dependencias. A cambio, hay que hablar con Windows directamente con `ctypes`. |
| Wifi creada por el PC | Wifi de casa | En una wifi compartida puede haber desconocidos, y algunas no dejan que los aparatos se vean entre sí. |
| Conectar con dos QR | Escribir la dirección y la clave | La primera versión pedía escribirlas en el móvil y era demasiado lío para un usuario normal. |
| Un solo `MandoPC.exe` | Pedir que se instale Python | Quien no sabe de informática no va a instalar Python ni a extraer un ZIP. El código sigue disponible para quien lo prefiera. |
| Lista cerrada de órdenes | Ejecutar cualquier comando | Aunque alguien consiguiera la clave, no podría lanzar programas a su gusto. |
| Sin servidor en internet | Supabase como intermediario | Evitaría cambiar de wifi, pero expondría el control del PC a internet y añadiría un servicio del que depender. |

## Problemas encontrados

- **Escribir tildes, eñes y emojis.** Simular teclas sueltas depende del idioma del teclado. Se resolvió con `SendInput` en modo Unicode, que envía el carácter y no la tecla.
- **Dos mandos abiertos a la vez.** En Windows, la opción de reutilizar el puerto permite que dos programas escuchen en el mismo. Se desactivó (`allow_reuse_address = False`), así el segundo detecta que ya hay uno.
- **La pantalla de los QR enseña la clave.** Por eso solo responde al propio PC, y comprueba también la cabecera `Host` para que otra web no pueda pedirla haciéndose pasar por local.
- **Encender la wifi sin abrir Ajustes.** Python no trae forma de hacerlo. Se usa la API de Windows desde PowerShell (`wifi.ps1`).
- **La clave se perdía dentro del `.exe`.** El programa se descomprime en una carpeta nueva cada vez que se abre, así que habría que escanear los QR siempre. La clave se guarda aparte, en la carpeta de datos del usuario.
- **No había forma de cerrarlo.** Funciona sin ventana, así que se añadió el botón «Apagar el mando». Solo obedece si lo pulsa la propia página.

## Seguridad

Hay tres filtros antes de obedecer una orden: que venga de la red del PC, que el aparato no esté bloqueado por fallar 10 veces y que la clave sea correcta. La limitación principal es que el tráfico va por HTTP: lo protege la contraseña de la wifi, pero no tiene cifrado propio.

## Pruebas

- **Automáticas:** 10 pruebas con Windows simulado. Cubren las órdenes, la clave, el bloqueo, los límites del ratón, la escritura, la pantalla de los QR y el botón de apagar.
- **Del `.exe`:** GitHub lo crea en un Windows limpio, lo abre y comprueba que responde, que rechaza una clave mala, que se cierra y que conserva la clave al volver a abrirlo. Si algo falla, no se publica.
- **En un caso real:** manejando un PC con Windows desde un móvil (iPhone), incluida la escritura de texto.
- **Sin comprobar todavía:** que `wifi.ps1` encienda la wifi cuando está apagada, móviles Android y otros PC.

## Qué falta

- Firmar el programa para que Windows no avise al abrirlo. Los certificados suelen ser de pago.
- Un icono junto al reloj para ver si está encendido y cerrarlo.
- Cifrado propio.
- Órdenes por voz desde el asistente del móvil. Es posible porque cada orden es una dirección web.
