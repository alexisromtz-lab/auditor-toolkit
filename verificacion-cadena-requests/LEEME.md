# Recibo de cadena — `psf/requests` `v2.32.0 -> v2.32.1 -> v2.32.2`

Once archivos, un comando, ningún árbol y nada instalado: dos recibos emitidos **por separado**, con
**dos claves públicas distintas**, componen una cadena sobre un repositorio que no es nuestro, y se
puede comprobar que nadie alteró el nodo intermedio entre las dos mediciones — y que la segunda clave
**relevó** a la primera, porque la primera firmó el traspaso.

Este directorio es la prueba de que el paquete viaja: no son los bytes que quedaron en una carpeta
temporal de la máquina que los emitió, sino los mismos once archivos que recibe un tercero,
versionados aquí y reejecutados por el aparato de CI de este repositorio en cada `push`.

## El comando

```
env -i PATH="$PATH" python3 -B verificar_recibo_externo.py \
    --cadena R1.json,R2.json --clave R1.pub,R2.pub --firma R1.firma,R2.firma \
    --regla regla-v2.32.0-v2.32.1.txt --regla regla-v2.32.1-v2.32.2.txt \
    --rotacion rotacion-v2.32.1.json
```

`--rotacion` toma **una entrada por enlace**: esta cadena tiene dos recibos y un solo enlace, así que
va un certificado. En una cadena de tres eslabones serían dos, y `-` marca el enlace que no declara
relevo.

`env -i` no es un adorno: borra el entorno entero (sin `PYTHONPATH`, sin árbol de trabajo, sin
`site-packages` del proyecto) para que el verificador no pueda apoyarse en nada que el comprador no
tenga. Sólo necesita `python3` —biblioteca estándar, nada más—.

## La salida honesta (verbatim, RC 0)

```
eslabon | 1 de 2 | v2.32.0 -> v2.32.1 | 1 tramo(s) | cierra
  firma | valida | clave d75a980182b1 | 4997 bytes firmados
  regla | v2.32.0->v2.32.1 | ata la transformacion a e27dcc3d9ba9
  tramo | v2.32.0->v2.32.1 | intacta | 18 filas | 73588f1c1f46
  veredicto | intacta | recalculado sobre 1 tramos | sostiene si
  limite | el verificador comprueba que las paginas encadenadas son las mismas; no que B hiciera su trabajo
  limite | la regla ata 1 tramo(s) a un artefacto declarado fuera; no prueba que B aplicara esa regla
  limite | la firma dice quien emitio estos bytes; no que el emisor dijera la verdad ni que la cadena mida lo que afirma medir
eslabon | 2 de 2 | v2.32.1 -> v2.32.2 | 1 tramo(s) | cierra
  firma | valida | clave 3d4017c3e843 | 4997 bytes firmados
  regla | v2.32.1->v2.32.2 | ata la transformacion a b8282445cec3
  tramo | v2.32.1->v2.32.2 | intacta | 18 filas | 372de2cb4608
  veredicto | intacta | recalculado sobre 1 tramos | sostiene si
  limite | el verificador comprueba que las paginas encadenadas son las mismas; no que B hiciera su trabajo
  limite | la regla ata 1 tramo(s) a un artefacto declarado fuera; no prueba que B aplicara esa regla
  limite | la firma dice quien emitio estos bytes; no que el emisor dijera la verdad ni que la cadena mida lo que afirma medir
frontera de cadena | continua | v2.32.1 | 73588f1c1f46
rotacion | declarada | d75a980182b1 -> 3d4017c3e843 | nodo v2.32.1 | frontera 73588f1c1f46 | fecha 2026-11-28
cadena | 2 eslabones | 1 enlace(s) | 0 sin medir | veredicto intacta | sostiene si
autoria | 2 claves en 2 eslabones | d75a980182b1, 3d4017c3e843
limite | la rotacion la firma la clave que se va y ata la frontera de su enlace: acredita quien releva a quien, no que la fecha declarada sea cierta —el recibo no trae reloj— ni que las dos claves esten en manos distintas
limite | la cadena mide el nodo compartido —nombre y bytes—: refuta el salto omitido que cambiara un byte y el que renombrado no encaja; es ciega solo cuando la pagina y el nombre coinciden, y no cuenta los tramos que un eslabon no declara
-> cierra
```

El nodo compartido `73588f1c1f46` **no se lee de ningún campo declarado**: se recalcula con el
`sha256` de las 18 filas de página que viajan dentro de los dos recibos. Por eso la frontera puede
refutar un empalme que los dos archivos, cada uno por su lado, consideran íntegro.

