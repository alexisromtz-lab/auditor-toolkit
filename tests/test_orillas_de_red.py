"""HUELLA-ORILLAS-DE-RED-CENSO-20261117 — el indice de orillas se calcula, no se escribe.

Medido el `2026-11-17`: el self-test de `medir_alcance.py` publicaba `74/74` en
verde mientras el `except` de su frontera de red fabricaba un cuerpo vacio. Dos
mutaciones -- `_json_http` devolviendo `{"body_markdown": ""}` y `or {}` en el
llamador de dev.to -- sobrevivieron a los setenta y cuatro casos. El cuerpo vacio
clasifica como `HUERFANO` y publica `SIN_ALCANCE`: **un corte de red se leia como
"mi articulo no tiene puerta"**.

Sobrevivieron porque el self-test es offline por diseno: la unica funcion que
decide "ilegible" era la unica que nadie ejercia. Y esa ceguera no era de ese
archivo, era del molde: **nada exigia que un instrumento con red tuviera una
orilla que la cortase**. Eso es lo que este archivo instala, y por eso mide el
arbol en vez de enumerar a mano: el corpus retiro dos literales de conteo el
mismo dia (`74 reglas` en alcance, `61/61` en recepcion) porque una cifra escrita
en un documento envejece en la copia.

Tres columnas, cada una con su lector declarado:

  `toca`    fronteras de red que el instrumento ejecuta (AST, no grep: un nombre
            en un comentario no abre un socket).
  `corta`   fronteras que el mismo archivo sustituye, para que el cuerpo real se
            ejecute contra un corte.
  `lector`  si algun archivo de `tests/` **invoca** al instrumento con
            `--self-test`, resuelto en el AST de la invocacion. La version
            anterior de esta columna decia "nombra", y medido el 17-Nov-2026
            contaba como lector a `test_invariante_orden.py`, que abre el
            docstring de `mecanismo_ciclos.py` con `read_text()` y nunca corre
            su self-test: publicaba `lector=si` sobre un self-test que nadie
            ejecuta. Mencion no es ejecucion.

Dos cosas se **exigen**: que toda frontera que `toca` se `corta`, y que todo
instrumento que expone `--self-test` tenga ejecutor o deuda fechada. `corta`
prueba que hay sustitucion, no que la asercion sea la correcta: eso lo prueba la
mutacion del propio instrumento, no este archivo. Un censo que exige lo que no
sabe medir es el mismo falso verde que persigue.

Limites declarados, medidos hoy y **no** arreglados aqui:

  - `escrutar_instalado.py` y `mecanismo_ciclos.py` exponian `--self-test` y no
    corrian en arbol limpio: el primero exigia un `<script>/venv/`, el segundo un
    `<script>/control_orden/`, y ninguno de los dos estaba en git. Deuda pagada
    el 18-Nov-2026 por la ruta contraria: cada instrumento fabrica su fixture
    (un `venv` symlinkado al interprete que corre, tres fuentes en memoria) y
    `test_self_tests_de_frontera.py` los ejecuta. `DEUDAS_LECTOR` queda vacio y
    el mecanismo sigue vivo: un instrumento nuevo sin lector y sin fecha vuelve
    a enrojecer `test_ningun_self_test_sin_ejecutor`.
  - `corta` no prueba que la asercion sea la correcta, solo que hay una
    sustitucion. Que `medir_alcance.py` corte `urlopen` **y ademas** afirme el
    defecto exacto lo prueba su propia mutacion, no este archivo.
  - Sin analisis interprocedural: una frontera ejecutada por un helper de otro
    modulo no se ve. Hoy los instrumentos son de un solo archivo.
  - Un censo con lector tiene que caber en el aparato que ya corre. Se instala
    como test y no como herramienta con su propio RC porque el CI ya ejecuta
    `python -m pytest -q tests`; una herramienta habria pedido un paso nuevo que
    nadie mira.
"""
from __future__ import annotations

