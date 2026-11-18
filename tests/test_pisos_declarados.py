"""HUELLA-PISOS-DECLARADOS-20261117 — un piso que no es el medido se declara o no existe.

`assertGreaterEqual(<algo>, N)` afirma "al menos N". Si N no es el valor medido, el
aserto sigue verde mientras el inventario real se vacia: medido el `2026-11-17`, este
repo declaro `>= 32` contra un instrumento que corria 84, `>= 61` contra 69, y `>= 9`
contra 10 **el mismo dia en que se midio**. Un piso flojo no falla: calla.

Los tres se arreglaron a igualdad exacta. Un barrido que encuentra cero no impide que
la costumbre vuelva -- ya habia vuelto una vez, en el tercer archivo, despues de
arreglar los otros dos. Lo que este archivo instala no es otro barrido: es la regla de
que **la forma no puede nacer sin declaracion**.

No prohibe el `>=`, porque hay dos formas legitimas y prohibirlas fabricaria rojos
falsos: un bracket sobre un cociente (`0 < cobertura < 0.6`) y una invariante de
existencia (`reparan > 0`). Lo que exige es que el aserto lleve un comentario que diga
por que el numero no es el medido. Y la almohadilla se lee con el tokenizador, no con
`"#" in linea`: una `#` dentro de una cadena no declara nada, y aceptarla seria un
falso verde en la direccion peligrosa.
"""

from __future__ import annotations

import ast
import io
import pathlib
import tokenize
import unittest

AQUI = pathlib.Path(__file__).resolve().parent
UMBRALES = ("assertGreater", "assertGreaterEqual", "assertLess", "assertLessEqual")


def _literal_numerico(llamada: ast.Call) -> str | None:
    """El literal del segundo argumento, o `None` si el umbral no esta escrito con numero."""
    if len(llamada.args) < 2:
        return None
    nodo = llamada.args[1]
    if not isinstance(nodo, ast.Constant):
        return None
    if isinstance(nodo.value, bool) or not isinstance(nodo.value, (int, float)):
        return None
    return repr(nodo.value)


def _lineas_con_comentario(fuente: str) -> set[int]:
    """Lineas que llevan un comentario real: una almohadilla en una cadena no cuenta."""
    lector = io.StringIO(fuente).readline
    return {
        token.start[0]
        for token in tokenize.generate_tokens(lector)
        if token.type == tokenize.COMMENT
    }


def umbrales(fuente: str) -> list[tuple[int, str, str, bool]]:
    """`(linea, texto, literal, declara)` por cada aserto de umbral con numero literal."""
    lineas = fuente.splitlines()
    comentadas = _lineas_con_comentario(fuente)
    hallados = []
    for nodo in ast.walk(ast.parse(fuente)):
        if not isinstance(nodo, ast.Expr):
            continue
        llamada = nodo.value
        if not isinstance(llamada, ast.Call):
            continue
        if not isinstance(llamada.func, ast.Attribute) or llamada.func.attr not in UMBRALES:
            continue
        literal = _literal_numerico(llamada)
        if literal is None:
            continue
        fin = nodo.end_lineno or nodo.lineno
        declara = any(n in comentadas for n in range(nodo.lineno, fin + 1)) or (
            (nodo.lineno - 1) in comentadas
        )
        hallados.append((nodo.lineno, lineas[nodo.lineno - 1].strip(), literal, declara))
    return hallados


def sin_declarar(fuente: str) -> list[tuple[int, str, str]]:
    return [(linea, texto, literal) for linea, texto, literal, ok in umbrales(fuente) if not ok]


def censo() -> tuple[list[tuple[str, int, str, str]], int]:
    """Umbrales sin declarar en todo `tests/`, y cuantos umbrales con numero se vieron."""
    pendientes: list[tuple[str, int, str, str]] = []
    vistos = 0
    for ruta in sorted(AQUI.glob("test_*.py")):
        fuente = ruta.read_text(encoding="utf-8")
        vistos += len(umbrales(fuente))
        for linea, texto, literal in sin_declarar(fuente):
            pendientes.append((ruta.name, linea, texto, literal))
    return pendientes, vistos


class ElEscanerDePisosTests(unittest.TestCase):
    """El escaner tiene que morder: un lector que nunca falla es prosa."""

    def test_marca_un_piso_sin_comentario(self) -> None:
        hallados = umbrales("self.assertGreaterEqual(totales, 32)\n")
        self.assertEqual(len(hallados), 1, "un piso sin comentario paso por no medido")
        self.assertFalse(hallados[0][3], "un piso sin comentario conto como declarado")

    def test_acepta_un_piso_que_declara_por_que_no_es_exacto(self) -> None:
        fuente = "# El conteo varia con el corpus: lo afirmado es que hay al menos uno.\nself.assertGreater(reparan, 0)\n"
        hallados = umbrales(fuente)
        self.assertEqual(len(hallados), 1)
        self.assertTrue(hallados[0][3], "un piso con su razon conto como no declarado")

    def test_ignora_un_limite_que_no_es_un_numero(self) -> None:
        """`clon >= unico` es contencion de dos medidas, no un piso sobre un conteo."""
        self.assertEqual(umbrales("self.assertGreaterEqual(clon, unico)\n"), [])

    def test_la_almohadilla_dentro_de_una_cadena_no_declara(self) -> None:
        fuente = 'self.assertGreaterEqual(totales, 32, "el # de aqui no es comentario")\n'
        self.assertEqual(umbrales(fuente)[0][3], False, "una # en una cadena declaro un piso")


class PisosDeclaradosTests(unittest.TestCase):
    """Ningun umbral del repositorio queda sin decir por que su numero no es el medido."""

    def test_ningun_umbral_queda_sin_declarar(self) -> None:
        pendientes, _ = censo()
        self.assertEqual(
            pendientes,
            [],
            "umbral con numero literal y sin comentario que declare por que no es exacto: "
            "un piso que no es el medido no falla, calla",
        )

    def test_el_censo_vio_todos_los_umbrales(self) -> None:
        # == y no > 0: hay tres umbrales con numero en todo el repo y este archivo los
        # conoce. Si el AST deja de verlos, el numero baja y el escaner no se cega en
        # silencio; si aparece un cuarto, se declara y el 3 sube en el mismo diff.
        _, vistos = censo()
        self.assertEqual(
            vistos,
            3,
            "el escaner vio %d umbrales con numero y este archivo declara 3: si anadiste "
            "un umbral, declaralo y sube el 3; si no, el escaner dejo de ver el arbol",
        )


if __name__ == "__main__":
    unittest.main()
