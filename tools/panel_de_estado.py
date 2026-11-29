"""El panel publica una medicion fechada sobre una poblacion declarada.

El panel no reimplementa el instrumento: lo cita. El bloque de salida del
markdown es el `stdout` de `estado_de_repos.py` tal cual, y el codigo de salida
del panel es el del instrumento, asi que los dos no pueden discrepar sin que la
cita se vea. Lo unico que este archivo decide es **quien entra al universo**.

El predicado tiene dos transcripciones a proposito: `pertenece()` (la que mide)
y `predicado()` (el bash que el panel publica). `tests/test_panel_de_estado.py`
corre el bash sobre la raiz real y exige que nombre exactamente las filas del
panel: si las dos transcripciones divergen, la pagina publica un censo de otra
poblacion.

Uso:
    python3 tools/panel_de_estado.py --raiz /Users/marlene --con-fetch
    python3 tools/panel_de_estado.py --raiz /Users/marlene --salida panel-de-estado.md
    python3 tools/panel_de_estado.py --self-test
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROPIETARIO = "alexisromtz-lab"
INSTRUMENTO = Path(__file__).resolve().parent / "estado_de_repos.py"
PANEL = Path(__file__).resolve().parents[1] / "panel-de-estado.md"

sys.path.insert(0, str(INSTRUMENTO.parent))
import estado_de_repos  # noqa: E402  (el token `NO_MEDIDO` se cita, no se copia)

NO_MEDIDO = estado_de_repos.NO_MEDIDO

TOTAL = re.compile(r"^total \| (\d+) repositorios \| (\d+) con trabajo local \| (\d+) sin medir \| (\w+)$")
FILA_COMPLETA = re.compile(r"^HEAD \w+ \| rama [^|]+ \| sucio (\w+) \| sin_empujar (\w+) \| "
                           r"sin_fusionar (\w+) \| (.+)$")
FILA_RESERVADA = re.compile(r"^sucio (\w+) \| sin_empujar (\w+) \| sin_fusionar (\w+) \| (.+)$")
FILA_SIN_REPO = re.compile(r"^no es un repositorio git \| (\w+)$")

# Medido el 2026-11-29 con `gh repo view --json visibility`: estos nombres son PUBLIC y ya
# viajan en este repositorio y en el catalogo. Cualquier otro repositorio del censo se publica
# como `repo-NN`: el panel publica el metodo y la aritmetica, no el inventario privado.
PUBLICOS = frozenset((
    "alexisromtz-lab", "auditor-toolkit", "fsm-ledger-guard", "git-complement-audit",
    "la-auditora", "litellm-ttl", "merge-lattice-governor", "protocol-core",
    "red-green-sandbox", "test-ordinal-ratchet", "ts-py-anchor-guard",
))


def _git(ruta: Path, *argumentos: str) -> Optional[str]:
    proceso = subprocess.run(
        ["git", "-C", str(ruta)] + list(argumentos),
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    if proceso.returncode != 0:
        return None
    return proceso.stdout.strip()


def pertenece(ruta: Path) -> bool:
    """Un repositorio de primer nivel cuyo trabajo se publica por nuestra cuenta.

    Sin remoto tambien pertenece: no poder publicar por otra cuenta es justo lo
    que lo deja dentro. Un fork con dueno ajeno queda fuera.
    """

    if _git(ruta, "rev-parse", "--git-dir") is None:
        return False
    origin = _git(ruta, "remote", "get-url", "origin")
    return origin is None or PROPIETARIO in origin


def universo(raiz: Path) -> List[Path]:
    return [ruta for ruta in sorted(raiz.iterdir())
            if ruta.is_dir() and not ruta.name.startswith(".") and pertenece(ruta)]


def predicado(raiz: Path) -> str:
    """El predicado en bash. `-e`, no `-d`: un worktree enlazado tiene `.git` de archivo y su
    trabajo cuenta igual que el del checkout principal (medido: 7 de 50 en `/Users/marlene`)."""

    return (
        "cd %s && for d in */; do n=\"${d%%/}\"; [ -e \"$n/.git\" ] || continue; "
        "u=$(git -C \"$n\" remote get-url origin 2>/dev/null); "
        "if [ -z \"$u\" ] || printf '%%s' \"$u\" | grep -q \"%s\"; "
        "then echo \"%s/$n\"; fi; done" % (raiz, PROPIETARIO, raiz))


def alias(rutas: List[Path]) -> Dict[str, str]:
    """Nombre publicado de cada repositorio del universo: el suyo si es publico, `repo-NN` si no.

    El seudonimo se asigna en orden alfabetico sobre el universo entero, no sobre las filas que
    quedaron sucias: asi el mismo repositorio conserva su alias entre cortes.
    """

    mapa = {}
    reservado = 0
    for nombre in sorted(ruta.name for ruta in rutas):
        if nombre in PUBLICOS:
            mapa[nombre] = nombre
        else:
            reservado += 1
            mapa[nombre] = "repo-%02d" % reservado
    return mapa


def redactar(salida: str, mapa: Dict[str, str]) -> str:
    """Sustituye el nombre y, en las filas reservadas, tambien `HEAD` y la rama.

    La rama de un repositorio privado nombra el asunto que se esta trabajando: `worker/.../
    voz-sincronizada` es el trabajo, no el conteo. Las tres fronteras y el veredicto se quedan
    porque son la aritmetica que el panel publica.
    """

    filas = []
    for linea in salida.splitlines():
        if linea.startswith("total |") or " | " not in linea:
            filas.append(linea)
            continue
        nombre, resto = linea.split(" | ", 1)
        publicado = mapa.get(nombre, nombre)
        if publicado != nombre:
            completa = FILA_COMPLETA.match(resto)
            if completa is not None:
                resto = "sucio %s | sin_empujar %s | sin_fusionar %s | %s" % completa.groups()
        filas.append("%s | %s" % (publicado, resto))
    return "\n".join(filas)


def _traer(rutas: List[Path]) -> Tuple[int, List[str]]:
    """`git fetch` sin red interactiva: un remoto que pide credenciales no cuelga."""

    entorno = dict(os.environ, GIT_TERMINAL_PROMPT="0",
                   GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=15")
    fallidos = []
    for ruta in rutas:
        try:
            proceso = subprocess.run(
                ["git", "-C", str(ruta), "fetch", "--quiet", "origin"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env=entorno, timeout=120)
            if proceso.returncode != 0:
                fallidos.append(ruta.name)
        except subprocess.TimeoutExpired:
            fallidos.append(ruta.name)
    return len(rutas), fallidos


def medir(raiz: Path, con_fetch: bool, nombres: bool = False) -> Dict[str, object]:
    rutas = universo(raiz)
    if not rutas:
        raise SystemExit("el universo esta vacio: %s no tiene repositorios del predicado" % raiz)
    intentos, fallidos = _traer(rutas) if con_fetch else (0, [])
    proceso = subprocess.run(
        [sys.executable, str(INSTRUMENTO)] + [str(ruta) for ruta in rutas],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    mapa = {ruta.name: ruta.name for ruta in rutas} if nombres else alias(rutas)
    return {
        "raiz": raiz,
        "blob": _git(PANEL.parent, "hash-object", str(INSTRUMENTO)) or "NO_MEDIDO",
        "head": _git(PANEL.parent, "rev-parse", "--short=12", "HEAD") or "NO_MEDIDO",
        "rama": _git(PANEL.parent, "rev-parse", "--abbrev-ref", "HEAD") or "NO_MEDIDO",
        "momento": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "con_fetch": con_fetch,
        "nombres": nombres,
        "reales": [ruta.name for ruta in rutas],
        "intentos": intentos,
        "fallidos": [mapa.get(nombre, nombre) for nombre in fallidos],
        "salida": redactar(proceso.stdout.strip("\n"), mapa),
        "codigo": proceso.returncode,
        "error": proceso.stderr.strip(),
    }


def rendir(medicion: Dict[str, object]) -> str:
    salida = str(medicion["salida"])
    total = [linea for linea in salida.splitlines() if linea.startswith("total |")]
    if not total:
        raise SystemExit("el instrumento no publico la linea total: %s" % medicion["error"])
    red = ("`git fetch` previo: si, en %d repositorios (%d fallidos)"
           % (medicion["intentos"], len(medicion["fallidos"]))) \
        if medicion["con_fetch"] else "`git fetch` previo: no (el instrumento no hace red)"
    fallidos = ("" if not medicion["fallidos"]
                else "\n- Remotos que no respondieron: %s." % ", ".join(sorted(medicion["fallidos"])))
    return """# Panel de estado — tres fronteras