import ast
import datetime
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# Fronteras de red reconocidas: nombre punteado en el AST -> etiqueta que publica
# el censo. Anadir una aqui es anadir un lector; dejarla fuera la vuelve invisible.
FRONTERAS = {
    "urllib.request.urlopen": "urlopen",
    "urllib.request.urlretrieve": "urlretrieve",
    "http.client.HTTPConnection": "http.client",
    "http.client.HTTPSConnection": "http.client",
    "socket.create_connection": "socket",
    "socket.socket": "socket",
}
PREFIJOS = {"requests": "requests", "httpx": "httpx"}
VERBOS_HTTP = {"get", "post", "put", "patch", "delete", "head", "options",
               "request", "Session", "Client"}
SUBPROCESO = {"subprocess.run", "subprocess.Popen", "subprocess.call",
              "subprocess.check_output", "subprocess.check_call"}
SUSTITUTORES = {"setattr", "patch", "mock.patch", "unittest.mock.patch",
                "monkeypatch.setattr"}

# Deudas con nombre, motivo y fecha. Una deuda sin plazo es una exencion
# permanente disfrazada; `test_las_deudas_no_envejecen` la cobra.
#
# Vacia desde el 28-Nov-2026: la de `medir_recepcion.py` cubria `urlopen` y `gh`
# porque su `--self-test` sustituia la fachada `_json_remoto`, nunca el
# transporte. Ahora sustituye los dos transportes reales, asi que la orilla
# existe y la exencion sobraba.
DEUDAS: dict[str, dict] = {}

# Deudas del otro eje: instrumentos que exponen `--self-test` y no tienen quien
# lo ejecute. Una deuda aqui es un verde que hoy es prosa, con fecha de cobro.
DEUDAS_LECTOR: dict[str, dict] = {}


def _punteado(nodo: ast.AST) -> str | None:
    """`urllib.request.urlopen` -> "urllib.request.urlopen"; si no, None."""
    partes: list[str] = []
    while isinstance(nodo, ast.Attribute):
        partes.append(nodo.attr)
        nodo = nodo.value
    if isinstance(nodo, ast.Name):
        partes.append(nodo.id)
        return ".".join(reversed(partes))
    return None


def _etiqueta(nombre: str | None) -> str | None:
    if not nombre:
        return None
    if nombre in FRONTERAS:
        return FRONTERAS[nombre]
    cabeza, _, cola = nombre.partition(".")
    if cabeza in PREFIJOS and cola.split(".")[0] in VERBOS_HTTP:
        return PREFIJOS[cabeza]
    return None


def _alias(arbol: ast.AST) -> dict[str, str]:
    """`from urllib.request import urlopen` liga el nombre suelto a la frontera."""
    tabla: dict[str, str] = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module and not nodo.level:
            for nombre in nodo.names:
                tabla[nombre.asname or nombre.name] = f"{nodo.module}.{nombre.name}"
    return tabla


def _candidatos(args: list[ast.expr]) -> list[str]:
    """Nombres punteados que un `setattr`/`patch` podria estar sustituyendo."""
    salida: list[str] = []
    for i, arg in enumerate(args):
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            salida.append(arg.value)
            previo = _punteado(args[i - 1]) if i else None
            if previo:
                salida.append(f"{previo}.{arg.value}")
    return salida


def _lanza_gh(nodo: ast.Call) -> bool:
    """`subprocess.run(["gh", ...])`: el binario nombrado no deja duda."""
    if not nodo.args:
        return False
    primero = nodo.args[0]
    if not isinstance(primero, (ast.List, ast.Tuple)) or not primero.elts:
        return False
    cabeza = primero.elts[0]
    return isinstance(cabeza, ast.Constant) and cabeza.value == "gh"


def _constantes(nodos: list[ast.AST]) -> set[str]:
    """Todo literal de texto que aparece dentro de las expresiones dadas."""
    salida: set[str] = set()
    for nodo in nodos:
        for hijo in ast.walk(nodo):
            if isinstance(hijo, ast.Constant) and isinstance(hijo.value, str):
                salida.add(hijo.value)
    return salida


