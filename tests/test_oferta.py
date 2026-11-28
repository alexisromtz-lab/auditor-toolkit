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
