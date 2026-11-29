"""El panel publicado, con sus falsadores.

El panel no es un adorno del repositorio: es la prueba que el catalogo comercial cita. Un panel
que se desincroniza del instrumento, que se cuenta mal a si mismo o que publica el nombre de un
repositorio privado convierte la prueba en una promesa, y una promesa no se verifica en segundos.

Cinco puertas, cada una con su mutante:

1. El panel publicado pasa su propio lector (`defectos`). Falsificador: cualquier fila limpia con
   un conteo, o un total que no cuadre con las filas.
2. El `blob` citado es el del instrumento que hoy esta en el arbol. Falsificador: tocar
   `tools/estado_de_repos.py` sin regenerar el panel: el corte deja de ser del instrumento.
3. Ninguna fila publica un nombre fuera de `PUBLICOS` ni ningun `HEAD`/rama de un repositorio
   privado. Falsificador: correr el generador con `--nombres` y publicar esa salida.
4. El panel declara instante, RC y sus limites. Falsificador: publicar la tabla sin fecha.
5. El predicado en bash y el que mide son la misma poblacion. Falsificador: cambiar uno de los
   dos: el panel publicaria un censo que no es el que midio. Esta prueba se salta fuera de la
   maquina cuyo censo publica el panel, porque ahi la raiz no existe.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PUBLICADO = REPO_ROOT / "panel-de-estado.md"
INSTRUMENTO = REPO_ROOT / "tools" / "estado_de_repos.py"

sys.path.insert(0, str(REPO_ROOT / "tools"))
import panel_de_estado  # noqa: E402

RESERVADO = re.compile(r"^repo-\d\d$")


def _filas(texto: str):
    bloque = re.search(r"(?s)## Salida\n\n```text\n(.*?)\n```\n", texto)
    if bloque is None:
        raise AssertionError("el panel no publica el bloque de salida")
    return [linea for linea in bloque.group(1).splitlines()
            if not linea.startswith("total |")]


class TestElPanelPublicado(unittest.TestCase):
    def setUp(self) -> None:
        self.texto = PUBLICADO.read_text(encoding="utf-8")

    def test_el_panel_pasa_su_propio_lector(self) -> None:
        self.assertEqual([], panel_de_estado.defectos(self.texto))

    def test_el_blob_citado_es_el_del_instrumento(self) -> None:
        citado = re.search(r"`tools/estado_de_repos\.py`, blob `([0-9a-f]{40})`", self.texto)
        self.assertIsNotNone(citado, "el panel no cita el blob del instrumento")
        vigente = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "hash-object", str(INSTRUMENTO)],
            stdout=subprocess.PIPE, universal_newlines=True, check=True).stdout.strip()
        self.assertEqual(vigente, citado.group(1),
                         "el instrumento cambio y el panel no se regenero")

    def test_ninguna_fila_publica_un_repositorio_privado(self) -> None:
        for linea in _filas(self.texto):
            nombre = linea.split(" | ", 1)[0]
            self.assertTrue(nombre in panel_de_estado.PUBLICOS or RESERVADO.match(nombre),
                            "%r no es publico y no va redactado" % nombre)

    def test_una_fila_reservada_no_publica_head_ni_rama(self) -> None:
        reservadas = [linea for linea in _filas(self.texto)
                      if RESERVADO.match(linea.split(" | ", 1)[0])]
        self.assertTrue(reservadas, "el panel no reservo ninguna fila; o el censo es publico "
                                    "o la redaccion no corrio")
        for linea in reservadas:
            self.assertNotIn("HEAD", linea)
            self.assertNotIn("rama", linea)

    def test_declara_instante_rc_y_limites(self) -> None:
        self.assertRegex(self.texto, r"\*\*Medido:\*\* `\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ`")
        self.assertRegex(self.texto, r"\*\*Resultado:\*\* RC [0-3] ")
        for numero in range(1, 7):
            self.assertRegex(self.texto, r"(?m)^%d\. \*\*" % numero)


class TestMutantesDelPanel(unittest.TestCase):
    """Cuatro paneles rotos que el lector tiene que rechazar."""

    def setUp(self) -> None:
        self.texto = PUBLICADO.read_text(encoding="utf-8")

    def _rechazado(self, mutante: str) -> None:
        self.assertNotEqual(self.texto, mutante, "el mutante no cambio nada: el patron no aplica")
        self.assertTrue(panel_de_estado.defectos(mutante),
                        "un panel mutado paso por bueno")

    def test_una_fila_limpia_con_un_conteo(self) -> None:
        self._rechazado(re.sub(r"\| sucio 0 \| sin_empujar 0 \| sin_fusionar 0 \| limpio",
                               "| sucio 0 | sin_empujar 0 | sin_fusionar 4 | limpio",
                               self.texto, count=1))

    def test_un_total_que_no_cuadra(self) -> None:
        self._rechazado(re.sub(r"total \| (\d+) repositorios",
                               lambda m: "total | %d repositorios" % (int(m.group(1)) + 1),
                               self.texto, count=1))

    def test_un_sin_medir_contado_como_limpio(self) -> None:
        self._rechazado(re.sub(r"\| sucio 0 \| sin_empujar NO_MEDIDO \| sin_fusionar NO_MEDIDO "
                               r"\| sin medir \(viaje/fusión\)",
                               "| sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio",
                               self.texto, count=1))

    def test_una_frontera_de_viaje_omitida(self) -> None:
        self._rechazado(re.sub(r"\| sucio 0 \| sin_empujar 1 \| sin_fusionar 1 \| "
                               r"sin empujar y sin fusionar",
                               "| sucio 0 | sin_empujar 1 | sin_fusionar 1 | sin fusionar",
                               self.texto, count=1))


class TestLasDosTranscripcionesDelUniverso(unittest.TestCase):
    """El bash que el panel publica y el codigo que mide tienen que nombrar lo mismo."""

    def setUp(self) -> None:
        raiz = re.search(r"Repositorios de primer nivel bajo `([^`]+)`", self.texto_panel())
        if raiz is None:
            self.skipTest("el panel no declara su raiz")
        self.raiz = Path(raiz.group(1))
        if not self.raiz.is_dir():
            self.skipTest("la raiz del panel no existe en esta maquina: %s" % self.raiz)

    def texto_panel(self) -> str:
        return PUBLICADO.read_text(encoding="utf-8")

    def test_el_predicado_publicado_nombra_lo_que_mide(self) -> None:
        comando = re.search(r"(?s)```bash\n(cd .*?)\n```", self.texto_panel())
        self.assertIsNotNone(comando, "el panel no publica su predicado ejecutable")
        publicado = subprocess.run(
            ["bash", "-c", comando.group(1)], stdout=subprocess.PIPE,
            universal_newlines=True, check=True,
            env=dict(os.environ, GIT_TERMINAL_PROMPT="0")).stdout.split()
        medido = [str(ruta) for ruta in panel_de_estado.universo(self.raiz)]
        self.assertEqual(sorted(publicado), sorted(medido))


if __name__ == "__main__":
    unittest.main()
