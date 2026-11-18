"""HUELLA-VERSION-CITADA-20261118 — el sujeto citado tiene que resolver a un objeto nombrable.

El pre-registro `research/recepcion/PREDICCION_recepcion.txt:6` nombra el sujeto
asi: `alexisromtz-lab/auditor-toolkit @ 98432e3`. Siete caracteres. Nada en el
repositorio resolvia ese prefijo a un OID de 40, y nada declaraba que el tag
`v0.2.0` del registro Zenodo 10.5281/zenodo.24323318 apunte a ese mismo commit:
el tag aparece nueve veces en el pre-registro, como parte del nombre del zip,
nunca como eslabon declarado. La cadena

    (DOI de version) -> (version v0.2.0) -> (tag) -> (commit) -> (arbol)

tenia los dos ultimos eslabones sin lector, asi que el veredicto de la ventana
se habria escrito contra una abreviatura que nadie verifico unica.

Lo que este lector fija, eslabon por eslabon:
  1. el prefijo citado identifica UN solo objeto, y es el declarado;
  2. el tag de la version resuelve a ese commit, no a otro;
  3. ese commit contiene exactamente 85 blobs bajo el arbol `e9b3594f...`;
  4. ninguno de esos 85 es un submodulo, asi que «numero de blobs» y «numero de
     entradas del contenedor publicado» son comparables uno a uno;
  5. los tres archivos declarativos (`CITATION.cff`, `README.md`, `README.es.md`)
     nombran el MISMO DOI de concepto. Es la clase de fallo medida el 18-Nov-2026
     en `.zenodo.json`, que declaraba como origen la web desplegada mientras
     `CITATION.cff` declaraba el repositorio: dos archivos del mismo repo
     discrepando sobre el mismo hecho.

LIMITE DECLARADO — el eslabon que NO se mide aqui. El contenedor publicado
(`alexisromtz-lab/auditor-toolkit-v0.2.0.zip`, 479 883 B, md5
`f9e2a0c3fae137d71aa393a304671f86`, medido por API el 2026-11-18T15:3xZ) no se
descarga aqui ni en ningun sitio antes de que cierre la ventana: descargarlo
forjaria P2 con el propio acto de verificarlo. Aqui no hay red; este archivo solo
fija contra que se comparara despues, para que esa comparacion tenga un objeto
declarado de antemano y no una cifra recordada.

LIMITE DE ENTORNO — por que hay una ruta de NO_MEDIDO. El CI hace
`actions/checkout@v4` sin `fetch-depth`, asi que su clon es SUPERFICIAL y el
commit citado no esta. En ese caso los tests 1..3 declaran NO_MEDIDO y se
saltan: un clon superficial no es evidencia de que el objeto haya desaparecido,
y enrojecer ahi seria un falso rojo que se apaga el dia que alguien pone
`fetch-depth: 0`. Si el clon NO es superficial y el objeto falta, entonces si es
rojo: el DOI de la version apunta a un objeto que ya no resuelve.

CONSECUENCIA DEL ALCANCE — dicha sin maquillar. En el CI estos cuatro tests NO
se ejecutan, asi que la suite del CI no gana ninguna cobertura con este archivo:
lo que se ve alli es `1 passed, 4 skipped`, y contarlo como cobertura seria la
misma mentira que la tabla de censo que contaba menciones en vez de ejecuciones.
El lector real es un clon completo —el de la maquina que publica y el de
cualquier lector que siga el README—, y ese es el alcance que se declara. Poner
`fetch-depth: 0` en el aparato no es un efecto colateral de este archivo: es una
decision sobre un workflow que es plantilla replicada en ocho repos, y se toma
con el aparato delante, no como daño colateral de una prueba.
HUELLA-VERSION-CITADA-ALCANCE-LOCAL-20261118
"""
from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CITATION = REPO_ROOT / "CITATION.cff"
README = REPO_ROOT / "README.md"
README_ES = REPO_ROOT / "README.es.md"

# Medidos el 2026-11-18 sobre el sujeto publicado. El prefijo es el del
# pre-registro, copiado tal cual: si el pre-registro se edita, este lector tiene
# que fallar y pedir que se declare el objeto nuevo.
PREFIJO_CITADO = "98432e3"
COMMIT_CITADO = "98432e36c2aba959f00049ca8bdd5f30dcd040ac"
ARBOL_CITADO = "e9b3594f6e729c63d62f51f5a224f98004668921"
BLOBS_CITADOS = 85
TAG_CITADO = "v0.2.0"

DOI_CONCEPTO = "10.5281/zenodo.24293665"
DOI_VERSION = "10.5281/zenodo.24323318"

MODOS_DE_FICHERO_REGULAR = ("100644", "100755")


def _git(*args):
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT)] + list(args),
        capture_output=True,
        text=True,
    )


def _es_superficial():
    hecho = _git("rev-parse", "--is-shallow-repository")
    return hecho.returncode == 0 and hecho.stdout.strip() == "true"


def _exigir(test, descripcion, *args):
    """stdout del comando, o NO_MEDIDO/rojo declarado. Nunca un verde por omision."""
    hecho = _git(*args)
    if hecho.returncode == 0:
        return hecho.stdout
    motivo = (hecho.stderr or hecho.stdout).strip().replace("\n", " ") or "sin stderr"
    if _es_superficial():
        test.skipTest(
            "NO_MEDIDO: el clon es superficial (CI hace checkout sin fetch-depth) y "
            "no contiene %s — %s. No haberlo traido no es haberlo perdido: se mide "
            "en un clon completo." % (descripcion, motivo)
        )
    test.fail(
        "%s no resuelve en la historia completa de este clon — %s. El DOI de la "
        "version estaria apuntando a un objeto que ya no existe." % (descripcion, motivo)
    )


