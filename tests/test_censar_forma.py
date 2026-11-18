"""HUELLA-CENSAR-FORMA-EJECUTOR-20261117 — el self-test de `censar_forma` tenia
nueve casos en verde y ningun lector. Un verde que nadie ejecuta es prosa.

QUE COBRA ESTE ARCHIVO. `tests/test_orillas_de_red.py` publica la columna
`lector` y mide el 17-Nov-2026 tres instrumentos con `--self-test` y sin
ejecutor: `censar_forma.py`, `escrutar_instalado.py` y `mecanismo_ciclos.py`.
Los dos ultimos corren en rojo en arbol limpio —exigen `<script>/venv/` y
`<script>/control_orden/p/`, rutas que no estan en git ni genera nadie— y por eso
llevan deuda fechada. `censar_forma` no: corre verde en 0,29 s y es offline. Su
deuda no era de plazo, era de lector, y se paga aqui.

LO QUE ESTE ARCHIVO MIDE, Y LO QUE NO. Mide dos cosas: que su self-test corre y
suma (n/n, nunca un literal memorizado), y que una red caida **no** produce un
cero. Lo segundo es lo que su propia deuda de orilla decia que faltaba: el
`except` de `censar` deja `NO_MEDIDO` por construccion, pero sin canario que lo
fije eso era una afirmacion leida en el codigo, no una medida. La sustitucion se
hace en la frontera real (`urllib.request.urlopen`), no en la fachada
`json_pypi`: sustituir la fachada mide el `except`, no la red, y es el defecto
que dejo pasar dos mutantes en `medir_recepcion.py` el 17-Nov-2026.

LIMITE DECLARADO. Un corte de red no prueba que el veredicto sea el correcto
para un paquete con la forma presente: eso lo prueban los nueve casos y los
mutantes del propio instrumento. Aqui solo se fija que la ausencia de red toma
la forma `NO_MEDIDO` y nunca la forma de un cero o de un `VIVO_*`.
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
CARPETA = REPO_ROOT / "research" / "frontera-import"
INSTRUMENTO = CARPETA / "instruments" / "censar_forma.py"
ESTADOS_FABRICADOS = {"VIVO_RAIZ", "VIVO_HOJA", "INERTE"}


def _cargar_modulo():
    especificacion = importlib.util.spec_from_file_location("censar_forma", INSTRUMENTO)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


class _Respuesta:
    """El contexto que `urlopen` promete, con un cuerpo que se elige."""

    def __init__(self, cuerpo: bytes) -> None:
        self._cuerpo = cuerpo

    def __enter__(self):
        return self

    def __exit__(self, *_excepcion) -> bool:
        return False

    def read(self, limite: int = 0) -> bytes:
        return self._cuerpo[:limite] if limite else self._cuerpo


class CensarFormaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = _cargar_modulo()

    def test_self_test_del_instrumento(self) -> None:
        proceso = subprocess.run(
            [sys.executable, str(INSTRUMENTO), "--self-test"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
        # El conteo se lee, no se memoriza: un literal aqui se queda quieto
        # mientras los casos crecen (medido 17-Nov-2026 en recepcion: decia 34
        # y corrian 61).
        coincidencia = re.search(r"self-test: (\d+)/(\d+)", proceso.stdout)
        self.assertIsNotNone(coincidencia, proceso.stdout)
        aprobadas, totales = (int(g) for g in coincidencia.groups())
        self.assertEqual(aprobadas, totales, "un caso del self-test no paso")
        self.assertGreaterEqual(totales, 9, "se perdieron casos del self-test")

    def test_red_caida_no_fabrica_un_cero(self) -> None:
        """Un corte de red es NO_MEDIDO: nunca un paquete inerte ni un cero."""
        caida = urllib.error.URLError("sin red")
        with mock.patch("urllib.request.urlopen", side_effect=caida):
            fila = self.m.censar("paquete-de-prueba")
        self.assertEqual(fila["estado"], "NO_MEDIDO", fila)
        self.assertNotIn(fila["estado"], ESTADOS_FABRICADOS, fila)
        self.assertEqual(fila["modulos"], 0, "un corte de red invento modulos")
        self.assertEqual(fila["aristas"], 0, "un corte de red invento aristas")
        self.assertIn("URLError", fila["detalle"], fila)

    def test_cuerpo_ilegible_no_fabrica_un_cero(self) -> None:
        """La red responde y no es JSON: tampoco es un cero, es NO_MEDIDO."""
        with mock.patch("urllib.request.urlopen",
                        return_value=_Respuesta(b"no es json")):
            fila = self.m.censar("paquete-de-prueba")
        self.assertEqual(fila["estado"], "NO_MEDIDO", fila)
        self.assertNotIn(fila["estado"], ESTADOS_FABRICADOS, fila)
        self.assertEqual(fila["modulos"], 0, "un cuerpo ilegible invento modulos")
        self.assertTrue(fila["detalle"], "un NO_MEDIDO sin motivo no dice nada")

    def test_el_corte_llega_a_la_frontera_real(self) -> None:
        """Control del control: `traer` se llama, y la sustitucion lo alcanza."""
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("x")):
            with self.assertRaises(urllib.error.URLError):
                self.m.traer("https://pypi.org/pypi/x/json")


if __name__ == "__main__":
    unittest.main()
