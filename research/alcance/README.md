# Alcance — ¿la pieza abre la puerta al objeto?

La etapa 0 del embudo. Las otras cuatro (candidato, ruptura, consumidor, recepción)
suponen algo que nadie medía: que el lector **pueda llegar**. Una pieza puede
describir un objeto con precisión perfecta y no ofrecer ninguna puerta.

## El hallazgo que creó este instrumento

Medido el 17-Nov-2026 sobre el artículo `dev.to/5059635`:

| momento | superficie | huella | estado | detalle | veredicto |
|---|---|---|---|---|---|
| 19:56 | `devto/5059635` (vivo) | `287e6b023274` | `SOLO_TEXTO` | `code_span` | **SIN_ALCANCE** |
| 19:56 | `archivo:devto-articulo-final.md` (original) | `ab0eff5a1ab9` | `ENLACE` | `markdown` | **ALCANZABLE** |
| 20:05 | `devto/5059635` (vivo, corregido) | `868e951fcee2` | `ENLACE` | `markdown` | **ALCANZABLE** |
| 20:05 | `devto/5059635#render` (lo que la plataforma sirve) | `a1ad5a7718f1` | `ENLACE` | `html` | **ALCANZABLE** |

`ORIGEN_DIVERGE: 1` — el original enlaza el repositorio y la pieza publicada **no**.
En el cuerpo vivo, `github.com` aparece **0 veces** y el repositorio se nombra una
sola vez, entre acentos graves: `` `auditor-toolkit` ``.

El defecto no fue de cifras. El autor había auditado las cifras de esa pieza tres
veces. Nunca auditó si era alcanzable. **Un instrumento puede medir el objeto con
precisión y no medir su puerta.**

La tabla es **append-only**: la corrección añade la fila de las 20:05 y no borra la
de las 19:56. Una fila que se reescribe convierte la historia de la medición en
una opinión sobre el presente.

## La plataforma es inocente (medido, no supuesto)

Antes de publicar la corrección se midió el render del artículo huérfano:

```bash
--pieza devto:5059635 --render --origen devto:5059635   # SOLO_TEXTO · sin_divergencia
```

El `body_html` decía exactamente lo mismo que el `body_markdown`: **la plataforma
no había borrado ningún enlace, porque nunca hubo ninguno que borrar.** La puerta
se perdió al pegar el texto, no al servirlo. Sin ese control, el diagnóstico
habría sido "dev.to sanea enlaces" — falso, y habría mandado a arreglar el sitio
equivocado.

