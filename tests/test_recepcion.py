"""HUELLA-RECEPCION-TEST-20261117 — la cuarta etapa del embudo, con su falsador.

Un instrumento que dice "medimos la recepción" sin control negativo mide su propia
opinión. Aquí se ejecuta su self-test y se comprueba que la tabla publicada no
infla lectores sumando poblaciones anidadas: el defecto medido el 17-Nov-2026 fue
656 clones donde había 488.
"""
from __future__ import annotations

import csv
import importlib.util
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CARPETA = REPO_ROOT / "research" / "recepcion"
INSTRUMENTO = CARPETA / "instruments" / "medir_recepcion.py"
TSV = CARPETA / "data" / "RECEPCION.tsv"
PREDICCION = CARPETA / "PREDICCION_recepcion.txt"
COLUMNAS = [
    "fecha_hora",
    "superficie",
    "metrica",
    "valor",
    "unidad",
    "clase",
    "ventana",
    "estado",
]
NO_MEDIDO = "NO_MEDIDO"


def _cargar_modulo():
    especificacion = importlib.util.spec_from_file_location("medir_recepcion", INSTRUMENTO)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def _filas() -> list[dict]:
    with TSV.open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter="\t"))


class TestRecepcion(unittest.TestCase):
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
        # El conteo se lee, no se memoriza — pero el piso es el medido. Declaro
        # `>= 61` mientras el instrumento corria 69 (medido 17-Nov-2026): ocho
        # canarios podian morir en silencio, y varios de ellos son los que
        # protegen la medicion del 19-N (`la ruta de vistas es la coleccion`,
        # `vistas nulas son NO_MEDIDO`). Un canario muerto ahi vuelve ciega la
        # ventana sin que nadie vea un rojo.
        coincidencia = re.search(r"SELF-TEST OK: (\d+)/(\d+)", proceso.stdout)
        self.assertIsNotNone(coincidencia, proceso.stdout)
        corridos, declarados = (int(g) for g in coincidencia.groups())
        self.assertEqual(corridos, declarados, "el self-test declara un total que no corrio")
        # 69 -> 73 el 28-Nov-2026: los cuatro canarios nuevos sustituyen los
        # transportes reales (`urlopen` y el lanzador de `gh`) con dobles, que es
        # la orilla que el censo de fronteras exige. Sin ellos la exencion vencia
        # y `main` quedaba en rojo.
        self.assertEqual(
            corridos, 73,
            "el instrumento mide %d canarios y este archivo declara 73: si "
            "anadiste canarios, sube el 73; si no, se perdieron" % corridos)

    def test_llave_devto_ilegible_es_rc_20(self) -> None:
        # Un archivo que no se puede leer es un error de invocacion, no un objeto
        # sin medir: por eso 20 y no 2. Y el mensaje nombra el archivo, porque un
        # `NO_MEDIDO` sin causa se lee como averia del objeto.
        proceso = subprocess.run(
            [
                sys.executable,
                str(INSTRUMENTO),
                "--repo",
                "alexisromtz-lab/auditor-toolkit",
                "--veredicto",
                "--llave-devto",
                "/tmp/no-existe-recepcion/.env.local",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proceso.returncode, 20, proceso.stdout + proceso.stderr)
        self.assertIn("/tmp/no-existe-recepcion/.env.local", proceso.stderr)

    def test_tsv_tiene_una_sola_cabecera(self) -> None:
        texto = TSV.read_text(encoding="utf-8")
        self.assertEqual(
            texto.count("fecha_hora\tsuperficie"), 1, "dos cabeceras parten cualquier parser"
        )

    def test_tsv_bien_formado(self) -> None:
        with TSV.open(encoding="utf-8", newline="") as archivo:
            filas = list(csv.reader(archivo, delimiter="\t"))
        self.assertEqual(filas[0], COLUMNAS)
        for numero, fila in enumerate(filas, 1):
            self.assertEqual(len(fila), len(COLUMNAS), f"la fila {numero} no tiene 8 columnas")

    def test_clones_no_son_lectores(self) -> None:
        filas = _filas()
        self.assertTrue(filas)
        self.assertNotIn("CLON_NO_ATRIBUIDO", {f["clase"] for f in filas})
        bloques: dict[str, list[dict]] = {}
        for fila in filas:
            bloques.setdefault(fila["fecha_hora"], []).append(fila)
        for momento, bloque in bloques.items():
            clon = sum(
                int(f["valor"]) for f in bloque if f["clase"] == "CLON" and f["valor"] != NO_MEDIDO
            )
            unico = sum(
                int(f["valor"])
                for f in bloque
                if f["clase"] == "CLON_UNICO" and f["valor"] != NO_MEDIDO
            )
            if clon and unico:
                self.assertGreaterEqual(
                    clon, unico, f"{momento}: los únicos están contenidos en los clones"
                )

    def test_estado_pieza_es_auditable(self) -> None:
        publicados = [f for f in _filas() if f["metrica"] == "publicado"]
        self.assertTrue(publicados, "falta ESTADO_PIEZA.publicado: la ventana no es auditable")
        self.assertIn(publicados[-1]["valor"], {"0", "1", NO_MEDIDO})

    def test_horas_desde_no_inventa_cifras(self) -> None:
        self.assertIsNone(self.m._horas_desde(None))
        self.assertIsNone(self.m._horas_desde("no-es-una-fecha"))
        self.assertIsNotNone(self.m._horas_desde("2026-11-17T19:24:53Z"))

    def test_huella_del_ci_no_se_suma_al_clon(self) -> None:
        """Un clon puede ser el propio CI. La huella se publica, no se agrega."""
        github = {
            "estrellas": 0,
            "forks": 0,
            "vistas": 2,
            "vistas_unicas": 2,
            "clones": 488,
            "clones_unicos": 168,
            "corridas": 121,
        }
        filas = self.m.construir_filas([], github)
        totales = self.m.totalizar(filas)
        self.assertEqual(totales["CLON"], 488, "la huella del CI no se resta sola")
        self.assertEqual(totales["LECTOR"], 2)
        self.assertNotIn("HUELLA_PROPIA", totales)
        huella = [f for f in filas if f["clase"] == "HUELLA_PROPIA"]
        self.assertEqual(len(huella), 1)
        self.assertEqual(huella[0]["metrica"], "runs_ci")
        self.assertEqual(huella[0]["valor"], 121)

    def test_todo_clon_publicado_lleva_su_huella(self) -> None:
        """Desde el arreglo, un CLON sin runs_ci no es interpretable.

        Los bloques anteriores al 17-Nov-2026 son el registro del defecto: por eso
        la aserción cae sobre el bloque más reciente, que es el que un lector mira.
        """
        bloques: dict[str, set[str]] = {}
        for fila in _filas():
            bloques.setdefault(fila["fecha_hora"], set()).add(fila["metrica"])
        ultimo = max(bloques)
        self.assertIn("clones", bloques[ultimo])
        self.assertIn("runs_ci", bloques[ultimo], f"{ultimo}: clon sin co-variable")

    def test_clase_pedida_sin_filas_es_no_medido(self) -> None:
        self.assertIsNone(self.m.totalizar([], {"DESCARGA"})["DESCARGA"])

    def test_la_huella_no_se_vende_como_explicacion_total(self) -> None:
        """Si el CI explicara el clon, la conclusión "rastreo ajeno" sobraría.

        Medido 17-Nov-2026: 2 x 121 = 242 contra 488 clones. Un instrumento que
        publicara cobertura cercana a 1 estaría vendiendo una explicación.
        """
        github = {
            "estrellas": 0,
            "forks": 0,
            "vistas": 2,
            "vistas_unicas": 2,
            "clones": 488,
            "clones_unicos": 168,
            "corridas": 121,
        }
        filas = self.m.construir_filas([], github)
        cobertura = self.m.cobertura_huella(
            self.m._valor_github(filas, "runs_ci"), self.m._valor_github(filas, "clones")
        )
        self.assertIsNotNone(cobertura)
        # Cota y no igualdad: cobertura es un cociente de clones, y los clones cambian
        # cada dia; lo afirmado es que el CI explica parte del conteo.
        self.assertGreater(cobertura, 0.0)
        # El techo si es el hallazgo: si el CI explicase la mayoria, no habria senal.
        self.assertLess(cobertura, 0.6, "el CI no explica el conteo de clones")

    def test_canal_exige_repo_y_sale_con_20(self) -> None:
        """Un argumento malo no es NO_MEDIDO: el contrato reserva 2 para eso."""
        proceso = subprocess.run(
            [sys.executable, str(INSTRUMENTO), "--canal"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proceso.returncode, 20, proceso.stderr)

    def test_la_regla_publica_la_cifra_que_decide(self) -> None:
        """La enmienda 4B decide sobre vistas ÚNICAS, no sobre el conteo.

        Medido 17-Nov-2026: la fila decía `vistas_pagina 2`, que era `count` y
        coincidía con `uniques` sólo porque con dos visitas las dos cifras son la
        misma. En el umbral (15) divergen, y ahí el nombre compartido elegiría la
        rama equivocada. La clase POBLACION no se suma a LECTOR: sería contar dos
        veces al mismo lector.
        """
        github = {
            "estrellas": 0,
            "forks": 0,
            "vistas": 20,
            "vistas_unicas": 6,
            "clones": 488,
            "clones_unicos": 168,
            "corridas": 121,
        }
        filas = self.m.construir_filas([], github)
        self.assertEqual(self.m.decidir(filas, {"referrers": [], "rutas": []})[0], "C")
        self.assertEqual(self.m._valor_superficie(filas, "github", "vistas_pagina_unicas"), 6)
        self.assertEqual(self.m._valor_superficie(filas, "github", "vistas_pagina"), 20)
        self.assertEqual(self.m.totalizar(filas)["LECTOR"], 20)
        self.assertNotIn("POBLACION", self.m.totalizar(filas))

    def test_github_com_no_es_una_puerta(self) -> None:
        """Un referrer de github.com es navegación interna, no tráfico de fuera.

        Medido 17-Nov-2026: el único referrer era `github.com` con 1 visita.
        Contarlo como puerta habría disparado la rama A con cero tráfico externo.
        """
        self.assertFalse(self.m.es_externo("github.com"))
        self.assertTrue(self.m.es_externo("dev.to"))
        canal = {"referrers": [("github.com", 1, 1)], "rutas": []}
        self.assertEqual(self.m.referrers_externos(canal), (0, 0))
        self.assertIsNone(self.m.referrers_externos({"referrers": None, "rutas": None}))

    def test_la_rama_d_no_es_un_veredicto_sobre_el_objeto(self) -> None:
        """Si falta una entrada que separa A de B, la regla no decide: reejecuta."""
        github = {
            "estrellas": 0,
            "forks": 0,
            "vistas": 40,
            "vistas_unicas": 40,
            "clones": 488,
            "clones_unicos": 168,
            "corridas": 121,
        }
        sin_canal = self.m.construir_filas([], github)
        self.assertEqual(self.m.decidir(sin_canal, None)[0], "D")
        caido = self.m.construir_filas([], github, {"alcanzable": False, "publicado": None,
                                                    "reacciones": None, "comentarios": None,
                                                    "vistas": None})
        self.assertEqual(self.m.decidir(caido, {"referrers": [("dev.to", 3, 3)], "rutas": []})[0], "A")

    def test_veredicto_exige_repo_y_sale_con_20(self) -> None:
        proceso = subprocess.run(
            [sys.executable, str(INSTRUMENTO), "--veredicto"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proceso.returncode, 20, proceso.stderr)

    def test_el_parser_no_fabrica_ceros(self) -> None:
        """Un 0 fabricado convierte la rama D en rama B el día del corte.

        Medido 17-Nov-2026: la ruta del artículo devuelve `page_views_count: null`
        con llave y sin llave. Si el parser tradujera esa ausencia a 0, la regla
        leería "no hay vistas" donde dice "no pude medir" y elegiría B (el cuello
        es la puerta) en lugar de D (reejecuta, no decide). El error simétrico
        —borrar un 0 real— apagaría la decisión igual, así que se fijan las dos
        orillas.
        """
        original = self.m._json_remoto

        def vistas_de(payload):
            self.m._json_remoto = lambda url, cabeceras=None: payload
            try:
                return self.m._vistas_devto(5059635, "clave-de-prueba")
            finally:
                self.m._json_remoto = original

        self.assertEqual(vistas_de([{"id": 5059635, "page_views_count": 0}]), 0)
        self.assertIsNone(vistas_de([{"id": 5059635, "page_views_count": None}]))
        self.assertIsNone(vistas_de([{"id": 5059635}]))
        self.assertIsNone(vistas_de([{"id": 1, "page_views_count": 9}]))
        self.assertIsNone(vistas_de([]))
        self.assertIsNone(vistas_de({"error": "nope"}))
        self.assertEqual(vistas_de(["basura", {"id": 5059635, "page_views_count": 4}]), 4)
        self.assertIs(self.m._json_remoto, original, "el canario dejó el lector tocado")

    def test_devto_no_contamina_lector(self) -> None:
        github = {
            "estrellas": 0,
            "forks": 0,
            "vistas": 2,
            "vistas_unicas": 2,
            "clones": 488,
            "clones_unicos": 168,
        }
        devto = {
            "alcanzable": True,
            "publicado": "2026-11-17T19:24:53Z",
            "reacciones": 5,
            "comentarios": 1,
            "vistas": None,
        }
        totales = self.m.totalizar(self.m.construir_filas([], github, devto))
        self.assertEqual(totales["LECTOR"], 2)
        self.assertIsNone(totales["LECTOR_DEVTO"])
        self.assertEqual(totales["SENAL"], 0)
        self.assertEqual(totales["SENAL_DEVTO"], 6)

    def test_el_pre_registro_declara_cuatro_umbrales_y_cero_de_prosa(self) -> None:
        """Una linea de prosa que arranca como un umbral se lee como un umbral.

        Medido 2026-11-18: de los renglones con la forma `  P<n> ...`, cuatro
        son umbrales sellados y uno es prosa de la enmienda 5C que empieza
        igual. Quien grep-ee la convencion cuenta cinco umbrales donde hay
        cuatro. El lector no adivina por sangria ni por posicion: un umbral se
        reconoce porque el sello P1..P4 arrastra `cota_error` y la prosa no.
        Un umbral sin cifra tampoco es un umbral.
        """
        texto = PREDICCION.read_text(encoding="utf-8")
        renglones = [
            linea
            for linea in texto.splitlines()
            if re.match(r"^  P[1-4]\b", linea)
        ]
        sellados = [linea for linea in renglones if "cota_error" in linea]
        etiquetas = sorted(re.match(r"^  (P[1-4])\b", linea).group(1) for linea in sellados)
        self.assertEqual(
            etiquetas,
            ["P1", "P2", "P3", "P4"],
            "un umbral sellado falta, sobra o se repite: la convencion se rompio",
        )
        for linea in sellados:
            self.assertRegex(linea, r">= \d+", "un umbral sin cifra no es un umbral")


if __name__ == "__main__":
    unittest.main()
