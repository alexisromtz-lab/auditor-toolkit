"""La vitrina organica: paridad entre lo que el sitio declara y lo que sirve.

Un sitemap que anuncia una URL que no existe es un enlace muerto con formato de
XML, y un JSON-LD que no parsea es metadata que ningun rastreador lee. Ambas son
la misma clase de defecto que este repositorio audita en otros: una afirmacion
publicada sin lector que la refute.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGINAS = sorted(p.name for p in REPO_ROOT.glob("*.html"))
BASE = "https://alexisromtz-lab.github.io/auditor-toolkit"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def leer(nombre: str) -> str:
    return (REPO_ROOT / nombre).read_text(encoding="utf-8")


class TestCabeceras(unittest.TestCase):
    def test_cada_pagina_declara_lo_minimo(self) -> None:
        for pagina in PAGINAS:
            with self.subTest(pagina=pagina):
                html = leer(pagina)
                title = re.search(r"<title>(.*?)</title>", html, re.S)
                self.assertIsNotNone(title, f"{pagina}: sin <title>")
                self.assertTrue(50 <= len(title.group(1).strip()) <= 60,
                                f"{pagina}: <title> fuera de 50-60 chars")

                desc = re.search(r'<meta name="description" content="([^"]*)"', html)
                self.assertIsNotNone(desc, f"{pagina}: sin meta description")
                self.assertTrue(140 <= len(desc.group(1)) <= 160,
                                f"{pagina}: description fuera de 140-160 chars")

                canon = re.search(r'<link rel="canonical" href="([^"]*)"', html)
                self.assertIsNotNone(canon, f"{pagina}: sin canonical")
                self.assertTrue(canon.group(1).startswith(BASE),
                                f"{pagina}: canonical fuera del sitio")

                self.assertIn('property="og:title"', html, f"{pagina}: sin og:title")
                self.assertIn('property="og:url"', html, f"{pagina}: sin og:url")
                self.assertEqual(len(re.findall(r"<h1[ >]", html)), 1,
                                 f"{pagina}: debe haber exactamente un <h1>")


class TestDatosEstructurados(unittest.TestCase):
    def test_cada_bloque_ld_json_parsea(self) -> None:
        bloques = 0
        for pagina in PAGINAS:
            html = leer(pagina)
            for crudo in re.findall(
                r'<script type="application/ld\+json">(.*?)</script>', html, re.S
            ):
                bloques += 1
                with self.subTest(pagina=pagina):
                    datos = json.loads(crudo)
                    self.assertEqual(datos.get("@context"), "https://schema.org")
        # Igualdad exacta: un bloque por pagina, medido. Un piso dejaria que una
        # pagina perdiera su JSON-LD sin que nada fallara.
        self.assertEqual(bloques, len(PAGINAS), "una pagina sin datos estructurados")

    def test_los_precios_del_jsonld_son_los_de_la_pagina(self) -> None:
        """El precio estructurado y el visible no pueden divergir."""
        visible = set(re.findall(r"USD (\d{3})", leer("oferta.html")))
        crudo = leer("oferta.html")
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', crudo, re.S)
        assert ld is not None
        datos = json.loads(ld.group(1))
        ofertas = datos["hasOfferCatalog"]["itemListElement"]
        declarado = {o["price"] for o in ofertas}
        self.assertTrue(declarado <= visible,
                        f"JSON-LD anuncia {declarado - visible} que no estan en la pagina")


class TestSitemapYRobots(unittest.TestCase):
    def test_el_sitemap_lista_exactamente_las_paginas_servidas(self) -> None:
        arbol = ElementTree.parse(REPO_ROOT / "sitemap.xml")
        locs = {u.find("sm:loc", NS).text for u in arbol.getroot()}
        esperado = {(f"{BASE}/" if p == "index.html" else f"{BASE}/{p}") for p in PAGINAS}
        self.assertEqual(locs, esperado,
                         f"huerfanas en sitemap: {locs - esperado}; "
                         f"paginas sin anunciar: {esperado - locs}")

    def test_robots_apunta_al_sitemap(self) -> None:
        robots = leer("robots.txt")
        self.assertIn(f"Sitemap: {BASE}/sitemap.xml", robots)
        self.assertNotIn("Disallow: /", robots.replace("Disallow: /dashboard", ""))


if __name__ == "__main__":
    unittest.main()
