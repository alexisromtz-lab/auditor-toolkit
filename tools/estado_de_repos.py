#!/usr/bin/env python3
"""estado_de_repos — ¿cuánto trabajo existe sólo en esta máquina?

El estado de un repositorio tiene cuatro fronteras encadenadas:

    Árbol --sucio--> HEAD --sin_empujar--> @{u} --sin_fusionar--> origin/main --ci--> checks

`sucio` cuenta rutas de `git status --porcelain`: lo que todavía no es commit.
`sin_empujar` cuenta `@{u}..HEAD`: los commits que el remoto no tiene.
`sin_fusionar` cuenta `origin/main..HEAD`: los commits que no están en el tronco.
`ci` no cuenta commits: pregunta por el **commit del tronco**. `VERDE` si sus corridas de
código completadas incluyen al menos un `success` y ninguna roja; `ROJO` si alguna falló,
canceló o se quedó pidiendo atención; `NO_MEDIDO` si el remoto no es de GitHub, no hay
workflows, no hay corridas, hay una en vuelo o la API no responde.

La cuarta es la que más se finge: un árbol limpio, empujado y fusionado con el CI apagado no
es un repositorio sano, es uno que nadie está mirando. Las tres fronteras de git en `0` con
`ci NO_MEDIDO` valen RC 3, nunca RC 0.

Las dos fronteras del medio **no** son conjuntos disjuntos: un commit puede estar sin empujar
y sin fusionar a la vez. Medir sólo la primera deja invisible el caso que más
duele —una rama `worker/...` empujada a su propio remoto cumple `sucio == 0` y
`sin_empujar == 0` y sigue fuera de `origin/main`.

Este instrumento imprime **una línea por repositorio** y no escribe nada:

    <nombre> | HEAD <12 hex> | rama <nombre> | sucio <n> | sin_empujar <n|NO_MEDIDO> | sin_fusionar <n|NO_MEDIDO> | ci <VERDE|ROJO|NO_MEDIDO> (motivo) | <veredicto>

Ninguna ausencia de referencia se colapsa a `0`: una rama sin upstream declarado
no tiene `sin_empujar`, un repositorio sin `refs/remotes/origin/main` —sin
remoto, o con el tronco en otro nombre— no tiene `sin_fusionar`, y un repositorio
cuyo CI no se pudo o no se quiso mirar no tiene `ci`. Los tres se imprimen
`NO_MEDIDO`.

La línea `total` publica cinco cuentas, y **se solapan a propósito**: un
repositorio con trabajo confirmado y una frontera ciega cuenta en `con trabajo
local` y en `sin medir`; uno sin `ci` cuenta además en `sin ci`. Contarlo una
sola vez adelgazaría la cifra que el lector usa para decidir si mira.

Contrato de códigos, en este orden de precedencia:

    RC 2 = no se pidió ninguna ruta, o alguna no es un repositorio git (NO_MEDIDO)
    RC 1 = defecto confirmado: trabajo que no llegó al tronco (sucio, sin empujar o
           sin fusionar) o CI rojo sobre el tronco
    RC 3 = frontera indeterminada (cualquiera de las cuatro NO_MEDIDO), sin ningún
           RC 1 confirmado
    RC 0 = las cuatro fronteras medidas y sanas: sucio 0, sin_empujar 0,
           sin_fusionar 0 y ci VERDE

El `1` va por delante del `3` porque un guion que trate `3` como «inconcluyente,
sigue» dejaría pasar trabajo real que **sí** se midió; la ceguera no se pierde
por devolver `1`, porque la línea `total` publica cuántos repositorios quedaron
sin medir. El `3` tampoco es un matiz: una rama limpia sin upstream es la que más
se parece a «ya lo subí», y devolver `0` ahí sería el falso verde en la dirección
peligrosa.

Límites declarados:

  - `sin_empujar` mide contra el upstream configurado, no contra el remoto real.
    Un upstream que apunte a una rama vacía da un número que este instrumento no
    puede distinguir de uno honesto.
  - `sin_fusionar` mide contra `refs/remotes/origin/main`, la **copia local** del
    tronco: este instrumento no hace red. Sin `git fetch` la copia envejece y
    puede informar como no fusionado lo que ya viajó; el error cae del lado que
    hace mirar, no del que tranquiliza. Una reescritura de historia en el
    servidor no está cubierta.
  - El tronco se llama `origin/main`. Un repositorio cuyo tronco sea
    `origin/master` no da `0`: da `NO_MEDIDO` y RC 3.
  - `sucio` cuenta rutas, no su tamaño. Diez archivos de un byte y diez de un
    megabyte cuentan igual.
  - `ci` **hace red**: sale por `gh api` contra el remoto, y sólo se mide si se
    pide (`--con-ci`) o si se le da una fixture (`--ci-fixture`). Sin pedirlo vale
    `NO_MEDIDO`, nunca `VERDE`: no haberlo mirado no es estar sano.
  - Sólo cuentan las corridas de eventos de código —`push`, `pull_request`,
    `merge_group`, `workflow_dispatch`, `schedule`, `workflow_call`—. Un `dynamic`
    es el despliegue de Pages: su `cancelled` dice que un despliegue fue
    sustituido, no que un check fallara. Excluirlo no esconde un rojo: declara qué
    coordenada se mide.
  - `ci` mira `origin/main` **local**, igual que `sin_fusionar`. Sin `git fetch` el
    commit mirado puede ser viejo, y las corridas pueden no existir todavía.
  - Una corrida en vuelo tapa el veredicto: mientras no termine no se firma
    `VERDE`, porque puede volverse la roja que nadie vio.
  - El motivo de cada `NO_MEDIDO` sale de un vocabulario fijo y nunca repite el
    texto del error de la API, que lleva la ruta del repositorio y viaja al panel.
    Ningún motivo lleva paréntesis: el panel publica `ci VERDE (motivo)`, y un
    paréntesis dentro del motivo rompe la fila de quien la lee.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

NO_MEDIDO = "NO_MEDIDO"
TRONCO = "refs/remotes/origin/main"
CI_VERDE = "VERDE"
CI_ROJO = "ROJO"
REMOTO_GITHUB = re.compile(r"github\.com[:/]+(?P<dueno>[^/\s]+)/(?P<repo>[^/\s]+?)(?:\.git)?/?$")
EVENTOS_DE_CODIGO = frozenset(("push", "pull_request", "merge_group", "workflow_dispatch",
                               "schedule", "workflow_call"))
CONCLUSIONES_ROJAS = frozenset(("failure", "timed_out", "cancelled", "startup_failure",
                                "action_required", "stale"))


def _git(ruta: str, *argumentos: str) -> Optional[str]:
    """El stdout de un `git` de sólo lectura, o `None` si el comando falló."""

    proceso = subprocess.run(
        ["git", "-C", ruta, "-c", "core.fsmonitor=false"] + list(argumentos),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if proceso.returncode != 0:
        return None
    return proceso.stdout.strip()


def _contar(ruta: str, rango: str) -> Optional[int]:
    """Los commits de un rango, o `None` si el rango no se puede medir."""

    cuenta = _git(ruta, "rev-list", "--count", rango)
    return int(cuenta) if cuenta is not None and cuenta.isdigit() else None


def _slug_github(ruta: str) -> Optional[str]:
    """El `dueno/repo` del `origin`, o `None` si el remoto no es de GitHub."""

    url = _git(ruta, "remote", "get-url", "origin")
    if not url:
        return None
    coincide = REMOTO_GITHUB.search(url)
    return "%s/%s" % coincide.group("dueno", "repo") if coincide else None


def _gh_json(endpoint: str) -> object:
    """Una lectura de la API de GitHub con `gh`. Lanza si no puede leer."""

    try:
        proceso = subprocess.run(["gh", "api", endpoint], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, universal_newlines=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(type(error).__name__)
    if proceso.returncode != 0:
        raise RuntimeError("RC %d" % proceso.returncode)
    return json.loads(proceso.stdout)


def api_de_fixture(datos: Dict[str, object]) -> Callable[[str], object]:
    """Una API de mentira con la misma forma que `_gh_json`, para medir sin red."""

    def consultar(endpoint: str) -> object:
        coincide = re.match(r"repos/([^/]+/[^/?]+)/actions/(workflows|runs)", endpoint)
        if coincide is None:
            raise RuntimeError("endpoint fuera de la fixture")
        entrada = datos.get(coincide.group(1))
        if entrada is None:
            raise RuntimeError("slug ausente de la fixture")
        if coincide.group(2) == "workflows":
            return {"total_count": int(entrada.get("workflows", 0))}
        return {"workflow_runs": entrada.get("runs", [])}

    return consultar


def medir_ci(ruta: str, sha: str, api: Optional[Callable[[str], object]] = None,
             slug: Optional[str] = None) -> Tuple[Optional[str], str]:
    """La frontera del CI sobre el commit del tronco: (`VERDE`|`ROJO`|`None`, motivo).

    `None` es `NO_MEDIDO` y es la respuesta por defecto: la ausencia de un dato de
    CI no es un CI sano. El motivo sale de un vocabulario fijo —nunca del texto del
    error— porque el panel lo publica tal cual y el error de `gh` lleva la ruta.
    """

    consultar = api or _gh_json
    nombre = slug or _slug_github(ruta)
    if nombre is None:
        return None, "sin origin de GitHub"
    try:
        flujos = consultar("repos/%s/actions/workflows" % nombre)
        if not int(flujos.get("total_count") or 0):
            return None, "sin workflows declarados"
        corridas = consultar("repos/%s/actions/runs?head_sha=%s&per_page=100" % (nombre, sha))
    except Exception:  # la API, la red o la fixture: ninguna se lee como verde
        return None, "API no responde"

    de_codigo = [corrida for corrida in corridas.get("workflow_runs") or []
                 if corrida.get("event") in EVENTOS_DE_CODIGO]
    completas = [corrida for corrida in de_codigo if corrida.get("status") == "completed"]
    en_vuelo = [corrida for corrida in de_codigo if corrida.get("status") != "completed"]
    if not de_codigo:
        return None, "sin corridas de codigo en el tronco"
    rojas = [corrida for corrida in completas
             if corrida.get("conclusion") in CONCLUSIONES_ROJAS]
    if rojas:
        # Una roja confirmada gana a una corrida en vuelo: el defecto ya existe.
        return CI_ROJO, "%d rojas de %d" % (len(rojas), len(completas))
    if en_vuelo:
        return None, "%d en vuelo" % len(en_vuelo)
    verdes = [corrida for corrida in completas if corrida.get("conclusion") == "success"]
    if not verdes:
        return None, "sin ningun success entre %d corridas" % len(completas)
    return CI_VERDE, "%d en success de %d" % (len(verdes), len(completas))


def _veredicto(sucio: Optional[int], sin_empujar: Optional[int],
               sin_fusionar: Optional[int], ci: Optional[str] = None) -> str:
    partes = []
    ciegas = [nombre for nombre, valor in (("árbol", sucio), ("viaje", sin_empujar),
                                           ("fusión", sin_fusionar), ("ci", ci))
              if valor is None]
    if ciegas:
        partes.append("sin medir (%s)" % "/".join(ciegas))
    if ci == CI_ROJO:
        partes.append("ci rojo")
    if sin_empujar:
        partes.append("sin empujar")
    if sin_fusionar:
        partes.append("sin fusionar")
    if sucio:
        partes.append("sucio")
    return " y ".join(partes) if partes else "limpio"


def medir(ruta: str, api_ci: Optional[Callable[[str], object]] = None,
          ci_slug: Optional[str] = None, sin_red: bool = False) -> Dict[str, object]:
    """El estado de un repositorio en cuatro fronteras.

    Escribe nada. Sólo hace red si se le da `api_ci`: sin ella la cuarta frontera
    sale `NO_MEDIDO`, que es lo que de verdad se sabe cuando nadie la miró.
    `ci_slug` es la costura de `--self-test`: inyecta el nombre del remoto para
    medir la frontera sin existir en GitHub.

    """

    nombre = os.path.basename(os.path.abspath(ruta)) or ruta
    absoluta = os.path.abspath(ruta)
    if _git(absoluta, "rev-parse", "--git-dir") is None:
        # Las cuatro fronteras salen None y no 0: no haberlas mirado no es hallarlas limpias.
        return {"nombre": nombre, "estado": NO_MEDIDO, "sucio": None, "sin_empujar": None,
                "sin_fusionar": None, "ci": None, "ci_motivo": "no es un repositorio",
                "veredicto": "sin medir"}

    head = _git(absoluta, "rev-parse", "--short=12", "--verify", "-q", "HEAD") or "sin_commit"
    rama = _git(absoluta, "rev-parse", "--abbrev-ref", "HEAD") or NO_MEDIDO
    if rama == "HEAD":
        rama = "(desprendida)"

    porcelana = _git(absoluta, "status", "--porcelain", "--untracked-files=normal")
    sucio: Optional[int] = len(porcelana.splitlines()) if porcelana is not None else None

    if _git(absoluta, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}") is None:
        sin_empujar: Optional[int] = None
    else:
        sin_empujar = _contar(absoluta, "@{u}..HEAD")

    tronco = _git(absoluta, "rev-parse", "--verify", "-q", TRONCO)
    if tronco is None:
        sin_fusionar: Optional[int] = None
    else:
        sin_fusionar = _contar(absoluta, "%s..HEAD" % TRONCO)

    ci: Optional[str] = None
    if sin_red:
        ci_motivo = "no se midio: --sin-red"
    elif api_ci is None:
        ci_motivo = "no se midio: sin --con-ci"
    elif tronco is None:
        ci_motivo = "sin tronco"
    else:
        ci, ci_motivo = medir_ci(absoluta, tronco, api_ci, ci_slug)

    return {
        "nombre": nombre,
        "estado": "medido",
        "head": head,
        "rama": rama,
        "sucio": sucio,
        "sin_empujar": sin_empujar,
        "sin_fusionar": sin_fusionar,
        "ci": ci,
        "ci_motivo": ci_motivo,
        "veredicto": _veredicto(sucio, sin_empujar, sin_fusionar, ci),
    }


def _campo_ci(estado: Dict[str, object]) -> str:
    """La cuarta frontera con su motivo entre paréntesis; el motivo nunca lleva un nombre."""

    valor = NO_MEDIDO if estado.get("ci") is None else str(estado["ci"])
    motivo = str(estado.get("ci_motivo") or "")
    return "%s (%s)" % (valor, motivo) if motivo else valor


def linea(estado: Dict[str, object]) -> str:
    if estado["estado"] == NO_MEDIDO:
        return "%s | no es un repositorio git | %s" % (estado["nombre"], NO_MEDIDO)
    sin_empujar = estado["sin_empujar"]
    sin_fusionar = estado["sin_fusionar"]
    sucio = estado["sucio"]
    return "%s | HEAD %s | rama %s | sucio %s | sin_empujar %s | sin_fusionar %s | ci %s | %s" % (
        estado["nombre"],
        estado["head"],
        estado["rama"],
        NO_MEDIDO if sucio is None else sucio,
        NO_MEDIDO if sin_empujar is None else sin_empujar,
        NO_MEDIDO if sin_fusionar is None else sin_fusionar,
        _campo_ci(estado),
        estado["veredicto"],
    )


FRONTERAS_GIT = ("sucio", "sin_empujar", "sin_fusionar")


def resumen(estados: List[Dict[str, object]]) -> Dict[str, int]:
    """Las cuatro cuentas de la linea `total`. Se solapan: ningun repositorio se resta."""

    locales = sum(1 for estado in estados
                  if estado["estado"] != NO_MEDIDO
                  and any(estado[frontera] for frontera in FRONTERAS_GIT))
    sin_medir = sum(1 for estado in estados
                    if estado["estado"] == NO_MEDIDO
                    or any(estado[frontera] is None for frontera in FRONTERAS_GIT))
    ci_rojo = sum(1 for estado in estados if estado.get("ci") == CI_ROJO)
    sin_ci = sum(1 for estado in estados
                 if estado["estado"] != NO_MEDIDO and estado.get("ci") is None)
    return {"repositorios": len(estados), "locales": locales, "sin_medir": sin_medir,
            "ci_rojo": ci_rojo, "sin_ci": sin_ci,
            "limpio": not (locales or sin_medir or ci_rojo or sin_ci)}


def codigo(estados: List[Dict[str, object]]) -> int:
    """0 limpio · 1 defecto confirmado · 2 ruta sin medir · 3 frontera sin medir.

    Ninguna frontera degrada a `0`: los estados que no se pueden leer —no es un
    repositorio, no hay upstream, no hay tronco, no se miró el CI— se devuelven
    como código propio. Un CI rojo sí es un defecto confirmado y sale `1`.
    """

    if not estados:
        return 2
    if any(estado["estado"] == NO_MEDIDO for estado in estados):
        return 2
    if any(estado[frontera] or estado.get("ci") == CI_ROJO
           for estado in estados for frontera in FRONTERAS_GIT):
        return 1
    if any(estado[frontera] is None for estado in estados
           for frontera in FRONTERAS_GIT + ("ci",)):
        return 3
    return 0


def _escribir(ruta: str, nombre: str, contenido: str) -> None:
    with open(os.path.join(ruta, nombre), "w", encoding="utf-8") as flujo:
        flujo.write(contenido)


def _commit(ruta: str, mensaje: str) -> None:
    subprocess.run(
        ["git", "-C", ruta, "-c", "user.name=estado", "-c", "user.email=estado@local",
         "commit", "-q", "-m", mensaje],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def self_test() -> int:
    """Las fronteras y su código, sobre repositorios de verdad en un temporal."""

    fallos = 0
    with tempfile.TemporaryDirectory() as raiz:
        origen = os.path.join(raiz, "origen.git")
        limpio = os.path.join(raiz, "limpio")
        atrasado = os.path.join(raiz, "atrasado")
        ramificada = os.path.join(raiz, "ramificada")
        suelto = os.path.join(raiz, "suelto")
        sucio = os.path.join(raiz, "sucio")
        roto = os.path.join(raiz, "roto")
        ajeno = os.path.join(raiz, "ajeno")
        os.makedirs(ajeno)

        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", origen], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", limpio], check=True)
        _escribir(limpio, "uno.txt", "primero\n")
        subprocess.run(["git", "-C", limpio, "add", "-A"], check=True)
        _commit(limpio, "primero")
        subprocess.run(["git", "-C", limpio, "remote", "add", "origin", origen], check=True)
        subprocess.run(["git", "-C", limpio, "push", "-q", "-u", "origin", "main"], check=True)

        subprocess.run(["git", "clone", "-q", origen, atrasado], check=True)
        _escribir(atrasado, "nuevo.txt", "sin empujar\n")
        subprocess.run(["git", "-C", atrasado, "add", "-A"], check=True)
        _commit(atrasado, "sin empujar")

        # El caso que motivo la tercera frontera: rama empujada a SU remoto, sin
        # upstream pendiente y fuera del tronco. `sucio` y `sin_empujar` valen 0.
        subprocess.run(["git", "clone", "-q", origen, ramificada], check=True)
        subprocess.run(["git", "-C", ramificada, "switch", "-q", "-c", "feat/x"], check=True)
        _escribir(ramificada, "rama.txt", "en su rama\n")
        subprocess.run(["git", "-C", ramificada, "add", "-A"], check=True)
        _commit(ramificada, "en su rama")
        subprocess.run(["git", "-C", ramificada, "push", "-q", "-u", "origin", "feat/x"],
                       check=True)

        # `roto`: el indice ilegible hace fallar `status` con `rev-parse` en verde,
        # asi que el arbol no se puede medir y no puede imprimirse como 0.
        subprocess.run(["git", "clone", "-q", origen, roto], check=True)
        with open(os.path.join(roto, ".git", "index"), "wb") as indice:
            indice.write(b"basura")

        subprocess.run(["git", "init", "-q", "-b", "main", suelto], check=True)
        _escribir(suelto, "uno.txt", "primero\n")
        subprocess.run(["git", "-C", suelto, "add", "-A"], check=True)
        _commit(suelto, "primero")

        subprocess.run(["git", "init", "-q", "-b", "main", sucio], check=True)
        _escribir(sucio, "uno.txt", "primero\n")
        subprocess.run(["git", "-C", sucio, "add", "-A"], check=True)
        _commit(sucio, "primero")
        _escribir(sucio, "borrador.txt", "sin commit\n")

        # La cuarta frontera se inyecta: `--self-test` no hace red ni necesita que el
        # repositorio exista en GitHub. Si el self-test consultara la API de verdad,
        # compartiria el defecto que busca.
        def api(entrada: Dict[str, object]) -> Callable[[str], object]:
            return api_de_fixture({"estado/prueba": entrada})

        sano = {"workflows": 1,
                "runs": [{"event": "push", "status": "completed", "conclusion": "success"}]}
        caido = {"workflows": 1,
                 "runs": [{"event": "push", "status": "completed", "conclusion": "failure"}]}
        sin_flujos = {"workflows": 0, "runs": []}
        # Un fork: hereda decenas de workflows y no tiene una sola corrida. La
        # diferencia entre «sin workflows» y «sin corridas» se publica en el motivo.
        sin_corridas = {"workflows": 40, "runs": []}
        despliegue = {"workflows": 1,
                      "runs": [{"event": "dynamic", "status": "completed",
                                "conclusion": "cancelled"}]}
        en_vuelo = {"workflows": 1,
                    "runs": [{"event": "push", "status": "in_progress", "conclusion": ""}]}
        empujado = "estado/prueba"

        # (ruta, sin_empujar, sin_fusionar, veredicto esperados). `suelto` y `sucio` no
        # declaran upstream ni tienen tronco; en `sucio` el arbol sucio cuenta igual. Todos
        # se miden con el CI sano inyectado: lo que se prueba aqui son las tres de git.
        casos: List[Tuple[str, Optional[int], Optional[int], str]] = [
            (limpio, 0, 0, "limpio"),
            (atrasado, 1, 1, "sin empujar y sin fusionar"),
            (ramificada, 0, 1, "sin fusionar"),
            (roto, 0, 0, "sin medir (árbol)"),
            (suelto, None, None, "sin medir (viaje/fusión/ci)"),
            (sucio, None, None, "sin medir (viaje/fusión/ci) y sucio"),
            (ajeno, None, None, "sin medir"),
        ]
        for ruta, sin_empujar, sin_fusionar, veredicto in casos:
            estado = medir(ruta, api_ci=api(sano), ci_slug=empujado)
            if estado["sin_empujar"] != sin_empujar:
                print("SELF-TEST FALLA | %s dio sin_empujar=%r y se esperaba %r"
                      % (estado["nombre"], estado["sin_empujar"], sin_empujar))
                fallos += 1
            if estado["sin_fusionar"] != sin_fusionar:
                print("SELF-TEST FALLA | %s dio sin_fusionar=%r y se esperaba %r"
                      % (estado["nombre"], estado["sin_fusionar"], sin_fusionar))
                fallos += 1
            if estado["veredicto"] != veredicto:
                print("SELF-TEST FALLA | %s dio veredicto %r y se esperaba %r"
                      % (estado["nombre"], estado["veredicto"], veredicto))
                fallos += 1

        # La cuarta frontera, caso por caso. `limpio` esta en el tronco y sin trabajo:
        # lo unico que puede separarlo de RC 0 es el CI.
        for entrada, esperado, campo in [
            (sano, CI_VERDE, "VERDE (1 en success de 1)"),
            (caido, CI_ROJO, "ROJO (1 rojas de 1)"),
            (sin_flujos, None, "NO_MEDIDO (sin workflows declarados)"),
            (sin_corridas, None, "NO_MEDIDO (sin corridas de codigo en el tronco)"),
            (despliegue, None, "NO_MEDIDO (sin corridas de codigo en el tronco)"),
            (en_vuelo, None, "NO_MEDIDO (1 en vuelo)"),
        ]:
            estado = medir(limpio, api_ci=api(entrada), ci_slug=empujado)
            if estado["ci"] != esperado or _campo_ci(estado) != campo:
                print("SELF-TEST FALLA | el CI dio %r y se esperaba %r"
                      % (_campo_ci(estado), campo))
                fallos += 1

        # Ningun codigo agregado puede decir 0 si algo no se pudo leer, y ninguno
        # puede devolver 3 —«no se midio»— tapando un defecto que si se midio.
        esperados = [
            (codigo([medir(limpio, api_ci=api(sano), ci_slug=empujado)]), 0,
             "las cuatro fronteras medidas y sanas"),
            (codigo([medir(limpio)]), 3, "el CI no se miro"),
            (codigo([medir(limpio, sin_red=True)]), 3, "el CI se declaro fuera de alcance"),
            (codigo([medir(limpio, api_ci=api(caido), ci_slug=empujado)]), 1,
             "CI rojo sobre el tronco"),
            (codigo([medir(limpio, api_ci=api(sin_flujos), ci_slug=empujado)]), 3,
             "cero corridas de CI no es un CI sano"),
            (codigo([medir(atrasado, api_ci=api(sano), ci_slug=empujado)]), 1,
             "un commit sin empujar"),
            (codigo([medir(ramificada, api_ci=api(sano), ci_slug=empujado)]), 1,
             "una rama empujada y sin fusionar"),
            (codigo([medir(limpio, api_ci=api(sano), ci_slug=empujado), medir(ajeno)]), 2,
             "una ruta que no es repositorio"),
            (codigo([medir(limpio, api_ci=api(sano), ci_slug=empujado), medir(suelto)]), 3,
             "una rama sin upstream"),
            (codigo([medir(limpio, api_ci=api(sano), ci_slug=empujado), medir(sucio)]), 1,
             "trabajo confirmado junto a una frontera sin medir"),
            (codigo([]), 2, "sin rutas"),
        ]
        for obtenido, esperado, caso in esperados:
            if obtenido != esperado:
                print("SELF-TEST FALLA | %s dio %d y se esperaba %d"
                      % (caso, obtenido, esperado))
                fallos += 1

        # Las cuentas del `total` se solapan y no se restan: `sucio` esta a la vez en
        # «con trabajo local» y en «sin medir», y en ninguna en «sin ci» porque su
        # frontera de CI no se pudo mirar (no tiene tronco).
        cuenta = resumen([medir(limpio, api_ci=api(sano), ci_slug=empujado),
                          medir(limpio, api_ci=api(caido), ci_slug=empujado),
                          medir(limpio), medir(sucio)])
        if (cuenta["repositorios"], cuenta["locales"], cuenta["sin_medir"],
                cuenta["ci_rojo"], cuenta["sin_ci"], cuenta["limpio"]) != (4, 1, 1, 1, 2, False):
            print("SELF-TEST FALLA | el resumen dio %r" % (cuenta,))
            fallos += 1

    if fallos:
        print("SELF-TEST | %d fallo(s)" % fallos)
        return 1
    print("SELF-TEST | %d estados, %d casos de CI, %d codigos agregados | OK"
          % (len(casos), 6, len(esperados)))
    return 0


def main(argumentos: List[str]) -> int:
    if argumentos == ["--self-test"]:
        return self_test()

    analizador = argparse.ArgumentParser(
        prog="estado_de_repos.py",
        description="El estado de un repositorio en cuatro fronteras. No escribe nada.")
    grupo = analizador.add_mutually_exclusive_group()
    grupo.add_argument("--con-ci", action="store_true",
                       help="mide la frontera de CI con `gh api` contra el remoto (hace red)")
    grupo.add_argument("--ci-fixture", type=Path, metavar="F",
                       help="mide la frontera de CI desde un JSON {slug: {workflows, runs}}")
    grupo.add_argument("--sin-red", action="store_true",
                       help="no mide el CI: las filas salen `ci NO_MEDIDO` (el defecto)")
    analizador.add_argument("rutas", nargs="+", metavar="RUTA")
    opciones = analizador.parse_args(argumentos)

    api: Optional[Callable[[str], object]] = None
    if opciones.con_ci:
        api = _gh_json
    elif opciones.ci_fixture is not None:
        api = api_de_fixture(json.loads(opciones.ci_fixture.read_text(encoding="utf-8")))

    estados = [medir(ruta, api_ci=api, sin_red=opciones.sin_red) for ruta in opciones.rutas]
    for estado in estados:
        print(linea(estado))
    cuenta = resumen(estados)
    print("total | %d repositorios | %d con trabajo local | %d sin medir | %d ci rojo | "
          "%d sin ci | %s" % (
              cuenta["repositorios"], cuenta["locales"], cuenta["sin_medir"],
              cuenta["ci_rojo"], cuenta["sin_ci"],
              "limpio" if cuenta["limpio"] else "pendiente"))
    return codigo(estados)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