**Instrumento:** `tools/estado_de_repos.py`, blob `%s`.
**Arbol:** `%s` · rama `%s` · HEAD `%s`.
**Medido:** `%s` (UTC) · %s.
**Resultado:** RC %d · `%s`.

Esta pagina es una **medicion fechada**, no un estado vivo. Los repositorios se mueven mientras
se miden; reproduce el corte con el comando de abajo y compara.

## Universo — un predicado, no una lista escrita a mano

Repositorios de primer nivel bajo `%s` cuyo `origin` vive en `%s` **o** que no declaran
remoto: los que no pueden publicar por otra cuenta. Quedan fuera los forks de dueno ajeno —
su trabajo no se publica aqui— y los directorios que no son repositorios. La transcripcion
ejecutable del predicado:

```bash
%s
```

Reproducir la medicion completa (una linea, cero instalacion):

```bash
python3 tools/panel_de_estado.py --raiz %s --con-fetch
```

Anade `--nombres` para leer los nombres de **tu** maquina: lo que se publica aqui va redactado.

## Salida

```text
%s
```

## Limites declarados

1. **Sin `git fetch`, `sin_fusionar` es una copia.** Lee `refs/remotes/origin/main` local; sin
   actualizarla, sobre-cuenta trabajo sin fusionar. Erra del lado que hace mirar, no del que
   tranquiliza.
