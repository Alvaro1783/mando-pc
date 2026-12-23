import ctypes
import json
import re
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import mando  # noqa: E402

CLAVE = "clave-de-prueba"


class PruebasMando(unittest.TestCase):
    def setUp(self):
        self.windll = MagicMock()
        for p in (patch.object(ctypes, "windll", self.windll, create=True),
                  patch.object(mando, "ejecutar"), patch.object(mando, "webbrowser"),
                  patch.object(mando, "CLAVE", CLAVE), patch.object(mando, "PUERTO", 0)):
            p.start()
            self.addCleanup(p.stop)
        mando.fallos.clear()
        self.servidor = mando.Servidor(("127.0.0.1", 0), mando.Mando)
        mando.PUERTO = self.servidor.server_port
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)

    def pedir(self, ruta, datos=None, clave=CLAVE, metodo="POST", host=None, origen=None):
        pet = urllib.request.Request(
            f"http://127.0.0.1:{mando.PUERTO}{ruta}?k={clave}", method=metodo,
            data=None if datos is None else json.dumps(datos).encode(), headers={k: v for k, v in (("Host", host), ("Origin", origen)) if v})
        try:
            with urllib.request.urlopen(pet) as r:
                return r.status
        except urllib.error.HTTPError as e:
            with e:
                return e.code

    def test_clave(self):
        self.assertEqual(self.pedir("/", metodo="GET"), 200)
        self.assertEqual(self.pedir("/", metodo="GET", clave="mala"), 403)
        self.assertEqual(self.pedir("/hacer/pausa", clave="mala"), 403)

    def test_bloqueo_tras_muchos_fallos(self):
        for _ in range(mando.MAX_FALLOS):
            self.assertEqual(self.pedir("/hacer/pausa", clave="mala"), 403)
        self.assertEqual(self.pedir("/hacer/pausa"), 429)

    def test_todas_las_ordenes(self):
        for orden in mando.ACCIONES:
            self.assertEqual(self.pedir("/hacer/" + orden), 200, orden)
        for web in mando.WEBS:
            self.assertEqual(self.pedir("/abrir/" + web), 200, web)

    def test_ordenes_desconocidas(self):
        self.assertEqual(self.pedir("/hacer/otra"), 404)
        self.assertEqual(self.pedir("/abrir/https:"), 404)
        self.assertEqual(self.pedir("/dormir", {"min": 7}), 400)
        self.assertEqual(self.pedir("/raton", [1]), 400)

    def test_botones_de_la_pagina_existen(self):
        html = (RAIZ / "pagina.html").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'data-o="(\w+)"', html)) | {"clic"}, set(mando.ACCIONES))

    def test_raton_limitado(self):
        self.assertEqual(self.pedir("/raton", {"dx": 5, "dy": -9999}), 200)
        self.windll.user32.mouse_event.assert_called_with(1, 5, -600, 0, 0)

    def test_escribir_con_tildes_y_emojis(self):
        self.assertEqual(self.pedir("/escribir", {"texto": "año😀"}), 200)
        self.assertEqual(self.windll.user32.SendInput.call_count, 10)

    def test_temporizador(self):
        self.assertEqual(self.pedir("/dormir", {"min": 30}), 200)
        self.assertEqual(mando.temporizador.interval, 1800)
        self.assertEqual(self.pedir("/dormir", {"min": 0}), 200)
        self.assertIsNone(mando.temporizador)

    def test_pantalla_qr_solo_en_el_pc(self):
        self.assertEqual(self.pedir("/conectar", metodo="GET"), 200)
        self.assertEqual(self.pedir("/conectar", metodo="GET", host="otra.web"), 403)

    def test_apagar_solo_desde_la_pantalla_del_pc(self):
        self.assertEqual(self.pedir("/local/cerrar"), 403)
        self.assertEqual(self.pedir("/local/cerrar", origen="https://otra.web"), 403)
        self.assertEqual(self.pedir("/hacer/pausa"), 200)
        self.assertEqual(self.pedir("/local/cerrar", origen=f"http://127.0.0.1:{mando.PUERTO}"), 200)
        self.hilo.join(5)
        self.assertFalse(self.hilo.is_alive())


if __name__ == "__main__":
    unittest.main()
