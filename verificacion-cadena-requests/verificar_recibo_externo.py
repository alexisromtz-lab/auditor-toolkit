"""examples/verificar_recibo_externo.py — un tercero que no llama al generador.

Uso:

    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json \\
        --manifiesto SHA256SUMS --ausente "cita-09:00-sillon1"
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json \\
        --ausente-prefijo node_modules/               # ¿cuelga algo del prefijo?
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json --demo
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json \\
        --regla regla-A-B.txt --regla regla-B-C.txt      # un --regla por tramo, en orden
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json --exigir-regla
    python3 -B examples/verificar_recibo_externo.py --recibo recibo.json \\
        --clave R.pub --firma R.firma                    # autoria del recibo
    python3 -B examples/verificar_recibo_externo.py \\
        --cadena R1.json,R2.json,R3.json                  # ¿enlazan las entregas?
    python3 -B examples/verificar_recibo_externo.py \\
        --cadena R1.json,R2.json --clave R1.pub,R2.pub \\
        --firma R1.firma,R2.firma \\
        --rotacion rot1.json                              # ¿declara k1 el relevo a k2?

El bloque `alcance` del recibo no necesita bandera: si viaja, se contesta entero.

QUE PRUEBA. Que un recibo se pueda cerrar **sin ejecutar el codigo que lo
produjo**. El verificador no importa `protocol`: reescribe por su cuenta el
formato canonico, el digest de pagina, la tabla de degradacion y la busqueda de
vecinos. Si los dos coinciden es porque el formato esta escrito y no porque los
dos llamen a la misma funcion; si divergen, el desacuerdo es el hallazgo.

LA REGLA, Y POR QUE BASTA CON UN DIGEST POR TRAMO. Una cadena de paginas
inventadas pero coherentes consigo mismas —cada tramo declara el digest de sus
propias filas, la frontera cierra porque el falsificador reusa la misma pagina en
el nodo comun— cierra hoy con RC 0 sin probar nada del mundo: prueba que el que
la escribio sabe multiplicar por si mismo. `sha256_entrada` **no** se anade como
campo aparte: la entrada de `B` ya se recalcula de las filas de `B` y se compara
con la salida de `A` (la frontera), de modo que un campo `sha256_entrada` seria
una copia *declarada* de una cantidad *recalculada*: la version debil de lo que
ya se mide. Lo que falta es la **regla**: el digest del artefacto que dice que
transformacion convierte `A` en `B`, declarado fuera del testigo de `B`. Un
`sha256_regla` sin el artefacto delante es otro numero que se cree a si mismo,
asi que el tercero lo coteja contra el archivo que le pasan con `--regla`
(uno por tramo, en orden). Un recibo `recibo-de-composicion/2` exige esa regla
por construccion; `--exigir-regla` se la exige tambien a un `/1`.

QUE RECIBE. Solo el JSON del recibo (que lleva sus paginas dentro) y, si se le
da, el manifiesto publicado, los artefactos de regla y —para medir autoria— una
clave publica y una firma. Nada mas: ni el arbol, ni el generador, ni la maquina
donde se produjo.

LA FIRMA, Y QUE ANADE. Una regla ata el tramo a un artefacto; no dice **quien**
emitio el recibo, y una cadena autentica de bytes puede presentarla cualquiera.
Con `--clave` y `--firma` el tercero coteja una firma Ed25519 —implementada
aqui, bajo la misma prohibicion de importar el generador— sobre el dominio y el
canon del recibo entero. El canon cubre hasta las llaves que este verificador no
conoce: anadir un campo al JSON invalida la firma aunque ninguna otra
comprobacion lo note. Solo se firma un `/2`: un `/1` no ata sus tramos y su
firma solo autenticaria a quien lo fabrico, asi que se acusa (`FIRMA_NO_FIRMABLE`)
en vez de cotejarse.

LA PREGUNTA NEGATIVA, Y POR QUE DECIDE EL CODIGO. `--ausente RUTA` y
`--ausente-prefijo P` no son informes: son la pregunta que un comprador hace
primero ("¿viaja `.env`? ¿cuelga algo de `node_modules/`?"). La respuesta
`presente` no es una alteracion del recibo —es la respuesta contraria a la que
se pidio— y por eso devuelve RC 1: si saliera en cero, la compuerta de exclusion
cerraria justo cuando la ruta viaja, que es el unico caso que importa. Medido el
2026-11-25: antes de esta version el bloque imprimia `presente` y el acto cerraba
con RC 0 (falso verde en la direccion peligrosa). `no_medida` —pagina con filas
redactadas, o recibo sin pagina final— devuelve RC 3: no poder medir no es haber
refutado, y confundirlos gasta el mismo numero para dos estados distintos.

EL PREFIJO NO ES UN PREFIJO DE CADENA CUALQUIERA. La pagina esta ordenada por
bytes, asi que la respuesta se decide con **una** fila: sea `v` la primera fila
que no baja de `P`; nada cuelga de `P` sii `v` no empieza por `P` (toda fila `r`
con prefijo `P` cumple `P < r`, y si `v` discrepa de `P` en la primera posicion
con `v[k] > P[k]`, toda `r` asi es `< v`). La cota publicada `anterior < P <
siguiente` es la misma que usa la ruta suelta, solo que el vecino se prueba por
prefijo y no por hueco. `node_modules/` y `node_modules` son dos preguntas
distintas y ambas se publican tal como se hicieron: con barra final la entrada
`node_modules` no cuelga; sin barra, el prefijo es de bytes y `node_modules.bak`
si cuelga.

EL ALCANCE VIAJA DENTRO, Y POR ESO NO SE PUEDE OLVIDAR. Una pregunta pasada por
CLI vive en la linea de ordenes de quien la escribe: si el cliente no la pasa, el
verde no dice «no hay nada excluido», dice «nadie pregunto». Por eso el emisor
escribe un bloque `alcance` **dentro** de la carga firmada cuando recibe
`--excluir-ruta` o `--excluir-prefijo`, y este verificador lo contesta entero —todas las
preguntas declaradas, en el mismo acto, sobre la pagina final— sin que haya que
repetirlas. Lo que autentica el alcance no es un digest del alcance (un numero
derivado de la lista nunca puede contradecirla: seria otro numero que se cree a
si mismo) sino la firma Ed25519 sobre el canon entero, que ya cubre hasta las
llaves que este verificador no conoce: quitar o alterar el bloque rompe la firma.
Las listas se leen como **conjunto** —se deduplican y se ordenan por bytes antes
de contestar— porque el recibo se firma sobre el conjunto y no sobre el orden en
que se tecleo: dos invocaciones con los mismos elementos producen los mismos
bytes y la misma firma. Un recibo `/2` anterior a este bloque no lo declara y
cierra igual: no se le exige al pasado lo que no prometio. Una llave ajena dentro
de `alcance` no se ignora, se acusa (`EntradaInvalida`): una marca declarada que
nadie mide es una afirmacion sin lector.

EL MOTIVO NO SE MIDE: SE ATRIBUYE. Si el bloque trae `motivos`, la declaracion es
**total**: cada exclusion con su texto y ningun texto sin exclusion. Una
exclusion anonima es un agujero que nadie reclama y un motivo huerfano es una
justificacion sin sujeto; las dos se acusan con `EntradaInvalida` en vez de
ignorarse, porque el recibo que las trae no es mas debil que uno sin motivos:
pretende una revision que no hizo. Lo que la firma garantiza de cada texto es
solo la atribucion —quien lo escribio no puede negarlo despues—, no que sea
cierto, y este acto no imprime ninguna linea que sugiera lo contrario. Si el
bloque no trae `motivos` y hay exclusiones, se publica `motivos no declarados`:
lo que el recibo calla tambien se lee.

EL VEREDICTO ES MONOTONO, TAMBIEN CON UN SOLO TRAMO. La etiqueta que se publica
no es la que el recibo declara: es la que la medicion sostiene. Un tramo cuyo
digest recalculado no cuadra no puede seguir imprimiendose `intacta` —el recibo
diria verde y el acto diria `REFUTA`, dos lineas del mismo informe contradiciendose—
asi que se degrada a `divergente` y el agregado se toma sobre los degradados, no
sobre los declarados. Medido el 2026-11-26: con un solo tramo no hay frontera
interior que arrastre el estado, de modo que un recibo de un tramo con un byte
tocado imprimia `veredicto | intacta` y `sostiene si` junto a `firma | REFUTA`.
Un recibo intacto sigue imprimiendo exactamente lo mismo que antes.

LA CADENA DE ENTREGAS. `--cadena R1,R2,...` contesta una pregunta que ningun
recibo suelto puede contestar: si el ultimo nodo de cada eslabon y el primero del
siguiente son **el mismo nodo con los mismos bytes**. Cada eslabon se verifica
entero por separado —su regla, su firma, sus testigos, su alcance— y el enlace se
mide con los digests **recalculados** de las dos paginas, nunca con los declarados:
comparar lo declarado seria comparar dos afirmaciones que el falsificador escribe
en los dos archivos. Un enlace con las dos paginas presentes y digests distintos
es `ROTA` (RC 1); un enlace donde falta una pagina es `sin medir` (RC 3); dos
eslabones que no nombran el mismo nodo se publican `NO ENLAZA` y tambien devuelven
RC 1 —`componer()` se niega a construirlo, el auditor si puede juzgarlo, y lo que
juzga es que la cadena no enlaza—. La cadena no re-mide tramos ni hereda
veredictos: un eslabon intacto no absuelve al anterior.

Con `--clave` y `--firma` la cadena publica ademas `autoria | k claves en m
eslabones`: cuenta **identidades criptograficas**, no firmas validas. Dos
eslabones firmados con la misma clave son dos actos de una sola mano, y la linea
lo dice aunque el veredicto no cambie —una bitacora de un unico auditor es
valida—. Y dos claves distintas no prueban dos partes: prueban dos identidades,
que es otra cosa y se declara aparte.

LA ROTACION, Y QUE ANADE A LA CARDINALIDAD. `--rotacion rot1.json[,-]` —uno por
enlace, o `-` donde el enlace no declare relevo— trae un certificado firmado por
la clave que **empezaba** el eslabon, que nombra a su relevo y ata la frontera de
ese enlace: `rotacion | declarada | d75a980182b1 -> 3d4017c3e843 | nodo ... |
frontera ... | fecha ...`. La diferencia con `autoria |` es de que se habla: la
cardinalidad dice cuantas identidades hay; la rotacion dice que la que se va
**declara** quien la releva, y lo declara sobre esta cadena concreta. Sin atar la
frontera, un certificado se mudaria a otra cadena; sin exigir la firma de la clave
saliente, una clave se coronaria a si misma (`REFUTA` con ese motivo exacto). La
rotacion es opcional: sin `--rotacion` el informe es byte a byte el de antes, y
el certificado no anade ni una linea.

La fecha la declara el firmante y se publica **como declarada**: el recibo no
trae reloj, asi que no hay orden temporal que cotejar contra los eslabones. Un
relevo anterior a la entrega que dice relevar no se puede detectar aqui, y
tampoco que las dos claves esten en manos distintas: la rotacion acredita la
declaracion de quien se va, no la propiedad de la clave que llega. Las dos cosas
se publican en `limite |`.

La frontera es **nombre y bytes**, y eso acota el punto ciego de forma exacta: un
salto omitido que cambiara un solo byte no se puede disfrazar de enlace continuo
—renombrar el nodo lo deja en `ROTA`, porque los digests recalculados de las dos
paginas discrepan—. Y un salto omitido cuyo nodo no cambio ningun byte sigue
enlazando mal mientras los dos nombres discrepen (`NO ENLAZA`). La cadena es
ciega unicamente cuando coinciden las dos cosas: la misma pagina **y** el nombre
que el emisor escribio. Ahi no queda distincion que medir: dos nodos con la misma
pagina y el mismo nombre son, para los bytes, el mismo nodo, y el nombre solo lo
pone el emisor.

QUE QUEDA FUERA, y se publica. Comprueba que las paginas encadenadas son las
mismas de punta a punta; **no comprueba que el nodo intermedio hiciera su
trabajo**. Un recibo certifica continuidad de bytes, no correccion de la
transformacion: quien transformo pudo aplicar el cambio equivocado y firmarlo.
La pregunta de prefijo no tiene todavia variante Merkle: se responde sobre la
pagina final del recibo, no sobre un arbol de recibos. Y una cadena mide lo que
los bytes dicen del orden, no que las entregas ocurrieran: el emisor que nombra
los nodos como le conviene produce una cadena coherente de entregas que quizas
nunca existieron —para eso esta la firma de cada eslabon, que ata autorias, no
hechos.

EL SOBRE. Un manifiesto de tercero puede venir firmado en claro (`BEGIN PGP
SIGNED MESSAGE`), en cuyo caso el archivo y el objeto son **dos** cosas: el
digest del archivo no es el de la carga. Se desenvuelve aqui, reimplementando
RFC 4880 §7.1 (linea que empieza por `-` viene escapada como `- `), y se
publican los dos digests. Medido el 2026-11-25: sin desenvolver, el
`InRelease` de Debian se leia bien **por casualidad** —la cabecera del sobre
caia en el mismo cubo que los comentarios— y el verificador no podia decir que
parte del archivo habia medido.

Codigo de salida:

- `0` la prueba cierra.
- `1` algo fue alterado (digest, frontera, vecinos, veredicto publicado, firma
  que no coteja, o un `/1` presentado como firmado), o la pregunta negativa
  recibio la respuesta contraria (`--ausente R` que resulta presente,
  `--ausente-prefijo P` del que cuelga alguna fila, o una exclusion declarada
  dentro del recibo que la pagina final no respeta): la exclusion no se sostiene.
  En `--cadena`, o un eslabon devuelve `1`, o un enlace sale `ROTA`/`NO ENLAZA`.
- `2` la entrada no se puede leer (JSON roto, pagina desordenada, falta un
  campo obligatorio, firma o clave mal formadas, alcance con llaves que nadie
  mide, un bloque `motivos` que deja una exclusion anonima o justifica lo que
  no se excluyo, una bandera que este verificador no mide —se nombra, no se
  ignora—, o una cadena con menos de dos eslabones o con un numero de
  reglas, claves, firmas o relevos que no cuadra con sus tramos).
- `3` no se pudo medir la pregunta negativa (pagina con filas redactadas, o
  recibo sin pagina final). No es lo mismo que refutar: se declara. En
  `--cadena`, tambien un enlace al que le falta una de las dos paginas.
"""

