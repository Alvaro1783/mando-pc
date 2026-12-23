"""Mando del PC desde el móvil. Solo usa Python, sin instalar nada más.

Se abre con MandoPC.exe o CONECTAR MOVIL.bat y se queda funcionando sin ventana.
Solo atiende a aparatos de la wifi creada por el PC que tengan la clave (se guarda en clave.txt).

Recorrido de una orden: el móvil hace POST /hacer/pausa?k=CLAVE, do_POST comprueba la red y la
clave (permitido), busca "pausa" en ACCIONES y esa función pulsa la tecla en Windows.
"""
import base64
import ctypes
import hmac
import ipaddress
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PUERTO = 8765
IP_PC = "192.168.137.1"    # la del PC en la wifi que crea él mismo (zona con cobertura)
RED = ipaddress.ip_network("192.168.137.0/24")
EXE = getattr(sys, "frozen", False)      # True dentro de MandoPC.exe
AQUI = Path(__file__).resolve().parent
# El .exe se descomprime en una carpeta nueva cada vez, así que la clave se guarda fuera
DATOS = Path(os.environ["LOCALAPPDATA"]) / "MandoPC" if EXE else AQUI
CLAVE_TXT = DATOS / "clave.txt"
MAX_FALLOS = 10          # claves erróneas seguidas antes de bloquear un aparato
BLOQUEO_SEG = 300

# Códigos de tecla de Windows
IZQ, DER, BORRAR, INTRO = 0x25, 0x27, 0x08, 0x0D
SILENCIO, BAJAR, SUBIR, PLAY = 0xAD, 0xAE, 0xAF, 0xB3
# Teclas que Windows distingue de las del teclado numérico con un aviso extra
EXTENDIDAS = {IZQ, DER, SILENCIO, BAJAR, SUBIR, PLAY}


def tecla(codigo, veces=1):
    """Pulsa y suelta una tecla, como si se hiciera en el teclado del PC."""
    extra = 1 if codigo in EXTENDIDAS else 0
    for _ in range(veces):
        ctypes.windll.user32.keybd_event(codigo, 0, extra, 0)
        ctypes.windll.user32.keybd_event(codigo, 0, extra | 2, 0)      # 2 = soltar
        time.sleep(0.02)


def raton(evento, dx=0, dy=0):
    """Evento de ratón. 0x0001 mueve (dx, dy) desde donde está; 0x0002 y 0x0004 pulsan y sueltan."""
    ctypes.windll.user32.mouse_event(evento, dx, dy, 0, 0)


def clic():
    raton(0x0002)
    raton(0x0004)


def ejecutar(*orden):
    subprocess.Popen(orden)


# Lista cerrada de órdenes: lo que no esté aquí no se puede ejecutar desde el móvil
ACCIONES = {
    "pausa": lambda: tecla(PLAY),
    "atras": lambda: tecla(IZQ),
    "adelante": lambda: tecla(DER),
    "subir": lambda: tecla(SUBIR, 2),        # cada pulsación es un 2 %
    "bajar": lambda: tecla(BAJAR, 2),
    "silencio": lambda: tecla(SILENCIO),
    "pantalla": lambda: tecla(ord("F")),
    "borrar": lambda: tecla(BORRAR),
    "intro": lambda: tecla(INTRO),
    "clic": clic,
    "solo_tele": lambda: ejecutar("DisplaySwitch.exe", "/external"),
    "duplicar": lambda: ejecutar("DisplaySwitch.exe", "/clone"),
    "solo_pc": lambda: ejecutar("DisplaySwitch.exe", "/internal"),
}

# Solo se pueden abrir estas webs, nunca una dirección que llegue de fuera
WEBS = {
    "netflix": "https://www.netflix.com/browse",
    "prime": "https://www.primevideo.com/",
    "youtube": "https://www.youtube.com/",
    "atresplayer": "https://www.atresplayer.com/",
    "rtve": "https://www.rtve.es/play/",
    "spotify": "https://open.spotify.com/",
}


