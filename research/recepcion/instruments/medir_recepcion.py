#!/usr/bin/env python3
"""medir_recepcion.py — cuarta etapa del embudo: ¿alguien leyó lo publicado?

El embudo medido hasta hoy tiene tres etapas: candidato (AST) -> ruptura
(ejecucion real) -> consumidor (busqueda publica). Le falta la cuarta: la
recepcion. Sin ella, "estamos ganando presencia" es una opinion, no un estado.

Reglas que este instrumento NO negocia:

1. Un clon no es un lector. Se publica aparte y nunca se suma a los lectores.
   Medido 17-Nov-2026: 488 clones y 168 unicos frente a 2 vistas en 14 dias
   (ratio 244:1). Ninguna audiencia humana produce eso: es rastreo automatico.

   Parte de ese rastreo es la huella propia: `architecture-audit.yml` clona este
   repositorio dos veces por corrida (`actions/checkout` mas el `git fetch
   --depth=1` que baja el motor) y `ci.yml` una por job, con dos jobs. Pero la
   huella NO explica el conteo, y afirmarlo seria el mismo defecto que este
   instrumento cura. Medido 17-Nov-2026 sobre 13..16-Nov, donde viven 456 de los
   488 clones: 87 corridas en total, 54 de los dos flujos que clonan. Maximo
   razonable 108 clones; contando las 87 como si todas clonaran dos veces, 174.
   Contra 456 medidos, el CI cubre entre el 24 % y el 38 %. Sobre los 14 dias el
   techo es 2 x 121 = 242 contra 488, y esa cuenta cruza ventanas: se publica
   como tope, no como cifra. Y la relacion no es monotona: el 15-Nov, con 4
   corridas, produjo 136 clones (34 por corrida). Un dato que no encaja se
   declara, no se absorbe.

   Lo que si queda establecido, y no depende del duenno: los 456 de 488
   ocurrieron ANTES del tag v0.1.0 y del articulo. Por eso toda fila CLON se
   publica junto a `runs_ci` -- clase HUELLA_PROPIA, no contable -- y junto a su
   cobertura (ver `cobertura_huella`). Sin esas dos cifras el conteo de clones se
   lee como si midiera al sujeto cuando a lo sumo acota al observador.

2. En Zenodo, la clave agregada `downloads` de una version hereda el total del
   concepto. La cifra propia de la version es `version_downloads`. Usar la
   primera en una tabla por version cuenta doble. Medido 17-Nov-2026: v0.2.0
   declara downloads=1 y version_downloads=0 -- el zip nuevo no se ha
   descargado nunca, y el 1 es del v0.1.0.

3. `clones` ya contiene `clones_unicos`: sumarlos inventa clones que no
   existen. Se publican en dos clases distintas y no se agregan entre si.

4. Superficie ilegible => NO_MEDIDO. Nunca 0. Un cero por fallo de red es la
   mentira estadistica que este corpus prohibe.

5. dev.to es una superficie DISTINTA de github y zenodo. Sus clases son
   LECTOR_DEVTO y SENAL_DEVTO y NO se suman a LECTOR/SENAL. Motivo medido: quien
   lee el articulo no es quien vio el repositorio. Sumarlos inventa una
   audiencia; y como `page_views_count` exige credencial de autor, sumarlo
   degradaria el LECTOR medido (2) a NO_MEDIDO y borraria la linea base.

6. `page_views_count` de dev.to solo viaja con llave de autor. Sin
   DEVTO_API_KEY no hay cifra: NO_MEDIDO, jamas 0. Las reacciones y los
   comentarios si son publicos y se miden igual.

7. Ninguna fila certifica que la pieza este publicada si no se mide. La fila
   ESTADO_PIEZA publica `publicado` y `horas_desde_publicacion` para que la
   ventana de una prediccion sea auditable desde la tabla y no desde la prosa.
   Medido 17-Nov-2026: un pre-registro declaro "la publicacion no ha ocurrido"
   365 s despues de que ocurriera.

8. La cabecera se escribe una sola vez. Un TSV append-only con dos cabeceras y
   una linea en blanco parte cualquier parser. Medido 17-Nov-2026: RECEPCION.tsv
   tenia cabecera en la linea 1 y en la 12.

9. La regla sellada en la enmienda 4B decide sobre `vistas_pagina` UNICAS, y esta
   tabla publicaba el conteo total bajo ese mismo nombre. Medido 17-Nov-2026: la
   fila decia `github vistas_pagina 2`, que era `count` -- coincidia con
   `uniques` solo porque con dos visitas las dos cifras son la misma. En el
   umbral (15) divergen, y ahi el nombre compartido decidiria la rama equivocada.
   Se publica `vistas_pagina_unicas` en clase POBLACION, que NO es contable:
   sumarla a LECTOR contaria dos veces al mismo lector. El umbral no se movio; se
   alineo el instrumento al nombre que la regla ya tenia.

10. `github.com` como referrer es navegacion DENTRO de github, no una puerta.
    Medido 17-Nov-2026: el unico referrer de la ventana era `github.com` con 1
    visita. Contarlo como puerta externa habria disparado la rama A con cero
    trafico de fuera -- es decir, habria declarado "hay puerta" justo cuando la
    puerta es lo que falta.

11. La regla del 19-Nov se aplica con `decidir()`, no a mano el dia del corte.
    Una consecuencia evaluada a mano sobre dos comandos y ocho columnas es una
    consecuencia que se puede leer mal. La rama D (NO_MEDIDO) no es un veredicto
    sobre el objeto: es un fallo del instrumento y se reejecuta.

12. `page_views_count` NO viaja por `/api/articles/<id>`, ni siquiera con la llave
    del autor. Medido 17-Nov-2026 sobre el articulo 5059635: la ruta del articulo
    devuelve el campo en `null` con llave y sin llave, mientras que la coleccion
    del autor (`/api/articles/me/published`) devuelve 16. Es decir: la cifra
    existia y el lector pedia la puerta equivocada. Leer la ruta equivocada no da
    un cero, da NO_MEDIDO -- y con P3 en cero la regla 4B no puede separar la
    rama A de la B, asi que el dia del corte habria devuelto rama D para siempre:
    un instrumento caido disfrazado de prudencia. Sin DEVTO_PAGINA_MAX la
    coleccion se recorre entera.

13. La llave de dev.to NO se hereda del entorno: se lee del archivo que declara
    `--llave-devto`. Medido 17-Nov-2026 en `~/primer/.env.local`: sourcear ese
    archivo para obtener `DEV_TO_API_KEY` exporta tambien un `GITHUB_TOKEN` de 40
    caracteres que la API rechaza (`Bad credentials`), de modo que el instrumento
    medía dev.to y perdia github en el mismo acto -- y el veredicto salia RAMA D
    con las dos mitades caidas por causas distintas y ninguna visible. Por eso
    `--llave-devto` saca UNA variable de UN archivo y no exporta nada mas: la
    credencial que entra es la que se pidio, y queda auditada en una linea
    (`n caracteres, prefijo xxxx`) sin publicar el valor. `DEVTO_API_KEY` del
    entorno sigue valiendo para CI, donde no hay archivo que leer.

Uso:
    medir_recepcion.py --recid 24323318 --repo alexisromtz-lab/auditor-toolkit --articulo 5059635
    medir_recepcion.py --recid 24323318 --repo alexisromtz-lab/auditor-toolkit
    medir_recepcion.py --repo alexisromtz-lab/auditor-toolkit --canal
    medir_recepcion.py --repo alexisromtz-lab/auditor-toolkit --articulo 5059635 --veredicto
    medir_recepcion.py --repo alexisromtz-lab/auditor-toolkit --articulo 5059635 --veredicto --llave-devto ~/primer/.env.local
    medir_recepcion.py --self-test
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ESPERA_S = 20
DIAS_VENTANA_GITHUB = 14     # la API de trafico devuelve una ventana movil
VENTANA_GITHUB = "14d"       # la API de trafico devuelve una ventana movil
VENTANA_ZENODO = "lifetime"  # los stats de Zenodo son acumulados
VENTANA_DEVTO = "lifetime"   # reacciones y comentarios son acumulados

MEDIDO = "MEDIDO"
NO_MEDIDO = "NO_MEDIDO"

RC_ARGUMENTOS = 20  # el contrato del corpus reserva 2 para NO_MEDIDO

# Clase de la cifra que DECIDE. No entra en CLASES_CONTABLES: sumarla a LECTOR
# contaria dos veces al mismo lector (ver regla 9 del docstring).
POBLACION = "POBLACION"
UMBRAL_POBLACION = 15  # vistas unicas del repositorio, sellado en la enmienda 4B
UMBRAL_DEVTO = 50      # vistas del articulo, sellado en la enmienda 4B
REFERRER_INTERNO = "github.com"

# `page_views_count` solo existe en la coleccion del autor (regla 12 del
# docstring). 100 por pagina es el maximo publicado por dev.to; el tope de
# paginas evita un bucle infinito si la API ignorase el parametro.
DEVTO_POR_PAGINA = 100
DEVTO_PAGINA_MAX = 20


class _ParserDeContrato(argparse.ArgumentParser):
    """argparse sale con 2; aqui 2 significa NO_MEDIDO, no "argumento malo"."""

    def error(self, mensaje: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(RC_ARGUMENTOS, f"{self.prog}: error: {mensaje}\n")


# ---------------------------------------------------------------- transporte


def _json_remoto(url: str, cabeceras: dict | None = None) -> dict | list:
    peticion = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "platino-recepcion/1",
                 **(cabeceras or {})},
    )
    with urllib.request.urlopen(peticion, timeout=ESPERA_S) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def _entorno_gh(limpio: bool) -> dict:
    """Entorno para `gh`. `limpio=True` retira las credenciales heredadas.

    Regla 13: un `GITHUB_TOKEN` muerto en el entorno gana sobre la sesion de `gh`
    y convierte cada lectura en 401 -- medido 17-Nov-2026. Si el primer intento
    falla se reintenta sin ellas, que es como `gh` vuelve a su credencial propia.
    """
    if not limpio:
        return dict(os.environ)
    return {clave: valor for clave, valor in os.environ.items()
            if clave not in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN")}


def _gh(args: list[str]) -> subprocess.CompletedProcess | None:
    """Ejecuta `gh` con la credencial del entorno; si falla, sin ella."""
    for limpio in (False, True):
        if limpio and not ({"GH_TOKEN", "GITHUB_TOKEN"} & set(os.environ)):
            break  # no habia nada heredado que retirar
        try:
            proceso = subprocess.run(
                ["gh", *args],
                capture_output=True,
                text=True,
                timeout=ESPERA_S,
                env=_entorno_gh(limpio),
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if proceso.returncode == 0:
            return proceso
    return None


def _json_gh(ruta: str) -> dict | None:
    """GitHub exige credencial; si no la hay, devuelve None (NO_MEDIDO)."""
    proceso = _gh(["api", f"repos/{ruta}"])
    if proceso is None:
        return None
    try:
        return json.loads(proceso.stdout)
    except json.JSONDecodeError:
        return None


def _gh_jq(ruta: str, filtro: str) -> str | None:
    """Igual que _json_gh pero deja que `gh` aplique el filtro en el borde."""
    proceso = _gh(["api", f"repos/{ruta}", "--jq", filtro])
    if proceso is None:
        return None
    return proceso.stdout.strip() or None


def contar_corridas(repo: str) -> int | None:
    """Corridas de CI del propio repo dentro de la misma ventana que los clones.

    Sin esta co-variable el conteo de clones no es interpretable: mide la huella
    del observador. Ver la regla 1 del docstring.
    """
    desde = (datetime.now(timezone.utc) - timedelta(days=DIAS_VENTANA_GITHUB)).strftime("%Y-%m-%d")
    crudo = _gh_jq(f"{repo}/actions/runs?created=%3E%3D{desde}&per_page=1", ".total_count")
    if crudo is None:
        return None
    try:
        return int(crudo)
    except ValueError:
        return None


def cobertura_huella(corridas: int | None, clones: int | None) -> float | None:
    """Fraccion de CLON que el propio CI puede explicar COMO MAXIMO (2 por corrida).

    Es un techo generoso, no una medicion de duenno: la API de trafico no dice
    quien clono. Y cero clones no es cobertura 1: una poblacion vacia no tiene
    denominador (regla 8 del self-test).
    """
    if corridas is None or clones is None or clones <= 0:
        return None
    return round((2 * corridas) / clones, 3)


def leer_canal(repo: str) -> dict:
    """De donde vienen las visitas que SI hubo: referrers y rutas populares.

    Es el lector de la rama C del pre-registro del 19-Nov-2026: cuando no hay
    poblacion, el acto siguiente no es escribir mas ni empaquetar -- es nombrar
    el canal. Trafico de los ultimos 14 dias, solo lectura.
    """
    referrers = _json_gh(f"{repo}/traffic/popular/referrers")
    rutas = _json_gh(f"{repo}/traffic/popular/paths")
    return {
        "referrers": None if referrers is None else [
            (f.get("referrer"), f.get("count"), f.get("uniques")) for f in referrers],
        "rutas": None if rutas is None else [
            (f.get("path"), f.get("count"), f.get("uniques")) for f in rutas],
    }


def formatear_canal(canal: dict) -> list[str]:
    """Lineas del canal. Un NO_MEDIDO se imprime como tal; vacio no es cero."""
    lineas = []
    for titulo in ("referrers", "rutas"):
        filas = canal.get(titulo)
        if filas is None:
            lineas.append(f"  {titulo.ljust(9)} NO_MEDIDO")
        elif not filas:
            lineas.append(f"  {titulo.ljust(9)} (vacio: nadie llego por aqui)")
        else:
            for etiqueta, visitas, unicos in filas[:5]:
                lineas.append(
                    f"  {titulo.ljust(9)} {str(etiqueta)[:46].ljust(46)} {visitas:>6} {unicos:>6}"
                )
    return lineas


def es_externo(referrer) -> bool:
    """Un referrer de github.com es navegacion interna, no una puerta de entrada.

    Medido 17-Nov-2026: el unico referrer de la ventana era `github.com`. Leerlo
    como puerta externa declararia que habia puerta justo cuando la puerta es lo
    que falta (regla 10 del docstring).
    """
    nombre = str(referrer or "").strip().lower()
    if not nombre:
        return False
    return not (nombre == REFERRER_INTERNO or nombre.endswith("." + REFERRER_INTERNO))


def referrers_externos(canal: dict) -> tuple[int, int] | None:
    """(referrers externos, visitas unicas suyas) o None si el canal no se leyo.

    Vacio medido devuelve (0, 0): "nadie llego de fuera" es un hecho medido, no
    una ausencia de medicion.
    """
    filas = canal.get("referrers")
    if filas is None:
        return None
    externos = [(visitas, unicos) for etiqueta, visitas, unicos in filas if es_externo(etiqueta)]
    return (len(externos), sum(unicos or 0 for _visitas, unicos in externos))


def resumen_puerta(canal: dict) -> str:
    """Una linea con lo que la rama A necesita saber: hay puerta o no hay."""
    externos = referrers_externos(canal)
    if externos is None:
        return "  puerta externa NO_MEDIDA: sin referrers no se sabe si hay puerta."
    cuantos, unicos = externos
    if cuantos == 0:
        return ("  puerta externa: 0 referrers externos. github.com es navegacion "
                "interna, no una puerta.")
    return f"  puerta externa: {cuantos} referrer(s) externo(s), {unicos} visita(s) unica(s)."


# ------------------------------------------------------------------ lectura


def leer_zenodo(recid: int) -> list[dict]:
    """Una fila por version. Usa version_* y no la clave agregada."""
    documento = _json_remoto(f"https://zenodo.org/api/records/{recid}/versions")
    filas = []
    for entrada in documento.get("hits", {}).get("hits", []):
        metadatos = entrada.get("metadata", {}) or {}
        stats = entrada.get("stats", {}) or {}
        filas.append(
            {
                "id": entrada.get("id"),
                "version": metadatos.get("version") or "NO_ETIQUETADA",
                "doi": entrada.get("doi"),
                "descargas": stats.get("version_downloads"),
                "vistas": stats.get("version_views"),
            }
        )
    return filas


def leer_github(repo: str) -> dict:
    base = _json_gh(repo)
    vistas = _json_gh(f"{repo}/traffic/views")
    clones = _json_gh(f"{repo}/traffic/clones")
    return {
        "estrellas": None if base is None else base.get("stargazers_count"),
        "forks": None if base is None else base.get("forks_count"),
        "vistas": None if vistas is None else vistas.get("count"),
        "vistas_unicas": None if vistas is None else vistas.get("uniques"),
        "clones": None if clones is None else clones.get("count"),
        "clones_unicos": None if clones is None else clones.get("uniques"),
        "corridas": contar_corridas(repo),
    }


def leer_llave_devto(ruta: str | os.PathLike) -> str | None:
    """Saca `DEV_TO_API_KEY` del archivo y no exporta ninguna otra variable.

    Regla 13 del docstring: sourcear un `.env` ajeno trae credenciales que no se
    pidieron -- medido 17-Nov-2026, un `GITHUB_TOKEN` muerto apago la mitad github
    del instrumento. Aqui entra una sola llave y por un solo camino.
    """
    try:
        texto = Path(ruta).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for linea in texto.splitlines():
        limpia = linea.strip()
        if not limpia.startswith("DEV_TO_API_KEY="):
            continue
        valor = limpia.split("=", 1)[1].strip()
        for comilla in ("'", '"'):
            if len(valor) >= 2 and valor.startswith(comilla) and valor.endswith(comilla):
                valor = valor[1:-1].strip()
        return valor or None
    return None


def procedencia_llave(llave: str | None, origen: str | None) -> str:
    """Audita la credencial sin publicarla: nombre, longitud y prefijo de 4."""
    if not llave:
        return "  llave dev.to: NO_MEDIDA (sin --llave-devto ni DEVTO_API_KEY)"
    return f"  llave dev.to: {len(llave)} caracteres, prefijo {llave[:4]}... (de {origen})"


def url_coleccion_devto(pagina: int) -> str:
    """Ruta que SI publica `page_views_count`. La del articulo no lo publica."""
    return (f"https://dev.to/api/articles/me/published"
            f"?per_page={DEVTO_POR_PAGINA}&page={pagina}")


def _vistas_devto(articulo: int, llave: str | None = None) -> int | None:
    """`page_views_count` solo viaja en la coleccion del autor. Sin llave, NO_MEDIDO.

    Medido 17-Nov-2026: `/api/articles/<id>` devuelve el campo en `null` con llave
    y sin llave -- la ruta no lo publica, no es que falte permiso. Pedirlo ahi no
    da un cero: da NO_MEDIDO, que es lo que la regla 4B lee para no decidir.
    """
    if llave is None:
        llave = os.environ.get("DEVTO_API_KEY")
    if not llave:
        return None
    cabeceras = {"api-key": llave}
    for pagina in range(1, DEVTO_PAGINA_MAX + 1):
        try:
            coleccion = _json_remoto(url_coleccion_devto(pagina), cabeceras)
        except Exception:  # llave muerta, red caida o 401: NO_MEDIDO
            return None
        if not isinstance(coleccion, list):
            return None
        for entrada in coleccion:
            if isinstance(entrada, dict) and entrada.get("id") == articulo:
                return entrada.get("page_views_count")
        if len(coleccion) < DEVTO_POR_PAGINA:
            break
    return None


def leer_devto(articulo: int, llave: str | None = None) -> dict:
    """Superficie publica: reacciones y comentarios. Vistas exigen credencial.

    `alcanzable` separa "no publicado" (0 medido) de "no leido" (NO_MEDIDO).
    """
    try:
        publico = _json_remoto(f"https://dev.to/api/articles/{articulo}")
    except Exception:  # inalcanzable o 404: NO_MEDIDO, no cero
        return {"alcanzable": False, "publicado": None, "reacciones": None,
                "comentarios": None, "vistas": None}
    return {
        "alcanzable": True,
        "publicado": publico.get("published_at"),
        "reacciones": publico.get("positive_reactions_count"),
        "comentarios": publico.get("comments_count"),
        "vistas": _vistas_devto(articulo, llave),
    }


# ---------------------------------------------------------------- agregacion


def celda(superficie: str, metrica: str, valor, unidad: str, clase: str, ventana: str):
    """Una fila de la tabla. valor None => NO_MEDIDO, jamas 0."""
    return {
        "superficie": superficie,
        "metrica": metrica,
        "valor": valor,
        "unidad": unidad,
        "clase": clase,
        "ventana": ventana,
        "estado": NO_MEDIDO if valor is None else MEDIDO,
    }


def _horas_desde(marca_iso: str | None) -> float | None:
    """Horas transcurridas desde una marca ISO. Hace auditable la ventana."""
    if not marca_iso:
        return None
    try:
        marca = datetime.fromisoformat(marca_iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    if marca.tzinfo is None:
        marca = marca.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - marca).total_seconds() / 3600.0, 2)


def construir_filas(zenodo: list[dict], github: dict, devto: dict | None = None) -> list[dict]:
    filas = []
    for version in zenodo:
        etiqueta = f"zenodo/{version['version']}"
        filas.append(
            celda(etiqueta, "descargas_zip", version["descargas"], "descarga", "DESCARGA", VENTANA_ZENODO)
        )
        filas.append(
            celda(etiqueta, "vistas_registro", version["vistas"], "vista", "LECTOR", VENTANA_ZENODO)
        )
    filas.append(celda("github", "vistas_pagina", github["vistas"], "vista", "LECTOR", VENTANA_GITHUB))
    # La cifra que decide la regla del 19-N. Clase propia y no contable: el
    # conteo y los unicos son el mismo lector dos veces (regla 9 del docstring).
    filas.append(celda("github", "vistas_pagina_unicas", github["vistas_unicas"], "vista", POBLACION, VENTANA_GITHUB))
    filas.append(celda("github", "estrellas", github["estrellas"], "estrella", "SENAL", VENTANA_GITHUB))
    filas.append(celda("github", "forks", github["forks"], "fork", "SENAL", VENTANA_GITHUB))
    # Los clones se miden, se publican y NO se suman: no son lectores.
    filas.append(celda("github", "clones", github["clones"], "clon", "CLON", VENTANA_GITHUB))
    filas.append(celda("github", "clones_unicos", github["clones_unicos"], "clon_unico", "CLON_UNICO", VENTANA_GITHUB))
    # Co-variable del clon: la huella del propio CI. No es clase contable.
    filas.append(celda("github", "runs_ci", github.get("corridas"), "corrida", "HUELLA_PROPIA", VENTANA_GITHUB))
    if devto is not None:
        # Clases propias: no se suman a LECTOR/SENAL (ver regla 5 del docstring).
        filas.append(celda("devto", "vistas_pagina", devto["vistas"], "vista", "LECTOR_DEVTO", VENTANA_DEVTO))
        filas.append(celda("devto", "reacciones", devto["reacciones"], "reaccion", "SENAL_DEVTO", VENTANA_DEVTO))
        filas.append(celda("devto", "comentarios", devto["comentarios"], "comentario", "SENAL_DEVTO", VENTANA_DEVTO))
        if devto["alcanzable"]:
            publicado = 1 if devto["publicado"] else 0
            horas = _horas_desde(devto["publicado"])
        else:
            publicado = None
            horas = None
        filas.append(celda("devto", "publicado", publicado, "booleano", "ESTADO_PIEZA", VENTANA_DEVTO))
        filas.append(celda("devto", "horas_desde_publicacion", horas, "hora", "ESTADO_PIEZA", VENTANA_DEVTO))
    return filas


CLASES_CONTABLES = ("LECTOR", "DESCARGA", "SENAL", "CLON", "CLON_UNICO",
                    "LECTOR_DEVTO", "SENAL_DEVTO")


def totalizar(filas: list[dict], pedidas=None) -> dict:
    """Suma por clase. Un NO_MEDIDO contamina su total con None, no con 0.

    Con `pedidas` se publica solo lo que se pregunto: una clase pedida sin filas
    es NO_MEDIDO, jamas 0. Un cero de poblacion vacia no es un cero medido.
    """
    presentes = {f["clase"] for f in filas if f["clase"] in CLASES_CONTABLES}
    clases = set(CLASES_CONTABLES) if pedidas is None else (presentes | set(pedidas))
    totales: dict[str, int | None] = {}
    for clase in CLASES_CONTABLES:
        if clase not in clases:
            continue
        del_grupo = [f for f in filas if f["clase"] == clase]
        if any(f["estado"] == NO_MEDIDO for f in del_grupo):
            totales[clase] = None
        elif del_grupo:
            totales[clase] = sum(f["valor"] for f in del_grupo)
        else:
            totales[clase] = None
    return totales


# ------------------------------------------------------------------ salidas

CABECERA = "fecha_hora\tsuperficie\tmetrica\tvalor\tunidad\tclase\tventana\testado"


def a_tsv(filas: list[dict], momento: str, con_cabecera: bool = True) -> str:
    """Cabecera solo la primera vez: dos cabeceras parten cualquier parser."""
    lineas = [CABECERA] if con_cabecera else []
    for fila in filas:
        valor = "NO_MEDIDO" if fila["valor"] is None else str(fila["valor"])
        lineas.append(
            "\t".join(
                [
                    momento,
                    fila["superficie"],
                    fila["metrica"],
                    valor,
                    fila["unidad"],
                    fila["clase"],
                    fila["ventana"],
                    fila["estado"],
                ]
            )
        )
    return "\n".join(lineas) + "\n"


def _valor_superficie(filas: list[dict], superficie: str, metrica: str):
    """Valor medido de una metrica de una superficie, o None. No totaliza: lee la fila."""
    for fila in filas:
        if fila["superficie"] == superficie and fila["metrica"] == metrica:
            return fila["valor"]
    return None


def _valor_github(filas: list[dict], metrica: str):
    return _valor_superficie(filas, "github", metrica)


def _entrada(filas: list[dict], superficie: str, metrica: str, umbral: int) -> str:
    """Una linea de las entradas de la regla, con su umbral y su estado.

    `NO_PEDIDA` no es `NO_MEDIDO`: la primera es una decision del operador, la
    segunda un fallo. La rama D es la misma, pero el remedio no.
    """
    for fila in filas:
        if fila["superficie"] == superficie and fila["metrica"] == metrica:
            valor = "NO_MEDIDO" if fila["valor"] is None else f"{fila['valor']:,}"
            return f"  {metrica.ljust(30)}{valor.rjust(10)}   umbral >= {umbral}"
    return f"  {metrica.ljust(30)}{'NO_PEDIDA'.rjust(10)}   umbral >= {umbral}"


def decidir(filas: list[dict], canal: dict | None) -> tuple[str, str]:
    """Aplica la regla sellada en la enmienda 4B. Devuelve (rama, motivo).

    Decide sobre vistas UNICAS y sobre referrers externos. CLON no decide nada
    en ninguna rama: es la huella del observador, no del sujeto.
    """
    p1 = _valor_superficie(filas, "github", "vistas_pagina_unicas")
    p4 = _valor_superficie(filas, "devto", "vistas_pagina")
    p3 = referrers_externos(canal) if canal is not None else None

    if p1 is None:
        return ("D", "P1 (vistas_pagina_unicas) NO_MEDIDA: sin poblacion no hay rama. Reejecutar.")
    if p1 < UMBRAL_POBLACION:
        return ("C", f"P1={p1} < {UMBRAL_POBLACION}: no hay poblacion. El acto es medir el "
                     "canal (--canal), no escribir mas ni empaquetar.")
    if (p3 is not None and p3[0] >= 1) or (p4 is not None and p4 >= UMBRAL_DEVTO):
        return ("A", f"P1={p1} con puerta: hay poblacion y hay puerta. Empaquetar la GitHub Action.")
    if p3 is None or p4 is None:
        falta = "P3 (referrers externos)" if p3 is None else "P4 (vistas de dev.to)"
        return ("D", f"P1={p1} pero {falta} NO_MEDIDA: no se puede separar A de B. Reejecutar.")
    return ("B", f"P1={p1} sin puerta (P3={p3[0]}, P4={p4}): hay poblacion y falta la puerta, "
                 "no el producto.")


def imprimir_veredicto(rama: str, motivo: str, filas: list[dict], canal: dict | None) -> None:
    print("  ENTRADAS DE LA REGLA (enmienda 4B, sellada 2026-11-17)")
    print(_entrada(filas, "github", "vistas_pagina_unicas", UMBRAL_POBLACION))
    externos = referrers_externos(canal) if canal is not None else None
    texto_p3 = "NO_MEDIDA" if externos is None else f"{externos[0]:,}"
    print(f"  {'referrers_externos'.ljust(30)}{texto_p3.rjust(10)}   umbral >= 1")
    print(_entrada(filas, "devto", "vistas_pagina", UMBRAL_DEVTO))
    print()
    print("  RAMA " + rama + ": " + motivo)


def imprimir_resumen(filas: list[dict], totales: dict) -> None:
    # La cabecera manda: "superficie" mide mas que cualquier nombre de superficie
    # corto y sin esto el encabezado se come la columna de al lado.
    ancho = max(len("superficie"), max(len(f["superficie"]) for f in filas)) + 2
    print(f"{'superficie'.ljust(ancho)}{'metrica'.ljust(20)}{'valor'.rjust(10)}  {'ventana'.ljust(9)}estado")
    print("-" * (ancho + 48))
    for fila in filas:
        valor = "NO_MEDIDO" if fila["valor"] is None else f"{fila['valor']:,}"
        print(
            fila["superficie"].ljust(ancho)
            + fila["metrica"].ljust(20)
            + valor.rjust(10)
            + "  "
            + fila["ventana"].ljust(9)
            + fila["estado"]
        )
    print()
    for clase, valor in totales.items():
        texto = "NO_MEDIDO" if valor is None else f"{valor:,}"
        print(f"  {clase.ljust(20)}{texto.rjust(10)}")
    print()
    print("  CLON y CLON_UNICO se publican aparte: NO se suman a LECTOR")
    print("  ni entre si (un unico ya esta contenido en el conteo).")
    print("  HUELLA_PROPIA (runs_ci) es el PISO medido del rastreo propio, no su")
    print("  explicacion: CLON no se resta solo, se lee contra esa fila y su cobertura.")
    cobertura = cobertura_huella(_valor_github(filas, "runs_ci"), _valor_github(filas, "clones"))
    if cobertura is None:
        print("  cobertura del CI: NO_MEDIDA (falta runs_ci o clones, o no hubo clones).")
    else:
        print(f"  cobertura del CI: como maximo {cobertura:.0%} de CLON. El resto NO tiene")
        print("  duenno medido: la API de trafico no dice quien clono.")
    print("  LECTOR_DEVTO y SENAL_DEVTO son otra superficie y NO se suman a LECTOR/SENAL.")


# --------------------------------------------------------------- self-test


def self_test() -> int:
    fallos: list[str] = []
    cuentas: list[str] = []

    def comprobar(nombre: str, obtenido, esperado) -> None:
        cuentas.append(nombre)
        if obtenido != esperado:
            fallos.append(f"{nombre}: esperado {esperado!r}, obtenido {obtenido!r}")

    # 1. Cero medido es un hecho, no una ausencia.
    ceros = [celda("z", "descargas_zip", 0, "descarga", "DESCARGA", VENTANA_ZENODO)]
    comprobar("cero medido", totalizar(ceros)["DESCARGA"], 0)
    comprobar("cero estado", ceros[0]["estado"], MEDIDO)

    # 2. Fallo de red => NO_MEDIDO, nunca 0.
    caido = [celda("z", "descargas_zip", None, "descarga", "DESCARGA", VENTANA_ZENODO)]
    comprobar("fallo total", totalizar(caido)["DESCARGA"], None)
    comprobar("fallo estado", caido[0]["estado"], NO_MEDIDO)

    # 3. Un NO_MEDIDO contaminado con ceros sigue siendo NO_MEDIDO.
    mixto = [
        celda("a", "vistas", 5, "vista", "LECTOR", VENTANA_ZENODO),
        celda("b", "vistas", None, "vista", "LECTOR", VENTANA_ZENODO),
    ]
    comprobar("mixto", totalizar(mixto)["LECTOR"], None)

    # 4. Los clones nunca entran en LECTOR.
    github = {"estrellas": 0, "forks": 0, "vistas": 2, "vistas_unicas": 2, "clones": 488, "clones_unicos": 168}
    filas = construir_filas([], github)
    totales = totalizar(filas)
    comprobar("clon fuera de lector", totales["LECTOR"], 2)
    comprobar("clon conteo", totales["CLON"], 488)
    comprobar("clon unico", totales["CLON_UNICO"], 168)
    comprobar("no hay clase agregada de clones", "CLON_NO_ATRIBUIDO" in totales, False)

    # 5. Por version se usa version_*, no la clave agregada heredada.
    heredada = [{"id": 1, "version": "v0.2.0", "doi": "x", "descargas": 0, "vistas": 0}]
    filas5 = construir_filas(heredada, {"estrellas": None, "forks": None, "vistas": None,
                                        "vistas_unicas": None, "clones": None, "clones_unicos": None})
    comprobar("version propia", filas5[0]["valor"], 0)
    comprobar("github caido", totales_github_caido(filas5), None)

    # 6. dev.to inalcanzable NO contamina LECTOR ni se lee como cero.
    caido_devto = {"alcanzable": False, "publicado": None, "reacciones": None,
                   "comentarios": None, "vistas": None}
    filas6 = construir_filas([], github, caido_devto)
    totales6 = totalizar(filas6)
    comprobar("devto no contamina lector", totales6["LECTOR"], 2)
    comprobar("devto caido", totales6["LECTOR_DEVTO"], None)
    comprobar("devto publicado NO_MEDIDO", [f["estado"] for f in filas6
                                            if f["metrica"] == "publicado"][0], NO_MEDIDO)

    # 7. Reacciones de dev.to y estrellas de github son poblaciones distintas.
    vivo_devto = {"alcanzable": True, "publicado": "2026-11-17T19:24:53Z",
                  "reacciones": 7, "comentarios": 2, "vistas": None}
    filas7 = construir_filas([], github, vivo_devto)
    totales7 = totalizar(filas7)
    comprobar("senal github intacta", totales7["SENAL"], 0)
    comprobar("senal devto propia", totales7["SENAL_DEVTO"], 9)
    comprobar("vistas devto sin llave", totales7["LECTOR_DEVTO"], None)
    comprobar("publicado medido", [f["valor"] for f in filas7
                                   if f["metrica"] == "publicado"][0], 1)

    # 8. Clase pedida sin filas => NO_MEDIDO. Un cero de poblacion vacia no es
    #    un cero medido (defecto medido en el control negativo de 17-Nov-2026).
    comprobar("clase pedida sin filas", totalizar(ceros, {"DESCARGA", "CLON_UNICO"})["CLON_UNICO"], None)
    comprobar("clase no pedida no se publica", "SENAL" in totalizar(ceros, {"DESCARGA"}), False)

    # 9. La cabecera se escribe una sola vez: dos cabeceras parten cualquier
    #    parser (defecto medido en RECEPCION.tsv el 17-Nov-2026, lineas 1 y 12).
    comprobar("cabecera primera vez", a_tsv(ceros, "t").count(CABECERA), 1)
    comprobar("cabecera anexada", a_tsv(ceros, "t", con_cabecera=False).count(CABECERA), 0)

    # 10. La huella del propio CI no es fila contable. Cada corrida clona el
    #     repo, asi que CLON se lee contra runs_ci y nunca se suma ni se resta
    #     solo (medido 17-Nov-2026: 87 corridas y 456 clones antes de publicar).
    con_huella = dict(github, corridas=121)
    totales10 = totalizar(construir_filas([], con_huella))
    comprobar("huella fuera de clon", totales10["CLON"], 488)
    comprobar("huella fuera de lector", totales10["LECTOR"], 2)
    comprobar("huella no es clase contable", "HUELLA_PROPIA" in totales10, False)
    comprobar("corrida sin medir", [f["estado"] for f in construir_filas([], con_huella)
                                    if f["metrica"] == "runs_ci"][0], MEDIDO)
    comprobar("corrida caida NO_MEDIDO", [f["valor"] for f in construir_filas([], github)
                                          if f["metrica"] == "runs_ci"][0], None)

    # 11. La huella del CI es un TECHO, no una explicacion total, y una poblacion
    #     vacia no tiene cobertura. Medido 17-Nov-2026: 24..38 % sobre 13..16-Nov.
    comprobar("cobertura 4 dias", cobertura_huella(87, 456), 0.382)
    comprobar("cobertura 14 dias", cobertura_huella(121, 488), 0.496)
    comprobar("cobertura sin corridas", cobertura_huella(None, 456), None)
    comprobar("cobertura sin clones", cobertura_huella(87, None), None)
    comprobar("cobertura sin poblacion", cobertura_huella(87, 0), None)

    # 12. El canal se imprime con tres estados distintos: NO_MEDIDO (fallo),
    #     vacio (nadie llego) y medido. Confundirlos convierte un fallo en un cero.
    sin_leer = formatear_canal({"referrers": None, "rutas": None})
    comprobar("canal caido NO_MEDIDO", all(linea.endswith("NO_MEDIDO") for linea in sin_leer), True)
    comprobar("canal vacio no es cero", "vacio" in formatear_canal({"referrers": [], "rutas": []})[0], True)
    comprobar("canal medido formatea cifras",
              formatear_canal({"referrers": [("github.com", 7, 3)], "rutas": []})[0].split()[-2:],
              ["7", "3"])

    # 13. La regla decide sobre vistas UNICAS y la tabla publicaba el conteo bajo
    #     ese nombre. Medido 17-Nov-2026: con 2 vistas las dos cifras coinciden, y
    #     por eso nadie noto que la regla nombraba una cifra que no se publicaba.
    con_unicas = {"estrellas": 0, "forks": 0, "vistas": 20, "vistas_unicas": 6,
                  "clones": 488, "clones_unicos": 168, "corridas": 121}
    filas13 = construir_filas([], con_unicas)
    comprobar("unicas publicadas", _valor_superficie(filas13, "github", "vistas_pagina_unicas"), 6)
    comprobar("conteo publicado aparte", _valor_superficie(filas13, "github", "vistas_pagina"), 20)
    comprobar("unicas no se suman a LECTOR", totalizar(filas13)["LECTOR"], 20)
    comprobar("poblacion no es clase contable", POBLACION in totalizar(filas13), False)

    # 14. La regla del 19-N se aplica con `decidir()`, no a mano el dia del corte.
    #     github.com no es puerta: es navegacion interna (medido 17-Nov-2026).
    def rama(vistas_unicas, p4=None, referrers=None):
        g = {"estrellas": 0, "forks": 0, "vistas": vistas_unicas,
             "vistas_unicas": vistas_unicas, "clones": 488, "clones_unicos": 168, "corridas": 121}
        d = None if p4 is None else {"alcanzable": True, "publicado": "2026-11-17T19:24:53Z",
                                     "reacciones": 0, "comentarios": 0, "vistas": p4}
        c = None if referrers is None else {"referrers": referrers, "rutas": []}
        return decidir(construir_filas([], g, d), c)[0]

    comprobar("rama A por puerta externa", rama(15, 0, [("dev.to", 3, 3)]), "A")
    comprobar("rama A por devto", rama(15, 50, []), "A")
    comprobar("rama B sin puerta", rama(15, 10, [("github.com", 9, 9)]), "B")
    comprobar("rama C sin poblacion", rama(14, 500, [("dev.to", 9, 9)]), "C")
    comprobar("rama D sin vistas", rama(None, 10, []), "D")
    comprobar("rama D por puerta no medida", rama(15, 10, None), "D")
    comprobar("github.com no es puerta", es_externo("github.com"), False)
    comprobar("subdominio de github no es puerta", es_externo("gist.github.com"), False)
    comprobar("devto si es puerta", es_externo("dev.to"), True)

    # 15. `page_views_count` viaja por la coleccion del autor, no por el articulo
    #     (medido 17-Nov-2026: la ruta del articulo devuelve null con llave y sin
    #     llave, y la coleccion devuelve 16). Pedir la ruta equivocada no da cero.
    url_coleccion = url_coleccion_devto(1)
    comprobar("la ruta de vistas es la coleccion", "/articles/me/published" in url_coleccion, True)
    comprobar("la ruta de vistas no pide el articulo suelto", "/articles/9" in url_coleccion, False)
    comprobar("la ruta de vistas pagina", "page=1" in url_coleccion, True)
    llave_previa = os.environ.pop("DEVTO_API_KEY", None)
    comprobar("sin llave no hay vistas", _vistas_devto(5059635), None)
    if llave_previa is not None:
        os.environ["DEVTO_API_KEY"] = llave_previa

    # 16. La llave sale de un archivo declarado y de ningun otro sitio (regla 13):
    #     sourcear el `.env` ajeno exporta credenciales que nadie pidio.
    import tempfile

    with tempfile.TemporaryDirectory() as caja:
        archivo = Path(caja) / ".env.local"
        archivo.write_text(
            "# comentario\nGITHUB_TOKEN=muerto\nDEV_TO_API_KEY='clave-de-prueba'\nOTRA=1\n",
            encoding="utf-8",
        )
        comprobar("llave desde archivo", leer_llave_devto(archivo), "clave-de-prueba")
        comprobar("comillas fuera", leer_llave_devto(archivo).startswith("'"), False)
        comprobar("no exporta el archivo", os.environ.get("OTRA"), None)
        comprobar("archivo inexistente", leer_llave_devto(Path(caja) / "no-existe"), None)
        vacio = Path(caja) / "vacio.env"
        vacio.write_text("DEV_TO_API_KEY=\n", encoding="utf-8")
        comprobar("llave vacia es NO_MEDIDO", leer_llave_devto(vacio), None)
    comprobar("procedencia no publica el valor",
              "clave-de-prueba" in procedencia_llave("clave-de-prueba", "x"), False)
    comprobar("procedencia si publica el prefijo",
              "clav..." in procedencia_llave("clave-de-prueba", "x"), True)
    comprobar("gh retira los tokens heredados", "GITHUB_TOKEN" in _entorno_gh(True), False)
    comprobar("gh conserva el resto del entorno", "HOME" in _entorno_gh(True), True)

    # 17. El parser no fabrica ceros ni borra los medidos (reglas 4 y 12): un 0
    #     real es 0, y una ausencia es None. Un cero fabricado convierte la rama D
    #     ("no puedo separar") en rama B ("el cuello es la puerta") el dia del
    #     corte, y el error simetrico -- borrar un 0 real -- tambien la desactiva.
    remoto_previo = globals()["_json_remoto"]

    def vistas_de(payload):
        globals()["_json_remoto"] = lambda url, cabeceras=None: payload
        try:
            return _vistas_devto(5059635, "clave-de-prueba")
        finally:
            globals()["_json_remoto"] = remoto_previo

    comprobar("cero de vistas medido",
              vistas_de([{"id": 5059635, "page_views_count": 0}]), 0)
    comprobar("vistas nulas son NO_MEDIDO",
              vistas_de([{"id": 5059635, "page_views_count": None}]), None)
    comprobar("vistas ausentes son NO_MEDIDO", vistas_de([{"id": 5059635}]), None)
    comprobar("articulo fuera de la coleccion",
              vistas_de([{"id": 1, "page_views_count": 9}]), None)
    comprobar("coleccion vacia", vistas_de([]), None)
    comprobar("coleccion ilegible", vistas_de({"error": "nope"}), None)
    comprobar("entrada no-dict no rompe el lector",
              vistas_de(["basura", {"id": 5059635, "page_views_count": 4}]), 4)
    comprobar("el lector queda restaurado", globals()["_json_remoto"], remoto_previo)

    # 18. La orilla es el transporte, no la fachada. Sustituir `_json_remoto`
    #     mide el parser y deja sin medir lo que de verdad toca la red: por eso
    #     el censo de fronteras (`tests/test_orillas_de_red.py`) publicaba
    #     `urlopen` y `gh` sin orilla y la exencion vencia el 20-Nov-2026. Aqui
    #     se reemplazan los dos transportes reales --`urllib.request.urlopen` y
    #     el lanzador de `gh`-- para que la llamada corra contra un doble.
    urlopen_original = urllib.request.urlopen
    run_original = subprocess.run

    class _Respuesta:
        """Lo minimo que `_json_remoto` usa de la respuesta: `read()`."""

        def __init__(self, carga) -> None:
            self._carga = carga

        def read(self) -> bytes:
            return json.dumps(self._carga).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *_excepcion) -> bool:
            return False

    def urlopen_doble(*_args, **_kwargs):
        return _Respuesta({"metadata": {"id": 7}})

    def run_doble(*_args, **_kwargs):
        return subprocess.CompletedProcess(
            args=[], returncode=0, stdout=json.dumps({"id": 7}), stderr="")

    try:
        urllib.request.urlopen = urlopen_doble
        subprocess.run = run_doble
        comprobar("el transporte http devuelve la carga del doble",
                  _json_remoto("https://ejemplo.mx/registro"), {"metadata": {"id": 7}})
        comprobar("el transporte gh devuelve la carga del doble",
                  _json_gh("repos/ejemplo/x"), {"id": 7})
    finally:
        urllib.request.urlopen = urlopen_original
        subprocess.run = run_original
    comprobar("urlopen queda restaurado",
              urllib.request.urlopen is urlopen_original, True)
    comprobar("el lanzador de gh queda restaurado",
              subprocess.run is run_original, True)

    if fallos:
        print(f"SELF-TEST FALLA: {len(fallos)} defecto(s)")
        for fallo in fallos:
            print(f"  - {fallo}")
        return 1
    # El numero lo dicta la cuenta, no una cadena escrita a mano: un "38/38"
    # literal en un self-test es la misma clase de defecto que este fichero mide
    # (el conteo se queda quieto mientras los canarios crecen).
    total = len(cuentas)
    print(f"SELF-TEST OK: {total}/{total} ({', '.join(cuentas)})")
    return 0


def totales_github_caido(filas: list[dict]) -> int | None:
    return totalizar(filas)["LECTOR"]


# --------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    parser = _ParserDeContrato(description="Mide la recepcion de una pieza publicada.")
    parser.add_argument("--recid", type=int, help="recid de Zenodo (el de la version mas reciente)")
    parser.add_argument("--repo", help="repositorio GitHub en forma owner/nombre")
    parser.add_argument("--articulo", type=int, help="id numerico del articulo en dev.to")
    parser.add_argument("--tsv", help="ruta donde anexar las filas")
    parser.add_argument("--canal", action="store_true",
                        help="nombra el canal de las visitas que si hubo (referrers y rutas)")
    parser.add_argument("--veredicto", action="store_true",
                        help="aplica la regla sellada del 19-Nov (ramas A/B/C/D)")
    parser.add_argument("--llave-devto", metavar="ARCHIVO",
                        help="archivo .env del que se lee DEV_TO_API_KEY y NADA mas")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.llave_devto:
        llave = leer_llave_devto(args.llave_devto)
        if llave is None:
            parser.error(f"--llave-devto: no pude leer DEV_TO_API_KEY de {args.llave_devto}")
        origen = args.llave_devto
    else:
        llave = os.environ.get("DEVTO_API_KEY") or None
        origen = "el entorno" if llave else None

    if args.self_test:
        return self_test()
    if args.canal:
        if not args.repo:
            parser.error("--canal exige --repo")
        canal = leer_canal(args.repo)
        print(f"  canal de {args.repo} (ultimos 14 dias)")
        print(f"  {'':9} {'origen / ruta'.ljust(46)} {'visitas':>6} {'unicos':>6}")
        for linea in formatear_canal(canal):
            print(linea)
        print(resumen_puerta(canal))
        if canal.get("referrers") is None and canal.get("rutas") is None:
            return 2
        return 0
    if args.veredicto:
        if not args.repo:
            parser.error("--veredicto exige --repo")
        github = leer_github(args.repo)
        devto = leer_devto(args.articulo, llave) if args.articulo else None
        filas = construir_filas([], github, devto)
        canal = leer_canal(args.repo)
        rama, motivo = decidir(filas, canal)
        imprimir_veredicto(rama, motivo, filas, canal)
        if args.articulo:
            print(procedencia_llave(llave, origen))
        if rama == "D":
            print("  Un fallo del instrumento no es un veredicto sobre el objeto: se reejecuta.")
            return 2
        return 0
    if not args.recid and not args.repo and not args.articulo:
        parser.error("hace falta --recid, --repo, --articulo, --canal, --veredicto o --self-test")

    zenodo: list[dict] = []
    if args.recid:
        try:
            zenodo = leer_zenodo(args.recid)
        except Exception:  # superficie ilegible: NO_MEDIDO, no cero
            zenodo = [{"version": "NO_LEIDO", "doi": None, "descargas": None, "vistas": None}]

    github = {"estrellas": None, "forks": None, "vistas": None,
              "vistas_unicas": None, "clones": None, "clones_unicos": None,
              "corridas": None}
    if args.repo:
        github = leer_github(args.repo)

    devto = leer_devto(args.articulo, llave) if args.articulo else None

    filas = construir_filas(zenodo, github, devto)
    momento = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pedidas = set()
    if args.recid:
        pedidas |= {"DESCARGA", "LECTOR"}
    if args.repo:
        pedidas |= {"LECTOR", "SENAL", "CLON", "CLON_UNICO"}
    if args.articulo:
        pedidas |= {"LECTOR_DEVTO", "SENAL_DEVTO"}
    imprimir_resumen(filas, totalizar(filas, pedidas))

    if args.tsv:
        nuevo = not os.path.exists(args.tsv)
        with open(args.tsv, "a", encoding="utf-8") as salida:
            salida.write(a_tsv(filas, momento, con_cabecera=nuevo))
        print(f"\n  filas anexadas a {args.tsv}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