def _nombres(nodos: list[ast.AST]) -> set[str]:
    """Todo identificador suelto que aparece dentro de las expresiones dadas."""
    salida: set[str] = set()
    for nodo in nodos:
        for hijo in ast.walk(nodo):
            if isinstance(hijo, ast.Name):
                salida.add(hijo.id)
    return salida


def _ligaduras(arbol: ast.AST) -> dict[str, ast.AST]:
    """Valor de cada nombre de modulo: `INSTRUMENTO = CARPETA / "x.py"`."""
    tabla: dict[str, ast.AST] = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                if isinstance(objetivo, ast.Name):
                    tabla[objetivo.id] = nodo.value
    return tabla


def _invocaciones(arbol: ast.AST) -> set[str]:
    """Archivos `.py` que este archivo **invoca** con `--self-test`.

    Se resuelve sobre la invocacion y no sobre el archivo: se busca un
    `subprocess.*` que lleve `--self-test` entre sus argumentos —o en un nombre
    ligado a esa invocacion— y se leen los literales `.py` de esa misma llamada.
    Asi `read_text()` sobre un instrumento no lo convierte en lector suyo.
    """
    tabla = _ligaduras(arbol)
    salida: set[str] = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if _punteado(nodo.func) not in SUBPROCESO:
            continue
        constantes = _constantes(nodo.args)
        pendientes = list(_nombres(nodo.args))
        visto: set[str] = set()
        while pendientes:
            nombre = pendientes.pop()
            if nombre in visto:
                continue
            visto.add(nombre)
            valor = tabla.get(nombre)
            if valor is None:
                continue
            constantes |= _constantes([valor])
            pendientes.extend(_nombres([valor]) - visto)
        if "--self-test" not in constantes:
            continue
        salida |= {c for c in constantes if c.endswith(".py")}
    return salida


def expone_self_test(fuente: str) -> bool:
    """El instrumento declara `--self-test` en su parser de argumentos."""
    for nodo in ast.walk(ast.parse(fuente)):
        if not isinstance(nodo, ast.Call):
            continue
        if not (_punteado(nodo.func) or "").endswith("add_argument"):
            continue
        if "--self-test" in _constantes(nodo.args):
            return True
    return False


def _nombra(archivo: str, invocados: set[str]) -> bool:
    """Un literal de la invocacion resuelve al mismo basename que el instrumento."""
    return any(Path(c).name == archivo for c in invocados)


def analizar(fuente: str) -> tuple[set[str], set[str]]:
    """Devuelve (fronteras que ejecuta, fronteras que sustituye).

    `gh` no se parece a `urlopen`: no hay un nombre de red que sustituir, asi que
    `_etiqueta` nunca lo absolvia y un instrumento que lanza `gh` cargaba con una
    deuda perpetua que ademas vencia (medido el 28-Nov-2026: la de
    `medir_recepcion.py` vencio el 20-Nov y dejo `main` en rojo). La orilla de un
    subproceso se declara sustituyendo **el lanzador con el que se invoca**: si el
    `--self-test` reemplaza `subprocess.run`, la llamada a `gh` corre contra un
    doble. Basta uno sin sustituir para que la frontera siga desnuda.
    """
    arbol = ast.parse(fuente)
    alias = _alias(arbol)
    toca: set[str] = set()
    corta: set[str] = set()
    lanzan: set[str] = set()
    sustituidos: set[str] = set()

    def _sustituido(candidato: str) -> None:
        nombre = alias.get(candidato, candidato)
        if nombre in SUBPROCESO:
            sustituidos.add(nombre)

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call):
            nombre = _punteado(nodo.func)
            nombre = alias.get(nombre, nombre) if nombre else nombre
            if nombre in SUBPROCESO:
                if _lanza_gh(nodo):
                    toca.add("gh")
                    lanzan.add(nombre)
                continue
            marca = _etiqueta(nombre)
            if marca:
                toca.add(marca)
            elif nombre in SUSTITUTORES:
                for candidato in _candidatos(nodo.args):
                    marca = _etiqueta(candidato)
                    if marca:
                        corta.add(marca)
                    else:
                        _sustituido(candidato)
        elif isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                nombre = _punteado(objetivo)
                nombre = alias.get(nombre, nombre) if nombre else nombre
                marca = _etiqueta(nombre)
                if marca:
                    corta.add(marca)
                elif nombre:
                    _sustituido(nombre)
    if lanzan and lanzan <= sustituidos:
        corta.add("gh")
    return toca, corta