from __future__ import annotations

import hashlib as _hashlib
import json as _json
import re as _re
import sys as _sys
import unicodedata as _unicodedata
from typing import Dict, List, Optional, Sequence, Tuple

#: Se reescribe, no se importa. Es la unica forma de que la comparacion mida
#: algo: dos modulos que importan la misma constante siempre coinciden.
FORMATO_CANONICO = "%s  %s\n"

#: El dominio y la version que el generador firma, reescritos aqui por la misma
#: razon que `FORMATO_CANONICO`: la firma coteja si los dos lados dicen lo mismo.
DOMINIO_FIRMA = b"recibo-de-composicion/2\n"
FORMATO_FIRMABLE = "recibo-de-composicion/2"

#: La rotacion se firma en su propio dominio. Sin el, una firma de recibo
#: presentada como rotacion —o una rotacion presentada como recibo— cotejaria,
#: y dos actos distintos quedarian intercambiables: el tercero no podria saber
#: cual de los dos le estan ensenando.
DOMINIO_ROTACION = b"rotacion-de-clave/1\n"
FORMATO_ROTACION = "rotacion-de-clave/1"

#: El orden declarado en `UBICACION.md` §4, de mejor a peor, con `frontera_rota`
#: encima porque un empalme roto invalida la cadena entera y no un tramo.
RANGO: Tuple[str, ...] = (
    "intacta",
    "reubicada",
    "no_medida",
    "intercambiada",
    "suplantada",
    "divergente",
    "frontera_rota",
)

SOSTIENEN: Tuple[str, ...] = ("intacta", "reubicada")

#: Las banderas que este verificador **mide**, y cuantas palabras consume cada
#: una. La tabla es la que hace de puerta: una bandera fuera de ella no se
#: ignora, se nombra. Un verificador que descarta en silencio lo que no entiende
#: contesta verde a una pregunta que el tercero creia estar haciendo.
BANDERAS: Dict[str, int] = {
    "--demo": 0,
    "--recibo": 1,
    "--cadena": 1,
    "--manifiesto": 1,
    "--ausente": 1,
    "--ausente-prefijo": 1,
    "--portador": 1,
    "--nombre": 1,
    "--regla": 1,
    "--exigir-regla": 0,
    "--clave": 1,
    "--firma": 1,
    "--rotacion": 1,
    "-h": 0,
    "--help": 0,
}


class EntradaInvalida(Exception):
    """Un fallo de la entrada, no del recibo. Sale con 2."""


def banderas_ajenas(argumentos: Sequence[str]) -> List[str]:
    """Las banderas que el verificador no lee, en el orden en que llegan.

    QUE MIDE. Que la linea de comandos no traiga preguntas que se van a tirar.
    El defecto que cierra se midio el 2026-11-28: `--manifiesto` tecleado como
    `--manifesto` no daba error —el nombre no estaba en ninguna tabla, asi que
    nadie lo buscaba— y el verificador publicaba `-> cierra` sobre un recibo
    cuyo manifiesto **nunca abrio**. Un falso verde no necesita que el
    verificador se equivoque: le basta con que la bandera se pierda.

    LO QUE NO MIDE. Que la bandera signifique lo que el tercero cree: `--nombre`
    con otro recibo sigue siendo una pregunta legitima. Solo mide que exista.
    """

    ajenas: List[str] = []
    posicion = 0
    while posicion < len(argumentos):
        token = argumentos[posicion]
        if token.startswith("-") and token != "-":
            if token not in BANDERAS:
                ajenas.append(token)
                posicion += 1
                continue
            posicion += 1 + BANDERAS[token]
            continue
        posicion += 1
    return ajenas


def _rango(veredicto: str) -> int:
    if veredicto not in RANGO:
        raise EntradaInvalida("veredicto desconocido: %r" % (veredicto,))
    return RANGO.index(veredicto)


def _cuenta(cantidad: int, uno: str, varios: str) -> str:
    """El numero con su sustantivo: `1 clave`, `2 eslabones`."""

    return "%d %s" % (cantidad, uno if cantidad == 1 else varios)


def _filas(crudas: object, donde: str) -> List[Tuple[str, str, str]]:
    """`(ruta, digest, motivo)` en el orden en que vienen escritas."""

    if not crudas:
        return []
    if not isinstance(crudas, list):
        raise EntradaInvalida("la pagina de %s no es una lista" % donde)
    salida = []
    for cruda in crudas:
        if not isinstance(cruda, dict) or "ruta" not in cruda or "digest" not in cruda:
            raise EntradaInvalida("fila sin ruta o sin digest en %s" % donde)
        digest = str(cruda["digest"])
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise EntradaInvalida("digest no hexadecimal de 64 en %s: %r" % (donde, digest))
        salida.append((str(cruda["ruta"]), digest, str(cruda.get("motivo", ""))))
    return salida


def _digest_de_pagina(filas: Sequence[Tuple[str, str, str]], donde: str) -> str:
    """Recalcula el digest **en el orden recibido**, y exige que sea el canonico.

    Ordenar aqui seria comprobar otra cosa: el digest autentica una secuencia, y
    una secuencia que se puede reordenar sin cambiar el digest no autentica el
    orden, que es justo lo que la prueba de ausencia usa.
    """

    for previa, actual in zip(filas, filas[1:]):
        if not previa[0].encode("utf-8") < actual[0].encode("utf-8"):
            raise EntradaInvalida(
                "pagina de %s fuera del orden canonico: %r antes de %r"
                % (donde, previa[0], actual[0])
            )
    texto = "".join(FORMATO_CANONICO % (digest, ruta) for ruta, digest, _ in filas)
    return _hashlib.sha256(texto.encode("utf-8")).hexdigest()


