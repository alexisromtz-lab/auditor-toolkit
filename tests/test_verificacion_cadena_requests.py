"""El recibo de `verificacion-cadena-requests/`, con sus dos lados medidos.

La afirmación que este archivo publica es una sola: **un comprador verifica la
cadena `psf/requests` `v2.32.0 -> v2.32.1 -> v2.32.2` sin instalar nada y sin
tener el árbol, y una frontera forjada no cierra**. Los cuatro controles que
siguen son sus condiciones: que las copias son las que se firmaron, que la
cadena honesta cierra, que la forja consistente no cierra y que el nombre igual
no compra el enlace.

Por qué vive aquí y no sólo en `protocol-core`: allí el recibo prueba el
instrumento; aquí prueba que el paquete **viajado** —diez archivos, 92 KiB—
funciona en un repositorio que no es el suyo. Un `env -i` en `/tmp` no deja
rastro; esto sí.

Lo que estos controles no miden está impreso por el propio verificador en sus
líneas `limite |`: certifica continuidad de bytes, no que el nodo intermedio
hiciera su trabajo, ni que quien firmó dijera la verdad.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CARPETA = REPO_ROOT / "verificacion-cadena-requests"

#: `sha256` de las diez piezas que viajan, medidas sobre `protocol-core` @ a74af0b.
#: Si alguien edita una copia, el primer control cae: el recibo no puede envejecer
#: en silencio porque el aparato de CI de este repositorio lo reejecuta.
MANIFIESTOS = {
    "verificar_recibo_externo.py": "bcc57496f634fad7312c9f111d47a8b6df36c1b3839c7aeeaf7bc790654b388e",
    "R1.json": "c88f4093c36cdb7b0dbb2926e7bb8a3e7e9c2ad47393307ebddce778b3ab6ccc",
    "R2.json": "255bfd60d047650b216ed864fa26b7d1b78007c5860a22cb709dceaa1714d2bb",
    "R1.firma": "65ce91326d5a0f8b84a742adda319f53d5962a7e03b380de934d86863671b1c7",
    "R2.firma": "ecf355c27c1923990398cdd3c4c59a317065a4d7305c8c0be9d936b18f741c8d",
    "R1.pub": "40d359139cfd8af4ff3ebfbf9c8845468ca7876582189c11d3293b832f660632",
    "R2.pub": "0d0b053c14976bfab1f4e944cbcceb3cb4e4fddc8e7fb152dd492748801d8903",
    "regla-v2.32.0-v2.32.1.txt": "e27dcc3d9ba917ff52d027653b44128a50f8154113d8d47a18de0c2a00070035",
    "regla-v2.32.1-v2.32.2.txt": "b8282445cec31ec2f368caeb30c3944f6373a6bf4cd132d5c6ad49eda36d9bf9",
    "rotacion-v2.32.1.json": "f5cfaf426bbab608ede2361661a93354d41a985fe2358937cc913cacc31c6d51",
}

#: El nodo compartido, recalculado sobre la página que viaja dentro de los dos recibos.
NODO = "73588f1c1f46"
REGLAS = ("regla-v2.32.0-v2.32.1.txt", "regla-v2.32.1-v2.32.2.txt")

#: La forma canónica de una página, reescrita aquí y no importada del verificador:
#: dos módulos que importan el mismo patrón siempre coinciden, y esa coincidencia
#: sería una tautología en lugar de una medición.
FORMATO_PAGINA = "%s  %s\n"


def _comando() -> list[str]:
    argumentos = [
        "verificar_recibo_externo.py",
        "--cadena", "R1.json,R2.json",
        "--clave", "R1.pub,R2.pub",
        "--firma", "R1.firma,R2.firma",
        "--rotacion", "rotacion-v2.32.1.json",
    ]
    for regla in REGLAS:
        argumentos.extend(["--regla", regla])
    return argumentos


def _correr(directorio: Path) -> tuple[int, str]:
    """Ejecuta el verificador como lo haría un tercero: fuera de su árbol y sin entorno."""

    corrida = subprocess.run(
        [sys.executable, "-B"] + _comando(),
        cwd=str(directorio),
        env={},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return corrida.returncode, corrida.stdout


def _digest_pagina(filas: list[dict]) -> str:
    texto = "".join(FORMATO_PAGINA % (fila["digest"], fila["ruta"]) for fila in filas)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _alterar(filas: list[dict]) -> list[dict]:
    """Un byte distinto en la primera fila: mismo número de filas, mismo orden, mismos nombres."""

    copia = json.loads(json.dumps(filas))
    primero = copia[0]["digest"]
    copia[0]["digest"] = ("0" if primero[0] != "0" else "1") + primero[1:]
    return copia


def _copia() -> tempfile.TemporaryDirectory:
    directorio = tempfile.TemporaryDirectory()
    for nombre in MANIFIESTOS:
        shutil.copy2(CARPETA / nombre, Path(directorio.name) / nombre)
    return directorio


class TestReciboDeCadenaAjena(unittest.TestCase):
    """El paquete de diez archivos, medido por los dos lados."""

    def test_p1_las_copias_son_las_que_se_firmaron(self) -> None:
        """El recibo no envejece: cada copia pesa el `sha256` que el recibo declara."""

        for nombre, esperado in MANIFIESTOS.items():
            with self.subTest(pieza=nombre):
                medido = hashlib.sha256((CARPETA / nombre).read_bytes()).hexdigest()
                self.assertEqual(esperado, medido, nombre)

    def test_p2_la_cadena_cierra_sin_arbol_y_sin_instalar_nada(self) -> None:
        """Diez archivos y un comando: la cadena cierra con dos claves públicas distintas."""

        with _copia() as directorio:
            codigo, salida = _correr(Path(directorio))
            self.assertEqual(codigo, 0, salida)
            self.assertIn("frontera de cadena | continua | v2.32.1 | %s" % NODO, salida)
            self.assertIn("veredicto intacta | sostiene si", salida)
            self.assertIn("-> cierra", salida)
            self.assertIn("clave d75a980182b1", salida)
            self.assertIn("clave 3d4017c3e843", salida)
            self.assertIn(
                "autoria | 2 claves en 2 eslabones | d75a980182b1, 3d4017c3e843", salida
            )
            self.assertIn("eslabon | 2 de 2 | v2.32.1 -> v2.32.2 | 1 tramo(s) | cierra", salida)
            self.assertIn(
                "rotacion | declarada | d75a980182b1 -> 3d4017c3e843", salida
            )

    def test_p3_una_frontera_forjada_no_cierra(self) -> None:
        """El falsificador controla los dos archivos: la frontera es ciega, el veredicto no.

        Se deja el nombre `v2.32.1` en las dos puntas, se mete la misma página
        alterada en el destino del eslabón 1 y en el origen del 2, y se corrigen
        los declarados para que cada eslabón cuadre consigo mismo. La línea de
        frontera imprime `continua` —es ciega exactamente donde su `limite |`
        lo declara— pero el agregado no puede quedar verde: las dos firmas dan
        `REFUTA` y el veredicto es `divergente`.
        """

        with _copia() as directorio:
            ruta = Path(directorio)
            recibos = [json.loads((ruta / nombre).read_text(encoding="utf-8"))
                       for nombre in ("R1.json", "R2.json")]
            self.assertEqual("v2.32.1", recibos[0]["tramos"][0]["destino"])
            self.assertEqual("v2.32.1", recibos[1]["tramos"][0]["origen"])
            forjada = _alterar(recibos[0]["tramos"][0]["pagina_destino"])
            forjado = _digest_pagina(forjada)
            recibos[0]["tramos"][0]["pagina_destino"] = json.loads(json.dumps(forjada))
            recibos[0]["tramos"][0]["digest_destino"] = forjado
            recibos[1]["tramos"][0]["pagina_origen"] = json.loads(json.dumps(forjada))
            recibos[1]["tramos"][0]["digest_origen"] = forjado
            for nombre, recibo in zip(("R1.json", "R2.json"), recibos):
                (ruta / nombre).write_text(json.dumps(recibo), encoding="utf-8")

            self.assertNotEqual(forjado, NODO)
            codigo, salida = _correr(ruta)
            self.assertEqual(codigo, 1, salida)
            self.assertIn("frontera de cadena | continua | v2.32.1 | %s" % forjado[:12], salida)
            self.assertEqual(2, salida.count("firma | REFUTA"), salida)
            self.assertIn("veredicto divergente | sostiene no", salida)
            self.assertIn("-> no cierra", salida)

    def test_p4_el_nombre_igual_no_compra_el_enlace(self) -> None:
        """Media forja —una sola punta tocada— sí la ve la frontera: `ROTA` y RC 1.

        Es la respuesta corta a quien crea que el enlace compara nombres: basta
        un byte en una punta para romperlo con la etiqueta intacta.
        """

        with _copia() as directorio:
            ruta = Path(directorio)
            recibo = json.loads((ruta / "R2.json").read_text(encoding="utf-8"))
            recibo["tramos"][0]["pagina_origen"] = _alterar(recibo["tramos"][0]["pagina_origen"])
            (ruta / "R2.json").write_text(json.dumps(recibo), encoding="utf-8")

            codigo, salida = _correr(ruta)
            self.assertEqual(codigo, 1, salida)
            self.assertIn("eslabon | 1 de 2 | v2.32.0 -> v2.32.1 | 1 tramo(s) | cierra", salida)
            self.assertIn("frontera de cadena | ROTA | v2.32.1 | el eslabon 1 dejo", salida)
            self.assertIn("veredicto frontera_rota | sostiene no", salida)
            self.assertIn("-> no cierra", salida)

    def test_p5_el_relevo_mutado_no_cierra(self) -> None:
        """Un caracter del certificado de relevo basta: la cadena queda `suplantada`.

        El certificado es la unica pieza del paquete que no firma un recibo, y por
        eso el comprador tiene que verla caer sola: los dos eslabones siguen
        cerrando y la firma de cada uno sigue valida, pero la clave que se va ya no
        declara a la que llega. RC 1, y la linea del relevo se nombra.
        """

        with _copia() as directorio:
            ruta = Path(directorio)
            pieza = ruta / "rotacion-v2.32.1.json"
            certificado = json.loads(pieza.read_text(encoding="utf-8"))
            firma = certificado["firma"]
            certificado["firma"] = ("0" if firma[0] != "0" else "1") + firma[1:]
            pieza.write_text(json.dumps(certificado), encoding="utf-8")

            codigo, salida = _correr(ruta)
            self.assertEqual(codigo, 1, salida)
            self.assertIn("rotacion | REFUTA | la firma no coteja con d75a980182b1", salida)
            self.assertIn("veredicto suplantada | sostiene no", salida)
            self.assertNotIn("-> cierra", salida)
            self.assertEqual(2, salida.count("firma | valida"), salida)


if __name__ == "__main__":
    unittest.main()