def censo(raiz: Path, deudas: dict | None = None,
          deudas_lector: dict | None = None) -> list[dict]:
    """El indice, calculado del arbol. Nada aqui se mantiene a mano."""
    deudas = DEUDAS if deudas is None else deudas
    deudas_lector = DEUDAS_LECTOR if deudas_lector is None else deudas_lector
    propio = Path(__file__).name
    invocados: set[str] = set()
    for prueba in sorted((raiz / "tests").glob("*.py")):
        if prueba.name == propio:
            continue
        invocados |= _invocaciones(ast.parse(prueba.read_text(encoding="utf-8")))
    filas = []
    for ruta in sorted(raiz.glob("research/*/instruments/*.py")):
        rel = ruta.relative_to(raiz).as_posix()
        fuente = ruta.read_text(encoding="utf-8")
        toca, corta = analizar(fuente)
        filas.append({
            "ruta": rel,
            "toca": toca,
            "corta": corta,
            "sin_orilla": toca - corta,
            "self_test": expone_self_test(fuente),
            "lector": _nombra(ruta.name, invocados),
            "deuda": deudas.get(rel),
            "deuda_lector": deudas_lector.get(rel),
        })
    return filas


def _problemas_de_deudas(filas: list[dict], deudas: dict,
                         hoy: datetime.date) -> list[str]:
    por_ruta = {f["ruta"]: f for f in filas}
    problemas = []
    for ruta, deuda in deudas.items():
        if ruta not in por_ruta:
            problemas.append(f"{ruta}: la deuda nombra un instrumento que no existe")
            continue
        if not deuda.get("motivo"):
            problemas.append(f"{ruta}: deuda sin motivo; una exencion muda es un control apagado")
        cubiertas = set(deuda.get("fronteras") or ())
        sobran = sorted(cubiertas - por_ruta[ruta]["sin_orilla"])
        if sobran:
            problemas.append(f"{ruta}: la deuda ya no aplica a {sobran} (la orilla existe)")
        if hoy > deuda["hasta"]:
            problemas.append(f"{ruta}: deuda vencida el {deuda['hasta']} y sigue abierta")
    return problemas


def _problemas_de_lector(filas: list[dict], deudas: dict,
                         hoy: datetime.date) -> list[str]:
    """Un `--self-test` sin ejecutor es prosa, salvo deuda fechada."""
    por_ruta = {f["ruta"]: f for f in filas}
    problemas = []
    for fila in filas:
        if fila["self_test"] and not fila["lector"] and fila["ruta"] not in deudas:
            problemas.append(
                f"{fila['ruta']}: expone `--self-test` y ningun test lo ejecuta")
    for ruta, deuda in deudas.items():
        if ruta not in por_ruta:
            problemas.append(f"{ruta}: la deuda nombra un instrumento que no existe")
            continue
        if not deuda.get("motivo"):
            problemas.append(f"{ruta}: deuda sin motivo; una exencion muda es un control apagado")
        if por_ruta[ruta]["lector"]:
            problemas.append(f"{ruta}: la deuda ya no aplica (ya hay ejecutor)")
        if not por_ruta[ruta]["self_test"]:
            problemas.append(f"{ruta}: la deuda ya no aplica (no expone `--self-test`)")
        if hoy > deuda["hasta"]:
            problemas.append(f"{ruta}: deuda vencida el {deuda['hasta']} y sigue abierta")
    return problemas


def _instalar(destino: Path, nombre: str, fuente: str) -> Path:
    carpeta = destino / "research" / "demo" / "instruments"
    carpeta.mkdir(parents=True, exist_ok=True)
    (destino / "tests").mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_text(fuente, encoding="utf-8")
    return ruta