La plataforma **sí reescribe** algo al guardar: los bloques de código sin lenguaje
se guardan como ```` ```plaintext ````. El markdown enviado y el almacenado difieren
en 9 bytes (`ab0eff5a1ab9` → `868e951fcee2`). **La copia no es el objeto**: por eso
lo que se publica en la tabla es la huella del texto *leído*, y por eso el veredicto
se toma del render cuando se pide `--render`.

## La huella identifica el cuerpo; nadie la comparaba

Una fila mide una pieza en un momento. La columna `huella` es la identidad de ese
cuerpo, y hasta el 18-Nov-2026 **ninguna prueba la comparaba contra el sujeto
declarado en el pre-registro**. El único lector de la transición miraba el
*conjunto* de estados —`{SOLO_TEXTO, ENLACE}`—, que sigue siendo cierto si la
puerta vuelve a cerrarse y se anexa la fila.

Medido el 18-Nov-2026T04:38Z, nueve horas después de sellar la ventana del 19-N:

| cuerpo | bytes | huella | `indice-rc.vercel.app` |
|---|---|---|---|
| borrador en el repo | 15 085 | `ab0eff5a1ab9` | 0 |
| `devto/5059635` vivo | 15 376 | `e5cc6b0c797b` | 2 |

El cuerpo vivo había cambiado desde `868e951fcee2` (20:05Z): se anexó una «Nota
del método» con dos enlaces a `indice-rc.vercel.app`, +291 B que el borrador no
tiene. La fila dice `origen: sin_divergencia` y **no miente**: esa columna compara
el veredicto —¿hay puerta?—, no el texto. Un nombre que invita a leer «mismo
cuerpo» cuando significa «misma puerta».

Dos lectores cierran eso, y los dos se probaron con la mutación que los falsa:

- `test_cada_identidad_del_sujeto_esta_declarada` — la historia de huellas de la
  pieza viva es una lista **cerrada**. Una huella nueva obliga a escribir ahí por
  qué: un cambio silencioso del sujeto se vuelve una decisión con autor.
- `test_la_transicion_queda_anexada` — la fila **vigente** debe ser `ENLACE`.
  Medido: con una fila `SOLO_TEXTO` anexada, la aserción de conjunto seguía
  pasando y la de vigente cayó nombrando `la puerta de devto/5059635 esta cerrada
  AHORA`.

### La cadena se deriva; el terreno del pre-registro, no

Las tres identidades del artículo no son tres constantes con la procedencia escrita
en prosa: **dos se derivan del repo, sin red**.

| paso | qué es | ch | B | huella |
|---|---|---|---|---|
| borrador en el repo | el texto versionado | 14 806 | 15 085 | `ab0eff5a1ab9` |
| + normalización de la plataforma | una valla sin lengua se etiqueta `plaintext` | 14 815 | 15 094 | `868e951fcee2` |
| + «Nota del método» (276 ch / 282 B) | el bloque pegado el 18-N 04:38Z | 15 091 | 15 376 | `e5cc6b0c797b` |

La consecuencia incómoda: **la «corrección» de las 20:05 no escribió una segunda
redacción.** Su cuerpo es el borrador del repo más lo que la plataforma hace sola,
byte por byte. `test_la_cadena_de_identidades_se_deriva_sin_red` calcula los dos
últimos pasos. Medido: vaciar la normalización rompe la derivación en el aserto de
la huella, y mover un carácter de la nota la rompe en el de la longitud — cada
mutante muere en el aserto que le toca, no en un traceback.

Y el hueco que ninguna derivación tapa: el pre-registro declara su terreno como
`artículo 14 824 B`. **`14 824` no es ninguna magnitud de ningún cuerpo medible, en
ninguna unidad** — 14 806 / 14 815 / 15 091 caracteres; 15 085 / 15 094 / 15 376
bytes. El único cuerpo que pudo medirlo es el de las 19:56, del que se guardó la
huella (`287e6b023274`) y **no el texto**: un conteo de un cuerpo que ya no existe.
En el mismo bloque, el sujeto de software se identifica por commit (`@ 98432e3`) y
el editorial por tamaño; la misma regla, aplicada a medias.
`test_el_pre_registro_identifica_el_repo_por_commit_y_el_articulo_por_tamano` fija
las dos mitades, de modo que ni el borrador ni el pre-registro pueden moverse sin
pasar por ahí.

### La nota tiene procedencia conocida y fuente ausente

El tercer paso de la cadena es el único que **no** sale de este repo. Medido a mano
el 18-11-2026 sobre `platino-labs`:

```
git grep -F "Nota del método"          → 0 coincidencias (todo el árbol rastreado)
git grep -l "indice-rc.vercel.app"     → 2 archivos · 5 ocurrencias
git grep -il "devto|dev.to" -- '*.py'  → tools/variantes_red.py, que LIMPIA
                                          (quita comentarios HTML y front matter)
                                          y no anexa ningún pie
