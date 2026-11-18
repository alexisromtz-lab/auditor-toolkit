"""HUELLA-ALCANCE-TEST-20261117 — la etapa 0 del embudo, con sus dos controles.

Un lector de puertas que solo sabe decir rojo no ha demostrado que sepa decir
verde, y uno que imprime "0/1" cuando no pudo leer la pieza miente con la misma
cara que un cero de poblacion vacia. Aqui se ejecuta su self-test y se comprueba
que la tabla publicada conserva las dos propiedades que el defecto del
17-Nov-2026 volvio obligatorias: una pieza que nombra el objeto sin enlazarlo es
HUERFANO, y una pieza ilegible es NO_MEDIDO, nunca HUERFANO.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CARPETA = REPO_ROOT / "research" / "alcance"
INSTRUMENTO = CARPETA / "instruments" / "medir_alcance.py"
TSV = CARPETA / "data" / "ALCANCE.tsv"
BORRADOR = REPO_ROOT / "case_studies" / "devto" / "encontre-2-bugs-reales-en-django-20261117.md"
PRERREGISTRO = REPO_ROOT / "research" / "recepcion" / "PREDICCION_recepcion.txt"
COLUMNAS = [
    "fecha_hora",
    "pieza",
    "huella",
    "objeto",
    "estado",
    "detalle",
    "veredicto",
    "origen",
]
ESTADOS = {"ENLACE", "SOLO_TEXTO", "HUERFANO", "NO_MEDIDO"}
VEREDICTOS = {"ALCANZABLE", "PARCIAL", "SIN_ALCANCE", "NO_MEDIDO"}
ORIGENES = {"divergente", "sin_divergencia", "sin_origen", "origen_ilegible"}
NO_MEDIDO = "NO_MEDIDO"
OBJETO = "https://github.com/alexisromtz-lab/auditor-toolkit"


def _cargar_modulo():
    especificacion = importlib.util.spec_from_file_location("medir_alcance", INSTRUMENTO)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def _filas() -> list[dict]:
    with TSV.open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter="\t"))


def _vigente(filas: list[dict], pieza: str) -> dict | None:
    """La fila mas reciente de una pieza. `None` si la pieza no aparece."""
    de_la_pieza = [f for f in filas if f["pieza"] == pieza]
    if not de_la_pieza:
        return None
    return max(de_la_pieza, key=lambda f: f["fecha_hora"])


def _identidades(filas: list[dict], pieza: str) -> list[str]:
    """Huellas de una pieza en orden, colapsando solo las repeticiones seguidas.

    Colapsar de mas borraria el caso peligroso: una pieza que vuelve a una
    identidad vieja (A -> B -> A) cambio dos veces, y una deduplicacion global
    la dejaria identica a dos lecturas de A. El conjunto de estados no ve la
    diferencia; esta lista si.
    """
    huellas: list[str] = []
    ordenadas = sorted(
        (f for f in filas if f["pieza"] == pieza), key=lambda f: f["fecha_hora"]
    )
    for fila in ordenadas:
        if not huellas or huellas[-1] != fila["huella"]:
            huellas.append(fila["huella"])
    return huellas


def _sha256_12(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def _normalizar_vallas(texto: str) -> str:
    """Lo que la plataforma hace sola: una valla sin lengua pasa a `plaintext`.

    Se alterna apertura y cierre para no confundir el cierre de un bloque
    etiquetado con una apertura sin lengua. Medido 2026-11-18: el borrador
    tiene UNA sola apertura sin lengua, y la plataforma normalizo esa.
    """
    salida = []
    dentro = False
    for linea in texto.split("\n"):
        if linea.startswith("```"):
            if dentro:
                dentro = False
                salida.append(linea)
                continue
            dentro = True
            lengua = linea[3:].strip()
            salida.append(linea if lengua else "```plaintext")
            continue
        salida.append(linea)
    return "\n".join(salida)


# El bloque que alguien pego en dev.to el 18-Nov a las 04:38Z, recuperado por
# diferencia contra el vivo. No es una copia del articulo: es la medida del
# delta, y por eso vive aqui y no en `case_studies/`.
NOTA_DEL_METODO = (
    "\n---\n\n**Nota del método:** los códigos de retorno que uso aquí están "
    "indexados con su causa declarada y la huella que los sella en "
    "https://indice-rc.vercel.app — y la compuerta que los emite se mueve a mano, "
    "sin llamadas de red, en https://indice-rc.vercel.app/simulador.html\n"
)


class TestAlcance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = _cargar_modulo()

    def test_self_test_del_instrumento(self) -> None:
        proceso = subprocess.run(
            [sys.executable, str(INSTRUMENTO), "--self-test"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
        # El numero es el medido, no un piso comodo. Este archivo declaro `>= 32`
        # mientras el instrumento corria 84 (medido 17-Nov-2026): 52 de 84
        # canarios podian desaparecer y la prueba seguia verde. La igualdad
        # exacta invierte el coste: anadir un canario obliga a subir el numero
        # —un acto barato y visible— y borrar uno obliga a confesarlo, que es
        # justo lo que un piso flojo dejaba de cobrar.
        coincidencia = re.search(r"SELF-TEST OK: (\d+)/(\d+)", proceso.stdout)
        self.assertIsNotNone(coincidencia, proceso.stdout)
        aprobadas, totales = (int(grupo) for grupo in coincidencia.groups())
        self.assertEqual(aprobadas, totales, "una regla del self-test no paso")
        self.assertEqual(
            totales, 84,
            "el instrumento mide %d canarios y este archivo declara 84: si "
            "anadiste reglas, sube el 84; si no, se perdieron" % totales)

    def test_tsv_tiene_una_sola_cabecera(self) -> None:
        texto = TSV.read_text(encoding="utf-8")
        self.assertEqual(
            texto.count("fecha_hora\tpieza"), 1, "dos cabeceras parten cualquier parser"
        )

    def test_tsv_bien_formado(self) -> None:
        with TSV.open(encoding="utf-8", newline="") as archivo:
            filas = list(csv.reader(archivo, delimiter="\t"))
        self.assertEqual(filas[0], COLUMNAS)
        for numero, fila in enumerate(filas, 1):
            self.assertEqual(len(fila), len(COLUMNAS), f"la fila {numero} no tiene 8 columnas")

    def test_estados_publicados_son_del_vocabulario(self) -> None:
        filas = _filas()
        self.assertTrue(filas)
        for fila in filas:
            self.assertIn(fila["estado"], ESTADOS)
            self.assertIn(fila["veredicto"], VEREDICTOS)
            self.assertIn(
                fila["detalle"],
                {
                    "markdown",
                    "autolink",
                    "referencia",
                    "url_desnuda",
                    "referencia_sin_uso",
                    "code_span",
                    "imagen",
                    "fence",
                    "mencion",
                    "ausente",
                    "ilegible",
                    "objeto_vacio",
                    "html",
                },
            )
            self.assertIn(fila["origen"], ORIGENES)

    def test_nombrar_no_es_enlazar(self) -> None:
        """El defecto medido: el nombre entre acentos graves no abre la puerta."""
        self.assertEqual(
            self.m.clasificar("mira `auditor-toolkit` y ya", OBJETO),
            ("SOLO_TEXTO", "code_span"),
        )
        self.assertEqual(
            self.m.clasificar("[repo](%s)" % OBJETO, OBJETO), ("ENLACE", "markdown")
        )

    def test_url_desnuda_no_es_enlace(self) -> None:
        """Falso rojo deliberado: un falso verde autoriza publicar huerfano."""
        self.assertEqual(self.m.clasificar("en %s" % OBJETO, OBJETO), ("SOLO_TEXTO", "url_desnuda"))

    def test_imagen_no_es_puerta(self) -> None:
        self.assertEqual(
            self.m.clasificar("![portada](%s)" % OBJETO, OBJETO), ("SOLO_TEXTO", "imagen")
        )

    def test_subruta_alcanza_y_hermano_no(self) -> None:
        self.assertTrue(self.m._alcanza(OBJETO + "/tree/main/research", OBJETO))
        self.assertTrue(self.m._alcanza(OBJETO + "/", OBJETO))
        self.assertTrue(self.m._alcanza("http://" + OBJETO.split("//", 1)[1], OBJETO))
        self.assertFalse(self.m._alcanza(OBJETO + "-extra", OBJETO))

    def test_pieza_ilegible_es_no_medido(self) -> None:
        """Un cero de poblacion vacia no es un defecto del objeto."""
        self.assertEqual(self.m.clasificar(None, OBJETO), ("NO_MEDIDO", "ilegible"))
        self.assertEqual(self.m.veredicto(["NO_MEDIDO"]), NO_MEDIDO)
        self.assertEqual(self.m.veredicto([]), NO_MEDIDO)

    def test_alcance_no_imprime_cero_de_poblacion_vacia(self) -> None:
        filas = self.m.construir_filas("devto/1", None, [OBJETO])
        linea = self.m.linea_alcance(filas)
        self.assertIn(NO_MEDIDO, linea)
        self.assertNotIn("0/", linea)

    def test_origen_divergente_declara_la_copia(self) -> None:
        """La copia no es el objeto: si el original enlaza y la pieza no, se dice."""
        filas = self.m.construir_filas(
            "devto/1", "`auditor-toolkit`", [OBJETO], origen_texto="[r](%s)" % OBJETO
        )
        self.assertEqual(filas[0]["origen"], "divergente")
        ilegible = self.m.construir_filas("devto/1", "x", [OBJETO], None, origen_pedido=True)
        self.assertEqual(ilegible[0]["origen"], "origen_ilegible")
        self.assertEqual(filas[0]["veredicto"], "SIN_ALCANCE")
        sin_origen = self.m.construir_filas("devto/1", "[r](%s)" % OBJETO, [OBJETO])
        self.assertEqual(sin_origen[0]["origen"], "sin_origen")

    def test_rc_es_el_veredicto(self) -> None:
        """La compuerta no devuelve 0 si la pieza no abre la puerta."""
        import tempfile

        with tempfile.TemporaryDirectory() as carpeta:
            huerfana = Path(carpeta) / "huerfana.md"
            huerfana.write_text("mira `auditor-toolkit` y ya", encoding="utf-8")
            alcanzable = Path(carpeta) / "alcanzable.md"
            alcanzable.write_text("mira [el repo](%s)" % OBJETO, encoding="utf-8")

            codigos = []
            for pieza in (huerfana, alcanzable):
                proceso = subprocess.run(
                    [sys.executable, str(INSTRUMENTO), "--pieza", str(pieza), "--debe", OBJETO],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                codigos.append(proceso.returncode)
                self.assertIn("VEREDICTO", proceso.stdout, proceso.stderr)

        self.assertEqual(codigos[0], 1, "una pieza huerfana no puede salir con RC 0")
        self.assertEqual(codigos[1], 0, "una pieza alcanzable debe salir con RC 0")

    def test_la_fila_del_articulo_vivo_se_conserva(self) -> None:
        """La tabla es append-only: corregir el articulo agrega fila, no edita esta.

        Si esta prueba cae, alguien reescribio la historia de la medicion en vez
        de anotar la nueva.
        """
        huerfanas = [
            f for f in _filas() if f["pieza"] == "devto/5059635" and f["estado"] == "SOLO_TEXTO"
        ]
        self.assertTrue(huerfanas, "la fila medida del articulo vivo desaparecio de la tabla")
        self.assertEqual(huerfanas[0]["detalle"], "code_span")
        self.assertEqual(huerfanas[0]["origen"], "divergente")

    def test_la_transicion_queda_anexada(self) -> None:
        """19:56 huerfano, 20:05 alcanzable: la correccion es una fila nueva.

        Y la pieza VIGENTE es alcanzable. Comparar el CONJUNTO de estados no lo
        dice: `{SOLO_TEXTO, ENLACE}` sigue siendo cierto si alguien vuelve a
        romper la puerta y anexa la fila. Lo que decide el 19-N es la ultima.
        """
        piezas = ("devto/5059635", "devto/5059635#render")
        filas = [f for f in _filas() if f["pieza"] in piezas]
        self.assertEqual({f["estado"] for f in filas}, {"SOLO_TEXTO", "ENLACE"})
        fechas = [f["fecha_hora"] for f in filas]
        self.assertEqual(fechas, sorted(fechas), "la tabla dejo de estar ordenada por tiempo")
        for pieza in piezas:
            with self.subTest(pieza=pieza):
                vigente = _vigente(filas, pieza)
                self.assertIsNotNone(vigente, "la pieza %s desaparecio de la tabla" % pieza)
                self.assertEqual(
                    vigente["estado"], "ENLACE", "la puerta de %s esta cerrada AHORA" % pieza
                )
                self.assertEqual(vigente["veredicto"], "ALCANZABLE", pieza)

    def test_cada_identidad_del_sujeto_esta_declarada(self) -> None:
        """Una huella nueva del articulo vivo no es ruido: es un cambio de sujeto.

        La ventana del 19-N mide un objeto. Si su cuerpo cambia a mitad de
        ventana, el veredicto se lee sobre un objeto distinto del pre-registrado.
        Medido 2026-11-18T04:38Z: el cuerpo vivo paso de `868e951fcee2` a
        `e5cc6b0c797b` porque se anexo una «Nota del metodo» que enlaza
        indice-rc.vercel.app — +291 B y 2 ocurrencias que el borrador del repo no
        tiene. `origen: sin_divergencia` no lo vio: esa columna compara el
        veredicto (¿hay puerta?), no el texto (¿es el mismo cuerpo?).

        Esta lista es CERRADA. Agregar una huella obliga a escribir aqui por que,
        y ese es el unico acto que convierte un cambio silencioso en decision.
        """
        declaradas = {
            "devto/5059635": [
                "287e6b023274",  # 19:56 solo texto: code_span, sin puerta
                "868e951fcee2",  # 20:05 correccion: el repositorio pasa a enlace
                "e5cc6b0c797b",  # 04:38 bloque anexado en dev.to, fuera de este repo
            ],
            "devto/5059635#render": [
                "a1ad5a7718f1",  # 20:05 render de la correccion
                "5b6174d16177",  # 04:39 render del bloque anexado
            ],
        }
        filas = _filas()
        for pieza, esperadas in declaradas.items():
            with self.subTest(pieza=pieza):
                self.assertEqual(
                    _identidades(filas, pieza),
                    esperadas,
                    "el cuerpo de %s cambio y nadie lo declaro" % pieza,
                )

    def test_el_lector_de_identidades_colapsa_solo_lo_repetido_seguido(self) -> None:
        """Una vuelta a la identidad vieja (A -> B -> A) es un cambio, no una lectura."""

        def tabla(*huellas: str) -> list[dict]:
            return [
                {"pieza": "p", "huella": h, "fecha_hora": "2026-11-17T20:%02d:00Z" % i}
                for i, h in enumerate(huellas)
            ]

        casos = {
            ("A",): ["A"],
            ("A", "A", "B"): ["A", "B"],
            ("A", "B", "A"): ["A", "B", "A"],
            ("A", "B", "A", "A"): ["A", "B", "A"],
            ("A", "A", "B", "B", "C"): ["A", "B", "C"],
        }
        for huellas, esperado in casos.items():
            with self.subTest(huellas=huellas):
                self.assertEqual(_identidades(tabla(*huellas), "p"), esperado)
        self.assertEqual(_identidades(tabla("A"), "otra"), [], "una pieza ausente no es una identidad")
        self.assertIsNone(_vigente(tabla("A"), "otra"))
        self.assertEqual(_vigente(tabla("A", "B"), "p")["huella"], "B")

    def test_la_cadena_de_identidades_se_deriva_sin_red(self) -> None:
        """Dos de las tres identidades del articulo son COMPUTADAS, no declaradas.

        Medido 2026-11-18: el borrador del repo (`ab0eff5a1ab9`) normalizado por
        la plataforma da exacta la huella de las 20:05 (`868e951fcee2`); y esa
        mas el bloque anexado da exacta la del vivo (`e5cc6b0c797b`). Es decir:
        la «correccion» de las 20:05 no escribio una segunda redaccion, escribio
        el borrador tal cual. Sin esta derivacion, `868e951fcee2` era una
        constante con la procedencia escrita en prosa — que es el defecto que
        este mismo archivo caza en otros.
        """
        borrador = BORRADOR.read_text(encoding="utf-8")
        self.assertEqual(_sha256_12(borrador), "ab0eff5a1ab9", "el borrador del repo cambio")
        normalizado = _normalizar_vallas(borrador)
        self.assertEqual(
            _sha256_12(normalizado),
            "868e951fcee2",
            "la cadena dejo de derivarse: o cambio el borrador o cambio la normalizacion",
        )
        self.assertEqual(len(NOTA_DEL_METODO), 276, "el bloque anexado no mide lo medido")
        self.assertEqual(len(NOTA_DEL_METODO.encode("utf-8")), 282)
        self.assertEqual(
            _sha256_12(normalizado + NOTA_DEL_METODO),
            "e5cc6b0c797b",
            "el cuerpo vivo ya no es normalizado + nota: hay una tercera mano",
        )

    def test_la_nota_tiene_procedencia_conocida_y_fuente_ausente(self) -> None:
        """La frontera borrador<->vivo: el delta existe y no lo produjo este repo.

        Medido 2026-11-18: `git grep -F "Nota del metodo"` en el arbol de
        `platino-labs` da 0 coincidencias sobre 4 archivos que mencionan
        `vercel.app` y 5 ocurrencias de la URL; en este repo la unica aparicion es
        la constante de arriba, que es la MEDIDA del delta y no su fuente. Los dos
        artefactos que la nota enlaza si estan declarados, en el `bloque-520` del
        otro arbol: el cuerpo que el mundo leyo tiene procedencia conocida y
        fuente ausente. No se anota en prosa: se vuelve aserto, porque una nota
        de prosa no impide que alguien pegue el bloque en el borrador y deje la
        cadena de tres identidades describiendo algo que ya no es lo publicado.
        """
        self.assertEqual(NOTA_DEL_METODO.count("https://indice-rc.vercel.app"), 2)
        self.assertIn("https://indice-rc.vercel.app/simulador.html", NOTA_DEL_METODO)
        borrador = BORRADOR.read_text(encoding="utf-8")
        self.assertNotIn(
            "Nota del método",
            borrador,
            "el borrador ya trae la nota: el delta vivo<->borrador desaparecio y la "
            "cadena ya no describe lo publicado",
        )
        superficie = REPO_ROOT / "case_studies"
        con_nota = [
            str(p.relative_to(REPO_ROOT))
            for p in sorted(superficie.rglob("*"))
            if p.is_file()
            and p.suffix in {".md", ".py", ".txt"}
            and "Nota del método" in p.read_text(encoding="utf-8", errors="replace")
        ]
        self.assertEqual(
            con_nota,
            [],
            "la nota ya tiene fuente en case_studies: reescribir la derivacion de "
            "la cadena en vez de mantener una constante sin autor",
        )

    def test_el_pre_registro_identifica_el_repo_por_commit_y_el_articulo_por_tamano(self) -> None:
        """`14 824 B` no es ninguna magnitud de ningun cuerpo medible, en ninguna unidad.

        Medido 2026-11-18 sobre las tres identidades: 14 806 / 14 815 / 15 091
        caracteres y 15 085 / 15 094 / 15 376 bytes. Ninguna es 14 824. El unico
        cuerpo que pudo medirlo es el de las 19:56, del que se guardo la huella
        (`287e6b023274`) y NO el texto: un conteo de un cuerpo que ya no existe.
        La linea siguiente del mismo bloque identifica el sujeto de software por
        commit (`@ 98432e3`); el editorial, por tamano. Misma regla, a medias.
        """
        texto = PRERREGISTRO.read_text(encoding="utf-8")
        self.assertIn(
            "auditor-toolkit @ 98432e3", texto, "el sujeto de software perdio su commit"
        )
        self.assertIn("artículo 14 824 B", texto, "el terreno editorial cambio de cifra")
        borrador = BORRADOR.read_text(encoding="utf-8")
        normalizado = _normalizar_vallas(borrador)
        estados = (borrador, normalizado, normalizado + NOTA_DEL_METODO)
        magnitudes = sorted(
            {len(e) for e in estados} | {len(e.encode("utf-8")) for e in estados}
        )
        self.assertEqual(magnitudes, [14806, 14815, 15085, 15091, 15094, 15376])
        self.assertNotIn(
            14824,
            magnitudes,
            "el terreno declarado se volvio medible: releer el pre-registro",
        )

    def test_el_render_es_un_lector_no_un_buscador(self) -> None:
        """Buscar `href=` en el HTML crudo da falso verde: dentro de <code> tambien aparece."""
        self.assertEqual(
            self.m.clasificar_html('<p><a href="%s">el repo</a></p>' % OBJETO, OBJETO),
            ("ENLACE", "html"),
        )
        escapado = '<p><code>&lt;a href="%s"&gt;x&lt;/a&gt;</code></p>' % OBJETO
        self.assertEqual(self.m.clasificar_html(escapado, OBJETO), ("SOLO_TEXTO", "code_span"))
        nombre = "<p>mira <code>auditor-toolkit</code> y ya</p>"
        self.assertEqual(self.m.clasificar_html(nombre, OBJETO), ("SOLO_TEXTO", "code_span"))

    def test_render_ilegible_es_no_medido(self) -> None:
        self.assertEqual(self.m.clasificar_html(None, OBJETO), ("NO_MEDIDO", "ilegible"))
        self.assertEqual(self.m.clasificar_html("<p>x</p>", ""), ("NO_MEDIDO", "objeto_vacio"))

    def test_origenes_es_un_vocabulario_con_lector(self) -> None:
        """La etiqueta que el instrumento escribe es la que esta prueba declara."""
        self.assertEqual(set(self.m.ORIGENES), ORIGENES)
        self.assertEqual(len(set(self.m.ORIGENES)), len(self.m.ORIGENES), "etiquetas repetidas")
        self.assertFalse(set(self.m.ORIGENES) & set(self.m.ESTADOS), "origen no es estado")
        ambos = self.m.construir_filas(
            "devto/1", "[r](%s)" % OBJETO, [OBJETO], origen_texto="[r](%s)" % OBJETO
        )
        self.assertEqual(ambos[0]["origen"], "sin_divergencia")

    def test_render_de_punta_a_punta_sobre_archivo(self) -> None:
        with tempfile.TemporaryDirectory() as carpeta:
            pieza = Path(carpeta) / "pieza.html"
            pieza.write_text('<p><a href="%s">repo</a></p>' % OBJETO, encoding="utf-8")
            proceso = subprocess.run(
                [sys.executable, str(INSTRUMENTO), "--pieza", str(pieza), "--render", "--debe", OBJETO],
                capture_output=True,
                text=True,
                timeout=120,
            )
        self.assertEqual(proceso.returncode, 0, proceso.stdout + proceso.stderr)
        self.assertIn("#render", proceso.stdout)
        self.assertIn("ENLACE", proceso.stdout)


    def test_especificacion_reconoce_las_superficies(self) -> None:
        """El despacho se decide antes de la red: se puede probar sin tocar el mundo."""
        casos = {
            "5059635": ("devto", ("5059635",)),
            "devto:5059635": ("devto", ("5059635",)),
            "zenodo:24323318": ("zenodo", ("24323318",)),
            "gh:alexisromtz-lab/auditor-toolkit": ("gh", ("alexisromtz-lab/auditor-toolkit", "")),
            "gh:alexisromtz-lab/auditor-toolkit@v0.2.0": (
                "gh",
                ("alexisromtz-lab/auditor-toolkit", "v0.2.0"),
            ),
            "https://example.org/x": ("url", ("https://example.org/x",)),
            "research/alcance/data/ALCANCE.tsv": ("archivo", ("research/alcance/data/ALCANCE.tsv",)),
            "devto:abc": ("desconocida", ()),
            "zenodo:": ("desconocida", ()),
            "gh:sin-barra": ("desconocida", ()),
        }
        for pieza, esperado in casos.items():
            with self.subTest(pieza=pieza):
                self.assertEqual(self.m.especificacion(pieza), esperado)

    def test_peldano_que_no_existe_es_rc_20(self) -> None:
        """GitHub releases no publica `body_html`: pedirlo no es NO_MEDIDO, es un error.

        Un NO_MEDIDO ahi promete una medicion que no puede llegar nunca.
        """
        proceso = subprocess.run(
            [
                sys.executable,
                str(INSTRUMENTO),
                "--pieza",
                "gh:alexisromtz-lab/auditor-toolkit@v0.2.0",
                "--render",
                "--debe",
                OBJETO,
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proceso.returncode, 20, proceso.stdout + proceso.stderr)
        self.assertIn("no expone body_html", proceso.stderr)
        self.assertNotIn("NO_MEDIDO", proceso.stdout)

    def test_puerta_lateral_no_vuelve_verde_el_cuerpo(self) -> None:
        """El campo de codigo del deposito es otra superficie: se publica aparte."""
        self.assertEqual(
            self.m.codigo_declarado({"metadata": {"custom": {"code:codeRepository": OBJETO}}}),
            [OBJETO],
        )
        self.assertEqual(self.m.identificadores_relacionados({"metadata": {"custom": {}}}), [])
        self.assertEqual(
            self.m.codigo_declarado({"metadata": {"custom": {"otro:campo": OBJETO}}}), []
        )


if __name__ == "__main__":
    unittest.main()