#: Las cuatro gramaticas, reescritas aqui desde su descripcion y no importadas:
#: dos modulos que importan el mismo patron siempre coinciden, y la coincidencia
#: seria entonces una tautologia. Son disjuntas por la columna donde exigen el
#: separador —`coreutils` en la 65 sin espacio delante, `deb822` con un espacio
#: delante, `bsd` con parentesis y `suelto` con la linea entera.
GRAMATICAS: Tuple[str, ...] = ("coreutils", "bsd", "deb822", "suelto")
_RE_GRAMATICA = {
    "coreutils": _re.compile(r"^([0-9a-f]{64}) [ *](\S.*)$"),
    "bsd": _re.compile(r"^SHA256 \((.+)\) = ([0-9a-f]{64})$"),
    "deb822": _re.compile(r"^ ([0-9a-f]{64}) +([0-9]+) (\S.*)$"),
    "suelto": _re.compile(r"^([0-9a-f]{64})$"),
}
_RE_SECCION = _re.compile(r"^[A-Za-z][A-Za-z0-9]*:[ \t]*$")
_RE_CAMPO = _re.compile(r"^[A-Za-z][A-Za-z0-9-]*: \S.*$")
_SUFIJOS_SUELTOS: Tuple[str, ...] = (".sha256", ".sha256sum", ".sum", ".txt")

_INICIO_CLARO = "-----BEGIN PGP SIGNED MESSAGE-----"
_INICIO_FIRMA = "-----BEGIN PGP SIGNATURE-----"
_FIN_FIRMA = "-----END PGP SIGNATURE-----"


def _desenvolver(texto: str) -> Tuple[str, str, int, int]:
    """`(topologia, carga, bytes de firma, escapadas)`; independiente del generador.

    Tres topologias, medidas sobre el mismo autor publicando el mismo contenido:
    `sin_sobre` (nada que desenvolver), `firmado_en_claro` (el objeto va dentro)
    y `firma_pegada` (el objeto esta en otro archivo y **su nombre no viaja**).

    La carga conserva su salto final: en el armadura ese salto es el separador
    de la linea `-----BEGIN PGP SIGNATURE-----`, y perderlo cambia el digest del
    objeto por un byte (medido: 149 265 contra 149 266 en el `InRelease` de Debian).
    """

    lineas = texto.split("\n")
    peladas = [l.rstrip() for l in lineas]
    claros = [i for i, l in enumerate(peladas) if l == _INICIO_CLARO]
    firmas = [i for i, l in enumerate(peladas) if l == _INICIO_FIRMA]
    if not claros and not firmas:
        return "sin_sobre", texto, 0, 0
    if not claros:
        bloque = _sin_cola(lineas[firmas[0] :])
        return "firma_pegada", "", len("\n".join(bloque).encode()), 0
    cuerpo = lineas[claros[0] + 1 :]
    # La cabecera del mensaje en claro son lineas `Clave: valor` hasta la primera en blanco.
    while cuerpo and cuerpo[0].strip() and _RE_CAMPO.match(cuerpo[0].strip()):
        cuerpo = cuerpo[1:]
    if cuerpo and not cuerpo[0].strip():
        cuerpo = cuerpo[1:]
    corte = next(
        (i for i, l in enumerate(cuerpo) if l.strip() in (_INICIO_FIRMA, _FIN_FIRMA)), len(cuerpo)
    )
    escapadas = 0
    carga = []
    for linea in cuerpo[:corte]:
        if linea.startswith("- "):
            escapadas += 1
            carga.append(linea[2:])
        elif linea.startswith("-"):
            escapadas += 1
            carga.append(linea[1:])
        else:
            carga.append(linea.rstrip())
    cuerpo_carga = "\n".join(carga)
    if cuerpo_carga and not cuerpo_carga.endswith("\n"):
        cuerpo_carga += "\n"
    bloque = _sin_cola(cuerpo[corte:])
    return "firmado_en_claro", cuerpo_carga, len("\n".join(bloque).encode()), escapadas


def _sin_cola(lineas: Sequence[str]) -> List[str]:
    """El bloque de firma sin las lineas vacias que lo siguen: `BEGIN`..`END`."""

    bloque = list(lineas)
    while bloque and not bloque[-1].strip():
        bloque.pop()
    return bloque


def _pares(
    portador: str, texto: str, nombre: Optional[str]
) -> Optional[Tuple[List[Tuple[str, str, str]], int]]:
    """Las filas y cuantas lineas quedaron fuera de la gramatica, o `None`.

    `ignoradas` no es un adorno: un manifiesto del que se ignora la mitad no se
    ha leido, se ha supuesto, y el numero que lo acompania es lo que permite al
    tercero ver que se supuso.
    """

    filas: List[Tuple[str, str, str]] = []
    ignoradas = 0
    seccion: Optional[str] = None
    for cruda in texto.split("\n"):
        linea = cruda[:-1] if cruda.endswith("\r") else cruda
        pelada = linea.strip()
        if not pelada:
            continue
        if pelada.startswith("-----BEGIN PGP SIGNATURE"):
            # El sobre de firma no es manifiesto: no se verifica, y se dice.
            ignoradas += 1
            break
        if pelada.startswith("#") or pelada.startswith("-----") or pelada.startswith("Hash:"):
            ignoradas += 1
            continue
        if _RE_SECCION.match(pelada):
            seccion = pelada
            ignoradas += 1
            continue
        if _RE_CAMPO.match(pelada):
            # Campo del preambulo deb822 (`Origin: Debian`): no es fila.
            ignoradas += 1
            continue
        hallado = _RE_GRAMATICA[portador].match(linea)
        if portador == "deb822":
            if seccion not in (None, "SHA256:"):
                # Fila de otro algoritmo: no es de esta gramatica, y se cuenta.
                ignoradas += 1
                continue
            if not hallado:
                return None
            digest, _, ruta = hallado.groups()
        elif portador == "coreutils":
            if not hallado:
                return None
            digest, ruta = hallado.groups()
        elif portador == "bsd":
            if not hallado:
                return None
            ruta, digest = hallado.groups()
        else:
            if not hallado:
                return None
            if not nombre:
                return None
            digest = hallado.group(1)
            ruta = nombre
            for sufijo in _SUFIJOS_SUELTOS:
                if ruta.endswith(sufijo):
                    ruta = ruta[: -len(sufijo)]
                    break
        filas.append((ruta, digest, ""))
    if not filas:
        return None
    return filas, ignoradas


def _leer_manifiesto(
    texto: str, declarado: str, nombre: Optional[str]
) -> Tuple[List[Tuple[str, str, str]], str, int]:
    """El portador declarado, o el unico que lo explica. Dos lecturas no se eligen."""

    if declarado not in ("auto",) + GRAMATICAS:
        raise EntradaInvalida("portador no declarado: %r" % (declarado,))
    if declarado == "suelto" and not nombre:
        raise EntradaInvalida("el portador suelto no escribe el nombre de la ruta: pase --nombre")
    if declarado != "auto":
        leido = _pares(declarado, texto, nombre)
        if leido is None:
            raise EntradaInvalida("el manifiesto no es %s" % (declarado,))
        return leido[0], declarado, leido[1]
    lecturas = {}
    for uno in GRAMATICAS:
        leido = _pares(uno, texto, nombre)
        if leido is not None:
            lecturas[uno] = leido
    if not lecturas:
        raise EntradaInvalida("ninguna de las cuatro gramaticas explica el manifiesto")
    if len(lecturas) > 1:
        raise EntradaInvalida(
            "el manifiesto abre %d lecturas (%s): declare --portador"
            % (len(lecturas), ", ".join(sorted(lecturas)))
        )
    unico = next(iter(lecturas))
    return lecturas[unico][0], unico, lecturas[unico][1]


def _vecinos(filas: Sequence[Tuple[str, str, str]], consulta: str) -> Dict[str, object]:
    """La consulta negativa, resuelta sin creerse nada del testigo declarado."""

    claves = [ruta.encode("utf-8") for ruta, _, _ in filas]
    objetivo = consulta.encode("utf-8")
    anterior: Optional[str] = None
    siguiente: Optional[str] = None
    posicion = 0
    for indice, clave in enumerate(claves):
        if clave == objetivo:
            return {"estado": "presente", "posicion": indice}
        if clave < objetivo:
            anterior = filas[indice][0]
            posicion = indice
        elif siguiente is None:
            siguiente = filas[indice][0]
    opacas = [ruta for ruta, _, motivo in filas if motivo]
    if opacas:
        return {"estado": "no_medida", "motivo": "huecos: %s" % ",".join(opacas)}
    return {"estado": "ausente", "anterior": anterior, "siguiente": siguiente, "posicion": posicion}


def _prefijo(filas: Sequence[Tuple[str, str, str]], prefijo: str) -> Dict[str, object]:
    """La pregunta de conjunto: ¿cuelga alguna fila de este prefijo?

    Se reescribe, no se importa, por la misma razon que la busqueda de vecinos.
    El argumento es el mismo que usa el nucleo y cabe en tres lineas: una fila que
    empieza por `p` **siempre es mayor que `p`**, de modo que nada por debajo de la
    cota puede colgar; y si el sucesor de la cota no cuelga, difiere de `p` en la
    primera posicion con un byte mayor, asi que toda fila que colgara tendria que
    ser **menor** que el — y entre `p` y su sucesor no hay ninguna.

    De ahi que una sola fila decida el conjunto. Lo que decide no es el digest de
    la pagina sino el **vecino**, y por eso el acto lo publica.
    """

    cota = prefijo.encode("utf-8")
    anterior: Optional[str] = None
    siguiente: Optional[str] = None
    for ruta, _, _ in filas:
        clave = ruta.encode("utf-8")
        if clave < cota:
            anterior = ruta
        elif siguiente is None:
            siguiente = ruta
    opacas = [ruta for ruta, _, motivo in filas if motivo]
    if opacas:
        return {"estado": "no_medida", "motivo": "huecos: %s" % ",".join(opacas)}
    if siguiente is not None and siguiente.encode("utf-8").startswith(cota):
        return {"estado": "presente", "anterior": anterior, "siguiente": siguiente}
    return {"estado": "ausente", "anterior": anterior, "siguiente": siguiente}