# --------------------------------------------------------------------- lectores


def test_el_indice_se_calcula_y_se_publica():
    """`pytest -s` sobre este archivo imprime el indice del arbol."""
    filas = censo(REPO_ROOT)
    assert filas, "no hay instrumentos bajo research/*/instruments/"
    print("\ninstrumento                                        toca              corta            self-test  lector")
    for fila in filas:
        print("%-50s %-17s %-17s %-10s %s" % (
            fila["ruta"].split("research/")[-1],
            ",".join(sorted(fila["toca"])) or "-",
            ",".join(sorted(fila["corta"])) or "-",
            "si" if fila["self_test"] else "-",
            "si" if fila["lector"] else "NO"))


def test_ninguna_frontera_de_red_sin_orilla():
    pendientes = []
    for fila in censo(REPO_ROOT):
        cubiertas = set(fila["deuda"]["fronteras"]) if fila["deuda"] else set()
        for marca in sorted(fila["sin_orilla"] - cubiertas):
            pendientes.append(f"{fila['ruta']}: `{marca}` sin orilla y sin deuda fechada")
    assert not pendientes, "\n".join(pendientes)


def test_las_deudas_no_envejecen():
    problemas = _problemas_de_deudas(censo(REPO_ROOT), DEUDAS, datetime.date.today())
    assert not problemas, "\n".join(problemas)


def test_ningun_self_test_sin_ejecutor():
    problemas = _problemas_de_lector(
        censo(REPO_ROOT), DEUDAS_LECTOR, datetime.date.today())
    assert not problemas, "\n".join(problemas)


def test_las_deudas_de_lector_no_envejecen():
    """Los dos ejes se cobran por separado: una deuda de orilla no da ejecutor."""
    filas = censo(REPO_ROOT)
    hoy = datetime.date.today()
    for fila in filas:
        deuda = fila["deuda_lector"]
        if deuda:
            assert hoy <= deuda["hasta"], f"{fila['ruta']}: deuda de lector vencida"
    sin_ejecutor = {f["ruta"] for f in filas if f["self_test"] and not f["lector"]}
    assert sin_ejecutor == set(DEUDAS_LECTOR), (
        f"los self-test sin ejecutor y las deudas no coinciden: {sin_ejecutor}")


# ------------------------------------------------------- controles del censo


def test_el_censo_nombra_una_orilla_borrada():
    """Control positivo: sin la sustitucion, la frontera queda desnuda."""
    fuente = (REPO_ROOT / "research" / "alcance" / "instruments"
              / "medir_alcance.py").read_text(encoding="utf-8")
    mutado = re.sub(r"(?m)^\s*urllib\.request\.urlopen\s*=.*\n", "", fuente)
    assert mutado != fuente, "la mutacion no aplico: no encontre la sustitucion"
    with _temporal() as raiz:
        _instalar(raiz, "medir_alcance.py", mutado)
        filas = censo(raiz)
    assert [f["sin_orilla"] for f in filas] == [{"urlopen"}], filas


def test_el_censo_calla_cuando_la_orilla_existe():
    """Control negativo: el mismo archivo sin mutar no es una frontera desnuda."""
    fuente = (REPO_ROOT / "research" / "alcance" / "instruments"
              / "medir_alcance.py").read_text(encoding="utf-8")
    with _temporal() as raiz:
        _instalar(raiz, "medir_alcance.py", fuente)
        filas = censo(raiz)
    assert [f["sin_orilla"] for f in filas] == [set()], filas


def test_el_censo_ve_el_transporte_gh():
    """`gh` es red aunque no sea `urlopen`: es la frontera del defecto del token muerto."""
    fuente = (
        "import subprocess\n"
        "\n"
        "def traer():\n"
        "    return subprocess.run([\"gh\", \"api\", \"repos/x\"], capture_output=True)\n")
    with _temporal() as raiz:
        _instalar(raiz, "demo_gh.py", fuente)
        filas = censo(raiz)
    assert filas[0]["toca"] == {"gh"}, filas
    assert filas[0]["sin_orilla"] == {"gh"}, filas