# Estructuras que pide SendInput. Tienen que medir lo mismo que en C o Windows las rechaza.
class _Teclado(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("letra", wintypes.WORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Raton(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("datos", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class _Union(ctypes.Union):
    _fields_ = [("teclado", _Teclado), ("raton", _Raton)]   # el ratón fija el tamaño que exige Windows


class _Entrada(ctypes.Structure):
    _fields_ = [("tipo", wintypes.DWORD), ("u", _Union)]


def escribir(texto):
    """Escribe letra a letra, con tildes, eñes y emojis."""
    crudo = "".join(c for c in texto if c.isprintable()).encode("utf-16-le")
    for i in range(0, len(crudo), 2):
        letra = int.from_bytes(crudo[i:i + 2], "little")
        for flags in (0x0004, 0x0006):      # pulsar y soltar, en modo Unicode
            e = _Entrada(1, _Union(teclado=_Teclado(0, letra, flags, 0, 0)))
            if not ctypes.windll.user32.SendInput(1, ctypes.byref(e), ctypes.sizeof(e)):
                raise OSError("la ventana que está abierta no deja escribir")
        time.sleep(0.005)


temporizador = None             # cuenta atrás de "Dormir"; solo hay una a la vez
candado = threading.Lock()


def suspender():
    """Pausa la serie y suspende el PC."""
    tecla(PLAY)
    time.sleep(1)
    ctypes.windll.powrprof.SetSuspendState(0, 0, 0)


def dormir(minutos):
    """Programa la suspensión. Pedir otra sustituye a la anterior y 0 la quita."""
    global temporizador
    if minutos not in (0, 30, 60, 90):
        raise ValueError
    with candado:
        if temporizador:
            temporizador.cancel()
            temporizador = None
        if not minutos:
            return "Temporizador quitado"
        temporizador = threading.Timer(minutos * 60, suspender)
        temporizador.daemon = True
        temporizador.start()
    return "El PC se suspenderá a las " + time.strftime("%H:%M", time.localtime(time.time() + minutos * 60))


# Icono de la pantalla de inicio, dentro del código para no depender de otro archivo
ICONO = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAMAAAAKE/YAAAAAYFBMVEX////9/f36+vqfoKIxhWAyg2Awgl4vfVsvfFsvfFoufFove1oue1osZU4yVEggSTobMywVGx4SFhoRFhoRFhkQFhkRFRkQFRkQFRgQFBgPEBUODhQODRQODBMJDBECBAlFGVQYAAADrUlEQVR4nO3c63qiMBAGYNQEzHJWLA0Huf+7bNB2f63BJPgNdue7gb7NM4FkIomSN0xEDfAJo1FhNCqMRoXRqDAaFUajwmhUGI0Ko1FhNCqMRoXRqDAaFUajwmhUGI3Kr0WrDBh1XAGt0kQKYGSsVCg6jUWWl8AUmWGHoZXIq7obgenPVS4Se43Y0UqWzajbBphWD12Z2NVWtDGPuvnU2Fw+xyrzHulUlGOLJs85j5W01bUFfYzzRlOYzWAPhfjjhU5FNTYkZt12tWWgreWR1TTkmzq3PPgeo5XMu5YK3YyleDwZH6MzMw2JqsOMdF95jTSjGc1oRjPamtPp/dAf1+vp483Qp2taTN0qgw1ET4foUE9r1AgWHe2L6RquxqL3UXSoJh3KBqN3u2gvu9AJCR/pnRns0AkJR0dmsHeBExKPvg32PCH9t2sU6HuNBExIGvRcI/tDN3lOSCL0z4TsvQabDB3t5od2PTUebDr0vUakzyqKEn2vkdJ9QtKi7xNSu05IYvTPQ9ttQpKjfx7aLm/IDaDdJ+QW0M6rqG2gHVdRG0H/XUU9pd4MOvre1jxT2BtC32pEXp9Qbwo9V0j/Vujbg69/r/Jw2ahvBO3y7NgI2nWvuwW0c1eBHu2xFSBHu6/xyNE+q2litN++hXhj67dDJG0hmGFOJ68GKhX6u+vh14akaosF9JeI0GGdPLJWb9ghBkFTPbQ7jUevcA6APyha4cQFjDbPuRXOtuCHn2ucIoLR65zXItEf18J1CUqPNmrfNyAhWq/0aw/+ORCjGc1oRv9WtIrf8Of1JnVHhdY6jx+7LOi5Ps40Ynt12Ec6q8kKxPbFiBU9V7W+4MFtayo6tcCsI53KQncNeLDbputLS0EvoZNU5NXYm38dF92NdSGsqqWPKLM4Kaq6A+ZclZm1NpbRiUpEnOXIxCJZMD/xNXOqkljiEh+zxe+Zn/puXAHzxBfYv/dj982F0agwGpX/FH1MXS/DoEeb97xjFi+VeDlaycz1MoxcEqOVKM6D42UYemG1/Gq0ksWgXS/D0GMZWCGBI52dtPvG5jLk1kslXotORTl49HOaobI0NV6N9mxCLTQIGP2PxLk7eb4oxXrlyKvR86U2l4vjfvs8VkF/NPzlEpfD0PUO6fr5Gp1nNlWvQ5sKqRxTzO9+WrSSInaKXLoaCoB236ovdTUQaIIwGhVGo8JoVBiNCqNRYTQqjEaF0agwGhVGo8JoVBiNCqNRYTQqjEaF0agwGpUv6qgZgh30C18AAAAASUVORK5CYII="
)

PAGINA_HTML = AQUI / "pagina.html"


def leer_clave():
    """Devuelve la clave guardada o crea una. Sin caracteres que se confundan, como la l y el 1."""
    if CLAVE_TXT.exists():
        clave = CLAVE_TXT.read_text(encoding="utf-8").strip()
        if len(clave) >= 8:
            return clave
    letras = "abcdefghjkmnpqrstuvwxyz23456789"
    clave = "".join(secrets.choice(letras) for _ in range(10))
    DATOS.mkdir(parents=True, exist_ok=True)
    CLAVE_TXT.write_text(clave, encoding="utf-8")
    return clave


CLAVE = ""
fallos = {}             # ip -> (intentos fallidos seguidos, momento del último)
visto = 0.0             # última vez que un móvil ha entrado con la clave
LOCALES = {"/conectar", "/qr.js", "/local/enlace", "/local/estado", "/local/wifi"}


def encender_wifi():
    """Lanza wifi.ps1, que devuelve el nombre y la clave de la wifi del PC en JSON."""
    try:
        hecho = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", (AQUI / "wifi.ps1").read_text(encoding="utf-8")],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=40, creationflags=0x08000000)      # sin ventana
        return json.loads(hecho.stdout.decode("utf-8"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"error": "No he podido encender la wifi"}


class Mando(BaseHTTPRequestHandler):
    """Atiende cada petición: GET sirve las páginas y POST ejecuta las órdenes."""
    timeout = 10

    def responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        datos = cuerpo if isinstance(cuerpo, bytes) else cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(datos)

    def error(self, codigo, texto):
        self.responder(codigo, json.dumps({"error": texto}, ensure_ascii=False))

    def permitido(self, consulta):
        """Tres filtros antes de obedecer: red del PC, aparato no bloqueado y clave correcta."""
        ip = self.client_address[0]
        if ip != "127.0.0.1" and ipaddress.ip_address(ip) not in RED:
            self.error(403, "Conecta el iPhone a la wifi creada por el PC")
            return False
        n, cuando = fallos.get(ip, (0, 0))
        if n >= MAX_FALLOS and time.time() - cuando < BLOQUEO_SEG:
            self.error(429, "Demasiados intentos. Espera 5 minutos.")
            return False
        dada = consulta.get("k", [""])[0]
        # compare_digest tarda lo mismo acierte o no, para no dar pistas de la clave
        if not hmac.compare_digest(dada.encode(), CLAVE.encode()):
            fallos[ip] = ((0 if n >= MAX_FALLOS else n) + 1, time.time())
            self.error(403, "La clave no es correcta")
            return False
        fallos.pop(ip, None)
        if ip != "127.0.0.1":
            global visto
            visto = time.time()
        return True

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/icono.png":
            return self.responder(200, ICONO, "image/png")
        if url.path in LOCALES:
            return self.local(url.path)
        if url.path != "/":
            return self.error(404, "No existe")
        if self.permitido(parse_qs(url.query)):
            self.responder(200, PAGINA_HTML.read_text(encoding="utf-8"), "text/html; charset=utf-8")

    def local(self, ruta):
        """Pantalla de conexión: enseña la clave, así que solo se ve en el propio PC."""
        if self.client_address[0] != "127.0.0.1" or self.headers.get("Host") != f"127.0.0.1:{PUERTO}":
            return self.error(403, "Solo desde el propio PC")
        if ruta == "/conectar":
            return self.responder(200, (AQUI / "conectar.html").read_bytes(), "text/html; charset=utf-8")
        if ruta == "/qr.js":
            return self.responder(200, (AQUI / "qr.js").read_bytes(), "text/javascript; charset=utf-8")
        if ruta == "/local/enlace":
            datos = {"url": f"http://{IP_PC}:{PUERTO}/?k={CLAVE}"}
        elif ruta == "/local/estado":
            datos = {"conectado": time.time() - visto < 30}
        else:
            datos = encender_wifi()
        self.responder(200, json.dumps(datos, ensure_ascii=False))

    def cerrar(self):
        """Botón "Apagar el mando". El Origin impide que otra web lo pulse por su cuenta."""
        propio = f"127.0.0.1:{PUERTO}"
        if (self.client_address[0] != "127.0.0.1" or self.headers.get("Host") != propio
                or self.headers.get("Origin") != f"http://{propio}"):
            return self.error(403, "Solo desde el propio PC")
        self.responder(200, json.dumps({"ok": True}))
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/local/cerrar":
            return self.cerrar()
        consulta = parse_qs(url.query)
        if not self.permitido(consulta):
            return
        aviso = ""
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if not 0 <= largo <= 4000:
                raise ValueError
            datos = json.loads(self.rfile.read(largo) or b"{}")
            if not isinstance(datos, dict):
                raise ValueError
            # "/hacer/pausa" -> zona "hacer", orden "pausa"
            _, zona, *resto = url.path.split("/")
            orden = "/".join(resto)
            if zona == "hacer" and orden in ACCIONES:
                ACCIONES[orden]()
            elif zona == "abrir" and orden in WEBS:
                webbrowser.open(WEBS[orden])
            elif url.path == "/raton":      # movimiento limitado a 600 px por mensaje
                raton(0x0001, *(max(-600, min(600, int(datos.get(c, 0)))) for c in ("dx", "dy")))
            elif url.path == "/escribir":
                escribir(str(datos.get("texto", ""))[:200])
            elif url.path == "/dormir":
                aviso = dormir(int(datos["min"]))
            else:
                return self.error(404, "Esa orden no existe")
        except (ValueError, TypeError, KeyError):
            return self.error(400, "No he entendido la orden")
        except OSError as fallo:
            return self.error(500, f"Windows no ha podido: {fallo}")
        self.responder(200, json.dumps({"ok": True, "aviso": aviso}, ensure_ascii=False))

    def log_message(self, *_):
        pass        # no escribir la clave en pantalla con cada pulsación


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False     # en Windows, True dejaría abrir dos mandos a la vez
    daemon_threads = True


def main():
    global CLAVE
    if sys.platform != "win32":
        sys.exit("Este mando es para Windows.")
    CLAVE = leer_clave()
    try:
        servidor = Servidor(("0.0.0.0", PUERTO), Mando)
    except OSError:
        servidor = None         # ya estaba abierto
    if EXE or "--conectar" in sys.argv:
        threading.Timer(0.5, webbrowser.open, [f"http://127.0.0.1:{PUERTO}/conectar"]).start()
    if servidor is None:
        return
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
