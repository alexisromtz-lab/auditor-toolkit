<!-- HUELLA-README-AUDITOR-TOOLKIT-20261021 -->
# Auditor-Toolkit — verificación metrológica y falsadores

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24293665.svg)](https://doi.org/10.5281/zenodo.24293665)

Instrumentos para auditar artefactos, manifiestos y CI **sin confiar en la palabra del autor**.

La mayoría de los benchmarks miden la media. Estos instrumentos miden **el límite del instrumento**:
qué puede ver, dónde es ciego, y qué devuelve cuando no alcanza a decidir.

Cada pieza cumple cuatro reglas, y el README las muestra en vez de jurarlas:

1. **Control negativo** — todo instrumento trae el mutante que *debe* fallar.
2. **Límite declarado** — se dice dónde el instrumento es ciego. Un instrumento sin límite declarado es otra caja negra.
3. **Procedencia** — cada cifra viaja con el comando que la produce.
4. **Reproducibilidad** — un comando, sin red, reproduce la tabla.

Si un número de este README no tiene comando, es un error del README: repórtalo con el `sha256` del archivo implicado.

---

## Demos en vivo — sin clonar, sin instalar

**[→ abrir las demos](https://alexisromtz-lab.github.io/auditor-toolkit/)**

Contrata la auditoría detrás de ellas: **[forense de CI — alcance fijo, precio publicado](https://alexisromtz-lab.github.io/auditor-toolkit/oferta.html)**.

Cada demo es una sola página autocontenida. Ninguna es una maqueta: la aritmética
que corre en tu navegador es un port línea por línea de un motor en Python, y la
carpeta `demo/<nombre>/` publica el banco de respuestas congelado junto al
falsificador que prueba que el port no se desvió. Sin llamadas de red, sin paso
de compilación, sin dependencias.

| Demo | Qué contesta | Banco de respuestas |
|---|---|---|
| [Clasificador de campos electromagnéticos](https://alexisromtz-lab.github.io/auditor-toolkit/demo/clasificador-de-campos/) | ¿A qué clase algebraica pertenece un campo `(E, B)` — y qué sobrevive a todo cambio de marco? | 66 casos + 8 controles de borde |
| [¿Tu nulo tiene dientes?](https://alexisromtz-lab.github.io/auditor-toolkit/demo/nulo-con-dientes/) | ¿Este test de permutación es un nulo para el invariante que dice destruir? Cinco remuestreadores, dos invariantes, cuatro estados. | 140 casos |
| [El piso de detección: ε no es una tolerancia](https://alexisromtz-lab.github.io/auditor-toolkit/demo/piso-de-deteccion/) | Una compuerta con ε constante no elige una precisión: elige entre dos cegueras. Mueve δ y mira la compuerta local ver lo que la constante aprueba. | 80 campos bit a bit + 108 compuertas |
| [El umbral: paga el intento, y ¿sobrevives a cobrarlo?](https://alexisromtz-lab.github.io/auditor-toolkit/demo/umbral-economico/) | Un intento cuesta `C` y paga `V` con probabilidad `p`. Dos preguntas que parecen una: si el intento paga en promedio, y si te quedan intentos cuando por fin sale. | 250 estados congelados · 4 270 valores exactos |

Cada página termina diciendo qué **no** prueba. Ese bloque no es decoración:
`tools/verificar_limites.py` falla cerrado con `RC 1` si una página lo pierde, lo deja
vacío, baja de dos límites declarados o deja una traducción atrás. Una página que no
sabe nombrar su propio límite aquí no está terminada.

Los motores de los que se tomaron **los tres primeros** ports viven en un
repositorio privado. El cuarto trae el suyo: `demo/umbral-economico/umbral.py`
**es** el oráculo, sólo biblioteca estándar, y corre desde cualquier sitio. Lo que
sí es público —y suficiente— es el banco de respuestas y la comprobación que
vuelve a correr cada port contra él:

```
python3 demo/clasificador-de-campos/verificar_paridad.py   # paridad contra el banco congelado
node    demo/clasificador-de-campos/verificar_ui.js        # la página arranca de verdad
python3 demo/nulo-con-dientes/verificar_paridad.py         # lo mismo, para el nulo de remuestreo
node    demo/nulo-con-dientes/verificar_ui.js
python3 demo/piso-de-deteccion/verificar_paridad.py        # lo mismo, para el piso de detección
node    demo/piso-de-deteccion/verificar_ui.js
python3 demo/umbral-economico/verificar_paridad.py         # lo mismo, para el umbral económico
node    demo/umbral-economico/verificar_ui.js
python3 demo/umbral-economico/umbral.py --self-test        # el oráculo, solo, sin más imports que stdlib
python3 -m pytest tests/ -q                                # todo lo anterior, más los mutantes
```

### Qué significa «no se desvió», exactamente

La segunda pieza declara su límite en vez de prometer de más. Toda salida
**discreta** —estado, código de retorno, los dos veredictos, número de muestras—
es idéntica en los 140 casos congelados. Los flotantes se comparan por distancia
en ULP y quedan dentro de **1 ULP medido, 4 declarados**. La cota no es un
apaño: CPython manda `x**2` a la `libm` del sistema, que no redondea
correctamente, así que `x**2 != x*x` en uno de cada ~800 dobles de esta máquina —
ningún port entre lenguajes puede ser bit a bit ahí sin reimplementar la libm del
anfitrión, y eso ataría el banco de respuestas a una sola máquina. Por eso la
página afirma **veredictos idénticos**, nunca «bit a bit», y el falsificador falla
si un campo discreto se mueve.

La tercera pieza añade un **segundo** nivel declarado, porque sus cantidades están
peor condicionadas que las de la pieza 2. Sus 16 campos de perfil por caso se
comparan **bit a bit** —80 de 80 exactos, 0 ULP— y sus 108 compuertas se comparan
como enteros exactos. Pero tres de sus diagnósticos son el cociente de una
diferencia que cancela: `τ = |div_central − div_exacta|`, así que un solo ULP en
`div` se convierte en error relativo grande en `τ`, y `τ̂/τ` lo amplifica.
`Math.exp` (V8/fdlibm) y `np.exp` (libm) difieren en 908 de 9 216 nodos por
exactamente 1 ULP; el cociente queda en **5.6e-13 medido, 1e-11 declarado**. Eso
no es deriva del port —es el condicionamiento de la cantidad— y la página lo dice
en vez de esconder un factor de apaño. Lo que hace fiables las cifras que lee un
visitante es otra cosa, y es comprobable: en las 108 compuertas congeladas
**ningún nodo cae a menos de 1e-9 relativo de su umbral** (`cerca_del_umbral == 0`),
así que cada conteo que la página muestra es exacto entre implementaciones, no
sólo parecido.

Dos defectos de esta pieza fueron invisibles para ella hasta que la página se abrió
en un navegador. Un control declarado `step="0.02"` **redondeaba el preset `δ = 0.25`
a `0.26`**: la cifra en pantalla cuadraba con el dibujo y las dos mentían sobre el
nombre del preset. Y el rótulo del eje del canvas y todas las etiquetas de fila de la
tabla de medidas seguían en español en la vista inglesa — el mismo defecto de la
pieza 1, una capa más abajo. Ahora los dos son asertos: el stub de DOM aplica la
regla de redondeo al paso del navegador, y toda cadena pintada o celda de tabla que
contenga prosa tiene que existir en el diccionario del idioma activo. **Diez
mutaciones, una por aserto, tienen que devolver `RC 1`** — un verificador que nunca
ha fallado es un adorno.

### Qué cambia la cuarta pieza: no había nada que portar

Las tres primeras demos son **ports**. Había un motor; el trabajo era probar que la
copia del navegador no se desvió de él. La cuarta no tuvo motor que portar —no hay
ninguno en el corpus—, así que se escribió dos veces, por caminos independientes, y su
falsificador compara **dos cómputos del mismo número**: la suma término a término de
`E[K]` contra su forma cerrada `(1 − uᵐ)/p`, y el motor JavaScript contra el oráculo
Python. La tolerancia es **0.0**, no una cota, porque nada en este motor es
trascendente: no hay último ULP del que discutir. 250 estados, 4 270 valores, 0
discrepancias.

Dos consecuencias que conviene nombrar:

- **El oráculo es público, y eso se mide.** `fixture.json` declara
  `fuente_publica: true` —la única afirmación que las tres primeras piezas no podían
  hacer— porque `demo/umbral-economico/umbral.py` viaja en la misma carpeta. La batería
  de tests prueba la afirmación en vez de enunciarla: copia ese único archivo a un
  directorio temporal y corre allí `python3 -I umbral.py --self-test`, con `-I`
  ignorando `PYTHONPATH` y el sitio de usuario, de modo que una dependencia oculta del
  corpus haría fallar la corrida en vez de esconderse en ella.
- **La afirmación es sobre el signo, no sobre la supervivencia.**
  `EV_política = q·(V − C/p)` con `q = 1 − (1−p)ᵐ` es un múltiplo positivo de
  `pV − C`, así que el signo no puede depender nunca de `m`; `m` sólo fija
  `P(ruina) = (1−p)ᵐ`. Los cuatro presets son exactamente ese 2×2: *al filo* paga +0.5
  por intento con 57.4 % de ruina, *sólido* paga +25 con 3.2 %, *bajo el umbral*
  **sobrevive para perder** (−4 con 0.2 % de ruina) y *una bala* paga +400 mientras se
  juega a cara o cruz si llega a cobrar.

Seis estados congelados se sientan exactamente sobre `p·V = C`, donde la afirmación del
signo tiene que sostenerse sin margen alguno (`cerca_del_umbral == 6`, banda
`1e-12·max(V,C)`). Si dejaran de caer en esa banda, el banco de respuestas devolvería
`RC 5` y nombraría qué se movió —el oráculo, el motor o los valores— en vez de debilitar
en silencio la afirmación que la página hace.

#### Lo que encontró mirar la página, y el verificador no podía

Todo lo de arriba lo miden programas. Los cuatro defectos de abajo **no**: salieron de
renderizar la página en un navegador headless y leer el PNG, y cada uno es hoy un
aserto para que esa clase no vuelva en silencio:

| lo que mostró el render | por qué el verificador estaba ciego | aserto |
|---|---|---|
| la vista inglesa pintaba el mensaje de "fuera del mapa" **en español** | `fuera_mapa` estaba declarada **dos veces** dentro de `TEXTO.en`, así que la cadena española *sí* estaba en el diccionario inglés. "¿Está esta cadena en el diccionario?" no puede verlo | **A16** recorre cada bloque de idioma buscando una clave declarada dos veces |
| pasar de ES a EN dejaba los rótulos españoles **debajo** de los ingleses | ningún pintor llamaba a `clearRect`, y el `clearRect` del stub de DOM no hacía nada: un pintor que nunca limpia parecía correcto | **A18** repinta tras cambiar de idioma *sin* limpiar a mano; el stub ahora borra de verdad |
| el eje x del gráfico de ruina no tenía **números**, y el título `m` chocaba con la marca `200` | del texto de canvas se comprobaba que estuviera *traducido*, nunca *dónde* cae | marcas en `10 / 50 / 100 / 200`, título centrado, medido por los dos casos que A7 pinta ahora |
| las dos placas del mapa `EV < 0` / `EV > 0` **se tocaban**, tapando justo la frontera que explican | A7 pregunta qué se pinta, no qué se lee | 32 px de hueco; las dos siguen en el diccionario |

La pieza además **publicaba cifras que nadie contó**: el pie anunciaba *26 880 valores
analíticos y 40 estados de simulación* mientras el fixture tenía **4 270 valores sobre
250 estados, 4 de ellos con bloque Monte Carlo**. Una página puede dar paridad exacta y
mentir en su propio pie. `verificar_paridad.py` ahora lee el número impreso en cada
idioma y lo compara con el conteo que acaba de hacer: **RC 8**, *el pie anuncia cifras
que nadie contó*.

#### Lo que encontró la CI y la corrida local no podía

El primer push salió rojo en `ubuntu-latest` / Python 3.12 mientras la misma batería
estaba verde en el portátil, y el fallo no era del motor: `procedencia.python` —el
intérprete que registró el fixture— estaba dentro de los bytes que se comparaban.
Medido: **3.9.6 y 3.12.13 producen los mismos 4 270 valores, bit a bit**; la única
diferencia entre los dos archivos es la cadena `3.9.6` → `3.12.13`, dos bytes. El
falsificador estaba midiendo al observador.

`--check` ahora compara el **sujeto** —todo menos los campos que sólo describen a quien
midió— y publica qué dejó fuera, para que la excepción se lea en vez de suponerse. Un
test fija las dos mitades: cruzar el intérprete sigue verde, y mover la semilla es `RC 5`
nombrando `cambió el contrato del Monte Carlo`.

La misma sesión cazó una intermitencia del arnés: `node` (24.15.0, macOS 26.5.2) se
cuelga al apagarse en 3 de 150 corridas de *una* página mutada — `sample` lo encuentra
dentro de `WorkerThreadsTaskRunner::Shutdown()`, después de haber impreso el fallo. La
página intacta: 0 de 200. El banco de mutaciones de la pieza 3 reintenta una vez y avisa;
un cuelgue de verdad cuelga también el reintento. El reintento ya se disparó en una
corrida real: la batería terminó verde con un `UserWarning`, que es justo el punto —la
afirmación no es «nunca se cuelga».

#### Lo que costó la cuarta pieza

Líneas escritas a mano, sin datos generados, con la misma medida para las cuatro:

| pieza | líneas a mano | de ellas el oráculo | filas de mutación en `pytest` |
|---|---|---|---|
| 1 · clasificador de campos | 1 406 | 0 (portada) | 0 — su test sólo invoca los dos verificadores |
| 2 · nulo de remuestreo | 1 802 | 0 (portada) | 6 |
| 3 · piso de detección | 1 827 | 0 (portada) | 10 |
| **4 · umbral económico** | **2 387** | **630** (`umbral.py` + `generar_fixture.py`) | **18** (5 capas de paridad + 13 de UI) |

El número de asertos no es columna a propósito: los cuatro verificadores no cuentan en
la misma unidad (la pieza 1 informa "32 ids · 18 readouts · 8 métodos de canvas"; la 3,
"14 comprobaciones"). Las filas de mutación sí son comparables, porque cada una es una
rotura nombrada que tiene que enrojecer al aserto que la posee.

La cuarta cuesta **cerca de un tercio más**, y ese tercio es exactamente lo que las
tres primeras no tuvieron que escribir: un motor del que portar. Restadas esas 630
líneas, la fábrica queda plana — 1 757 contra 1 802 y 1 827. Lo que creció sin que
nadie lo pidiera es el **verificador** (607 líneas contra 296–523), porque cada defecto
encontrado mirando se volvió un aserto. Ese es el intercambio que este escaparate hace
a propósito: la página es barata, la prueba de que la página está bien no lo es.

El tiempo transcurrido **no se mide** aquí: las sesiones no estaban instrumentadas, y
un número dictado de memoria sería el mismo defecto que tenía el pie.

La primera corrida de CI, ya publicado, costó **121 líneas** más que ninguna columna de
arriba recoge: 43 de prosa, 40 de test y 38 de código, ninguna en la página. Un defecto
del falsificador no encarece la pieza; encarece la prueba —que es lo que este escaparate
vende.

---

## Catálogo público — un comando por instrumento

Son repositorios públicos distintos, todos medidos `PUBLIC` en GitHub. Cada comando de abajo se
corrió antes de publicarse y devolvió `RC 0` con su propio uso impreso. A `uvx` se le pasa la URL
`git+https` completa porque **ninguno de estos paquetes está en PyPI**: un nombre suelto resolvería
al código de otro o a nada, y un comando que sólo funciona en la máquina del autor no es un comando.

```bash
uvx --from git+https://github.com/alexisromtz-lab/fsm-ledger-guard       fsm-ledger-guard       --help
uvx --from git+https://github.com/alexisromtz-lab/git-complement-audit   git-complement-audit   --help
uvx --from git+https://github.com/alexisromtz-lab/test-ordinal-ratchet   test-ordinal-ratchet   --help
uvx --from git+https://github.com/alexisromtz-lab/merge-lattice-governor merge-lattice-governor --help
uvx --from git+https://github.com/alexisromtz-lab/red-green-sandbox     redgreen-sandbox       --help
```

La quinta línea lleva dos nombres distintos a propósito —la distribución es `red-green-sandbox` y el
ejecutable es `redgreen-sandbox`— y `uvx` lo dice cuando los nombres no coinciden en vez de fallar en
silencio. Una sexta pieza, [`ts-py-anchor-guard`](https://github.com/alexisromtz-lab/ts-py-anchor-guard),
falta de ese bloque a propósito: su `pyproject.toml` no declara `[project.scripts]`, así que es una
GitHub Action cuyos códigos de salida son el contrato, no un CLI. Se declara aquí en lugar de
inventarle una línea de `uvx` que se rompería al copiarla.

| Repositorio | Qué pregunta contesta |
|---|---|
| [`fsm-ledger-guard`](https://github.com/alexisromtz-lab/fsm-ledger-guard) | ¿Una máquina de estados financiera conserva su saldo, o hay un ciclo que lo fuga? |
| [`git-complement-audit`](https://github.com/alexisromtz-lab/git-complement-audit) | ¿Qué rutas guarda git fuera de `HEAD`, antes de que `worktree prune` o `gc --prune` las destruyan? |
| [`test-ordinal-ratchet`](https://github.com/alexisromtz-lab/test-ordinal-ratchet) | ¿Dos pruebas se pisan el nombre, y cuánta deuda heredada no está viendo nadie? |
| [`merge-lattice-governor`](https://github.com/alexisromtz-lab/merge-lattice-governor) | ¿En qué orden exacto aterrizan las ramas bajo solvencia por prefijo? |
| [`red-green-sandbox`](https://github.com/alexisromtz-lab/red-green-sandbox) | ¿El parche resuelve el issue (`RC != 0` → `RC == 0`) sin mutar el examen? |

## El censo — lo que el instrumento dice de sí mismo

[`panel-de-estado.md`](./panel-de-estado.md) es un corte **fechado**, no un estado vivo: 52
repositorios de una máquina, cada uno con sus cuatro fronteras medidas por separado —`sucio` (árbol
contra `HEAD`), `sin_empujar` (`HEAD` contra su upstream), `sin_fusionar` (`HEAD` contra `origin/main`)
y `ci` (¿el commit del tronco pasa sus propios checks?)—, más la tabla de límites y el único comando
que reproduce el corte. Cuando una frontera no se puede medir, la fila dice `NO_MEDIDO` y el panel la
cuenta en su propia columna: **una referencia ausente nunca se colapsa a cero**, que es justo el modo
de fallo que este toolkit audita en otros.

Casi todos los tableros llaman limpio a un repositorio cuando `git status` está vacío, aunque su CI
esté apagado. Éste no puede: `limpio` exige `sucio = sin_empujar = sin_fusionar = 0` **y**
`ci = VERDE`. El corte del `2026-11-30T03:07:14Z` devuelve **RC 1** — **23** repositorios limpios y el
CI repartido en **36 VERDE · 4 ROJO · 12 NO_MEDIDO** —, y la prueba de que la cuarta frontera no es
adorno es una fila que no se movió: `litellm-ttl` estaba en `4cd2b3f0811c` en el corte anterior y se
publicaba `limpio`; en el mismo commit, con las tres fronteras de git en `0`, hoy se publica
`sin medir (ci)` porque su tronco no tiene corridas de código que mirar. Cinco filas caen en esa
posición —`0 | 0 | 0` y el CI sin medir—: dos porque el repositorio no declara ningún workflow, dos
porque el tronco no lleva corrida de código, y una porque la API no respondió en este corte. Un
repositorio público vale por todo el ejercicio: nada cambió en él y el veredicto pasó de limpio a
desconocido, que es para lo que sirve una medición.

Los troncos rojos son reales y la fila lleva el recibo: `1 rojas de 1` y `5 rojas de 5`, contadas
sobre las corridas que de verdad se completaron. La frontera enrojece un tronco ante cualquier
conclusión de fallo, cancelación o arranque fallido, y no confunde el fallo con el silencio: un tronco
sin corridas dice `NO_MEDIDO`, nunca `ROJO` ni `VERDE`. Los repositorios privados de la población se
publican como alias `repo-NN` y con su rama retenida: el censo se puede reproducir sin convertir el
inventario de trabajo de nadie en texto público.

## Pieza 1 · `pre-write-gate` (A2.1) — ¿esta escritura tiene derecho a ocurrir?

Un gate que se corre **antes** de escribir: no mide el resultado, mide si la escritura está autorizada.
Contrato de cuatro parámetros — `TARGET · BLOB_PRE · HUELLA · LINEAS_PRE`.

- **Pieza.** Autoriza o bloquea una escritura comparando el blob declarado contra el blob en disco, la huella contra el archivo y las líneas contra el contrato. Si no coincide, sale con **causa impresa**, no con un adjetivo.
- **Control negativo.** `--self-test` corre el banco: **20 casos**, de los cuales **12 tienen que enrojecer** (huella ya presente `11`, blob mutado `12`, árbol sucio `13`, líneas distintas `15`, contrato incompleto `20`, repo ausente `14`, resta no declarada `16`, retiro huérfano `18`) y **8 quedan verdes por diseño** (`0` ×5, `10` ×2, `17` ×1) — un banco sin verde es tan ciego como un test sin rojo. Medido, no afirmado: `pre-write-gate --self-test` el 2026-10-21 ⇒ `CASOS: 20, VERDES: 20, ROJOS: 0`, más **1 declarado no medido** (`RC 15` con `LINEAS_PRE` sin declarar). El motor embarcado declara **13** causas en `CAUSAS`; la cifra `n_ramas=8` pertenece al **referente bash** (`tools/gate_pre_escritura.sh`, 8 `exit N` distintos) y **no** es el denominador del puerto: no se funden. Uno de los 20 casos (`B20_PARIDAD`) mide el puerto **contra** ese referente: si falta el gemelo, el banco devuelve `ROJOS: 1`, `19/20`, `RC 2` — falla cerrado en vez de pasar sin gemelo.
<!-- HUELLA-CORRECCION-BANCO-20-CAUSAS-13-20261021 -->
<!-- HUELLA-EXTRACCION-GEMELO-B20-20261021 -->
- **Límite declarado.** **No escribe** y **no autoriza por sí mismo**: `RC 0` significa *la tupla es coherente con el objeto en este instante*, no *el contenido es correcto*. No mide intención. `LINEAS_PRE` cuenta bytes `0x0A`, no líneas lógicas. `RC 13` **no enrojece** sobre un objeto git-ignored: ahí el `RC 0` es *verde latente*. `RC 10` es etiqueta ancha (también dispara si `TARGET` es un directorio inexistente).
- **Comando.**

```bash
pre-write-gate TARGET BLOB_PRE HUELLA LINEAS_PRE   # una operación
pre-write-gate --plan tuplas.declaradas.tsv        # lote; 0 tuplas ⇒ RC 31, no verde
pre-write-gate --self-test                         # banco must-fail
```

Tabla de causas completa en [`pre-write-gate/README.md`](./pre-write-gate/README.md) (`0 · 10 · 11 · 12 · 13 · 14 · 15 · 16 · 17 · 18 · 20 · 30 · 31`). El hook de pre-commit es la **mitad commit** y tiene **vocabulario propio** (`10` `13` `16`): el mismo número no significa lo mismo en las dos tablas, y no se funden.

---

## Pieza 2 · `verify_claims` — ¿la prosa dice la cifra que el dato contiene?

El aparato de manifiesto prueba que un `.json` parsea y que un `.md` tiene líneas. **No** prueba que la cifra publicada sea la del dato. Este verificador mide eso y nada más: cada claim declara la afirmación, el dato del que sale y la expresión que la deriva; se compara **derivado contra afirmado** bajo una polaridad declarada.

- **Pieza.** Cotejo prosa↔dato, con la sonda de dígitos para detectar cifras que ningún cómputo sostiene.
- **Control negativo.** `--falsador-dato` inyecta el dato falseado; el verificador debe enrojecer el claim. Sin ese mutante, un verde no distingue "la cifra es correcta" de "no la estoy mirando".
- **Límite declarado.** Cuando no hay poder para decidir, **no firma rojo**: devuelve `PODER_INSUFICIENTE`. Los veredictos `DIGITO_MUERTO`, `SIN_DIGITO_VIVO` y `PODER_INSUFICIENTE` son estados distintos y se cuentan por separado: un cero de `DIGITO_MUERTO` no es un cero de todo.
- **Comando.**

```bash
python3 verify_claims/verify_claims.py REPO [REPO ...]
python3 verify_claims/verify_claims.py --sonda-digitos REPO [REPO ...] [--presupuesto N|todo]
python3 verify_claims/verify_claims.py --falsador-dato REPO [REPO ...]
python3 verify_claims/verify_claims.py --json
```

---

## Pieza 3 · `barrido_limite_bytes` — ¿el tope es prudencia medida o decreto?

Mide el coste real de un hook de contenido en función del tamaño del archivo indexado, para decidir si `LIMITE_BYTES = 2 MiB` es una frontera **medida** o un número redondo.

- **Pieza.** Cada punto se mide en **dos regímenes sobre el mismo archivo**: `TOPE` (el hook real, que **no escanea** por encima del límite) y `RSS`/pases (el escaneo efectivo). Tamaños por defecto: `0.5 · 1 · 2 · 4 · 6 · 12` MiB, mínimo de `--reps` repeticiones.
- **Control negativo.** El régimen `TOPE` **es** el control: cronometrar solo el hook real mide la rama de rechazo (constante, ~1 s) y concluiría "el coste es plano, el tope es superstición" — *el instrumento mediría su propia excepción*. `--solo-pases` y `--solo-rss` aíslan cada mitad para que la diferencia sea visible.
- **Límite declarado.** Mide el **hook**, no el sistema de archivos. Toma el **mínimo** de las repeticiones (declarado con `--declaro-reps`), no la media: el mínimo es el coste reproducible, la media incluye el ruido de la máquina. Los forzados (`--force-sello`, `--force-ventana`, `--force-curva`, `--force-regimen`) existen para **romper** la curva a propósito, no para publicar un número más bonito. **No adivina el hook**: si falta, o no declara `LIMITE_BYTES=<cap>` exactamente una vez, falla cerrado (`RC 5`) en vez de medir otra cosa. Aquí el hook vive en `tools/hooks/pre-commit`; `--hook` existe para medir una **copia** sin tocar el real.
- **Comando.**

```bash
python3 barrido_limite_bytes/barrido_limite_bytes_20261021.py --repo . --solo-pases
python3 barrido_limite_bytes/barrido_limite_bytes_20261021.py --repo . \
  --sizes 0.5,1,2,4,6,12 --reps 2 --json puntos.json
```
<!-- HUELLA-EXTRACCION-HOOK-DEFAULT-20261021 -->

---

## Pieza 4 · `ci_sweep.py` — ¿qué dicen los checks actuales de los PRs paginados?

Inventaría PRs abiertos y clasifica los shards configurados contra el SHA actual de cada PR.

- **Pieza.** Lista PRs y consulta check-runs con paginación; registra `ROJO`, `VERDE`, `PENDIENTE`, `SIN_CHECKS` o `NO_VERIFICABLE`, junto con SHA y fecha medidos.
- **Control negativo.** `--self-test` comprueba cinco resultados sintéticos, incluidos checks ausentes y una ejecución cancelada; ninguno se convierte en verde.
- **Límite declarado.** `--limit` es un tope, no un censo. La caché local predeterminada vence en 900 segundos; los reintentos usan backoff acotado. `CANDIDATA_FUERA_DEL_DIFF` solo significa que el archivo del caso no aparece en el diff: no es prueba causal. El barrido no descarga logs ni recrea mediciones históricas.
- **Comando.**

```bash
python3 ci_sweep.py --repo tenstorrent/tt-metal --out ci-sweep.json --limit 1000
python3 ci_sweep.py --self-test
```

<!-- HUELLA-CI-SWEEP-README-ES-20261021 -->

---

## Pieza 5 · `auditar_supply_chain.py` — ¿un workflow concede más de lo que necesita?

Lee workflows de GitHub Actions y publica lo que el gate encuentra, un código por hallazgo, agrupado por política: **SC-1** (qué concede `permissions` en la raíz del workflow — alcances explícitos, `write` heredado), **SC-2** (refs de acciones remotas fijadas a un SHA completo), **SC-3** (`pull_request_target` / `workflow_run` que alcanza un contexto privilegiado con entrada no confiable). Un universo vacío no es un certificado de limpieza: una raíz sin workflows devuelve `UNIVERSO_VACIO`, nunca `PASS`.

- **Pieza.** Una tabla de reglas y un llamador: los veredictos los emite `gate_workflows_ci.py`, un port de 711 líneas del gate privado, vendorizado aquí para que el auditor se sostenga solo.
- **Control negativo.** `--self-test` corre 19 workflows sintéticos —uno por código, más las formas que deben quedarse calladas— y falla si falta un código esperado o aparece uno inesperado.
- **Límite declarado.** Lee los archivos de workflow del checkout o del repositorio que le señalas; no se autentica por su cuenta contra la API de GitHub ni juzga si el código de un job es confiable. Un hallazgo habla de la superficie de permisos declarada, no del runtime.
- **Dependencia.** `PyYAML` (ver `requirements.txt`). Sin ella el auditor no adivina: se detiene con `UNVERIFIABLE` y `DEPENDENCIA_GATE_AUSENTE_RC_30`.
- **Comando.**

```bash
python3 -m pip install -r requirements.txt
python3 auditar_supply_chain.py --self-test
python3 auditar_supply_chain.py --repo alexisromtz-lab/git-preflight-gate
```

<!-- HUELLA-PORT-SUPPLY-AUDITOR-TOOLKIT-20261031 -->

---

## Pieza 6 · `calculate_arch_index.py` — ¿cuántos ciclos tiene tu propio grafo?

Convierte una ingesta estática en las dos cifras sobre las que se apoya cualquier afirmación de arquitectura: cuántas **componentes fuertemente conexas (SCC) cíclicas** tiene el grafo de imports, y cuántas **líneas físicas de código** hay detrás. `LOC` cuenta líneas físicas con tokens Python distintos de comentarios y espacios; la ingesta y el checkout quedan atados por el **SHA-256** de cada archivo y por el commit Git, así que un informe no puede describir un árbol distinto del que nombra.

- **Pieza.** `tools/ingesta_ast_v2.py` recorre los archivos Python rastreados y emite un documento `ingesta_ast/v2` que además declara la proyección `graph-input/1` que consume `--graph-sensitivity`; `tools/calculate_arch_index.py` lo proyecta y publica; `tools/publish_architecture_snapshot.py` escribe la insignia y la tabla dentro del bloque `PLATINO-LABS-ARCHITECTURE-AUDIT` de la cabecera de este archivo.
- **Control negativo.** `--self-test` corre la comprobación mínima de Tarjan sobre un grafo sintético más un caso de condensación: debe encontrar los ciclos que la fixture declara y quedarse callado ante un DAG. Medido en un clon limpio de este repositorio, `2026-11-12`, `RC 0` ⇒ `SELF-TEST OK: 4 SCC, 2 cyclic SCC` y `SELF-TEST CONDENSACION OK: DAG aciclico, 2 aristas, SCC maximo 2, 1 modulo expuesto`.
- **Límite declarado.** Mide imports **estáticos** de archivos Python en un commit: los imports en runtime y dinámicos, otros lenguajes y los archivos que la ingesta excluye quedan fuera de su universo. Una componente cuenta como cíclica cuando su tamaño es mayor que 1 o es un autoenlace. `0 cyclic SCC` es una observación sobre un commit — no un veredicto de calidad, ni una nota, ni un umbral.
- **Dos lecturas, y por qué una cifra no basta.** Una componente cíclica grande suele ser la raíz del paquete expandida: cada `from .sub import X` cuenta también como arista de vuelta a `__init__.py`, así que la raíz entra en la componente sin que dos de esos módulos se importen entre sí. `--graph-sensitivity` reproyecta **el mismo documento** sin esa expansión, y la componente que sobrevive es la que es ciclo y no artefacto de la raíz. Medido el `2026-11-13` sobre cinco bibliotecas públicas en su `HEAD`, cada una sobre su **directorio de paquete importable** (`requests` 19 módulos, `click` 17, `httpx` 23, `attrs` 13, `rich` 100): `httpx` `b5addb64` **19 → 2** módulos, `requests` `3c7baaa0` **13 → 7**, `click` `e38188e9` **1 componente de 14 → 3 componentes de 8, 2 y 2**, mientras que `attrs` `9d9f94a0` **7 → 7** y `rich` `3a109ccd` **56 → 53** apenas se mueven. En `click` la segunda lectura deja en **ningún ciclo** a 2 módulos que la primera acusaba, y la primera esconde tres nudos detrás de uno; en `httpx` la primera lectura informa **0** módulos expuestos a un ciclo donde la segunda informa **15**. Cada fila lleva su número de módulos y el SHA-256 del corpus, para que una medición distinta se distinga de una equivocada: [`case_studies/arch-two-readings-20261113.md`](./case_studies/arch-two-readings-20261113.md) — que además registra la **corrección** de la primera versión de esta tabla, cuyas filas de `click` y `rich` se habían medido sobre el repositorio entero en vez del paquete.
- **Dependencia.** Python **3.9** o superior, **medido**: en un clon limpio de este repositorio con el `python3` que trae macOS (**3.9.6**), los cuatro comandos de abajo devuelven `RC 0` (`2026-11-13`). Por debajo de ese piso la ingesta se niega con `INTERPRETE_INSUFICIENTE` y `RC 30`, nombrando el intérprete, en vez de levantar un `TypeError`. La versión anterior de esta línea declaraba **3.12**, que no era propiedad del código sino de una llamada `Path.write_text(newline=...)` — se sustituyó por `open(..., newline="\n")`, y el trabajo `floor-python` del CI corre este pipe sobre 3.9 para que la declaración tenga lector. Sin paquetes de terceros.
- **Comando.** El control negativo es un comando; la tabla son tres; la segunda lectura es uno más.

```bash
python3 tools/calculate_arch_index.py --self-test

# reproducir la tabla del informe para HEAD
python3 tools/ingesta_ast_v2.py . "$(git rev-parse HEAD)" --source-root . \
  --package audited_project --output /tmp/ingesta.json
python3 tools/calculate_arch_index.py /tmp/ingesta.json --repo <owner>/<repo> \
  --repo-root . --commit "$(git rev-parse HEAD)" > /tmp/architecture.json
python3 tools/publish_architecture_snapshot.py --report /tmp/architecture.json \
  --readme README.md --run-url <workflow-run-url> --observed-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# la segunda lectura: la misma ingesta, sin expansión de inicializadores
python3 tools/calculate_arch_index.py /tmp/ingesta.json --graph-sensitivity
```

<!-- HUELLA-PIEZA6-ARCH-INDEX-20261112 -->

---

## Caso de estudio · tt-metal (CI) — el barrido que evitó un cero falso

Medido el 2026-10-19T05:42Z sobre `tenstorrent/tt-metal`.

**Lo que se midió, y lo que NO se mide:**

- Universo: **1000** PRs abiertos — **tope de paginación**, no censo total. Se declara el tope; no se presenta como universo.
- **12** PRs con `sim_wh_n150` o `sim_bh_p150` en rojo.
- **8** confirmados con la causa **fuera de su propio diff**.
- **6** logs de job descargados: en los 6, **un solo nodo** falla, y es el mismo.
- **229** PRs inventariados.

**La corrección que da valor al método:** el rollup de la API se corta a **100 entradas**, y en **143** PRs ese corte **ocultaba el shard rojo**. Un barrido que solo lee la primera ventana reporta un **cero falso**. Ese cero falso se detectó primero en casa.

**Causa raíz: una, no doce.** `tests/ttnn/unit_tests/operations/transformers/test_prefetcher_worker_pipes.py` no lleva `@skip_for_slow_dispatch`; entró con el PR #59955 y bloquea PRs cuyo diff no lo toca. Por eso este documento dice **12 PRs rojos por shard**, y no "12 fallos": doce síntomas, una causa.

**Lo que NO hay:** **0** PRs competidores abiertos, **0** merges, **0** bounties cobrados. El rastro público son **12** comentarios de diagnóstico, con URL por PR.

---

## Hoja de ruta — declarada ausente, no prometida

Lo que todavía **no existe** se dice aquí en vez de aparecer como "pieza" en la tabla de arriba:

- **Checkpoint atómico / guardián de objetos.** No hay implementación publicada. El requisito está claro: escritura `os.replace`, control negativo con `kill -9` a mitad de proceso, y el archivo resultante debe contener los ítems parciales (**no 0 bytes**). Hasta que exista el script y su `kill -9`, no hay pieza.
- **Reproducción histórica completa de CI.** `ci_sweep.py` mide checks actuales y aplica el criterio de archivo ausente del diff, pero no descarga logs ni reconstruye el barrido histórico de 2026-10-19 (229 PRs, 12 shards rojos, 8 casos fuera del diff y 6 logs).
- **Packaging del driver D4B.** Existe como driver de investigación con sus semillas y blobs declarados, **no** como instrumento de línea de comandos. No se le inventan flags.

---

## Opcional · informe de arquitectura de Platino Labs

Instala la auditoría automatizada en aproximadamente un minuto:

1. Copia [`.github/workflows/architecture-audit.yml`](./.github/workflows/architecture-audit.yml) a la misma ruta de tu repositorio.
2. En **Settings → Actions → General**, permite que `GITHUB_TOKEN` tenga permisos de **Read and write**.
3. Sube el workflow a la rama predeterminada. En la siguiente ejecución agregará la insignia y actualizará el bloque de métricas en `README.md`.

El informe muestra el **número de módulos Python**, los **componentes fuertemente conexos cíclicos (SCC)** y los **bytes de código fuente Python elegible**, junto con el commit analizado y la hora UTC. No asigna nivel, puntuación ni umbral de calidad. La insignia enlaza a la ejecución y representa un análisis estático automatizado, no una certificación.

El texto de la insignia se construye con las cifras medidas — `static scan: N modules · M cyclic SCC` —, así que viaja con su propio denominador y no puede leerse como una afirmación genérica de calidad o seguridad. Una insignia sin números no la produce este workflow.

**Alcance y límites:** archivos Python rastreados en la instantánea de la rama predeterminada; se excluyen directorios ocultos y `__pycache__`. El motor usa Python 3.12 para analizar imports y no mide imports dinámicos/de ejecución ni otros lenguajes. El workflow solo escribe el resumen agregado en `README.md`. Si las reglas de la rama bloquean los pushes de GitHub Actions, permite que este workflow actualice ese archivo. Por defecto, el motor se descarga desde `main`; para fijar una versión inmutable, reemplaza `TOOLKIT_REF: main` por el SHA completo de un commit revisado.

<!-- HUELLA-PLATINO-AUDIT-WORKFLOW-README-ES-20261029 -->

## Principios de colaboración

- No pedimos bounties: pedimos **datasets** y **merges**.
- Si encuentras un fallo en este toolkit, adjunta el **`sha256` del mutante** que lo demuestra.
- Un reporte sin límite declarado se lee como opinión. Un reporte con límite declarado se puede re-auditar — y eso es todo lo que este repo ofrece.

## Licencia

El código de este repositorio está bajo [Apache License 2.0](LICENSE). Es la licencia
que llevan los depósitos publicados `v0.1.0` y `v0.2.0`, y no se puede revocar para
ellos.

Apache 2.0 se eligió porque aquí el premio es la adopción: un mantenedor puede leer,
ejecutar y citar estos instrumentos sin una revisión legal. Si auditas algo con ellos,
no nos debes nada salvo la medición.

Los productos construidos sobre estos instrumentos —servicios de red, no librerías—
salen bajo **AGPL-3.0 desde el primer commit**. La regla y las condiciones de
contribución (DCO, sin CLA) están en [CONTRIBUTING.md](CONTRIBUTING.md).

## Divulgación

- [Encontré 2 bugs reales en Django y decidí no reportarlos](https://dev.to/alexisromtz7/encontre-2-bugs-reales-en-django-y-decidi-no-reportarlos-la-razon-es-mas-interesante-que-el-bug-3b7n) — el embudo de tres etapas detrás de [`research/frontera-import/`](research/frontera-import), incluidos los tres instrumentos propios que tuvo que refutar por el camino.

## Cómo citar

El DOI [`10.5281/zenodo.24293665`](https://doi.org/10.5281/zenodo.24293665) resuelve a la última versión depositada; cada release tiene el suyo. `CITATION.cff` alimenta el botón *Cite this repository* de GitHub.