def test_el_censo_acepta_un_lanzador_sustituido_como_orilla():
    """Control negativo: `gh` sale del indice si el doble reemplaza su lanzador."""
    fuente = (
        "import subprocess\n"
        "\n"
        "def traer():\n"
        "    return subprocess.run([\"gh\", \"api\", \"repos/x\"], capture_output=True)\n"
        "\n"
        "def parche():\n"
        "    subprocess.run = lambda *a, **k: None\n")
    with _temporal() as raiz:
        _instalar(raiz, "demo_gh_orilla.py", fuente)
        filas = censo(raiz)
    assert filas[0]["toca"] == {"gh"}, filas
    assert filas[0]["sin_orilla"] == set(), filas


def test_el_censo_no_absuelve_gh_por_sustituir_otro_lanzador():
    """Control positivo: sustituir `Popen` no cubre la llamada que usa `run`."""
    fuente = (
        "import subprocess\n"
        "\n"
        "def traer():\n"
        "    return subprocess.run([\"gh\", \"api\", \"repos/x\"], capture_output=True)\n"
        "\n"
        "def parche():\n"
        "    subprocess.Popen = lambda *a, **k: None\n")
    with _temporal() as raiz:
        _instalar(raiz, "demo_gh_ajeno.py", fuente)
        filas = censo(raiz)
    assert filas[0]["toca"] == {"gh"}, filas
    assert filas[0]["sin_orilla"] == {"gh"}, filas


def test_el_censo_acepta_setattr_como_orilla():
    """Una sustitucion por nombre no deja de ser una sustitucion."""
    fuente = (
        "import urllib.request\n"
        "\n"
        "def traer():\n"
        "    return urllib.request.urlopen(\"https://ejemplo.mx\")\n"
        "\n"
        "def parche():\n"
        "    setattr(urllib.request, \"urlopen\", lambda *a, **k: None)\n")
    with _temporal() as raiz:
        _instalar(raiz, "demo_setattr.py", fuente)
        filas = censo(raiz)
    assert filas[0]["toca"] == {"urlopen"}, filas
    assert filas[0]["sin_orilla"] == set(), filas


def test_el_censo_ve_la_importacion_directa():
    """`from urllib.request import urlopen` abre el mismo socket con otro nombre."""
    fuente = (
        "from urllib.request import urlopen\n"
        "\n"
        "def traer():\n"
        "    return urlopen(\"https://ejemplo.mx\")\n")
    with _temporal() as raiz:
        _instalar(raiz, "demo_import.py", fuente)
        filas = censo(raiz)
    assert filas[0]["toca"] == {"urlopen"}, filas


def test_una_deuda_vencida_se_nombra():
    """Sin esta prueba, el plazo de una deuda seria decorativo."""
    filas = [{"ruta": "a.py", "sin_orilla": {"urlopen"}}]
    deudas = {"a.py": {"fronteras": {"urlopen"}, "motivo": "x",
                       "hasta": datetime.date(2026, 1, 1)}}
    problemas = _problemas_de_deudas(filas, deudas, datetime.date(2026, 11, 17))
    assert any("vencida" in p for p in problemas), problemas


def test_una_deuda_que_sobra_se_nombra():
    """Una exencion que ya no cubre nada es una puerta abierta sin sujeto."""
    filas = [{"ruta": "a.py", "sin_orilla": set()}]
    deudas = {"a.py": {"fronteras": {"urlopen"}, "motivo": "x",
                       "hasta": datetime.date(2026, 12, 1)}}
    problemas = _problemas_de_deudas(filas, deudas, datetime.date(2026, 11, 17))
    assert any("ya no aplica" in p for p in problemas), problemas


# ------------------------------------------- controles del eje `self-test`


_INSTRUMENTO = """\
import argparse


def self_test() -> int:
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    raise SystemExit(self_test())
"""

