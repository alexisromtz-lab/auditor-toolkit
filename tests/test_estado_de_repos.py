"""El panel de estado, con sus falsadores.

Un censo de repositorios que devuelve `0` cuando no pudo leer algo es peor que no
tener censo: convierte "no lo mire" en "esta limpio", que es exactamente el falso
verde que este repositorio audita en otros. Las pruebas de abajo construyen
repositorios de verdad en un directorio temporal y exigen el codigo exacto para
cada estado; ninguna llama al `--self-test` de la herramienta, porque una prueba
que pregunta a la herramienta si esta bien comparte el defecto que busca.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PANEL = REPO_ROOT / "tools" / "estado_de_repos.py"

sys.path.insert(0, str(REPO_ROOT / "tools"))
import estado_de_repos  # noqa: E402


def _git(ruta: Path, *argumentos: str) -> None:
    subprocess.run(("git", "-C", str(ruta)) + argumentos,
                   check=True, capture_output=True)


def _repositorio(base: Path, nombre: str) -> Path:
    """Un repositorio con un commit en `main`, para que `HEAD` y el tronco existan."""

    ruta = base / nombre
    ruta.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(ruta)], check=True)
    _git(ruta, "config", "user.email", "prueba@ejemplo.mx")
    _git(ruta, "config", "user.name", "prueba")
    (ruta / "uno.txt").write_text("primero\n", encoding="utf-8")
    _git(ruta, "add", "-A")
    _git(ruta, "commit", "-q", "-m", "primero")
    return ruta


class TestLecturaDeUnRepositorio(unittest.TestCase):
    def setUp(self) -> None:
        self._caja = tempfile.TemporaryDirectory()
        self.base = Path(self._caja.name)
        self.addCleanup(self._caja.cleanup)

    def test_una_ruta_que_no_es_repositorio_es_no_medida(self) -> None:
        ajeno = self.base / "carpeta-suelta"
        ajeno.mkdir()
        estado = estado_de_repos.medir(str(ajeno))
        self.assertEqual(estado["estado"], estado_de_repos.NO_MEDIDO)
        self.assertIsNone(estado["sucio"])
        self.assertIsNone(estado["sin_empujar"])

    def test_una_rama_sin_upstream_no_declara_cero_sin_empujar(self) -> None:
        suelto = _repositorio(self.base, "suelto")
        estado = estado_de_repos.medir(str(suelto))
        self.assertEqual(estado["sucio"], 0)
        self.assertIsNone(estado["sin_empujar"])
        # Sin remoto no hay tronco: la tercera frontera tampoco vale 0.
        self.assertIsNone(estado["sin_fusionar"])
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_un_arbol_que_no_se_puede_leer_no_declara_cero_sucio(self) -> None:
        origen = _repositorio(self.base, "origen")
        clon = self.base / "clon"
        subprocess.run(["git", "clone", "-q", str(origen), str(clon)], check=True)
        (clon / ".git" / "index").write_bytes(b"basura")
        estado = estado_de_repos.medir(str(clon))
        self.assertIsNone(estado["sucio"])
        self.assertEqual((estado["sin_empujar"], estado["sin_fusionar"]), (0, 0))
        self.assertEqual(estado["veredicto"], "sin medir (árbol)")
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_un_commit_local_se_cuenta_como_sin_empujar(self) -> None:
        origen = _repositorio(self.base, "origen")
        clon = self.base / "clon"
        subprocess.run(["git", "clone", "-q", str(origen), str(clon)], check=True)
        _git(clon, "config", "user.email", "prueba@ejemplo.mx")
        _git(clon, "config", "user.name", "prueba")

        limpio = estado_de_repos.medir(str(clon))
        self.assertEqual((limpio["sucio"], limpio["sin_empujar"]), (0, 0))
        self.assertEqual(limpio["sin_fusionar"], 0)

        (clon / "dos.txt").write_text("sin empujar\n", encoding="utf-8")
        _git(clon, "add", "-A")
        _git(clon, "commit", "-q", "-m", "segundo")
        atrasado = estado_de_repos.medir(str(clon))
        self.assertEqual(atrasado["sin_empujar"], 1)
        self.assertEqual(atrasado["sin_fusionar"], 1)

    def test_un_archivo_sin_commitear_es_sucio(self) -> None:
        origen = _repositorio(self.base, "origen")
        clon = self.base / "clon"
        subprocess.run(["git", "clone", "-q", str(origen), str(clon)], check=True)
        (clon / "borrador.txt").write_text("sucio\n", encoding="utf-8")
        estado = estado_de_repos.medir(str(clon))
        self.assertEqual(estado["sucio"], 1)
        self.assertEqual(estado["sin_empujar"], 0)


class TestFronteraDelTronco(unittest.TestCase):
    """El tercer salto: una rama empujada a su propio remoto sigue fuera del tronco."""

    def setUp(self) -> None:
        self._caja = tempfile.TemporaryDirectory()
        self.base = Path(self._caja.name)
        self.addCleanup(self._caja.cleanup)

    def test_una_rama_empujada_y_no_fusionada_no_es_limpia(self) -> None:
        origen = _repositorio(self.base, "origen")
        clon = self.base / "clon"
        subprocess.run(["git", "clone", "-q", str(origen), str(clon)], check=True)
        _git(clon, "config", "user.email", "prueba@ejemplo.mx")
        _git(clon, "config", "user.name", "prueba")
        _git(clon, "switch", "-q", "-c", "feat/x")
        (clon / "rama.txt").write_text("en su rama\n", encoding="utf-8")
        _git(clon, "add", "-A")
        _git(clon, "commit", "-q", "-m", "en su rama")
        _git(clon, "push", "-q", "-u", "origin", "feat/x")

        estado = estado_de_repos.medir(str(clon))
        self.assertEqual((estado["sucio"], estado["sin_empujar"]), (0, 0))
        self.assertEqual(estado["sin_fusionar"], 1)
        self.assertEqual(estado["veredicto"], "sin fusionar")
        self.assertEqual(estado_de_repos.codigo([estado]), 1)


class TestCodigoAgregado(unittest.TestCase):
    """El codigo es la unica salida que un guion puede leer; no admite matices."""

    def setUp(self) -> None:
        self._caja = tempfile.TemporaryDirectory()
        self.base = Path(self._caja.name)
        self.addCleanup(self._caja.cleanup)

    def _estados(self) -> tuple:
        origen = _repositorio(self.base, "origen")
        clon = self.base / "clon"
        subprocess.run(["git", "clone", "-q", str(origen), str(clon)], check=True)
        ajeno = self.base / "ajeno"
        ajeno.mkdir()
        suelto = _repositorio(self.base, "suelto")
        return (estado_de_repos.medir(str(clon)),
                estado_de_repos.medir(str(ajeno)),
                estado_de_repos.medir(str(suelto)))

    def test_cero_solo_si_todo_se_leyo_y_viajo(self) -> None:
        limpio, ajeno, suelto = self._estados()
        self.assertEqual(estado_de_repos.codigo([limpio]), 0)
        self.assertEqual(estado_de_repos.codigo([limpio, ajeno]), 2)
        self.assertEqual(estado_de_repos.codigo([limpio, suelto]), 3)
        self.assertEqual(estado_de_repos.codigo([ajeno, suelto]), 2)
        self.assertEqual(estado_de_repos.codigo([]), 2)

    def test_el_trabajo_confirmado_gana_a_la_frontera_sin_medir(self) -> None:
        limpio, ajeno, suelto = self._estados()
        transcurrido = self.base / "transcurrido"
        subprocess.run(["git", "clone", "-q", str(self.base / "origen"), str(transcurrido)],
                       check=True)
        _git(transcurrido, "config", "user.email", "prueba@ejemplo.mx")
        _git(transcurrido, "config", "user.name", "prueba")
        (transcurrido / "dos.txt").write_text("sin empujar\n", encoding="utf-8")
        _git(transcurrido, "add", "-A")
        _git(transcurrido, "commit", "-q", "-m", "segundo")
        atrasado = estado_de_repos.medir(str(transcurrido))

        self.assertEqual(estado_de_repos.codigo([limpio, suelto]), 3)
        self.assertEqual(estado_de_repos.codigo([atrasado, suelto]), 1)
        self.assertEqual(estado_de_repos.codigo([suelto, ajeno]), 2)


class TestSelfTestDeclarado(unittest.TestCase):
    def test_el_self_test_de_la_herramienta_cierra_en_cero(self) -> None:
        corrida = subprocess.run([sys.executable, "-B", str(PANEL), "--self-test"],
                                 capture_output=True, text=True)
        self.assertEqual(corrida.returncode, 0, corrida.stdout + corrida.stderr)


if __name__ == "__main__":
    unittest.main()