## El segundo recibo: la forja, medida

Un verificador que sólo se ejecuta sobre el caso bueno mide su propia opinión. El control negativo de
este paquete altera el nodo intermedio en **las dos puntas a la vez** —el destino del eslabón 1 y el
origen del 2, con los declarados corregidos para que cada eslabón cuadre consigo mismo— y lo pasa por
el mismo comando:

```
eslabon | 1 de 2 | v2.32.0 -> v2.32.1 | 1 tramo(s) | no cierra
  firma | REFUTA | la firma no coteja este recibo | clave d75a980182b1 | 4997 bytes firmados
  regla | v2.32.0->v2.32.1 | ata la transformacion a e27dcc3d9ba9
  tramo | v2.32.0->v2.32.1 | intacta | 18 filas | 71c06f728cab
  veredicto | intacta | recalculado sobre 1 tramos | sostiene si
  limite | el verificador comprueba que las paginas encadenadas son las mismas; no que B hiciera su trabajo
  limite | la regla ata 1 tramo(s) a un artefacto declarado fuera; no prueba que B aplicara esa regla
eslabon | 2 de 2 | v2.32.1 -> v2.32.2 | 1 tramo(s) | no cierra
  firma | REFUTA | la firma no coteja este recibo | clave 3d4017c3e843 | 4997 bytes firmados
  regla | v2.32.1->v2.32.2 | ata la transformacion a b8282445cec3
  tramo | v2.32.1->v2.32.2 | intacta | 18 filas | 372de2cb4608
  veredicto | intacta | recalculado sobre 1 tramos | sostiene si
  limite | el verificador comprueba que las paginas encadenadas son las mismas; no que B hiciera su trabajo
  limite | la regla ata 1 tramo(s) a un artefacto declarado fuera; no prueba que B aplicara esa regla
frontera de cadena | continua | v2.32.1 | 71c06f728cab
rotacion | REFUTA | ata la frontera 73588f1c1f46 y este enlace entrega 71c06f728cab
cadena | 2 eslabones | 1 enlace(s) | 0 sin medir | veredicto divergente | sostiene no
autoria | 2 claves en 2 eslabones | d75a980182b1, 3d4017c3e843
limite | la rotacion la firma la clave que se va y ata la frontera de su enlace: acredita quien releva a quien, no que la fecha declarada sea cierta —el recibo no trae reloj— ni que las dos claves esten en manos distintas
limite | la cadena mide el nodo compartido —nombre y bytes—: refuta el salto omitido que cambiara un byte y el que renombrado no encaja; es ciega solo cuando la pagina y el nombre coinciden, y no cuenta los tramos que un eslabon no declara
-> no cierra
```

Léase la línea de frontera con cuidado, porque es la parte incómoda y la que se publica tal cual:
imprime **`continua`** con el digest forjado. La frontera es **ciega exactamente donde su `limite |`
lo declara** —cuando el nombre de la página y la página coinciden— y esa ceguera no se arregla
mintiendo en la línea: el agregado sigue siendo `divergente | sostiene no`, las dos firmas dan
`REFUTA` y el proceso devuelve **RC 1**. El enlace de la cadena no es lo que impide la forja; lo que
la impide es que cada eslabón esté firmado y que la frontera se recalcule sobre las filas, no sobre
el nombre.

Media forja —tocar una sola punta— la ve incluso la frontera: `frontera de cadena | ROTA` y RC 1, con
la etiqueta intacta. Es decir, el enlace **no compara nombres**.

## Los once archivos

| archivo | bytes | `sha256` (12) | qué es |
|---|---:|---|---|
| `verificar_recibo_externo.py` | 78 578 | `bcc57496f634` | el verificador; biblioteca estándar, cero dependencias |
| `R1.json` | 7 050 | `c88f4093c36c` | recibo `v2.32.0 -> v2.32.1`, con sus 18 filas de página dentro |
| `R1.firma` | 129 | `65ce91326d5a` | Ed25519 (RFC 8032) sobre la forma canónica del recibo |
| `R1.pub` | 65 | `40d359139cfd` | clave pública del emisor 1 — `d75a980182b1…` |
| `R2.json` | 7 050 | `255bfd60d047` | recibo `v2.32.1 -> v2.32.2`, 18 filas |
| `R2.firma` | 129 | `ecf355c27c19` | Ed25519 del emisor 2 |
| `R2.pub` | 65 | `0d0b053c1497` | clave pública del emisor 2 — `3d4017c3e843…`, **distinta** |
| `regla-v2.32.0-v2.32.1.txt` | 446 | `e27dcc3d9ba9` | la regla declarada **fuera** del testigo del eslabón 1 |
| `regla-v2.32.1-v2.32.2.txt` | 461 | `b8282445cec3` | la regla declarada fuera del eslabón 2 |
| `rotacion-v2.32.1.json` | 468 | `f5cfaf426bab` | el relevo: la clave 1 firma quién la sustituye y sobre qué frontera |

