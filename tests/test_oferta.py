"""La puerta de la pagina de oferta, con su falsador.

Una llamada a la accion que apunta a una plantilla inexistente devuelve 404: el
lector se va y no queda rastro de que la puerta estaba rota. Y una pagina que
promete "no mide visitas" mientras carga un contador es la misma clase de defecto
que este repositorio audita en otros: una afirmacion sin lector que la refute.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGINA = REPO_ROOT / "oferta.html"
PLANTILLAS = REPO_ROOT / ".github" / "ISSUE_TEMPLATE"
CAPSULA = REPO_ROOT / "verificacion-cadena-requests"

#: Los diez archivos que el comprador copia para correr la cadena. Las tres
#: paginas no viajan: las filas van dentro del recibo y el digest se recalcula.
#: El decimo es el relevo: sin el, la pagina prometeria una sucesion de claves
#: que el comando que ofrece no mide.
DIEZ = ("R1.json", "R1.pub", "R1.firma", "R2.json", "R2.pub", "R2.firma",
        "regla-v2.32.0-v2.32.1.txt", "regla-v2.32.1-v2.32.2.txt",
        "rotacion-v2.32.1.json", "verificar_recibo_externo.py")


class TestPuertaDeSolicitud(unittest.TestCase):
    def setUp(self) -> None:
        self.pagina = PAGINA.read_text(encoding="utf-8")

    def test_la_puerta_apunta_a_una_plantilla_que_existe(self) -> None:
        """Un `?template=` que nombra un archivo ausente es la puerta cerrada con cartel."""

        nombres = re.findall(r"issues/new\?template=([\w.-]+)", self.pagina)
        self.assertTrue(nombres, "la pagina no ofrece ninguna puerta de solicitud")
        for nombre in nombres:
            self.assertTrue(
                (PLANTILLAS / nombre).is_file(),
                f"la pagina apunta a {nombre} y esa plantilla no existe")

    def test_la_plantilla_exige_el_repositorio_y_declara_su_etiqueta(self) -> None:
        """Sin el repositorio obligatorio la fila gratis no se puede entregar."""

        texto = (PLANTILLAS / "solicitud-auditoria.yml").read_text(encoding="utf-8")
        self.assertIn("labels: [\"solicitud-auditoria\"]", texto)
        bloque = re.search(
            r"(?ms)^  - type: input\n(.*?)(?=^  - type:)", texto)
        self.assertIsNotNone(bloque, "la plantilla no declara ningun campo de texto")
        assert bloque is not None
        self.assertIn("id: repositorio", bloque.group(1))
        self.assertIn("required: true", bloque.group(1))
        # La ultima casilla es la que hace del limite una lectura, no una letra chica.
        self.assertRegex(texto, r"(?ms)type: checkboxes.*required: true")

    def test_la_cadena_que_ofrece_la_pagina_es_la_que_el_recibo_mide(self) -> None:
        """Un comando copiable que nombra archivos ausentes es una caja vacia.

        La pagina cita un digest de frontera; el recibo lo publica. Si la pagina
        cita uno que el recibo no mide, el lector verifica una promesa.
        """

        bloques = re.findall(r"(?s)<pre><code>(.*?)</code></pre>", self.pagina)
        cadena = [bloque for bloque in bloques if "--cadena" in bloque]
        self.assertEqual(len(cadena), 1, "la pagina no ofrece la cadena ejecutable")
        nombres = set(re.findall(r"\b[\w.-]+\.(?:json|pub|firma|txt|py)\b", cadena[0]))
        self.assertEqual(nombres, set(DIEZ), "la pagina ofrece otro juego de archivos")
        for nombre in sorted(nombres):
            self.assertTrue((CAPSULA / nombre).is_file(), f"la pagina nombra {nombre} y no esta")

        frontera = re.search(
            r"frontera de cadena \| continua \| v\d[\d.]* \| [0-9a-f]{12}", self.pagina)
        self.assertIsNotNone(frontera, "la pagina no cita el nodo compartido")
        assert frontera is not None
        recibo = (CAPSULA / "LEEME.md").read_text(encoding="utf-8")
        self.assertIn(frontera.group(0), recibo, "la pagina cita un digest que el recibo no publica")

    def test_la_pagina_no_carga_medicion_de_terceros(self) -> None:
        """`no mide visitas` es una afirmacion publicada; un contador la falsifica."""

        prohibidos = ("gtag(", "googletagmanager", "plausible.io", "analytics.js",
                      "_paq", "fbq(", "clarity.ms", "hotjar")
        for marca in prohibidos:
            self.assertNotIn(marca, self.pagina.lower(), f"la pagina carga {marca}")
        self.assertNotRegex(self.pagina, r"(?i)<script[^>]+src=")
        self.assertNotRegex(self.pagina, r"(?i)<img[^>]+src=\"https?://")


if __name__ == "__main__":
    unittest.main()