# La forma exacta del defecto medido el 17-Nov-2026: un mismo archivo de prueba
# invoca un instrumento y LEE el docstring de otro. El leido no tiene ejecutor.
_PRUEBA_CON_MENCION = """\
import subprocess
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1] / "research" / "demo" / "instruments"
INSTRUMENTO = CARPETA / "corrido.py"


def test_corre() -> None:
    subprocess.run([sys.executable, str(INSTRUMENTO), "--self-test"], check=True)


def test_lee_el_otro() -> None:
    assert (CARPETA / "mudo.py").read_text(encoding="utf-8")
"""

_PRUEBA_CON_VARIABLE = """\
import subprocess
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parents[1] / "research" / "demo" / "instruments"
INSTRUMENTO = CARPETA / "corrido.py"
ORDEN = [sys.executable, str(INSTRUMENTO), "--self-test"]


def test_corre() -> None:
    subprocess.run(ORDEN, check=True)
"""


def _instalar_prueba(destino: Path, fuente: str) -> None:
    (destino / "tests").mkdir(parents=True, exist_ok=True)
    (destino / "tests" / "test_demo.py").write_text(fuente, encoding="utf-8")


def _dos_instrumentos(destino: Path) -> None:
    _instalar(destino, "corrido.py", _INSTRUMENTO)
    _instalar(destino, "mudo.py", _INSTRUMENTO)


def test_el_censo_no_confunde_mencion_con_ejecucion():
    """Control del defecto: leer un archivo no es ejecutarlo."""
    with _temporal() as raiz:
        _dos_instrumentos(raiz)
        _instalar_prueba(raiz, _PRUEBA_CON_MENCION)
        estado = {f["ruta"].split("/")[-1]: f["lector"] for f in censo(raiz)}
    assert estado == {"corrido.py": True, "mudo.py": False}, estado


def test_el_censo_ve_la_invocacion_por_variable():
    """Control positivo: la orden puede vivir en un nombre, y se sigue el nombre."""
    with _temporal() as raiz:
        _dos_instrumentos(raiz)
        _instalar_prueba(raiz, _PRUEBA_CON_VARIABLE)
        estado = {f["ruta"].split("/")[-1]: f["lector"] for f in censo(raiz)}
    assert estado == {"corrido.py": True, "mudo.py": False}, estado


def test_un_self_test_sin_ejecutor_se_nombra():
    """Sin deuda, un `--self-test` que nadie corre es rojo, no adorno."""
    filas = [{"ruta": "a.py", "self_test": True, "lector": False}]
    problemas = _problemas_de_lector(filas, {}, datetime.date(2026, 11, 17))
    assert any("ningun test lo ejecuta" in p for p in problemas), problemas


def test_una_deuda_de_lector_vencida_se_nombra():
    filas = [{"ruta": "a.py", "self_test": True, "lector": False}]
    deudas = {"a.py": {"motivo": "x", "hasta": datetime.date(2026, 11, 1)}}
    problemas = _problemas_de_lector(filas, deudas, datetime.date(2026, 11, 17))
    assert any("vencida" in p for p in problemas), problemas


def test_una_deuda_de_lector_que_sobra_se_nombra():
    """Si ya hay ejecutor, la deuda es una puerta abierta sin sujeto."""
    filas = [{"ruta": "a.py", "self_test": True, "lector": True}]
    deudas = {"a.py": {"motivo": "x", "hasta": datetime.date(2026, 12, 1)}}
    problemas = _problemas_de_lector(filas, deudas, datetime.date(2026, 11, 17))
    assert any("ya hay ejecutor" in p for p in problemas), problemas


# ------------------------------------------------------------------- auxiliar


class _temporal:
    """Arbol desechable: el censo se mide sobre copias, nunca sobre el repo."""

    def __enter__(self) -> Path:
        import tempfile
        self._carpeta = tempfile.TemporaryDirectory()
        return Path(self._carpeta.name)

    def __exit__(self, *_excepcion) -> None:
        self._carpeta.cleanup()