```

Es decir: **los dos artefactos que la nota enlaza sí están declarados** — la raíz
`indice-rc.vercel.app` y `/simulador.html`, publicados y medidos el 12 y 13-11-2026
en el `BITACORA/bloque-520-escaparate-indice-rc.md` del otro árbol — pero **el bloque
pegado no existe en ningún archivo versionado de ninguno de los dos repos**. La
sustancia de la genealogía cuadra; el mecanismo no, y no se anota como si hubiera
sido medido.

Es la tercera instancia de una misma clase: **lo que llega al público no es el
objeto versionado.** El `14 824 B` de arriba no es ningún cuerpo; la «corrección» de
las 20:05 no escribió un segundo borrador; y el cuerpo vivo arrastra 276 caracteres
que ningún archivo produjo. En los tres casos la diferencia es real y su fuente es
ausente.

Por eso la frontera no se queda en prosa:
`test_la_nota_tiene_procedencia_conocida_y_fuente_ausente` fija que el borrador **no**
contiene la nota y que ningún archivo de `case_studies/` la publica. Medido: pegar el
bloque en el borrador mata ese aserto con `'Nota del método' unexpectedly found`. Si
mañana alguien la pega, el vivo deja de ser `normalizado + nota` y el test lo dice
antes que la lectura del jueves.

**Frontera declarada:** el hecho es cruzar-repos, así que no tiene lector automático
—este repo no puede leer el árbol de `platino-labs` en su CI—. Se re-mide con los tres
comandos de arriba, igual que la URL del `bloque-520` se re-mide con `curl -sI`.

## Los cuatro estados

| estado | significado | se arregla con |
|---|---|---|
| `ENLACE` | hay URL en posición de enlace | nada: la puerta está abierta |
| `SOLO_TEXTO` | el objeto está nombrado, sin puerta | corchetes alrededor de la URL |
| `HUERFANO` | el objeto no aparece ni nombrado | escribir el objeto en la pieza |
| `NO_MEDIDO` | la pieza no se pudo leer | reintentar; **nunca** se lee como huérfano |

`SOLO_TEXTO` lleva el **detalle** de la causa, porque "falta el enlace" es un
diagnóstico y no una causa: `url_desnuda` (la dirección está escrita, sin
corchetes), `code_span`, `fence`, `imagen` (la URL pinta un pixel y no una
puerta), `referencia_sin_uso` (definida y nunca usada: el lector no la ve),
`mencion` (solo el nombre).

## Cuatro trampas que el instrumento no negocia

1. **URL desnuda no es `ENLACE`.** Se reporta `url_desnuda`. Un falso rojo se
   corrige añadiendo corchetes; un falso verde autoriza publicar una pieza
   huérfana creyendo que tiene puerta. La asimetría es deliberada.
2. **Nombrar no es enlazar.** `` `auditor-toolkit` `` describe el objeto y no lo
   alcanza. Es el defecto medido, con nombre propio.
3. **Una imagen no es una puerta.** `![portada](url)` no se pincha hacia el
   objeto, y su URL no la ve el lector. Mismo criterio que `cover_image: None`
   frente a `social_image`: una portada no es un enlace.
4. **La página servida no es la pieza.** La barra del sitio, el perfil del autor y
   la barra lateral enlazan a GitHub por su cuenta. Contar `<a href>` en el HTML
   público daría verde a cualquier artículo, incluso a uno que no menciona el
   objeto: es un **falso verde de fábrica**. Por eso `--render` lee `body_html` —
   el cuerpo que la plataforma renderizó— y no el documento completo.

## Reproducir

```bash
# reproducir
python3 research/alcance/instruments/medir_alcance.py --pieza 5059635 \
  --debe https://github.com/alexisromtz-lab/auditor-toolkit \
  --origen case_studies/devto/encontre-2-bugs-reales-en-django-20261117.md

# el render que sirve la plataforma, contra el markdown que la plataforma guarda:
# la misma pieza, tres objetos (markdown · body_html · pagina servida)
python3 research/alcance/instruments/medir_alcance.py --pieza 5059635 --render \
  --debe https://github.com/alexisromtz-lab/auditor-toolkit \
  --origen devto:5059635

# control positivo: el original corregido debe dar RC 0
python3 research/alcance/instruments/medir_alcance.py \
  --pieza case_studies/devto/encontre-2-bugs-reales-en-django-20261117.md \
  --debe https://github.com/alexisromtz-lab/auditor-toolkit

# control negativo: pieza ilegible => NO_MEDIDO, RC 2, nunca HUERFANO
python3 research/alcance/instruments/medir_alcance.py --pieza 999999999 \
  --debe https://github.com/alexisromtz-lab/auditor-toolkit

