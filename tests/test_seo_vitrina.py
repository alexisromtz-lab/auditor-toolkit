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


class TestAtribucionSinCookies(unittest.TestCase):
    """El canal de la visita: una tabla, dos copias y un desplegable que deben coincidir.

    Medido el 30-Nov-2026, antes de este lector: `oferta.html` declaraba nueve canales,
    la plantilla del issue ofrecia ocho —ninguno de los dos con `dev.to`, `Reddit` ni
    `YouTube`, que son los canales del kit de distribucion—, e `index.html` no tenia
    script: un visitante que llegaba con `?s=` desde un post perdia el canal antes de
    ver el precio. Tres vocabularios y ninguno comparado contra los otros.
    """

    PROPIAS = ("index.html", "oferta.html")

    def tabla(self, pagina: str, nombre: str) -> dict[str, str]:
        html = leer(pagina)
        bloque = re.search(rf"{nombre}\s*=\s*\{{(.*?)\}}", html, re.S)
        self.assertIsNotNone(bloque, f"{pagina}: no declara {nombre}")
        assert bloque is not None
        pares = re.findall(r"'?([\w.]+)'?\s*:\s*'([^']*)'", bloque.group(1))
        # Existencia, no piso: el tamano exacto lo fija la paridad entre paginas y el
        # cruce contra el desplegable, no un numero escrito aqui.
        self.assertTrue(pares, f"{pagina}: {nombre} quedo vacia o ilegible")
        return dict(pares)

    def test_las_dos_paginas_declaran_la_misma_tabla(self) -> None:
        """Dos copias de una tabla divergen; el lector lo impide antes del navegador."""
        for nombre in ("CANAL_NOMBRE", "CANAL_SINONIMOS"):
            with self.subTest(tabla=nombre):
                copias = {p: self.tabla(p, nombre) for p in self.PROPIAS}
                self.assertEqual(copias["index.html"], copias["oferta.html"],
                                 f"{nombre} difiere entre indice y oferta")

    def test_ningun_sinonimo_apunta_a_un_canal_inexistente(self) -> None:
        """`utm_source=twitter` que resuelve a `undefined` es atribucion perdida en silencio."""
        nombres = self.tabla("oferta.html", "CANAL_NOMBRE")
        sinonimos = self.tabla("oferta.html", "CANAL_SINONIMOS")
        huerfanos = {k: v for k, v in sinonimos.items() if v not in nombres}
        self.assertEqual(huerfanos, {}, f"sinonimos sin canal: {huerfanos}")

    def test_cada_canal_tiene_su_opcion_en_la_plantilla_del_issue(self) -> None:
        """Un canal sin opcion se colapsa en «Otra» y deja de distinguirse."""
        texto = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "solicitud-auditoria.yml").read_text(
            encoding="utf-8")
        bloque = re.search(r"(?ms)^  - type: dropdown\n(.*?)id: canal\n(.*?)(?=^  - type:|\Z)",
                           texto)
        self.assertIsNotNone(bloque, "la plantilla no declara el desplegable del canal")
        assert bloque is not None
        opciones = {o.strip() for o in re.findall(r"(?m)^        - (.+)$", bloque.group(2))}
        # Existencia, no piso: cuantas opciones hay lo decide la tabla de canales, que se
        # compara unas lineas mas abajo por contencion exacta.
        self.assertTrue(opciones, "el desplegable del canal quedo vacio")
        faltan = {etiqueta.split(" (")[0] for etiqueta in
                  self.tabla("oferta.html", "CANAL_NOMBRE").values()} - opciones
        self.assertEqual(faltan, set(), f"canales sin opcion en el issue: {faltan}")

    def test_el_canal_no_se_almanacena_ni_se_cuenta(self) -> None:
        """La pagina promete no medir visitas: una cookie o un almacen la falsifican."""
        prohibidos = ("localStorage", "sessionStorage", "document.cookie", "indexedDB")
        for pagina in self.PROPIAS:
            for marca in prohibidos:
                with self.subTest(pagina=pagina, marca=marca):
                    self.assertNotIn(marca, leer(pagina), f"{pagina} usa {marca}")

    def test_el_indice_conserva_el_canal_al_saltar_al_precio(self) -> None:
        """Sin esto el parametro moria en la puerta y la oferta recibia `null` siempre."""
        indice = leer("index.html")
        self.assertIn('a[href^="oferta.html"]', indice,
                      "el indice no propaga el canal a la pieza con precio")
        self.assertIn("utm_source", indice, "el indice no lee utm_source")
        self.assertIn("s", indice)

    def test_la_solicitud_copiada_lleva_el_origen(self) -> None:
        """El correo sale de una cuenta ajena: si el origen no viaja escrito, no viaja."""
        oferta = leer("oferta.html")
        self.assertIn('id="copiar-solicitud"', oferta, "no hay boton para copiar la solicitud")
        self.assertIn("'Origen: '", oferta, "la solicitud copiada no declara el origen")
        self.assertIn("sin canal declarado", oferta,
                      "sin canal no se declara la ausencia: se inventa un valor")
        self.assertIn("utm_campaign", oferta, "la campana no se conserva al navegar")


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
