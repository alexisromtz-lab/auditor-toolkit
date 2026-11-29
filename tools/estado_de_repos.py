#!/usr/bin/env python3
"""estado_de_repos — ¿cuánto trabajo existe sólo en esta máquina?

El trabajo de un repositorio se parte en tres conjuntos **disjuntos**: lo que ya
viajó al remoto, los commits que viven sólo en el disco y los cambios que todavía
no son commit. Un panel que sume mal esos tres conjuntos, o que imprima `0`
cuando no pudo mirar, no informa: tranquiliza. Y el olvido típico —«creía que
esto estaba empujado»— no se detecta leyendo un `git log` de una rama: se detecta
comparando HEAD con su upstream.

Este instrumento imprime **una línea por repositorio** y no escribe nada:

    <nombre> | HEAD <12 hex> | rama <nombre> | sucio <n> | sin_empujar <n|NO_MEDIDO> | <veredicto>

`sin_empujar` cuenta `@{u}..HEAD`: los commits que el remoto no tiene. Una rama
sin upstream declarado **no** vale `0` —no se midió— y se imprime `NO_MEDIDO`.

Contrato de códigos, en este orden de precedencia:

    RC 0 = todos los repositorios medidos, limpios y empujados
    RC 1 = alguno tiene trabajo que existe sólo en esta máquina (sucio, sin empujar o ambos)
    RC 2 = no se pidió ninguna ruta, o alguna no es un repositorio git (NO_MEDIDO)
    RC 3 = alguna rama no declara upstream: no se puede medir si viajó

El `3` no es un matiz: una rama sin upstream es la que más se parece a «ya lo
subí», y devolver `0` ahí sería el falso verde en la dirección peligrosa. Vale
más que el `1` porque un árbol limpio sin upstream es indistinguible de uno
empujado.

Límite declarado: mide la diferencia entre el disco y **el upstream configurado**,
no entre el disco y el remoto real. Una rama cuyo upstream apunte a una rama
vacía, o un remoto que ya no exista, dan un número que este instrumento no puede
distinguir de uno honesto. Tampoco compara contra `main`: una rama empujada que
nunca se fusionó se informa como `limpio`, porque para este instrumento lo que
está fuera de discusión es el viaje, no la integración.

Segundo límite: cuenta rutas de `git status --porcelain`, no su tamaño. Diez
archivos de un byte y diez de un megabyte cuentan igual.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

NO_MEDIDO = "NO_MEDIDO"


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


def _veredicto(sucio: int, sin_empujar: Optional[int]) -> str:
    partes = []
    if sin_empujar is None:
        partes.append("sin medir")
    elif sin_empujar:
        partes.append("sin empujar")
    if sucio:
        partes.append("sucio")
    return " y ".join(partes) if partes else "limpio"


def medir(ruta: str) -> Dict[str, object]:
    """El estado de un repositorio, sin escribir y sin red."""

    nombre = os.path.basename(os.path.abspath(ruta)) or ruta
    absoluta = os.path.abspath(ruta)
    if _git(absoluta, "rev-parse", "--git-dir") is None:
        # `sucio` sale None y no 0: no haberlo mirado no es haberlo hallado limpio.
        return {"nombre": nombre, "estado": NO_MEDIDO, "sucio": None, "sin_empujar": None,
                "veredicto": "sin medir"}

    head = _git(absoluta, "rev-parse", "--short=12", "--verify", "-q", "HEAD") or "sin_commit"
    rama = _git(absoluta, "rev-parse", "--abbrev-ref", "HEAD") or NO_MEDIDO
    if rama == "HEAD":
        rama = "(desprendida)"

    porcelana = _git(absoluta, "status", "--porcelain", "--untracked-files=normal")
    sucio = len(porcelana.splitlines()) if porcelana is not None else 0

    sin_empujar: Optional[int]
    if _git(absoluta, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}") is None:
        sin_empujar = None
    else:
        cuenta = _git(absoluta, "rev-list", "--count", "@{u}..HEAD")
        sin_empujar = int(cuenta) if cuenta is not None and cuenta.isdigit() else None

    return {
        "nombre": nombre,
        "estado": "medido",
        "head": head,
        "rama": rama,
        "sucio": sucio,
        "sin_empujar": sin_empujar,
        "veredicto": _veredicto(sucio, sin_empujar),
    }


def linea(estado: Dict[str, object]) -> str:
    if estado["estado"] == NO_MEDIDO:
        return "%s | no es un repositorio git | %s" % (estado["nombre"], NO_MEDIDO)
    sin_empujar = estado["sin_empujar"]
    sucio = estado["sucio"]
    return "%s | HEAD %s | rama %s | sucio %s | sin_empujar %s | %s" % (
        estado["nombre"],
        estado["head"],
        estado["rama"],
        NO_MEDIDO if sucio is None else sucio,
        NO_MEDIDO if sin_empujar is None else sin_empujar,
        estado["veredicto"],
    )


def codigo(estados: List[Dict[str, object]]) -> int:
    """0 limpio · 1 trabajo local · 2 ruta sin medir · 3 rama sin upstream.

    Ninguna rama degrada a `0`: los dos estados que no se pueden leer —no es un
    repositorio, no tiene upstream— se devuelven como código propio.
    """

    if not estados:
        return 2
    if any(estado["estado"] == NO_MEDIDO for estado in estados):
        return 2
    if any(estado["sin_empujar"] is None for estado in estados):
        return 3
    if any(estado["sucio"] or estado["sin_empujar"] for estado in estados):
        return 1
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
    """Los cuatro estados y su código, sobre repositorios de verdad en un temporal."""

    fallos = 0
    with tempfile.TemporaryDirectory() as raiz:
        origen = os.path.join(raiz, "origen.git")
        limpio = os.path.join(raiz, "limpio")
        atrasado = os.path.join(raiz, "atrasado")
        suelto = os.path.join(raiz, "suelto")
        ajeno = os.path.join(raiz, "ajeno")
        os.makedirs(ajeno)

        subprocess.run(["git", "init", "-q", "--bare", origen], check=True)
        subprocess.run(["git", "init", "-q", limpio], check=True)
        _escribir(limpio, "uno.txt", "primero\n")
        subprocess.run(["git", "-C", limpio, "add", "-A"], check=True)
        _commit(limpio, "primero")
        subprocess.run(["git", "-C", limpio, "remote", "add", "origin", origen], check=True)
        subprocess.run(["git", "-C", limpio, "push", "-q", "-u", "origin", "HEAD"], check=True)

        subprocess.run(["git", "clone", "-q", origen, atrasado], check=True)
        _escribir(atrasado, "nuevo.txt", "sin empujar\n")
        subprocess.run(["git", "-C", atrasado, "add", "-A"], check=True)
        _commit(atrasado, "sin empujar")

        subprocess.run(["git", "init", "-q", suelto], check=True)
        _escribir(suelto, "uno.txt", "primero\n")
        subprocess.run(["git", "-C", suelto, "add", "-A"], check=True)
        _commit(suelto, "primero")
        _escribir(suelto, "borrador.txt", "sucio\n")

        # (ruta, sin_empujar esperado, veredicto esperado). `suelto` no tiene
        # upstream: su `sin_empujar` es NO_MEDIDO y aun asi el arbol sucio cuenta.
        casos: List[Tuple[str, Optional[int], str]] = [
            (limpio, 0, "limpio"),
            (atrasado, 1, "sin empujar"),
            (suelto, None, "sin medir y sucio"),
            (ajeno, None, "sin medir"),
        ]
        for ruta, sin_empujar, veredicto in casos:
            estado = medir(ruta)
            if estado["sin_empujar"] != sin_empujar:
                print("SELF-TEST FALLA | %s dio sin_empujar=%r y se esperaba %r"
                      % (estado["nombre"], estado["sin_empujar"], sin_empujar))
                fallos += 1
            if estado["veredicto"] != veredicto:
                print("SELF-TEST FALLA | %s dio veredicto %r y se esperaba %r"
                      % (estado["nombre"], estado["veredicto"], veredicto))
                fallos += 1

        # Ningun codigo agregado puede decir 0 si algo no se pudo leer.
        esperados = [
            (codigo([medir(limpio)]), 0, "limpio y empujado"),
            (codigo([medir(atrasado)]), 1, "un commit sin empujar"),
            (codigo([medir(limpio), medir(ajeno)]), 2, "una ruta que no es repositorio"),
            (codigo([medir(limpio), medir(suelto)]), 3, "una rama sin upstream"),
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
    print("SELF-TEST | 4 estados, 4 codigos agregados | OK")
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
    locales = sum(1 for estado in estados
                  if estado["estado"] != NO_MEDIDO
                  and (estado["sucio"] or estado["sin_empujar"]))
    sin_medir = sum(1 for estado in estados
                    if estado["estado"] == NO_MEDIDO or estado["sin_empujar"] is None)
    print("total | %d repositorios | %d con trabajo local | %d sin medir | %s" % (
        len(estados), locales, sin_medir,
        "limpio" if not locales and not sin_medir else "pendiente"))
    return codigo(estados)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