# self-test del instrumento, sin red; el conteo lo publica la corrida
python3 research/alcance/instruments/medir_alcance.py --self-test
```

El código de salida **es** el veredicto, porque esto es una compuerta y no un
medidor: `0` ALCANZABLE · `1` PARCIAL o SIN_ALCANCE · `2` NO_MEDIDO · `20`
argumentos mal formados.

Los vocabularios de estado y de veredicto son **disjuntos a propósito**: `estado`
habla de un objeto (`ENLACE` · `SOLO_TEXTO` · `HUERFANO` · `NO_MEDIDO`) y
`veredicto` de la pieza entera (`ALCANZABLE` · `PARCIAL` · `SIN_ALCANCE` ·
`NO_MEDIDO`). Reutilizar una palabra en los dos fue el error que este instrumento
cometió en su primer borrador y que solo se vio al escribir su prueba.

## La columna `origen`, y por qué no dice `coincide`

`origen` compara la pieza con el original declarado. Tiene cuatro etiquetas y
ninguna es "coincide", aunque el caso normal lo parezca: lo que se mide es **"la
pieza no perdió ninguna puerta que el original tuviera"**, no "las dos dicen lo
mismo". Si la plataforma *añade* un enlace (autolink de una URL desnuda), el render
sale `ENLACE` y el markdown `SOLO_TEXTO`: los dos objetos **no** coinciden, y sin
embargo no se perdió nada. Se llama `sin_divergencia` porque es lo que se midió.

| etiqueta | significado |
|---|---|
| `divergente` | el original enlazaba y la pieza no: **se perdió la puerta** |
| `sin_divergencia` | la pieza no perdió ninguna puerta del original |
| `sin_origen` | no se declaró original |
| `origen_ilegible` | se declaró y no se pudo leer |

## Publicar: lo que la API escribe y lo que solo lee

Cuatro hechos medidos el 17-Nov-2026 publicando la corrección del `5059635`. Ninguno
se deduce de la documentación; los cuatro costaron una medición.

1. **`cover_image` es de lectura.** `PUT` con `cover_image` devuelve **HTTP 200** y
   el campo sigue en `None`. El parámetro de escritura es **`main_image`**: con él,
   `cover_image` pasa a ser la URL del CDN a `width=1000,height=420`, el aspecto
   exacto que dev.to recomienda.
2. **Un 200 no es un efecto.** La primera escritura devolvió 200 y el cuerpo no
   cambió. Se verifica con un `GET` posterior *y* con la huella del texto, nunca con
   el código de estado: el mismo «verde sin efecto» que este corpus persigue en sus
   propias compuertas.
3. **La página pública responde 403 a agentes y 200 a un navegador.** Un 403 en el
   peldaño de la página es `NO_MEDIDO`, jamás «0 enlaces»: medir el bloqueo y
   llamarlo cero es el defecto que esta tabla existe para no repetir.
4. **El locus se toma de `canonical_url`, no de la memoria.** Un slug compuesto a
   mano devolvió 404 sobre una pieza que existía: se midió una URL inexistente y se
   habría diagnosticado «el artículo desapareció».

## Tres superficies, y los peldaños que cada una tiene

Una superficie sin delimitador declarado no se mide. Por eso `--pieza` no adivina lo
que recibe: lo declara. Lo que sigue se midió el 17-Nov-2026 contra el mundo, no
contra la documentación.

| superficie | especificación | peldaños | delimitador |
|---|---|---|---|
| dev.to | `5059635` · `devto:5059635` | **dos**: `body_markdown` y `body_html` | `<a href>`, y `<a href>` escapado dentro de `<code>` |
| release de GitHub | `gh:<owner>/<repo>[@tag]` | **uno**: `body` | `<a href>` |
| Zenodo | `zenodo:<registro>` | **uno**: `metadata.description` | `<a href>` |
| archivo local | ruta | el que pida `--render` | el mismo |
| URL cruda | `https://…` | ninguno | aviso en stderr, `NO_MEDIDO` |

Portar el lector de `dev.to` a las otras dos superficies midió cuatro cosas que
ninguna de ellas declara:

1. **La API de releases de GitHub no publica `body_html`.** Verificado con
   `'body_html' in d` → `False`. Pedir el segundo peldaño ahí **no es** `NO_MEDIDO`:
   es `RC 20`. Un `NO_MEDIDO` promete una medición que no puede llegar nunca, y este
   corpus ya pagó ese defecto. `--render` sobre un release es un error de uso, no un
   estado del objeto.
2. **Una copia servida antes de corregir la pieza se lee como si siguiera rota.**
   Mismo endpoint, dos segundos de diferencia: 94 B y 515 B. Desde entonces el lector
   pide `Cache-Control: no-cache`; sin eso el instrumento producía un rojo falso
   sobre una pieza que ya estaba arreglada, y el rojo venía del transporte.
3. **El depósito declara puertas en dos sitios que no son el cuerpo.** Además de
   `related_identifiers`, el registro lleva `custom["code:codeRepository"]`. Los dos
   se pintan en la barra lateral. **No se suman al veredicto** (sería sumar dos
   superficies en un veredicto) y **no se ignoran** (daría un rojo falso sobre la
   página): se publican aparte con las dos líneas `RELACIONES` y `CODIGO DECLARADO`.
   No son columnas de la tabla, que conserva sus ocho.