Total de las diez piezas con `sha256`: **94 441 B** (≈ 92 KiB); esta guía es la pieza once y no lleva
digest —no se firma un texto que habla de las firmas—. No viajan las páginas `.txt`: las 18 filas de cada una van dentro de su recibo, y por eso
la frontera se puede recalcular sin el árbol.

**Dos emisores, no uno.** Un recibo firmado dos veces por la misma clave prueba continuidad de bytes.
Dos claves distintas prueban lo que una auditoría recurrente necesita: que el segundo corte **no lo
firmó quien firmó el primero**. La verificación de una clave contra el otro recibo falla
(`firma | REFUTA`), y eso es el control.

**Y el número está escrito.** La corrida cierra con `autoria | 2 claves en 2 eslabones` y las dos
etiquetas: no hay que contar hexadecimales a ojo para saber si detrás de la cadena hay una mano o dos.
En una cadena de un solo auditor la línea dirá `1 clave en 2 eslabones` y el veredicto seguirá en
RC 0 —una bitácora personal es válida—, pero ya no se podrá confundir con una cadena entre partes.

## Lo que este recibo no prueba

Está impreso por el propio verificador en sus tres líneas `limite |`, y conviene leerlo antes de
comprar nada:

- Comprueba que las páginas encadenadas son las mismas; **no que B hiciera su trabajo**.
- La regla ata cada tramo a un artefacto declarado fuera del testigo; **no prueba que B aplicara esa
  regla**.
- La firma dice quién emitió estos bytes; **no que el emisor dijera la verdad** ni que la cadena mida
  lo que afirma medir.
- La frontera es ciega cuando el nombre y la página coinciden: el caso está arriba, con su RC 1.
- No cuenta los tramos que un eslabón no declara: un recibo puede omitir trabajo y seguir cerrando.
- No sobrevive a que el nodo intermedio se reescriba *y* se refirmen los dos eslabones: ahí ya no hay
  cadena que verificar, hay dos emisores nuevos, y lo que falla es la confianza en las claves.
- `rotacion |` acredita **quién releva a quién** y sobre qué frontera; la fecha la declara el propio
  certificado, porque los recibos no traen reloj, y dos claves pueden estar en la misma mano.
- `autoria |` cuenta **identidades criptográficas**, no partes independientes: dos claves distintas
  pueden estar en la misma mano. Que sean dos organizaciones, o que el dato de origen sea honesto, no
  lo mide este verificador ni ningún otro que sólo lea archivos.

## Procedencia y cómo se rehace

Las diez piezas son copias **byte a byte** de `protocol-core`: los nueve archivos del recibo @
`57458a7` (`examples/cadena-real/`, el certificado de relevo incluido) y el verificador @ `8961eba`,
la única pieza que cambió desde entonces —ahora cuenta las claves y el relevo, y no toca ni un byte
del recibo—. Los estados se midieron con
`platino-scan 1.5.8` sobre tres etiquetas consecutivas del repositorio `psf/requests`. En `protocol-core` cada paquete
lleva su `reemitir.py`: si un recibo envejece, se vuelve a emitir en lugar de editarse a mano.

Este repositorio **no** edita las copias: si una cambia, cae el control
`tests/test_verificacion_cadena_requests.py::test_p1_las_copias_son_las_que_se_firmaron`, que fija el
`sha256` de las diez.

## Cómo se comprueba desde aquí

```
python -m pytest -q tests/test_verificacion_cadena_requests.py
```

Cinco controles: las copias son las firmadas · la cadena honesta cierra con RC 0 y declara el relevo ·
la forja consistente da `divergente` con RC 1 · media forja da `ROTA` con RC 1 · un relevo mutado en
un carácter da `rotacion | REFUTA` con RC 1. El tercero y el cuarto afirman cosas **opuestas** sobre
la misma línea de frontera, y el quinto toca la única pieza que habla de las claves y no de los bytes,
así que ninguno puede pasar por accidente si el verificador cambia de conducta.
