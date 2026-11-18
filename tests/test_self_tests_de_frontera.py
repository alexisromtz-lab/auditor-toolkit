"""Ejecuta los `--self-test` de frontera que el censo daba por prosa.

`test_orillas_de_red` exige que todo `--self-test` tenga ejecutor o deuda
fechada, pero no puede ser su propio lector: `_invocaciones` se salta el archivo
que hace el censo. Los dos instrumentos que quedaban sin ejecutor lo deben aqui,
y cada nombre va como literal `.py` dentro de la llamada porque el censo resuelve
la invocacion, no el archivo.

Limite declarado: un `--self-test` verde prueba que corre, no que su asercion
sea la correcta. Eso lo prueba la mutacion del instrumento, no este archivo.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

INSTRUMENTOS = (Path(__file__).resolve().parents[1]
                / "research" / "frontera-import" / "instruments")
ESCRUTAR_INSTALADO = INSTRUMENTOS / "escrutar_instalado.py"
MECANISMO_CICLOS = INSTRUMENTOS / "mecanismo_ciclos.py"


def test_escrutar_instalado_ejecuta_su_self_test() -> None:
    p = subprocess.run([sys.executable, str(ESCRUTAR_INSTALADO), "--self-test"],
                       capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stdout + p.stderr


def test_mecanismo_ciclos_ejecuta_su_self_test() -> None:
    p = subprocess.run([sys.executable, str(MECANISMO_CICLOS), "--self-test"],
                       capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stdout + p.stderr