4. **Editar un DOI publicado con la forma vieja pierde campos en silencio.** El
   registro se creó con `related_identifiers[].relation`; el flujo de borrador
   espera `relation_type`. Un `PUT` al borrador devolvió **HTTP 200** y dejó
   `creators`, `resource_type`, `license` y `custom` en `null`, además de recortar
   `related_identifiers`. **La publicación está fail-closed** —la validación rechazó
   el borrador con 400— y el borrador se descartó (`DELETE` → 204) verificando los
   catorce campos contra la copia previa: los catorce, idénticos. El `200` no era
   prueba de que el campo hubiera entrado.

### Dos hallazgos sobre piezas ya publicadas

Las dos se midieron **antes** de tocarlas, y las filas de antes y después están en
`data/ALCANCE.tsv` (append-only: la corrección agrega fila, no edita la vieja).

| pieza | antes | después |
|---|---|---|
| `gh:alexisromtz-lab/auditor-toolkit@v0.2.0` | `fd3f50b02eae` · repo `SOLO_TEXTO/url_desnuda`, DOI `HUERFANO/ausente` · **0/2** · `SIN_ALCANCE` | `795886a32837` · repo `ENLACE`, DOI `ENLACE` · **2/2** · `ALCANZABLE` |
| `zenodo/24323318` | `bdd5b6455029` · repo `SOLO_TEXTO/mencion` · **0/1** · `SIN_ALCANCE` | sin cambio: `mencion` en el cuerpo, `CODIGO DECLARADO: 1 … 1 hacia los objetos pedidos` |

La nota del release `v0.2.0` era la línea que GitHub autogenera: 94 bytes, un
`**Full Changelog**` y ni una puerta al repositorio ni al DOI. La página del DOI
nombra `auditor-toolkit` **sólo** dentro de la URL de Pages, y su descripción no
enlaza el código. La diferencia entre las dos: el release no tenía ninguna puerta y
se arregló; el registro ya tenía la de la barra lateral, así que su rojo es de
cuerpo, no de página. Corregir el cuerpo de un DOI publicado a cambio de arriesgar
sus metadatos es un mal cambio: la puerta ya está abierta.

## Límites declarados

- No es un parser CommonMark: mide presencia de URL en posición de enlace. Los
  enlaces por referencia se resuelven (definición + uso); los construidos por
  otra extensión de la plataforma no se ven.
- Mide la pieza que se le entrega. Si dev.to reescribe el cuerpo al guardar, la
  copia que se midió no es la copia que se publicó: por eso `--origen` existe y
  por eso la tabla publica la **huella** del texto leído.
- No mide si el objeto destino responde: mide si existe una puerta, no si está
  abierta al otro lado.
- No corrige la pieza. Es un lector; publicar exige un acto humano.
- Si se pide `--origen` y no se puede leer, la fila dice `origen_ilegible`, no
  `sin_origen`: "no me dieron original" y "no pude leerlo" son estados distintos.
- **La red caída no fabrica cuerpo.** `_json_http` devuelve `None` y los cuatro
  peldaños lo propagan como `NO_MEDIDO`. Fabricar `''` en su lugar no levanta
  nada: `''` se clasifica `HUERFANO` y la pieza se publica huérfana durante un
  corte de red. El self-test es offline por diseño, así que esa orilla tiene
  canarios propios que sustituyen `urlopen` y el lector remoto. Medido el
  17-11-2026: antes de esos canarios, dos mutaciones que fabricaban cuerpo vacío
  sobrevivían **74/74 en verde**.
- El release de GitHub tiene **un** peldaño: no hay HTML servido que contrastar. La
  página renderizada autolinkea las URL desnudas, así que `SOLO_TEXTO/url_desnuda`
  sobre un release es un **falso rojo deliberado y barato**: el arreglo es un enlace
  markdown explícito, no un cambio en el instrumento.
- **Un HTTP 200 no prueba que el campo entró.** Medido el 17-11-2026 sobre el
  registro Zenodo `24323318`: `PUT /api/records/<id>` devolvió 200 y dejó
  `creators`, `resource_type`, `license` y `custom` en `null`. El registro publicado
  exige `POST /draft` → `PUT /draft` → `POST /draft/actions/publish`, y un registro
  creado con la forma heredada `related_identifiers[].relation` debe migrarse a
  `relation_type` al editar, o el borrador anula esos campos en silencio. La
  publicación es *fail-closed* (400), así que el DOI no corrió riesgo — pero el 200
  no era evidencia. Este lector no escribe; si algún día escribe, la lección entra
  aquí antes que el código.