def _doi_de_citation():
    texto = CITATION.read_text(encoding="utf-8")
    hallado = re.search(r"^doi:\s*\"?([^\"\n]+?)\"?\s*$", texto, re.MULTILINE)
    if hallado is None:
        raise AssertionError(
            "CITATION.cff no declara `doi:`: el objeto citable no tiene "
            "identificador legible por una maquina"
        )
    return hallado.group(1).strip()


def _doi_del_escaparate(ruta):
    texto = ruta.read_text(encoding="utf-8")
    hallado = re.search(r"zenodo\.org/badge/DOI/(10\.5281/zenodo\.\d+)\.svg", texto)
    if hallado is None:
        raise AssertionError(
            "%s no lleva insignia con DOI: el escaparate no declara que objeto cita"
            % (ruta.name,)
        )
    return hallado.group(1)


class ElSujetoCitadoResuelveAUnObjetoNombrable(unittest.TestCase):
    def test_el_prefijo_del_sujeto_identifica_un_solo_objeto(self):
        _exigir(self, "el commit citado '%s'" % (PREFIJO_CITADO,),
                "cat-file", "-e", COMMIT_CITADO + "^{commit}")
        salida = _git("rev-parse", "--disambiguate=" + PREFIJO_CITADO)
        self.assertEqual(
            salida.returncode,
            0,
            "`git rev-parse --disambiguate=%s` fallo — %s"
            % (PREFIJO_CITADO, salida.stderr.strip() or "sin stderr"),
        )
        objetos = sorted(salida.stdout.split())
        self.assertEqual(
            objetos,
            [COMMIT_CITADO],
            "el pre-registro nombra el sujeto con el prefijo `%s`, y ese prefijo no "
            "identifica un solo objeto: %d lo comparten (%r). La abreviatura del "
            "sujeto se volvio ambigua sin que nadie editara el pre-registro."
            % (PREFIJO_CITADO, len(objetos), objetos[:5]),
        )

    def test_el_tag_de_la_version_apunta_al_commit_citado(self):
        salida = _exigir(
            self,
            "el tag %s" % (TAG_CITADO,),
            "rev-parse", "--verify", TAG_CITADO + "^{commit}",
        )
        self.assertEqual(
            salida.strip(),
            COMMIT_CITADO,
            "el tag %s resuelve a %s y el pre-registro cita %s: la version que el "
            "registro Zenodo %s publica como `%s` no es el commit sobre el que se "
            "midio la ventana." % (
                TAG_CITADO, salida.strip(), COMMIT_CITADO, DOI_VERSION, TAG_CITADO,
            ),
        )

    def _lineas_del_arbol(self):
        if not hasattr(self, "_arbol_en_cache"):
            salida = _exigir(
                self,
                "el arbol del commit %s" % (COMMIT_CITADO[:7],),
                "ls-tree", "-r", COMMIT_CITADO,
            )
            self._arbol_en_cache = [l for l in salida.splitlines() if l.strip()]
        return self._arbol_en_cache

    def test_el_commit_citado_contiene_exactamente_el_arbol_declarado(self):
        arbol = _exigir(
            self,
            "el arbol del commit %s" % (COMMIT_CITADO[:7],),
            "rev-parse", COMMIT_CITADO + "^{tree}",
        ).strip()
        self.assertEqual(
            arbol,
            ARBOL_CITADO,
            "el commit %s contiene el arbol %s y se declaro %s: el contenido "
            "publicado cambio aunque el nombre del tag no — comparar contra una "
            "cifra vieja daria un verde falso." % (COMMIT_CITADO[:7], arbol, ARBOL_CITADO),
        )
        lineas = self._lineas_del_arbol()
        self.assertEqual(
            len(lineas),
            BLOBS_CITADOS,
            "el arbol contiene %d entradas y se declararon %d. El numero es el "
            "denominador de la comparacion posterior contra el contenedor: si se "
            "mueve, la comparacion deja de cubrir lo que dice cubrir."
            % (len(lineas), BLOBS_CITADOS),
        )

    def test_el_arbol_publicado_no_contiene_submodulos(self):
        modos = {}
        for linea in self._lineas_del_arbol():
            modo = linea.split(None, 1)[0]
            modos[modo] = modos.get(modo, 0) + 1
        sobrantes = {m: n for m, n in modos.items() if m not in MODOS_DE_FICHERO_REGULAR}
        self.assertEqual(
            sobrantes,
            {},
            "el arbol publicado tiene entradas que el contenedor no reproduce una "
            "por una (%r). Un gitlink 160000 no deja fichero en el archivo y un "
            "enlace 120000 deja el texto del destino: en cualquier caso «%d blobs» "
            "y «numero de entradas del contenedor» dejan de ser el mismo universo, "
            "y la comparacion contaria de menos sin avisar." % (sobrantes, BLOBS_CITADOS),
        )

    def test_los_archivos_declarativos_declaran_el_mismo_doi_de_concepto(self):
        declarados = {
            "CITATION.cff": _doi_de_citation(),
            "README.md": _doi_del_escaparate(README),
            "README.es.md": _doi_del_escaparate(README_ES),
        }
        for archivo, doi in declarados.items():
            self.assertEqual(
                doi,
                DOI_CONCEPTO,
                "`%s` declara el DOI %s y el concepto del registro es %s. Dos "
                "archivos del mismo repo discrepando sobre que objeto cita el "
                "escaparate es la clase de fallo medida el 18-Nov-2026 en "
                "`.zenodo.json`; el de version (%s) no es el de concepto."
                % (archivo, doi, DOI_CONCEPTO, DOI_VERSION),
            )


if __name__ == "__main__":
    unittest.main()
