#!/usr/bin/env python3
"""estado_de_repos — ¿cuánto trabajo existe sólo en esta máquina?

El estado de un repositorio tiene tres fronteras encadenadas:

    Árbol --sucio--> HEAD --sin_empujar--> @{u} --sin_fusionar--> origin/main

`sucio` cuenta rutas de `git status --porcelain`: lo que todavía no es commit.
`sin_empujar` cuenta `@{u}..HEAD`: los commits que el remoto no tiene.
`sin_fusionar` cuenta `origin/main..HEAD`: los commits que no están en el tronco.

Las dos últimas **no** son conjuntos disjuntos: un commit puede estar sin empujar
y sin fusionar a la vez. Medir sólo la primera deja invisible el caso que más
duele —una rama `worker/...` empujada a su propio remoto cumple `sucio == 0` y
`sin_empujar == 0` y sigue fuera de `origin/main`.

Este instrumento imprime **una línea por repositorio** y no escribe nada:

    <nombre> | HEAD <12 hex> | rama <nombre> | sucio <n> | sin_empujar <n|NO_MEDIDO> | sin_fusionar <n|NO_MEDIDO> | <veredicto>

Ninguna ausencia de referencia se colapsa a `0`: una rama sin upstream declarado
no tiene `sin_empujar`, y un repositorio sin `refs/remotes/origin/main` —sin
remoto, o con el tronco en otro nombre— no tiene `sin_fusionar`. Los dos se
imprimen `NO_MEDIDO`.

Contrato de códigos, en este orden de precedencia:

    RC 2 = no se pidió ninguna ruta, o alguna no es un repositorio git (NO_MEDIDO)
    RC 1 = trabajo confirmado que no llegó al tronco (sucio, sin empujar o sin fusionar)
    RC 3 = frontera indeterminada (sucio, sin_empujar o sin_fusionar NO_MEDIDO),
           sin ningún RC 1 confirmado
    RC 0 = todas las rutas medidas: sucio 0, sin_empujar 0 y sin_fusionar 0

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
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

NO_MEDIDO = "NO_MEDIDO"
TRONCO = "refs/remotes/origin/main"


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


def _veredicto(sucio: Optional[int], sin_empujar: Optional[int],
               sin_fusionar: Optional[int]) -> str:
    partes = []
    ciegas = [nombre for nombre, valor in (("árbol", sucio), ("viaje", sin_empujar),
                                           ("fusión", sin_fusionar)) if valor is None]
    if ciegas:
        partes.append("sin medir (%s)" % "/".join(ciegas))
    if sin_empujar:
        partes.append("sin empujar")
    if sin_fusionar:
        partes.append("sin fusionar")
    if sucio:
        partes.append("sucio")
    return " y ".join(partes) if partes else "limpio"


def medir(ruta: str) -> Dict[str, object]:
    """El estado de un repositorio, sin escribir y sin red."""

    nombre = os.path.basename(os.path.abspath(ruta)) or ruta
    absoluta = os.path.abspath(ruta)
    if _git(absoluta, "rev-parse", "--git-dir") is None:
        # Las tres fronteras salen None y no 0: no haberlas mirado no es hallarlas limpias.
        return {"nombre": nombre, "estado": NO_MEDIDO, "sucio": None, "sin_empujar": None,
                "sin_fusionar": None, "veredicto": "sin medir"}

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

    if _git(absoluta, "rev-parse", "--verify", "-q", TRONCO) is None:
        sin_fusionar: Optional[int] = None
    else:
        sin_fusionar = _contar(absoluta, "%s..HEAD" % TRONCO)

    return {
        "nombre": nombre,
        "estado": "medido",
        "head": head,
        "rama": rama,
        "sucio": sucio,
        "sin_empujar": sin_empujar,
        "sin_fusionar": sin_fusionar,
        "veredicto": _veredicto(sucio, sin_empujar, sin_fusionar),
    }


def linea(estado: Dict[str, object]) -> str:
    if estado["estado"] == NO_MEDIDO:
        return "%s | no es un repositorio git | %s" % (estado["nombre"], NO_MEDIDO)
    sin_empujar = estado["sin_empujar"]
    sin_fusionar = estado["sin_fusionar"]
    sucio = estado["sucio"]
    return "%s | HEAD %s | rama %s | sucio %s | sin_empujar %s | sin_fusionar %s | %s" % (
        estado["nombre"],
        estado["head"],
        estado["rama"],
        NO_MEDIDO if sucio is None else sucio,
        NO_MEDIDO if sin_empujar is None else sin_empujar,
        NO_MEDIDO if sin_fusionar is None else sin_fusionar,
        estado["veredicto"],
    )


def codigo(estados: List[Dict[str, object]]) -> int:
    """0 limpio · 1 trabajo sin llegar al tronco · 2 ruta sin medir · 3 frontera sin medir.

    Ninguna frontera degrada a `0`: los estados que no se pueden leer —no es un
    repositorio, no hay upstream, no hay tronco— se devuelven como código propio.
    """

    if not estados:
        return 2
    if any(estado["estado"] == NO_MEDIDO for estado in estados):
        return 2
    if any(estado["sucio"] or estado["sin_empujar"] or estado["sin_fusionar"]
           for estado in estados):
        return 1
    if any(estado[frontera] is None for estado in estados
           for frontera in ("sucio", "sin_empujar", "sin_fusionar")):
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

        # (ruta, sin_empujar, sin_fusionar, veredicto esperados). `suelto` y
        # `sucio` no declaran upstream ni tienen tronco: sus dos fronteras son
        # NO_MEDIDO, y en `sucio` el arbol sucio cuenta igual.
        casos: List[Tuple[str, Optional[int], Optional[int], str]] = [
            (limpio, 0, 0, "limpio"),
            (atrasado, 1, 1, "sin empujar y sin fusionar"),
            (ramificada, 0, 1, "sin fusionar"),
            (roto, 0, 0, "sin medir (árbol)"),
            (suelto, None, None, "sin medir (viaje/fusión)"),
            (sucio, None, None, "sin medir (viaje/fusión) y sucio"),
            (ajeno, None, None, "sin medir"),
        ]
        for ruta, sin_empujar, sin_fusionar, veredicto in casos:
            estado = medir(ruta)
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

        # Ningun codigo agregado puede decir 0 si algo no se pudo leer, y ninguno
        # puede devolver 3 —«no se midio»— tapando trabajo que si se midio.
        esperados = [
            (codigo([medir(limpio)]), 0, "limpio y en el tronco"),
            (codigo([medir(atrasado)]), 1, "un commit sin empujar"),
            (codigo([medir(ramificada)]), 1, "una rama empujada y sin fusionar"),
            (codigo([medir(limpio), medir(ajeno)]), 2, "una ruta que no es repositorio"),
            (codigo([medir(limpio), medir(suelto)]), 3, "una rama sin upstream"),
            (codigo([medir(limpio), medir(sucio)]), 1,
             "trabajo confirmado junto a una frontera sin medir"),
            (codigo([]), 2, "sin rutas"),
        ]
        for obtenido, esperado, caso in esperados:
            if obtenido != esperado:
                print("SELF-TEST FALLA | %s dio %d y se esperaba %d"
                      % (caso, obtenido, esperado))
                fallos += 1

    if fallos:
        print("SELF-TEST | %d fallo(s)" % fallos)
        return 1
    print("SELF-TEST | %d estados, %d codigos agregados | OK" % (len(casos), len(esperados)))
    return 0


def main(argumentos: List[str]) -> int:
    if argumentos == ["--self-test"]:
        return self_test()
    if not argumentos or any(argumento.startswith("-") for argumento in argumentos):
        print("uso: estado_de_repos.py <ruta> [<ruta> ...] | --self-test", file=sys.stderr)
        return 2

    estados = [medir(ruta) for ruta in argumentos]
    for estado in estados:
        print(linea(estado))
    fronteras = ("sucio", "sin_empujar", "sin_fusionar")
    locales = sum(1 for estado in estados
                  if estado["estado"] != NO_MEDIDO
                  and any(estado[frontera] for frontera in fronteras))
    sin_medir = sum(1 for estado in estados
                    if estado["estado"] == NO_MEDIDO
                    or any(estado[frontera] is None for frontera in fronteras))
    print("total | %d repositorios | %d con trabajo local | %d sin medir | %s" % (
        len(estados), locales, sin_medir,
        "limpio" if not locales and not sin_medir else "pendiente"))
    return codigo(estados)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