#: Las llaves que el bloque de alcance puede declarar. Cualquier otra se acusa:
#: una marca declarada sin lector es una afirmacion que nadie mide.
LLAVES_DEL_ALCANCE = ("rutas_excluidas", "prefijos_excluidos", "motivos")


def _alcance(
    declarado: object, ultima: Sequence[Tuple[str, str, str]]
) -> Tuple[List[str], int, int]:
    """El alcance declarado **dentro** del recibo: la lista de preguntas, no datos.

    Hoy el tercero pregunta por CLI y puede olvidar la pregunta; entonces el verde
    no dice nada del conjunto. Cuando el bloque viaja dentro de la carga firmada,
    omitirlo rompe la firma, y aqui se contestan **todas** las preguntas que el
    emisor declaro, sobre la pagina final, con las mismas dos funciones que la
    pregunta suelta. La respuesta contraria —`presente`— es un fallo, no un
    informe: es el mismo falso verde en la direccion peligrosa que la exclusion
    por CLI ya cerro.

    `motivos` es el otro extremo del mismo cierre: sin el, el recibo dice que
    excluyo y no por que, y cada exclusion es un agujero sin dueno. Con el, la
    declaracion tiene que ser total y sin huerfanos —se acusa con
    `EntradaInvalida`— y cada linea publica su atribucion. El texto no se juzga:
    no hay forma de medir si un motivo es cierto, y fingir que la hay seria el
    defecto que este acto existe para no tener.
    """

    if not isinstance(declarado, dict):
        raise EntradaInvalida("el alcance declarado no es un objeto")
    ajenas = sorted(str(llave) for llave in declarado if llave not in LLAVES_DEL_ALCANCE)
    if ajenas:
        raise EntradaInvalida(
            "el alcance declara llaves que nadie mide: %s | una marca sin lector no se ignora" % ", ".join(ajenas)
        )
    preguntas: List[Tuple[str, str]] = []
    for llave, etiqueta in (("rutas_excluidas", "ruta"), ("prefijos_excluidos", "prefijo")):
        crudas = declarado.get(llave, [])
        if not isinstance(crudas, list) or any(
            not isinstance(valor, str) or valor == "" for valor in crudas
        ):
            raise EntradaInvalida(
                "el alcance declara %s como una lista de textos no vacios" % llave
            )
        for valor in sorted(set(crudas), key=lambda v: v.encode("utf-8")):
            preguntas.append((etiqueta, valor))
    motivos = declarado.get("motivos")
    justificados: Dict[str, str] = {}
    if motivos is not None:
        if not isinstance(motivos, dict):
            raise EntradaInvalida("el alcance declara motivos que no son un objeto")
        universo = {valor for _, valor in preguntas}
        for clave in sorted(motivos, key=lambda v: str(v).encode("utf-8")):
            texto = motivos[clave]
            if not isinstance(texto, str) or texto.strip() == "":
                raise EntradaInvalida(
                    "el alcance justifica con un motivo vacio: %s | un motivo sin texto no justifica" % clave
                )
            if clave not in universo:
                raise EntradaInvalida(
                    "el alcance justifica lo que no excluye: %s | un motivo huerfano no tiene sujeto" % clave
                )
            justificados[clave] = texto.strip()
        anonimas = sorted(universo - set(justificados), key=lambda v: v.encode("utf-8"))
        if anonimas:
            raise EntradaInvalida(
                "el alcance excluye sin motivo: %s | o se justifica el conjunto o no se declara"
                % ", ".join(anonimas)
            )
    lineas = [
        "alcance | el recibo declara %d ruta(s) y %d prefijo(s) excluidos"
        % (sum(1 for e, _ in preguntas if e == "ruta"), sum(1 for e, _ in preguntas if e == "prefijo"))
    ]
    if preguntas:
        if motivos is None:
            lineas.append(
                "alcance | motivos no declarados | la firma dice quien excluyo, no por que"
            )
        else:
            lineas.append(
                "alcance | motivos | %d de %d exclusiones justificadas | se atribuye, no se mide"
                % (len(justificados), len(preguntas))
            )
    fallos = 0
    sin_medir = 0
    for etiqueta, valor in preguntas:
        atribucion = " | motivo: %s" % justificados[valor] if valor in justificados else ""
        if not ultima:
            sin_medir += 1
            lineas.append(
                "alcance | %s | %s | no_medida | el recibo no trae pagina final%s"
                % (etiqueta, valor, atribucion)
            )
            continue
        respuesta = _vecinos(ultima, valor) if etiqueta == "ruta" else _prefijo(ultima, valor)
        estado = str(respuesta.get("estado", ""))
        if estado == "presente":
            fallos += 1
            cuelga = (
                "la pagina final declara la ruta"
                if etiqueta == "ruta"
                else "%s cuelga del prefijo" % respuesta.get("siguiente")
            )
            lineas.append(
                "alcance | %s | %s | presente | %s: la exclusion declarada no se sostiene%s"
                % (etiqueta, valor, cuelga, atribucion)
            )
        elif estado == "ausente":
            lineas.append("alcance | %s | %s | ausente%s" % (etiqueta, valor, atribucion))
        else:
            sin_medir += 1
            lineas.append(
                "alcance | %s | %s | no_medida | %s%s"
                % (etiqueta, valor, respuesta.get("motivo", ""), atribucion)
            )
    return lineas, fallos, sin_medir


