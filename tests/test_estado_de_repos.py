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


SLUG = "estado/prueba"


def _repositorio_con_tronco(base: Path, nombre: str = "tronco") -> Path:
    """Un repositorio cuyas **cuatro** fronteras se pueden medir sin red.

    `refs/remotes/origin/main` se escribe a mano, y el upstream se apunta a mano: las
    tres fronteras de git quedan en `0` sin salir de la maquina, que es la unica forma
    de probar la cuarta sin confundirla con un fallo de red.
    """

    ruta = _repositorio(base, nombre)
    _git(ruta, "remote", "add", "origin", "https://github.com/%s.git" % SLUG)
    _git(ruta, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(ruta, "branch", "-q", "--set-upstream-to=origin/main")
    return ruta


def _api(corridas: tuple, flujos: int = 1, slug: str = SLUG):
    """Corridas del tronco, tal como las devuelve `actions/runs`."""

    return estado_de_repos.api_de_fixture(
        {slug: {"workflows": flujos, "runs": list(corridas)}})


def _corrida(evento: str = "push", estado: str = "completed",
             conclusion: str = "success") -> dict:
    return {"event": evento, "status": estado, "conclusion": conclusion}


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
        _git(clon, "config", "user.email", "prueba@ejemplo.mx")
        _git(clon, "config", "user.name", "prueba")
        (clon / ".git" / "index").write_bytes(b"basura")
        # La cuarta frontera se inyecta sana para que el unico defecto medido sea el arbol.
        estado = estado_de_repos.medir(str(clon), api_ci=_api((_corrida(),)), ci_slug=SLUG)
        self.assertIsNone(estado["sucio"])
        self.assertEqual((estado["sin_empujar"], estado["sin_fusionar"]), (0, 0))
        self.assertEqual(estado["ci"], estado_de_repos.CI_VERDE)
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

        estado = estado_de_repos.medir(str(clon), api_ci=_api((_corrida(),)), ci_slug=SLUG)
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
        return (estado_de_repos.medir(str(clon), api_ci=_api((_corrida(),)), ci_slug=SLUG),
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


class TestFronteraDeCI(unittest.TestCase):
    """El cuarto salto: git en cero no dice que el tronco pase sus propios checks.

    Todos los casos son deterministas: la API entra como funcion, asi que ninguna
    prueba depende de la red ni del estado de GitHub.
    """

    def setUp(self) -> None:
        self._caja = tempfile.TemporaryDirectory()
        self.base = Path(self._caja.name)
        self.addCleanup(self._caja.cleanup)
        self.ruta = _repositorio_con_tronco(self.base)

    def test_corridas_en_verde_son_limpias(self) -> None:
        estado = estado_de_repos.medir(str(self.ruta), api_ci=_api((_corrida(),) * 2))
        self.assertEqual(estado["ci"], estado_de_repos.CI_VERDE)
        self.assertEqual(estado["ci_motivo"], "2 en success de 2")
        self.assertEqual(estado["veredicto"], "limpio")
        self.assertEqual(estado_de_repos.codigo([estado]), 0)

    def test_una_corrida_fallida_es_roja_y_no_limpia(self) -> None:
        estado = estado_de_repos.medir(
            str(self.ruta), api_ci=_api((_corrida(conclusion="success"),
                                         _corrida(conclusion="failure"))))
        self.assertEqual(estado["ci"], estado_de_repos.CI_ROJO)
        self.assertEqual(estado["veredicto"], "ci rojo")
        self.assertEqual(estado_de_repos.codigo([estado]), 1)

    def test_sin_workflows_declarados_no_es_verde(self) -> None:
        # El caso real del fork con workflows heredados pero sin corridas nunca medidas.
        estado = estado_de_repos.medir(str(self.ruta), api_ci=_api((), flujos=0))
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "sin workflows declarados")
        self.assertEqual(estado["veredicto"], "sin medir (ci)")
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_workflows_sin_corridas_en_el_tronco_no_es_verde(self) -> None:
        estado = estado_de_repos.medir(str(self.ruta), api_ci=_api((), flujos=40))
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "sin corridas de codigo en el tronco")
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_el_despliegue_cancelado_no_es_un_ci_rojo(self) -> None:
        # `pages build and deployment` es `dynamic`: su `cancelled` suspende un despliegue,
        # no un check. Contarlo rojo haria que el instrumento se acusara de desplegar.
        estado = estado_de_repos.medir(
            str(self.ruta), api_ci=_api((_corrida(evento="dynamic", conclusion="cancelled"),)))
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "sin corridas de codigo en el tronco")
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_una_corrida_en_vuelo_no_se_lee_como_verde(self) -> None:
        estado = estado_de_repos.medir(
            str(self.ruta), api_ci=_api((_corrida(),
                                         _corrida(estado="in_progress", conclusion=None))))
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "1 en vuelo")
        self.assertEqual(estado["veredicto"], "sin medir (ci)")

    def test_terminar_sin_success_no_es_verde(self) -> None:
        estado = estado_de_repos.medir(
            str(self.ruta), api_ci=_api((_corrida(conclusion="neutral"),)))
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "sin ningun success entre 1 corridas")

    def test_la_api_caida_no_se_lee_como_verde(self) -> None:
        def caida(_endpoint: str) -> object:
            raise RuntimeError("repos/%s: HTTP 502" % SLUG)

        estado = estado_de_repos.medir(str(self.ruta), api_ci=caida)
        self.assertIsNone(estado["ci"])
        self.assertEqual(estado["ci_motivo"], "API no responde")
        self.assertEqual(estado_de_repos.codigo([estado]), 3)

    def test_el_motivo_no_publica_el_texto_del_error(self) -> None:
        # El panel publica el motivo tal cual: si el error de `gh` lo llenara, la ruta del
        # repositorio privado se publicaria saltandose la guardia de nombres.
        def caida(_endpoint: str) -> object:
            raise RuntimeError("repos/marlene/secreto-privado: HTTP 404")

        estado = estado_de_repos.medir(str(self.ruta), api_ci=caida)
        self.assertNotIn("secreto-privado", estado["ci_motivo"])
        self.assertNotIn("404", estado["ci_motivo"])

    def test_la_bandera_sin_red_llega_a_la_medicion(self) -> None:
        # La bandera existia pero no llegaba a `medir()`: el CLI publicaba `sin --con-ci`
        # mientras el documento declaraba `--sin-red`. Quien declara el alcance lo publica.
        corrida = subprocess.run(
            [sys.executable, "-B", str(PANEL), "--sin-red", str(self.ruta)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertIn("ci NO_MEDIDO (no se midio: --sin-red)", corrida.stdout)
        self.assertEqual(3, corrida.returncode, corrida.stdout + corrida.stderr)

    def test_sin_medir_el_ci_la_frontera_es_ciega_y_no_cero(self) -> None:
        sin_red = estado_de_repos.medir(str(self.ruta), sin_red=True)
        self.assertIsNone(sin_red["ci"])
        self.assertEqual(sin_red["ci_motivo"], "no se midio: --sin-red")
        self.assertEqual(estado_de_repos.codigo([sin_red]), 3)
        # Sin remoto no hay a que preguntar: tampoco es un cero.
        self.assertEqual(sin_red["sin_fusionar"], 0)


class TestSelfTestDeclarado(unittest.TestCase):
    def test_el_self_test_de_la_herramienta_cierra_en_cero(self) -> None:
        corrida = subprocess.run([sys.executable, "-B", str(PANEL), "--self-test"],
                                 capture_output=True, text=True)
        self.assertEqual(corrida.returncode, 0, corrida.stdout + corrida.stderr)


if __name__ == "__main__":
    unittest.main()
