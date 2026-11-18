"""HUELLA-PUBLICACION-CITABLE-20261118 — el objeto citable tiene que declarar su origen.

El 18-Nov-2026 el registro Zenodo 10.5281/zenodo.24323318 publicaba un unico
`related_identifiers`: `isSupplementedBy` hacia
https://alexisromtz-lab.github.io/auditor-toolkit/ — la web que se reconstruye en
cada push a `main`. Un lector automatico del DOI llegaba a una superficie SIN
VERSION y no al codigo. El defecto era una linea, y los dos archivos de
declaracion del mismo repo discrepaban sobre el mismo hecho: `CITATION.cff` ya
declaraba `repository-code`, `.zenodo.json` no lo nombraba.

La regla que este lector fija: ningun objeto citable declara parentesco SOLO con
una superficie desplegada. El origen tiene que estar declarado, porque
(repositorio, `version`) -> tag -> commit es una cadena que una maquina puede
recorrer, y (sitio desplegado) no lo es.

LIMITE DECLARADO: aqui no hay red. Este test mide los archivos versionados, no el
registro publicado. El registro `24323318` ya salio con el metadato viejo y
corregirlo seria un acto sobre un objeto publicado: queda fuera de este lector a
proposito, como la URL del escaparate en `test_alcance.py`.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ZENODO = REPO_ROOT / ".zenodo.json"
CITATION = REPO_ROOT / "CITATION.cff"

SUPERFICIES_DESPLEGADAS = (
    ".github.io",
    ".vercel.app",
    ".netlify.app",
    ".pages.dev",
    ".web.app",
)


def _zenodo():
    return json.loads(ZENODO.read_text(encoding="utf-8"))


def _relaciones():
    return _zenodo().get("related_identifiers") or []


def _repositorio_de_citation():
    texto = CITATION.read_text(encoding="utf-8")
    hallado = re.search(r"^repository-code:\s*\"?([^\"\n]+)\"?\s*$", texto, re.MULTILINE)
    if hallado is None:
        raise AssertionError(
            "CITATION.cff no declara repository-code: sin ese campo el origen del "
            "objeto citable no es derivable ni siquiera a mano"
        )
    return hallado.group(1).strip()


def _es_desplegada(identificador):
    return any(host in identificador for host in SUPERFICIES_DESPLEGADAS)


class LaPublicacionCitableDeclaraSuOrigen(unittest.TestCase):
    def test_toda_relacion_esta_bien_formada_y_es_absoluta(self):
        relaciones = _relaciones()
        self.assertNotEqual(
            relaciones,
            [],
            "el objeto citable no declara ninguna relacion: un DOI sin parentesco "
            "es una cifra sin locus",
        )
        for entrada in relaciones:
            for campo in ("identifier", "relation", "resource_type"):
                self.assertIn(
                    campo,
                    entrada,
                    "entrada de related_identifiers sin `%s`: %r" % (campo, entrada),
                )
            identificador = entrada["identifier"]
            self.assertTrue(
                identificador.startswith("https://"),
                "identificador no absoluto en related_identifiers: %r" % (identificador,),
            )

    def test_el_origen_que_citation_cff_declara_esta_tambien_en_zenodo(self):
        origen = _repositorio_de_citation()
        identificadores = [e["identifier"] for e in _relaciones()]
        self.assertIn(
            origen,
            identificadores,
            "los dos archivos de declaracion discrepan: CITATION.cff dice que el "
            "origen es %r y .zenodo.json no lo nombra. Zenodo publica el segundo, "
            "asi que el DOI acaba apuntando a la superficie mas debil" % (origen,),
        )

    def test_el_parentesco_no_es_solo_una_superficie_desplegada(self):
        identificadores = [e["identifier"] for e in _relaciones()]
        no_desplegadas = [i for i in identificadores if not _es_desplegada(i)]
        self.assertNotEqual(
            no_desplegadas,
            [],
            "todas las relaciones apuntan a superficies desplegadas %r: una web "
            "que se reconstruye en cada push no identifica el cuerpo publicado"
            % (identificadores,),
        )

    def test_la_relacion_con_el_origen_es_isDerivedFrom(self):
        origen = _repositorio_de_citation()
        relaciones = {
            e["identifier"]: e["relation"]
            for e in _relaciones()
            if e["identifier"] == origen
        }
        if origen not in relaciones:
            self.skipTest("cubierto por test_el_origen_que_citation_cff_declara_esta_tambien_en_zenodo")
        self.assertEqual(
            relaciones[origen],
            "isDerivedFrom",
            "el origen esta declarado con la relacion %r; un release deriva del "
            "repositorio, y `isSupplementedBy` lo dejaria como material accesorio"
            % (relaciones[origen],),
        )


if __name__ == "__main__":
    unittest.main()