def _canonizar(objeto: object) -> bytes:
    """El canon del recibo, reescrito: NFC, llaves ordenadas, sin espacios, UTF-8.

    Las cuatro decisiones del generador. Si una sola faltara, la firma no
    cotejaria nunca y el verificador culparia al recibo de su propia deriva.
    """

    def canon(nodo: object) -> object:
        if isinstance(nodo, float):
            raise ValueError("el canon rechaza flotantes: su representacion no es portable")
        if isinstance(nodo, str):
            return _unicodedata.normalize("NFC", nodo)
        if isinstance(nodo, bool) or nodo is None or isinstance(nodo, int):
            return nodo
        if isinstance(nodo, dict):
            return {_unicodedata.normalize("NFC", clave): canon(valor) for clave, valor in nodo.items()}
        if isinstance(nodo, (list, tuple)):
            return [canon(valor) for valor in nodo]
        raise ValueError("tipo no admisible en el canon: %s" % type(nodo).__name__)

    return _json.dumps(
        canon(objeto), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


# --- Ed25519 (RFC 8032 §5.1.7) -------------------------------------------
#
# El cotejo de la firma, escrito aqui desde la curva y no importado: un
# verificador que llama al firmador para saber si la firma vale no verifica,
# reproduce. Los cinco vectores oficiales de §7.1 se miden contra **este** bloque
# en P-110a, junto a los del generador; sin esa atadura dos copias divergen solas.

_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_D2 = 2 * _D % _P
_I = pow(2, (_P - 1) // 4, _P)
_B = (
    15112221349535400772501151409588531511454012693041857206046113283949847762202,
    46316835694926478169428394003475163141307993866256225615783033603165251855960,
    1,
    0,
)
_B = (_B[0], _B[1], 1, _B[0] * _B[1] % _P)


def _punto_suma(p, q):
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _P
    b = (y1 + x1) * (y2 + x2) % _P
    c = t1 * _D2 % _P * t2 % _P
    d = 2 * z1 * z2 % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _punto_dobla(p):
    x1, y1, z1, _ = p
    a = x1 * x1 % _P
    b = y1 * y1 % _P
    c = 2 * z1 * z1 % _P
    h = a + b
    e = h - (x1 + y1) * (x1 + y1) % _P
    g = a - b
    f = c + g
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _punto_escala(k: int, punto) -> tuple:
    resultado = (0, 1, 1, 0)
    for bit in bin(k)[2:]:
        resultado = _punto_dobla(resultado)
        if bit == "1":
            resultado = _punto_suma(resultado, punto)
    return resultado


def _punto_comprime(p) -> bytes:
    x, y, z, _ = p
    inversa = pow(z, _P - 2, _P)
    return ((y * inversa % _P) | (((x * inversa % _P) & 1) << 255)).to_bytes(32, "little")


def _punto_descomprime(bruto: bytes) -> tuple:
    if len(bruto) != 32:
        raise ValueError("un punto Ed25519 mide 32 bytes")
    crudo = int.from_bytes(bruto, "little")
    signo, y = crudo >> 255, crudo & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("la coordenada y no es canonica")
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        if signo:
            raise ValueError("x = 0 no tiene signo negativo")
        return (0, y, 1, 0)
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P:
        x = x * _I % _P
    if (x * x - x2) % _P:
        raise ValueError("el punto no esta sobre la curva")
    if x & 1 != signo:
        x = _P - x
    return (x, y, 1, x * y % _P)


def verificar_firma(mensaje: bytes, firma: bytes, publica: bytes) -> bool:
    """`[S]B = R + [k]A` sin cofactor: lo que no mide esa igualdad es `False`."""

    if len(firma) != 64 or len(publica) != 32:
        return False
    s = int.from_bytes(firma[32:], "little")
    if s >= _L:
        return False
    try:
        a = _punto_descomprime(publica)
        r = _punto_descomprime(firma[:32])
    except ValueError:
        return False
    k = int.from_bytes(_hashlib.sha512(firma[:32] + publica + mensaje).digest(), "little") % _L
    return _punto_comprime(_punto_escala(s, _B)) == _punto_comprime(_punto_suma(r, _punto_escala(k, a)))


def _leer_hex(ruta: str, que: str, bytes_esperados: int) -> bytes:
    """Un archivo de hex con comentarios `#` y espacios; el largo se exige, no se adivina."""

    with open(ruta, "r", encoding="utf-8") as flujo:
        crudo = "".join(
            linea.split("#", 1)[0] for linea in flujo.read().splitlines()
        )
    limpio = "".join(crudo.split())
    if len(limpio) != 2 * bytes_esperados:
        raise EntradaInvalida("%s declara %d bytes hex y trae %d" % (que, 2 * bytes_esperados, len(limpio)))
    try:
        return bytes.fromhex(limpio)
    except ValueError:
        raise EntradaInvalida("%s no es hexadecimal" % que) from None


def verificar(
    recibo: Dict[str, object],
    manifiesto: Optional[str],
    ausente: Optional[str],
    portador: str = "auto",
    nombre: Optional[str] = None,
    reglas: Sequence[str] = (),
    exigir_regla: bool = False,
    firma: Optional[bytes] = None,
    clave: Optional[bytes] = None,
    prefijo: Optional[str] = None,
) -> Tuple[int, List[str], str]:
    """`(RC, lineas, veredicto)` con el veredicto **concluido**, no el declarado.

    Quien encadene eslabones no puede volver a mirar la etiqueta que el recibo
    trae escrita: ese es el falso verde que el agregado de aqui evita. Devolver
    el concluido es lo que permite que la cadena tampoco lo herede.
    """
    lineas: List[str] = []
    fallos = 0
    sin_medir = 0
    if firma is not None or clave is not None:
        if firma is None or clave is None:
            raise EntradaInvalida("la firma se coteja contra su clave: faltan --clave o --firma")
        formato = str(recibo.get("formato", ""))
        if formato != FORMATO_FIRMABLE:
            fallos += 1
            lineas.append(
                "firma | FIRMA_NO_FIRMABLE | el recibo declara %s | solo un %s ata sus tramos y su regla"
                % (formato or "sin formato", FORMATO_FIRMABLE)
            )
        else:
            try:
                mensaje = DOMINIO_FIRMA + _canonizar(recibo)
            except ValueError as fallo:
                raise EntradaInvalida("el recibo no se puede canonizar: %s" % fallo) from None
            if verificar_firma(mensaje, firma, clave):
                lineas.append(
                    "firma | valida | clave %s | %d bytes firmados" % (clave.hex()[:12], len(mensaje))
                )
            else:
                fallos += 1
                lineas.append(
                    "firma | REFUTA | la firma no coteja este recibo | clave %s | %d bytes firmados"
                    % (clave.hex()[:12], len(mensaje))
                )
    tramos = recibo.get("tramos")
    if not isinstance(tramos, list) or not tramos:
        raise EntradaInvalida("el recibo no trae tramos")
    if reglas and len(reglas) != len(tramos):
        raise EntradaInvalida(
            "se aportaron %d reglas para %d tramos: una por salto y en orden"
            % (len(reglas), len(tramos))
        )
    ata = 0
    ultima: List[Tuple[str, str, str]] = []
    previo_destino: Optional[str] = None
    efectivos: List[str] = []
    for indice, tramo in enumerate(tramos):
        if not isinstance(tramo, dict):
            raise EntradaInvalida("el tramo %d no es un objeto" % indice)
        alterado = False
        origen = _filas(tramo.get("pagina_origen"), "origen")
        destino = _filas(tramo.get("pagina_destino"), "destino")
        d_origen = _digest_de_pagina(origen, "origen") if origen else ""
        d_destino = _digest_de_pagina(destino, "destino") if destino else ""
        veredicto = str(tramo.get("veredicto", ""))
        _rango(veredicto)
        declarada_regla = str(tramo.get("sha256_regla", "") or "")
        if declarada_regla and (
            len(declarada_regla) != 64
            or any(c not in "0123456789abcdef" for c in declarada_regla)
        ):
            raise EntradaInvalida(
                "digest de regla no hexadecimal de 64 en el tramo %d" % indice
            )
        if exigir_regla and not declarada_regla:
            fallos += 1
            lineas.append(
                "regla | %s->%s | REGLA_NO_DECLARADA | el tramo no ata su transformacion a una regla declarada fuera"
                % (tramo.get("origen"), tramo.get("destino"))
            )
        elif declarada_regla:
            if indice >= len(reglas):
                fallos += 1
                lineas.append(
                    "regla | %s->%s | REGLA_NO_APORTADA | declara %s y el tercero no trae el artefacto"
                    % (tramo.get("origen"), tramo.get("destino"), declarada_regla[:12])
                )
            else:
                calculada = _hashlib.sha256(
                    reglas[indice].encode("utf-8", "surrogateescape")
                ).hexdigest()
                if calculada != declarada_regla:
                    fallos += 1
                    lineas.append(
                        "regla | %s->%s | REGLA_NO_COINCIDE | declarada %s | artefacto %s"
                        % (tramo.get("origen"), tramo.get("destino"), declarada_regla[:12], calculada[:12])
                    )
                else:
                    ata += 1
                    lineas.append(
                        "regla | %s->%s | ata la transformacion a %s"
                        % (tramo.get("origen"), tramo.get("destino"), calculada[:12])
                    )
        declarado_origen = str(tramo.get("digest_origen", ""))
        declarado_destino = str(tramo.get("digest_destino", ""))
        if declarado_origen != d_origen:
            fallos += 1
            alterado = True
            lineas.append(
                "tramo | %s->%s | digest de origen alterado | declarado %s | recalculado %s"
                % (tramo.get("origen"), tramo.get("destino"), declarado_origen[:12] or "vacio", d_origen[:12] or "vacio")
            )
        if declarado_destino != d_destino:
            fallos += 1
            alterado = True
            lineas.append(
                "tramo | %s->%s | digest de destino alterado | declarado %s | recalculado %s"
                % (tramo.get("origen"), tramo.get("destino"), declarado_destino[:12] or "vacio", d_destino[:12] or "vacio")
            )
        # El veredicto declarado no es un dato del sujeto una vez que el recibo
        # discrepa de si mismo: se degrada a lo que la medicion sostiene.
        efectivo = veredicto
        if alterado and efectivo in SOSTIENEN:
            efectivo = "divergente"
        if previo_destino is not None and d_origen and previo_destino != d_origen:
            fallos += 1
            efectivo = "frontera_rota"
            lineas.append(
                "frontera | rota | el tramo previo dejo %s y este leyo %s"
                % (previo_destino[:12], d_origen[:12])
            )
        elif previo_destino is not None and not d_origen:
            if efectivo in SOSTIENEN:
                efectivo = "no_medida"
            lineas.append("frontera | sin medir | el tramo no trae pagina de origen")
        else:
            lineas.append("tramo | %s->%s | %s | %d filas | %s" % (
                tramo.get("origen"), tramo.get("destino"), efectivo, len(destino), d_destino[:12] or "vacio"))
        efectivos.append(efectivo)
        previo_destino = d_destino or None
        if origen:
            ultima = origen
        if destino:
            ultima = destino
        for testigo in tramo.get("testigos", ()):  # type: ignore[union-attr]
            if not isinstance(testigo, dict):
                raise EntradaInvalida("testigo ilegible en el tramo %d" % indice)
            declarada = str(testigo.get("digest_pagina", ""))
            if declarada not in (d_destino, d_origen):
                fallos += 1
                lineas.append(
                    "testigo | %s | declara una pagina que el recibo no trae | %s"
                    % (testigo.get("consulta"), declarada[:12] or "vacio")
                )
                continue
            esperado = _vecinos(destino if declarada == d_destino else origen, str(testigo.get("consulta")))
            if esperado.get("estado") != testigo.get("estado"):
                fallos += 1
                lineas.append(
                    "testigo | %s | estado alterado | declarado %s | recalculado %s"
                    % (testigo.get("consulta"), testigo.get("estado"), esperado.get("estado"))
                )
                continue
            if esperado.get("estado") == "ausente" and (
                esperado.get("anterior") != testigo.get("anterior")
                or esperado.get("siguiente") != testigo.get("siguiente")
            ):
                fallos += 1
                lineas.append(
                    "testigo | %s | vecinos alterados | declarado %s..%s | recalculado %s..%s"
                    % (testigo.get("consulta"), testigo.get("anterior"), testigo.get("siguiente"),
                       esperado.get("anterior"), esperado.get("siguiente"))
                )
                continue
            lineas.append(
                "testigo | %s | %s | %s < consulta < %s"
                % (testigo.get("consulta"), testigo.get("estado"), esperado.get("anterior"), esperado.get("siguiente"))
            )

    publicado = str(recibo.get("veredicto", ""))
    if recibo.get("frontera"):
        peor = "frontera_rota"
    else:
        # El agregado se calcula sobre lo que la medicion sostiene, no sobre lo
        # que el recibo declaro: un tramo degradado no puede quedar tapado por
        # el maximo de los declarados.
        peor = max(efectivos, key=_rango) if efectivos else "intacta"
        if recibo.get("frontera_vacua") and _rango(peor) < _rango("no_medida"):
            peor = "no_medida"
    if publicado != peor:
        fallos += 1
        lineas.append("veredicto | alterado | declarado %s | recalculado %s" % (publicado, peor))
    else:
        lineas.append("veredicto | %s | recalculado sobre %d tramos | sostiene %s" % (
            peor, len(tramos), "si" if peor in SOSTIENEN else "no"))

    if manifiesto is not None and ultima:
        topologia, carga, bytes_firma, escapadas = _desenvolver(manifiesto)
        if topologia == "firma_pegada":
            raise EntradaInvalida(
                "firma pegada de %d bytes y cero carga: el manifiesto esta en otro archivo "
                "y su nombre no viaja dentro de este" % (bytes_firma,)
            )
        if topologia != "sin_sobre":
            lineas.append(
                "sobre | %s | %d bytes de firma | %d escapadas | firma no verificada | archivo %s | carga %s"
                % (
                    topologia,
                    bytes_firma,
                    escapadas,
                    _hashlib.sha256(manifiesto.encode("utf-8", "surrogateescape")).hexdigest()[:12],
                    _hashlib.sha256(carga.encode("utf-8", "surrogateescape")).hexdigest()[:12],
                )
            )
        crudas, leido_por, ignoradas = _leer_manifiesto(carga, portador, nombre)
        ordenado = all(a[0].encode() < b[0].encode() for a, b in zip(crudas, crudas[1:]))
        canonica = sorted(crudas, key=lambda fila: fila[0].encode("utf-8"))
        d_manifiesto = _digest_de_pagina(canonica, "manifiesto")
        ultimo = _digest_de_pagina(ultima, "ultima")
        lineas.append("portador | %s | %d filas | %d lineas fuera de la gramatica" % (
            leido_por, len(crudas), ignoradas))
        if d_manifiesto != ultimo:
            fallos += 1
            lineas.append("manifiesto | no reproduce la ultima pagina | %s | %s" % (d_manifiesto[:12], ultimo[:12]))
        else:
            lineas.append("manifiesto | %d filas | %s | archivo %s" % (
                len(crudas), d_manifiesto[:12], "ya canonico" if ordenado else "fuera de orden, reordenado y reproducido"))

    # La pregunta negativa no es un informe: es lo que el comprador pregunta
    # primero, y `presente` es la respuesta contraria a la que se pidio. Dejarla
    # salir en cero vuelve la compuerta de exclusion un falso verde en la
    # direccion peligrosa: cerraria justo cuando la ruta viaja. `no_medida` no se
    # confunde con `refuta`: no poder medir es un estado propio y no un veredicto.
    if ausente is not None:
        if not ultima:
            sin_medir += 1
            lineas.append("ausencia | %s | no_medida | el recibo no trae pagina final" % ausente)
        else:
            vecino = _vecinos(ultima, ausente)
            if vecino.get("estado") == "ausente":
                lineas.append("ausencia | %s | ausente" % ausente)
                lineas.append("intervalo | %s < %s < %s | adyacentes en la pagina sellada" % (
                    vecino.get("anterior"), ausente, vecino.get("siguiente")))
            elif vecino.get("estado") == "presente":
                fallos += 1
                lineas.append(
                    "ausencia | %s | presente | la pagina sellada declara la ruta: la exclusion no se sostiene" % ausente
                )
            else:
                sin_medir += 1
                lineas.append("ausencia | %s | no_medida | %s" % (ausente, vecino.get("motivo", "")))

    if prefijo is not None:
        if not ultima:
            sin_medir += 1
            lineas.append("prefijo | %s | no_medida | el recibo no trae pagina final" % prefijo)
        else:
            cuelga = _prefijo(ultima, prefijo)
            if cuelga.get("estado") == "ausente":
                lineas.append("prefijo | %s | ausente" % prefijo)
                lineas.append("cota | %s < %s < %s | ninguna fila de la pagina sellada cuelga del prefijo" % (
                    cuelga.get("anterior"), prefijo, cuelga.get("siguiente")))
            elif cuelga.get("estado") == "presente":
                fallos += 1
                lineas.append(
                    "prefijo | %s | presente | %s cuelga del prefijo: la exclusion no se sostiene" % (
                        prefijo, cuelga.get("siguiente"))
                )
            else:
                sin_medir += 1
                lineas.append("prefijo | %s | no_medida | %s" % (prefijo, cuelga.get("motivo", "")))

    # El alcance declarado dentro del recibo se contesta aqui: la pregunta suelta
    # la puede olvidar el cliente, y entonces el verde no habla del conjunto. Si
    # el bloque no viaja, no hay pregunta que contestar y nada cambia —los /2
    # anteriores siguen cerrando igual—.
    if recibo.get("alcance") is not None:
        de_alcance, fallos_alcance, sin_medir_alcance = _alcance(recibo["alcance"], ultima)
        lineas.extend(de_alcance)
        fallos += fallos_alcance
        sin_medir += sin_medir_alcance

    lineas.append("limite | el verificador comprueba que las paginas encadenadas son las mismas; no que B hiciera su trabajo")
    if ata:
        lineas.append(
            "limite | la regla ata %d tramo(s) a un artefacto declarado fuera; no prueba que B aplicara esa regla" % ata
        )
    if firma is not None and not fallos:
        lineas.append(
            "limite | la firma dice quien emitio estos bytes; no que el emisor dijera la verdad ni que la cadena mida lo que afirma medir"
        )
    return (1 if fallos else (3 if sin_medir else 0)), lineas, peor


def _leer_rotacion(datos: object, enlace: int) -> Dict[str, object]:
    """La **forma** del certificado de rotacion; sus valores se juzgan contra la cadena.

    QUE MIDE. Que los cuatro campos que se comparan sean hex del tamano que dicen
    ser. Un campo corto no es una rotacion debil: es una entrada que no se puede
    cotejar, y se nombra aqui antes de que el cotejo la convierta en una
    refutacion que no ocurrio.

    LO QUE NO MIDE. Si los valores son los de esta cadena: eso lo decide
    `_medir_rotacion` contra el enlace medido, no la forma del archivo.
    """

    if not isinstance(datos, dict):
        raise EntradaInvalida("la rotacion del enlace %d no trae un objeto JSON" % enlace)
    for campo, bytes_esperados in (("desde", 32), ("hacia", 32), ("frontera", 32), ("firma", 64)):
        valor = datos.get(campo)
        texto = valor if isinstance(valor, str) else ""
        if len(texto) != 2 * bytes_esperados or any(c not in "0123456789abcdef" for c in texto):
            raise EntradaInvalida(
                "la rotacion del enlace %d trae %s ilegible: se esperan %d caracteres hex"
                % (enlace, campo, 2 * bytes_esperados)
            )
    return datos


def _mensaje_rotacion(datos: Dict[str, object]) -> bytes:
    """Lo que la clave que se va firma: su propio dominio y el canon, sin el campo `firma`."""

    cuerpo = {clave: valor for clave, valor in datos.items() if clave != "firma"}
    return DOMINIO_ROTACION + _canonizar(cuerpo)


def _medir_rotacion(
    datos: Dict[str, object], desde: bytes, hacia: bytes, nodo: str, frontera: str, enlace: int
) -> Tuple[Optional[bool], str]:
    """`(sostiene, linea)` sobre un enlace concreto: la clave que se va declara su relevo.

    QUE MIDE. Que el certificado lo firme la clave que **empezo** el eslabon, que
    nombre como relevo a la clave que empieza el siguiente, y que ate **la
    frontera de este enlace** —nombre y digest recalculado—. Las tres cosas
    juntas son lo que convierte «dos identidades» en «una sucesion declarada»: sin
    la tercera, el certificado se podria mudar a otra cadena; sin la primera, una
    clave se coronaria a si misma.

    LO QUE NO MIDE. La fecha: los recibos no traen marca de tiempo, asi que la
    rotacion no se puede fechar contra ellos. Ni que las dos claves esten en
    manos distintas: acredita la declaracion de quien se va, no la propiedad.
    `None` cuando el enlace no trae frontera que atar: no poder medir no es
    refutar.
    """

    formato = str(datos.get("formato", ""))
    if formato != FORMATO_ROTACION:
        return False, (
            "rotacion | REFUTA | el certificado declara %s y solo un %s ata una sucesion"
            % (formato or "sin formato", FORMATO_ROTACION)
        )
    declarada = str(datos.get("desde", ""))
    if declarada != desde.hex():
        return False, (
            "rotacion | REFUTA | la declara %s y el eslabon %d lo firma %s"
            % (declarada[:12], enlace, desde.hex()[:12])
        )
    relevo = str(datos.get("hacia", ""))
    if relevo != hacia.hex():
        return False, (
            "rotacion | REFUTA | entrega a %s y el eslabon %d lo firma %s"
            % (relevo[:12], enlace + 1, hacia.hex()[:12])
        )
    if desde == hacia:
        return False, (
            "rotacion | REFUTA | una clave no se releva a si misma | %s en los dos extremos"
            % desde.hex()[:12]
        )
    if not frontera or not nodo:
        return None, (
            "rotacion | sin medir | el enlace %d no trae pagina: no hay frontera que atar" % enlace
        )
    if str(datos.get("nodo", "")) != nodo:
        return False, (
            "rotacion | REFUTA | ata el nodo %s y este enlace entrega %s"
            % (str(datos.get("nodo", "")) or "sin nodo", nodo)
        )
    atada = str(datos.get("frontera", ""))
    if atada != frontera:
        return False, (
            "rotacion | REFUTA | ata la frontera %s y este enlace entrega %s"
            % (atada[:12], frontera[:12])
        )
    mensaje = _mensaje_rotacion(datos)
    firma = bytes.fromhex(str(datos.get("firma", "")))
    if verificar_firma(mensaje, firma, desde):
        return True, (
            "rotacion | declarada | %s -> %s | nodo %s | frontera %s | fecha %s"
            % (
                desde.hex()[:12],
                hacia.hex()[:12],
                nodo,
                frontera[:12],
                str(datos.get("fecha", "")) or "sin declarar",
            )
        )
    if verificar_firma(mensaje, firma, hacia):
        return False, (
            "rotacion | REFUTA | la firma la puso %s, el relevo: una clave no se corona a si misma"
            % hacia.hex()[:12]
        )
    return False, (
        "rotacion | REFUTA | la firma no coteja con %s, la clave que se va | %d bytes firmados"
        % (desde.hex()[:12], len(mensaje))
    )


def _extremo(recibo: Dict[str, object], lado: str) -> Tuple[str, str]:
    """`(nodo, digest)` del extremo, con el digest **recalculado** de la pagina.

    Devolver el declarado convertiria la frontera en una comparacion entre lo que
    los dos recibos *dicen* de si mismos, que es justo lo que el falsificador
    escribe. Sin pagina el digest es vacio: ese enlace se declara sin medir y
    nunca continua.
    """

    tramos = recibo.get("tramos")
    if not isinstance(tramos, list) or not tramos:
        raise EntradaInvalida("un eslabon de la cadena no trae tramos")
    tramo = tramos[0] if lado == "origen" else tramos[-1]
    if not isinstance(tramo, dict):
        raise EntradaInvalida("un eslabon de la cadena trae un tramo ilegible")
    nodo = str(tramo.get("origen" if lado == "origen" else "destino", ""))
    crudas = tramo.get("pagina_origen" if lado == "origen" else "pagina_destino")
    filas = _filas(crudas, lado)
    return nodo, (_digest_de_pagina(filas, lado) if filas else "")


def verificar_cadena(
    recibos: Sequence[Dict[str, object]],
    reglas: Sequence[str],
    firmas: Sequence[Optional[bytes]],
    claves: Sequence[Optional[bytes]],
    rotaciones: Sequence[Optional[Dict[str, object]]] = (),
) -> Tuple[int, List[str]]:
    """Componer es asociativo a n saltos; verificar una cadena de entregas, tambien.

    QUE MIDE. Que el ultimo nodo de un recibo y el primero del siguiente sean el
    mismo nodo con los mismos bytes, y que cada eslabon se sostenga **por
    separado** con su regla y su firma. Lo segundo se delega entero en
    `verificar()`: la cadena no re-mide tramos ni hereda veredictos, porque un
    eslabon intacto no absuelve al anterior ni al siguiente. Con claves publicas
    mide ademas la cardinalidad de la autoria —`autoria | k claves en m
    eslabones`—, que es lo que separa una cadena de dos manos de la de un solo
    auditor firmando dos veces. Y si el enlace trae un certificado de rotacion,
    mide que la clave que se va lo firme y que ate **la frontera de este
    enlace**: `rotacion | declarada`. La rotacion es opcional y no cambia una
    sola linea del informe cuando falta.

    QUE NO MIDE. Que el eslabon k contenga la transformacion que el eslabon k+1
    supone: eso se mide regla a regla dentro de cada eslabon. Y no cuenta los
    tramos que un eslabon no declara: un recibo que se salta dos saltos en uno
    declara uno, y el que lo declara es el emisor. Tampoco mide que dos claves
    distintas esten en dos manos distintas: cuenta identidades, no partes. Ni la
    fecha de la rotacion: el recibo no trae reloj, asi que la fecha la declara el
    firmante y se publica como declarada. La rotacion acredita **quien releva a
    quien**, no cuando.

    EL PUNTO CIEGO, ACOTADO. La frontera compara **nombre y bytes** del nodo
    compartido, asi que un salto omitido que cambiara un byte no pasa por continuo
    aunque el emisor renombre el nodo para que encaje: los digests recalculados de
    las dos paginas discrepan y el enlace sale `ROTA`. Y un salto omitido que no
    cambio ningun byte sigue enlazando mal mientras los nombres discrepen. Queda
    sin medir solo el caso en que coinciden las dos cosas —la misma pagina y el
    nombre—: ahi los dos nodos son el mismo objeto y el nombre solo lo pone el
    emisor, asi que no hay distincion que los bytes puedan sostener.
    """

    total = 0
    for datos in recibos:
        tramos = datos.get("tramos")
        total += len(tramos) if isinstance(tramos, list) else 0
    if reglas and len(reglas) != total:
        raise EntradaInvalida(
            "se aportaron %d reglas para %d tramos en %d eslabones: una por salto y en orden"
            % (len(reglas), total, len(recibos))
        )
    lineas: List[str] = []
    codigos: List[int] = []
    concluidos: List[str] = []
    consumidas = 0
    previo: Optional[Tuple[str, str]] = None
    rotas = 0
    vacuas = 0
    rotaciones_rotas = 0
    rotaciones_sin_medir = 0
    for indice, datos in enumerate(recibos):
        tramos = datos.get("tramos")
        cuenta = len(tramos) if isinstance(tramos, list) else 0
        codigo, propias, concluido = verificar(
            datos,
            None,
            None,
            "auto",
            None,
            reglas[consumidas : consumidas + cuenta],
            str(datos.get("formato", "")) == FORMATO_FIRMABLE,
            firmas[indice],
            claves[indice],
            None,
        )
        consumidas += cuenta
        codigos.append(codigo)
        concluidos.append(concluido)
        origen, destino = _extremo(datos, "origen"), _extremo(datos, "destino")
        lineas.append(
            "eslabon | %d de %d | %s -> %s | %d tramo(s) | %s"
            % (
                indice + 1,
                len(recibos),
                origen[0] or "sin nodo",
                destino[0] or "sin nodo",
                cuenta,
                "cierra" if codigo == 0 else ("no se pudo medir" if codigo == 3 else "no cierra"),
            )
        )
        lineas.extend("  %s" % linea for linea in propias)
        if previo is not None:
            if previo[0] != origen[0]:
                # `componer()` se niega a construirlo; el auditor si puede
                # juzgarlo, y lo que juzga es que la cadena no enlaza.
                rotas += 1
                lineas.append(
                    "frontera de cadena | NO ENLAZA | el eslabon %d acaba en %s y el %d empieza en %s"
                    % (indice, previo[0] or "sin nodo", indice + 1, origen[0] or "sin nodo")
                )
            elif previo[1] and origen[1] and previo[1] != origen[1]:
                rotas += 1
                lineas.append(
                    "frontera de cadena | ROTA | %s | el eslabon %d dejo %s y el %d leyo %s"
                    % (origen[0], indice, previo[1][:12], indice + 1, origen[1][:12])
                )
            elif not (previo[1] and origen[1]):
                vacuas += 1
                lineas.append(
                    "frontera de cadena | sin medir | %s | un extremo no trae pagina" % (origen[0],)
                )
            else:
                lineas.append(
                    "frontera de cadena | continua | %s | %s" % (origen[0], origen[1][:12])
                )
            certificado = rotaciones[indice - 1] if rotaciones else None
            if certificado is not None:
                saliente, entrante = claves[indice - 1], claves[indice]
                if saliente is None or entrante is None:
                    raise EntradaInvalida(
                        "el enlace %d trae rotacion y le falta la clave de un extremo:"
                        " sin clave publica no hay firma que cotejar" % indice
                    )
                sostiene, linea_rotacion = _medir_rotacion(
                    certificado, saliente, entrante, origen[0], previo[1], indice
                )
                lineas.append(linea_rotacion)
                if sostiene is False:
                    rotaciones_rotas += 1
                elif sostiene is None:
                    rotaciones_sin_medir += 1
        previo = destino
    if rotas:
        peor = "frontera_rota"
    else:
        # El agregado se toma sobre lo que cada eslabon **concluyo**, no sobre lo
        # que declaro: un recibo que se declara `intacta` y cuya medicion lo
        # degrado no puede quedar tapado por el maximo de las etiquetas escritas.
        peor = max(concluidos, key=_rango) if concluidos else "intacta"
        if vacuas and _rango(peor) < _rango("no_medida"):
            peor = "no_medida"
        if rotaciones_sin_medir and _rango(peor) < _rango("no_medida"):
            peor = "no_medida"
        # Un relevo que no lo firma quien se va es una suplantacion declarada: el
        # escalon ya existe en `UBICACION.md` §4 y no se inventa uno nuevo.
        if rotaciones_rotas and _rango(peor) < _rango("suplantada"):
            peor = "suplantada"
        # Los dos escalones se aplican por rango y no por pertenencia: un veredicto
        # leve que tape uno peor es el falso verde en la direccion peligrosa. Un
        # eslabon refutado (RC 1) sube el agregado hasta `divergente` aunque la
        # rotacion ya lo hubiera dejado en `suplantada`.
        if 1 in codigos and _rango(peor) < _rango("divergente"):
            peor = "divergente"
    lineas.append(
        "cadena | %d eslabones | %d enlace(s) | %d sin medir | veredicto %s | sostiene %s"
        % (len(recibos), len(recibos) - 1, vacuas, peor, "si" if peor in SOSTIENEN else "no")
    )
    if not any(clave is not None for clave in claves):
        lineas.append("limite | cadena sin firmas | la continuidad se midio; la autoria no")
    else:
        # Una firma valida por eslabon no dice cuantas manos hay detras: dos
        # eslabones firmados con la misma clave declaran dos actos y una sola
        # identidad. Se cuenta y se publica; el veredicto no se toca, porque una
        # bitacora de un solo auditor tambien sostiene.
        con_clave: List[bytes] = [clave for clave in claves if clave is not None]
        # La identidad es la clave misma —`_leer_hex` ya entrego bytes canonicos,
        # sin espacios ni comentarios—, y la etiqueta es la misma que imprime
        # cada eslabon, para que una mano se pueda seguir de una linea a otra.
        identidades: List[bytes] = []
        for clave in con_clave:
            if clave not in identidades:
                identidades.append(clave)
        partes = [
            "autoria | %s en %s"
            % (
                _cuenta(len(identidades), "clave", "claves"),
                _cuenta(len(recibos), "eslabon", "eslabones"),
            ),
            ", ".join(clave.hex()[:12] for clave in identidades[:3])
            + (" y %d mas" % (len(identidades) - 3) if len(identidades) > 3 else ""),
        ]
        if len(con_clave) < len(recibos):
            partes.append(
                "%s sin clave" % _cuenta(len(recibos) - len(con_clave), "eslabon", "eslabones")
            )
        elif len(identidades) < len(con_clave):
            partes.append(
                "%s firma mas de un eslabon"
                % _cuenta(len(con_clave) - len(identidades), "clave", "claves")
            )
        lineas.append(" | ".join(partes))
    if any(rotaciones):
        # La rotacion no hereda el limite de la autoria: dice una cosa distinta y
        # la dice con otra firma, asi que se acota aparte.
        lineas.append(
            "limite | la rotacion la firma la clave que se va y ata la frontera de su enlace:"
            " acredita quien releva a quien, no que la fecha declarada sea cierta —el recibo"
            " no trae reloj— ni que las dos claves esten en manos distintas"
        )
    lineas.append(
        "limite | la cadena mide el nodo compartido —nombre y bytes—: refuta el salto"
        " omitido que cambiara un byte y el que renombrado no encaja; es ciega solo"
        " cuando la pagina y el nombre coinciden, y no cuenta los tramos que un"
        " eslabon no declara"
    )
    if rotas or rotaciones_rotas or 1 in codigos:
        return 1, lineas
    if vacuas or rotaciones_sin_medir or 3 in codigos:
        return 3, lineas
    return 0, lineas


def _demo() -> Dict[str, object]:
    filas = [
        {"ruta": "cita-09:00-sillon1", "digest": _hashlib.sha256(b"a").hexdigest(), "motivo": ""},
        {"ruta": "cita-10:00-sillon2", "digest": _hashlib.sha256(b"b").hexdigest(), "motivo": ""},
    ]
    d = _hashlib.sha256("".join(FORMATO_CANONICO % (f["digest"], f["ruta"]) for f in filas).encode()).hexdigest()
    tramo = {"origen": "A", "destino": "B", "veredicto": "intacta", "pagina_origen": filas,
             "pagina_destino": filas, "digest_origen": d, "digest_destino": d,
             "testigos": [{"consulta": "cita-09:30-sillon1", "estado": "ausente", "posicion": 0,
                           "anterior": "cita-09:00-sillon1", "siguiente": "cita-10:00-sillon2",
                           "digest_pagina": d}]}
    return {"tramos": [tramo], "frontera": None, "frontera_vacua": False, "veredicto": "intacta"}


def _publicar(codigo: int, lineas: Sequence[str]) -> int:
    for linea in lineas:
        print(linea)
    print("-> %s" % ("cierra" if codigo == 0 else ("no se pudo medir" if codigo == 3 else "no cierra")))
    return codigo


def _lista(argumentos: Sequence[str], bandera: str) -> List[str]:
    return [parte for parte in argumentos[argumentos.index(bandera) + 1].split(",") if parte]


def _main_cadena(argumentos: Sequence[str]) -> int:
    if "--recibo" in argumentos:
        print("entrada-invalida | --recibo y --cadena no se mezclan: la cadena pregunta por los eslabones")
        return 2
    for prohibido in ("--manifiesto", "--ausente", "--ausente-prefijo"):
        if prohibido in argumentos:
            print(
                "entrada-invalida | %s es una pregunta de un recibo suelto: en cadena se contesta eslabon a eslabon"
                % prohibido
            )
            return 2
    rutas = _lista(argumentos, "--cadena")
    if len(rutas) < 2:
        print("entrada-invalida | una cadena son al menos dos recibos y se traen %d" % len(rutas))
        return 2
    if ("--clave" in argumentos) != ("--firma" in argumentos):
        print("entrada-invalida | --clave y --firma se dan juntas: una firma sin su clave no se coteja")
        return 2
    reglas: List[str] = []
    posicion = 0
    while posicion < len(argumentos):
        if argumentos[posicion] == "--regla":
            if posicion + 1 >= len(argumentos):
                print("entrada-invalida | --regla sin archivo")
                return 2
            with open(argumentos[posicion + 1], "r", encoding="utf-8", errors="surrogateescape") as flujo:
                reglas.append(flujo.read())
            posicion += 2
        else:
            posicion += 1
    claves: List[Optional[bytes]] = [None] * len(rutas)
    firmas: List[Optional[bytes]] = [None] * len(rutas)
    rotaciones: List[Optional[Dict[str, object]]] = []
    try:
        if "--rotacion" in argumentos:
            if "--clave" not in argumentos:
                print(
                    "entrada-invalida | --rotacion exige --clave y --firma: una rotacion sin"
                    " clave publica no se coteja y se leeria como declarada"
                )
                return 2
            rutas_rotacion = _lista(argumentos, "--rotacion")
            if len(rutas_rotacion) != len(rutas) - 1:
                print(
                    "entrada-invalida | se traen %d rotacion(es) para %d enlace(s): una por enlace"
                    " y en orden, o `-` donde el enlace no declare relevo"
                    % (len(rutas_rotacion), len(rutas) - 1)
                )
                return 2
            for indice, ruta in enumerate(rutas_rotacion):
                if ruta == "-":
                    rotaciones.append(None)
                    continue
                with open(ruta, "r", encoding="utf-8") as flujo:
                    rotaciones.append(_leer_rotacion(_json.load(flujo), indice + 1))
        if "--clave" in argumentos:
            rutas_clave = _lista(argumentos, "--clave")
            rutas_firma = _lista(argumentos, "--firma")
            if len(rutas_clave) != len(rutas) or len(rutas_firma) != len(rutas):
                raise EntradaInvalida(
                    "se traen %d clave(s) y %d firma(s) para %d eslabones: una por eslabon y en orden"
                    % (len(rutas_clave), len(rutas_firma), len(rutas))
                )
            claves = [
                _leer_hex(ruta, "la clave publica del eslabon %d" % (indice + 1), 32)
                for indice, ruta in enumerate(rutas_clave)
            ]
            firmas = [
                _leer_hex(ruta, "la firma del eslabon %d" % (indice + 1), 64)
                for indice, ruta in enumerate(rutas_firma)
            ]
        recibos: List[Dict[str, object]] = []
        for ruta in rutas:
            with open(ruta, "r", encoding="utf-8") as flujo:
                datos = _json.load(flujo)
            if not isinstance(datos, dict):
                raise EntradaInvalida("%s no trae un objeto JSON" % ruta)
            recibos.append(datos)
        codigo, lineas = verificar_cadena(recibos, reglas, firmas, claves, rotaciones)
    except EntradaInvalida as fallo:
        print("entrada-invalida | %s" % fallo)
        return 2
    except (OSError, ValueError) as fallo:
        print("entrada-invalida | %s" % fallo)
        return 2
    return _publicar(codigo, lineas)


def main(argv: Sequence[str]) -> int:
    argumentos = list(argv)
    ajenas = banderas_ajenas(argumentos)
    if ajenas:
        print(
            "entrada-invalida | bandera que este verificador no mide: %s"
            % ", ".join(ajenas)
        )
        return 2
    if "--demo" in argumentos:
        codigo, lineas, _ = verificar(_demo(), None, "cita-09:30-sillon1")
        return _publicar(codigo, lineas)
    if "--cadena" in argumentos:
        return _main_cadena(argumentos)
    if "--recibo" not in argumentos:
        print(
            "uso: verificar_recibo_externo.py --recibo RECIBO.json [--manifiesto F]"
            " [--ausente RUTA] [--ausente-prefijo P] [--portador auto|coreutils|bsd|deb822|suelto]"
            " [--nombre F] [--regla F ...] [--exigir-regla] [--clave R.pub --firma R.firma]"
            "\n     verificar_recibo_externo.py --cadena R1.json,R2.json[,R3.json ...]"
            " [--regla F ...] [--clave P1.pub,P2.pub --firma F1,F2]"
            " [--rotacion rot1.json[,-]]"
        )
        return 2
    ruta = argumentos[argumentos.index("--recibo") + 1]
    manifiesto = None
    ausente = None
    prefijo = None
    if "--manifiesto" in argumentos:
        with open(argumentos[argumentos.index("--manifiesto") + 1], "r", encoding="utf-8") as flujo:
            manifiesto = flujo.read()
    if "--ausente" in argumentos:
        ausente = argumentos[argumentos.index("--ausente") + 1]
    if "--ausente-prefijo" in argumentos:
        prefijo = argumentos[argumentos.index("--ausente-prefijo") + 1]
    portador = "auto"
    nombre = None
    if "--portador" in argumentos:
        portador = argumentos[argumentos.index("--portador") + 1]
    if "--nombre" in argumentos:
        nombre = argumentos[argumentos.index("--nombre") + 1]
    # `--regla` se repite; el orden de aparicion es el orden de los tramos.
    reglas: List[str] = []
    posicion = 0
    while posicion < len(argumentos):
        if argumentos[posicion] == "--regla":
            if posicion + 1 >= len(argumentos):
                print("entrada-invalida | --regla sin archivo")
                return 2
            with open(argumentos[posicion + 1], "r", encoding="utf-8", errors="surrogateescape") as flujo:
                reglas.append(flujo.read())
            posicion += 2
        else:
            posicion += 1
    exigir_regla = "--exigir-regla" in argumentos
    firma = None
    clave = None
    tiene_clave = "--clave" in argumentos
    tiene_firma = "--firma" in argumentos
    if tiene_clave != tiene_firma:
        print("entrada-invalida | --clave y --firma se dan juntas: una firma sin su clave no se coteja")
        return 2
    try:
        with open(ruta, "r", encoding="utf-8") as flujo:
            datos = _json.load(flujo)
        if not exigir_regla and isinstance(datos, dict):
            exigir_regla = str(datos.get("formato", "")) == "recibo-de-composicion/2"
        if tiene_clave:
            clave = _leer_hex(argumentos[argumentos.index("--clave") + 1], "la clave publica", 32)
            firma = _leer_hex(argumentos[argumentos.index("--firma") + 1], "la firma", 64)
        codigo, lineas, _ = verificar(
            datos, manifiesto, ausente, portador, nombre, reglas, exigir_regla, firma, clave, prefijo
        )
    except EntradaInvalida as fallo:
        print("entrada-invalida | %s" % fallo)
        return 2
    except (OSError, ValueError) as fallo:
        print("entrada-invalida | %s" % fallo)
        return 2
    return _publicar(codigo, lineas)


if __name__ == "__main__":
    _sys.exit(main(tuple(_sys.argv[1:])))