2. **La foto envejece.** El corte nombra su instante y el blob del instrumento; si el
   instrumento cambia, los numeros de arriba dejaron de ser suyos.
3. **`sucio` cuenta rutas, no bytes**, y una reescritura de historia del lado del servidor no
   aparece aqui.
4. **No mide correccion.** Que un repositorio este limpio dice que su trabajo llego al tronco;
   no dice que el trabajo sea bueno.
5. **El panel no puede medirse a si mismo sin ensuciarse.** Se mide antes de escribirse, asi que
   su propia fila publica el estado **previo** al commit que lo publica: la fila
   `auditor-toolkit` de este corte no es la del lector. La sonda de la seccion anterior, corrida
   despues del commit, si lo es.
6. **Los nombres son parte del sujeto, y por eso se redactan.** Un repositorio privado conserva su
   conteo y pierde su nombre, su `HEAD` y su rama: la rama de un repositorio privado es el asunto
   que se esta trabajando. Los publicos conservan nombre y `HEAD`, porque el lector puede ir a
   verlos. El seudonimo `repo-NN` es estable entre cortes (orden alfabetico sobre el universo).
   Para ver los nombres en tu propia maquina: `--nombres`.%s
""" % (medicion["blob"], "auditor-toolkit", medicion["rama"], medicion["head"],
       medicion["momento"], red, medicion["codigo"], total[-1].split("|", 1)[1].strip(),
       medicion["raiz"], PROPIETARIO, predicado(medicion["raiz"]), medicion["raiz"],
       salida, fallidos)


def defectos(texto: str) -> List[str]:
    """Lo que un panel publicado no puede decirse a si mismo sin contradecirse."""

    problemas = []
    bloque = re.search(r"(?s)## Salida\n\n```text\n(.*?)\n```\n", texto)
    if bloque is None:
        return ["el panel no publica el bloque de salida del instrumento"]
    filas = [linea for linea in bloque.group(1).splitlines() if not linea.startswith("total |")]
    totales = [linea for linea in bloque.group(1).splitlines() if linea.startswith("total |")]
    if len(totales) != 1:
        return ["el panel no publica exactamente una linea total"]

    coincide = TOTAL.match(totales[0])
    if coincide is None:
        return ["la linea total no tiene la forma del instrumento"]
    repositorios, locales, sin_medir = (int(grupo) for grupo in coincide.groups()[:3])
    if repositorios != len(filas):
        problemas.append("%d filas y la linea total dice %d repositorios" % (len(filas), repositorios))

    contados = {"locales": 0, "sin_medir": 0}
    for linea in filas:
        if " | " not in linea:
            problemas.append("fila ilegible: %s" % linea)
            continue
        nombre, resto = linea.split(" | ", 1)
        completa = FILA_COMPLETA.match(resto)
        reservada = FILA_RESERVADA.match(resto)
        sin_repo = FILA_SIN_REPO.match(resto)
        if completa is not None or reservada is not None:
            campos = (completa or reservada).groups()
        elif sin_repo is not None:
            contados["sin_medir"] += 1
            if sin_repo.group(1) != NO_MEDIDO:
                problemas.append("%s: una ruta sin medir publica %s" % (nombre, sin_repo.group(1)))
            continue
        else:
            problemas.append("fila ilegible: %s" % linea)
            continue
        numeros = {frontera: (None if valor == NO_MEDIDO else int(valor))
                   for frontera, valor in zip(("sucio", "sin_empujar", "sin_fusionar"), campos[:3])}
        veredicto = campos[3]
        # Los dos contadores del instrumento no son excluyentes: un repositorio con trabajo
        # confirmado y una frontera ciega (`primer`: sucio 269, sin_empujar NO_MEDIDO) cuenta
        # en los dos. Contarlo una sola vez adelgaza `con trabajo local`.
        if any(valor is None for valor in numeros.values()):
            contados["sin_medir"] += 1
        if any(numeros.values()):
            contados["locales"] += 1
        limpio = all(valor == 0 for valor in numeros.values())
        if (veredicto == "limpio") != limpio:
            problemas.append("%s: veredicto %r con %s" % (nombre, veredicto, numeros))
        elif not limpio and numeros["sin_fusionar"] and "sin fusionar" not in veredicto:
            problemas.append("%s: omite la frontera de fusion" % nombre)
        elif not limpio and numeros["sin_empujar"] and "sin empujar" not in veredicto:
            problemas.append("%s: omite la frontera de viaje" % nombre)

    if contados["locales"] != locales:
        problemas.append("la linea total dice %d con trabajo local y las filas cuentan %d"
                         % (locales, contados["locales"]))
    if contados["sin_medir"] != sin_medir:
        problemas.append("la linea total dice %d sin medir y las filas cuentan %d"
                         % (sin_medir, contados["sin_medir"]))
    return problemas


def superficie(texto: str) -> List[str]:
    """Los lugares donde el generador escribe un nombre de repositorio, y solo esos.

    No es un detector de prosa: `primer` es un repositorio y tambien una palabra castellana
    («de primer nivel»), y buscarlo en el texto entero da rojo por el idioma. Lo que se mide es
    la superficie que el generador llena: la primera columna de cada fila, la lista de remotos
    que no respondieron y el arbol del encabezado.
    """

    tokens = []
    bloque = re.search(r"(?s)## Salida\n\n```text\n(.*?)\n```\n", texto)
    if bloque is not None:
        tokens += [linea.split(" | ", 1)[0] for linea in bloque.group(1).splitlines()
                   if " | " in linea and not linea.startswith("total |")]
    fallidos = re.search(r"(?m)^- Remotos que no respondieron: (.+)\.$", texto)
    if fallidos is not None:
        tokens += [nombre.strip() for nombre in fallidos.group(1).split(",")]
    arbol = re.search(r"\*\*Arbol:\*\* `([^`]+)`", texto)
    if arbol is not None:
        tokens.append(arbol.group(1))
    return tokens


def fugas(texto: str, reales: List[str]) -> List[str]:
    """Nombres de repositorio que el texto publica sin que el repositorio sea publico.

    Redactar es una decision, no una propiedad del texto: el lector comprueba que ningun nombre
    real del universo sobreviva al corte. Publicar el nombre de un repositorio privado publica
    el asunto que se esta trabajando en el.
    """

    return sorted({token for token in superficie(texto)
                   if token not in PUBLICOS and token in reales})


def self_test() -> int:
    raiz = Path(tempfile.mkdtemp(prefix="panel-"))
    entorno = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for nombre, remoto in (("propio", "https://github.com/%s/x.git" % PROPIETARIO),
                           ("ajeno", "https://github.com/hanzoai/vfs.git"),
                           ("suelto", None)):
        ruta = raiz / nombre
        ruta.mkdir()
        subprocess.run(["git", "-C", str(ruta), "init", "-q", "-b", "main"], env=entorno, check=True)
        if remoto:
            subprocess.run(["git", "-C", str(ruta), "remote", "add", "origin", remoto],
                           env=entorno, check=True)
    (raiz / "no-es-repo").mkdir()
    (raiz / ".oculto").mkdir()

    nombres = [ruta.name for ruta in universo(raiz)]
    if nombres != ["propio", "suelto"]:
        print("SELF-TEST | el universo fue %r" % (nombres,))
        return 1

    texto = rendir({
        "raiz": raiz, "blob": "0" * 40, "head": "0" * 12, "rama": "main",
        "momento": "2026-01-01T00:00:00Z", "con_fetch": False, "intentos": 0,
        "fallidos": [], "codigo": 0, "error": "",
        "salida": ("propio | HEAD abc123456789 | rama main | sucio 0 | sin_empujar 0 | "
                   "sin_fusionar 0 | limpio\nsuelto | HEAD abc123456789 | rama main | sucio 0 | "
                   "sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | sin medir (viaje/fusión)\n"
                   "mixto | HEAD abc123456789 | rama main | sucio 4 | sin_empujar NO_MEDIDO | "
                   "sin_fusionar 2 | sin medir (viaje) y sin fusionar y sucio\n"
                   "total | 3 repositorios | 1 con trabajo local | 2 sin medir | pendiente"),
    })
    if defectos(texto):
        print("SELF-TEST | el panel de referencia no pasa su propio lector: %r" % (defectos(texto),))
        return 1

    mapa = alias([Path("zeta"), Path("auditor-toolkit"), Path("alfa")])
    if mapa != {"alfa": "repo-01", "auditor-toolkit": "auditor-toolkit", "zeta": "repo-02"}:
        print("SELF-TEST | alias no es estable ni respeta los publicos: %r" % (mapa,))
        return 1
    reservada = redactar("zeta | HEAD abc123456789 | rama worker/secreto | sucio 3 | "
                         "sin_empujar 1 | sin_fusionar 1 | sin empujar y sin fusionar y sucio",
                         mapa)
    if "HEAD" in reservada or "worker/secreto" in reservada or "sucio 3" not in reservada:
        print("SELF-TEST | la redaccion no borro HEAD y rama, o se llevo el conteo: %r" % reservada)
        return 1
    fuga = ("## Salida\n\n```text\nalfa | HEAD abc123456789 | rama main | sucio 0 | "
            "sin_empujar 0 | sin_fusionar 0 | limpio\n```\n")
    if fugas(fuga, ["zeta", "alfa"]) != ["alfa"] or fugas(redactar(fuga, mapa), ["zeta", "alfa"]) != []:
        print("SELF-TEST | el lector de fugas no distingue lo publicado: %r"
              % (fugas(fuga, ["zeta", "alfa"]),))
        return 1

    mutants = {
        "una fila limpia con un conteo": texto.replace("sucio 0 | sin_empujar 0 | "
                                                        "sin_fusionar 0 | limpio",
                                                        "sucio 0 | sin_empujar 0 | sin_fusionar 3 | limpio"),
        "un total que no cuadra": texto.replace("3 repositorios | 1 con trabajo local",
                                                "4 repositorios | 1 con trabajo local"),
        "un sin medir contado como limpio": texto.replace(
            "sin_fusionar NO_MEDIDO | sin medir (viaje/fusión)",
            "sin_fusionar 0 | limpio"),
        "un trabajo confirmado contado solo como ciego": texto.replace(
            "3 repositorios | 1 con trabajo local | 2 sin medir",
            "3 repositorios | 0 con trabajo local | 2 sin medir"),
        "el mismo repositorio contado solo como local": texto.replace(
            "3 repositorios | 1 con trabajo local | 2 sin medir",
            "3 repositorios | 1 con trabajo local | 1 sin medir"),
    }
    for nombre, mutante in mutants.items():
        if not defectos(mutante):
            print("SELF-TEST | %s paso por bueno" % nombre)
            return 1
    print("SELF-TEST | universo, panel de referencia y %d mutantes | OK" % len(mutants))
    return 0


def main(argumentos: List[str]) -> int:
    analizador = argparse.ArgumentParser(description="Regenera el panel de estado publicado.")
    analizador.add_argument("--raiz", type=Path, default=Path.home(),
                            help="carpeta cuyos repositorios de primer nivel forman el universo")
    analizador.add_argument("--con-fetch", action="store_true",
                            help="actualiza origin/main antes de medir la frontera de fusion")
    analizador.add_argument("--salida", type=Path, default=PANEL, help="ruta del markdown")
    analizador.add_argument("--nombres", action="store_true",
                            help="publica los nombres reales; sin esto, solo los repositorios "
                                 "declarados publicos conservan nombre, HEAD y rama")
    analizador.add_argument("--self-test", action="store_true")
    opciones = analizador.parse_args(argumentos)
    if opciones.self_test:
        return self_test()

    medicion = medir(opciones.raiz.resolve(), opciones.con_fetch, opciones.nombres)
    texto = rendir(medicion)
    problemas = defectos(texto)
    if not opciones.nombres:
        problemas += ["publica el nombre de %s, que no es publico" % nombre
                      for nombre in fugas(texto, medicion["reales"])]
    if problemas:
        for problema in problemas:
            print("PANEL CONTRADICTORIO | %s" % problema, file=sys.stderr)
        return 1
    opciones.salida.write_text(texto, encoding="utf-8")
    print(str(opciones.salida))
    return medicion["codigo"]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
