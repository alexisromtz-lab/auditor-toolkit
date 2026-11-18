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
  `lector`  si algun archivo de `tests/` nombra al instrumento. Es lexico y se
            declara lexico: mide el nombre, no el rigor de la asercion.

Solo `toca -> corta` se **exige**. Las otras dos se **publican**. La diferencia
importa: un censo que exige lo que no sabe medir es el mismo falso verde que
persigue.

Limites declarados, medidos hoy y **no** arreglados aqui:

  - `escrutar_instalado.py` y `mecanismo_ciclos.py` tienen self-test que no corre
    en arbol limpio: el primero exige un `<script>/venv/`, el segundo un
    `<script>/control_orden/`, y ninguno de los dos esta en git ni lo genera
    nadie. No tocan red, asi que este censo no los juzga; quedan nombrados
    porque un self-test sin lector no ha medido nada.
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
DEUDAS = {
    "research/recepcion/instruments/medir_recepcion.py": {
        "fronteras": {"urlopen", "gh"},
        "motivo": ("decide la rama A/B/C/D del 19-N y esta congelado hasta el "
                   "veredicto; su self-test sustituye la fachada `_json_remoto`, "
                   "nunca el cuerpo real ni el transporte `gh`"),
        "hasta": datetime.date(2026, 11, 20),
    },
    "research/frontera-import/instruments/censar_forma.py": {
        "fronteras": {"urlopen"},
        "motivo": ("su self-test prueba la forma del grafo, nunca la caida de "
                   "red, y no lo ejecuta ningun test; el `except` de `censar` "
                   "deja `NO_MEDIDO` por construccion, sin canario que lo fije"),
        "hasta": datetime.date(2026, 11, 21),
    },
}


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


def analizar(fuente: str) -> tuple[set[str], set[str]]:
    """Devuelve (fronteras que ejecuta, fronteras que sustituye)."""
    arbol = ast.parse(fuente)
    alias = _alias(arbol)
    toca: set[str] = set()
    corta: set[str] = set()

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call):
            nombre = _punteado(nodo.func)
            nombre = alias.get(nombre, nombre) if nombre else nombre
            if nombre in SUBPROCESO:
                if _lanza_gh(nodo):
                    toca.add("gh")
                continue
            marca = _etiqueta(nombre)
            if marca:
                toca.add(marca)
            elif nombre in SUSTITUTORES:
                for candidato in _candidatos(nodo.args):
                    marca = _etiqueta(candidato)
                    if marca:
                        corta.add(marca)
        elif isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                nombre = _punteado(objetivo)
                nombre = alias.get(nombre, nombre) if nombre else nombre
                marca = _etiqueta(nombre)
                if marca:
                    corta.add(marca)
    return toca, corta


def censo(raiz: Path, deudas: dict | None = None) -> list[dict]:
    """El indice, calculado del arbol. Nada aqui se mantiene a mano."""
    deudas = DEUDAS if deudas is None else deudas
    propio = Path(__file__).name
    lectores = [(t.name, t.read_text(encoding="utf-8"))
                for t in sorted((raiz / "tests").glob("*.py")) if t.name != propio]
    filas = []
    for ruta in sorted(raiz.glob("research/*/instruments/*.py")):
        rel = ruta.relative_to(raiz).as_posix()
        toca, corta = analizar(ruta.read_text(encoding="utf-8"))
        filas.append({
            "ruta": rel,
            "toca": toca,
            "corta": corta,
            "sin_orilla": toca - corta,
            "lector": any(ruta.stem in texto for _, texto in lectores),
            "deuda": deudas.get(rel),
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
    print("\ninstrumento                                        toca              corta            lector")
    for fila in filas:
        print("%-50s %-17s %-17s %s" % (
            fila["ruta"].split("research/")[-1],
            ",".join(sorted(fila["toca"])) or "-",
            ",".join(sorted(fila["corta"])) or "-",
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


# ------------------------------------------------------------------- auxiliar


class _temporal:
    """Arbol desechable: el censo se mide sobre copias, nunca sobre el repo."""

    def __enter__(self) -> Path:
        import tempfile
        self._carpeta = tempfile.TemporaryDirectory()
        return Path(self._carpeta.name)

    def __exit__(self, *_excepcion) -> None:
        self._carpeta.cleanup()
