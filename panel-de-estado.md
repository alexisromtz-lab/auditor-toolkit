# Panel de estado — cuatro fronteras

**Instrumento:** `tools/estado_de_repos.py`, blob `5d9f4ecb07e82b49e2d8b16c6681f71375972f5a`.
**Arbol:** `auditor-toolkit` · rama `feat/limite-skip-ci` · HEAD `4856da9a9f57`.
**Medido:** `2026-11-30T03:07:14Z` (UTC) · `git fetch` previo: si, en 52 repositorios (3 fallidos).
**Frontera de CI: medida con `gh api` contra el tronco de cada repositorio (red).**
**Resultado:** RC 1 · `52 repositorios | 16 con trabajo local | 9 sin medir | 4 ci rojo | 12 sin ci | pendiente`.

Esta pagina es una **medicion fechada**, no un estado vivo. Los repositorios se mueven mientras
se miden; reproduce el corte con el comando de abajo y compara.

## Universo — un predicado, no una lista escrita a mano

Repositorios de primer nivel bajo `/Users/marlene` cuyo `origin` vive en `alexisromtz-lab` **o** que no declaran
remoto: los que no pueden publicar por otra cuenta. Quedan fuera los forks de dueno ajeno —
su trabajo no se publica aqui— y los directorios que no son repositorios. La transcripcion
ejecutable del predicado:

```bash
cd /Users/marlene && for d in */; do n="${d%/}"; [ -e "$n/.git" ] || continue; u=$(git -C "$n" remote get-url origin 2>/dev/null); if [ -z "$u" ] || printf '%s' "$u" | grep -q "alexisromtz-lab"; then echo "/Users/marlene/$n"; fi; done
```

Reproducir la medicion completa (una linea, cero instalacion):

```bash
python3 tools/panel_de_estado.py --raiz /Users/marlene --con-fetch --con-ci
```

Anade `--nombres` para leer los nombres de **tu** maquina: lo que se publica aqui va redactado.

## Las cuatro fronteras

El trabajo recorre cuatro preguntas encadenadas, y cada una mide una cosa distinta:

```text
arbol de trabajo --sucio--> HEAD --sin_empujar--> @{u} --sin_fusionar--> origin/main --ci--> checks
```

- **`sucio`** — rutas sin adjudicar en el arbol de trabajo.
- **`sin_empujar`** — commits en `HEAD` que el upstream remoto no tiene.
- **`sin_fusionar`** — commits en `HEAD` que `origin/main` no tiene, aunque ya viajaran.
- **`ci`** — si el commit de `origin/main` pasa sus propios checks.

Una rama de trabajo puede publicarse a su propio remoto y seguir fuera del tronco: las dos
primeras fronteras quedan en `0` y la tercera no. Esa es la razon de que existan las tres.

## La cuarta frontera — `ci`

Las tres primeras dicen si el trabajo existe y si llego al tronco; ninguna dice si el tronco
pasa sus propios checks. Un repositorio puede estar limpio, empujado y fusionado con el CI
apagado, y entonces nadie lo esta mirando. La cuarta frontera pregunta por las corridas del
**commit de `origin/main`**:

- `VERDE` — al menos un `success` entre las corridas completadas de eventos de codigo, ninguna
  roja y ninguna en vuelo.
- `ROJO` — alguna corrida completo en `failure`, `timed_out`, `cancelled`, `startup_failure`,
  `action_required` o `stale`. Es un defecto confirmado: RC 1, con o sin trabajo local.
- `NO_MEDIDO` — sin remoto de GitHub, sin workflows declarados, sin corridas de codigo en el
  tronco, una corrida en vuelo, o la API no responde. **Se imprime `NO_MEDIDO`, nunca `VERDE`**:
  tres fronteras de git en `0` con el CI sin mirar valen RC 3, no RC 0.

Un tronco cuyo ultimo commit se escribio con `[skip ci]` —el commit de mantenimiento que este
mismo repositorio escribe tras cada push— no tiene corridas que leer, asi que su fila sale
`NO_MEDIDO` **aunque el commit anterior este en verde**: heredar ese `success` seria medir otro
arbol, y es una medicion distinta que este corte declara no haber hecho. El panel lo publica en
la fila en vez de rellenarlo.

Solo cuentan las corridas de eventos de codigo (`push`, `pull_request`, `merge_group`,
`workflow_dispatch`, `schedule`, `workflow_call`). Un evento `dynamic` es el despliegue de
Pages: su `cancelled` dice que un despliegue fue sustituido, no que un check fallara. Excluirlo
no esconde un rojo: declara que coordenada se mide.

## Salida

```text
repo-01 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | ci NO_MEDIDO (sin tronco) | sin medir (viaje/fusión/ci)
repo-02 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
alexisromtz-lab | HEAD 9251591e215a | rama fix/cobertura-init-raiz-20261129 | sucio 0 | sin_empujar 0 | sin_fusionar 1 | ci VERDE (2 en success de 2) | sin fusionar
repo-03 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci NO_MEDIDO (sin workflows declarados) | sin medir (ci)
repo-04 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci ROJO (1 rojas de 1) | ci rojo
repo-05 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
auditor-toolkit | HEAD 4856da9a9f57 | rama feat/limite-skip-ci | sucio 0 | sin_empujar 1 | sin_fusionar 1 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci) y sin empujar y sin fusionar
repo-06 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | ci NO_MEDIDO (sin tronco) | sin medir (viaje/fusión/ci)
repo-07 | sucio 1 | sin_empujar 1 | sin_fusionar 1 | ci VERDE (1 en success de 1) | sin empujar y sin fusionar y sucio
repo-08 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
repo-09 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-10 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci NO_MEDIDO (sin workflows declarados) | sin medir (ci)
repo-11 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | ci VERDE (1 en success de 1) | sin medir (viaje)
repo-12 | sucio 9 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | sucio
repo-13 | sucio 8 | sin_empujar NO_MEDIDO | sin_fusionar 0 | ci VERDE (1 en success de 1) | sin medir (viaje) y sucio
repo-14 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-15 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci)
fsm-ledger-guard | HEAD e2e33a483be4 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
git-complement-audit | HEAD 167d1b7d0a84 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
repo-16 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
repo-17 | sucio 29 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | sucio
repo-18 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | ci VERDE (2 en success de 2) | sin medir (viaje)
la-auditora | HEAD 77664d935ebd | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (3 en success de 3) | limpio
repo-19 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | ci VERDE (3 en success de 3) | sin medir (viaje)
repo-20 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | ci VERDE (3 en success de 3) | sin medir (viaje)
repo-21 | sucio 0 | sin_empujar 0 | sin_fusionar 1 | ci VERDE (3 en success de 3) | sin fusionar
repo-22 | sucio 0 | sin_empujar 1 | sin_fusionar 1 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci) y sin empujar y sin fusionar
litellm-ttl | HEAD 4cd2b3f0811c | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci)
merge-lattice-governor | HEAD a9a2b81c8234 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (3 en success de 3) | limpio
repo-23 | sucio 1 | sin_empujar 1 | sin_fusionar 1 | ci ROJO (1 rojas de 1) | ci rojo y sin empujar y sin fusionar y sucio
repo-24 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-25 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-26 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
repo-27 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-28 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-29 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | ci NO_MEDIDO (sin tronco) | sin medir (viaje/fusión/ci)
repo-30 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-31 | sucio 15 | sin_empujar 20 | sin_fusionar 20 | ci VERDE (1 en success de 1) | sin empujar y sin fusionar y sucio
repo-32 | sucio 25 | sin_empujar 2 | sin_fusionar 2 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci) y sin empujar y sin fusionar y sucio
repo-33 | sucio 0 | sin_empujar 3 | sin_fusionar 3 | ci NO_MEDIDO (sin corridas de codigo en el tronco) | sin medir (ci) y sin empujar y sin fusionar
repo-34 | sucio 269 | sin_empujar NO_MEDIDO | sin_fusionar 54 | ci ROJO (5 rojas de 5) | sin medir (viaje) y ci rojo y sin fusionar y sucio
repo-35 | sucio 6 | sin_empujar 15 | sin_fusionar 15 | ci ROJO (5 rojas de 5) | ci rojo y sin empujar y sin fusionar y sucio
repo-36 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci NO_MEDIDO (API no responde) | sin medir (ci)
protocol-core | HEAD c1cffaf60572 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
repo-37 | sucio 1 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | sucio
repo-38 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
red-green-sandbox | HEAD d15e64940eb4 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-39 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
repo-40 | sucio 135 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | sucio
repo-41 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (2 en success de 2) | limpio
test-ordinal-ratchet | HEAD d0396f2ce22c | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
ts-py-anchor-guard | HEAD d337a0cda27e | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | ci VERDE (1 en success de 1) | limpio
total | 52 repositorios | 16 con trabajo local | 9 sin medir | 4 ci rojo | 12 sin ci | pendiente
```

## Limites declarados

1. **Sin `git fetch`, `sin_fusionar` es una copia.** Lee `refs/remotes/origin/main` local; sin
   actualizarla, sobre-cuenta trabajo sin fusionar. Erra del lado que hace mirar, no del que
   tranquiliza.
2. **La foto envejece.** El corte nombra su instante y el blob del instrumento; si el
   instrumento cambia, los numeros de arriba dejaron de ser suyos.
3. **`sucio` cuenta rutas, no bytes**, y una reescritura de historia del lado del servidor no
   aparece aqui.
4. **No mide correccion.** Que un repositorio este limpio dice que su trabajo llego al tronco y
   que su CI paso; no dice que el trabajo sea bueno.
5. **El panel no puede medirse a si mismo sin ensuciarse.** Se mide antes de escribirse, asi que
   su propia fila publica el estado **previo** al commit que lo publica: la fila
   `auditor-toolkit` de este corte no es la del lector. La sonda de la seccion anterior, corrida
   despues del commit, si lo es.
6. **Los nombres son parte del sujeto, y por eso se redactan.** Un repositorio privado conserva su
   conteo y pierde su nombre, su `HEAD` y su rama: la rama de un repositorio privado es el asunto
   que se esta trabajando. Los publicos conservan nombre y `HEAD`, porque el lector puede ir a
   verlos. El seudonimo `repo-NN` es estable entre cortes (orden alfabetico sobre el universo).
   Para ver los nombres en tu propia maquina: `--nombres`.
7. **La frontera de CI la paga quien la pide.** Sale por `gh api` contra el remoto de cada
   repositorio: sin red no hay medicion, y `--sin-red` publica las filas en `ci NO_MEDIDO` con
   RC 3. Este corte declara arriba como la midio. Una corrida **en vuelo** tambien es
   `NO_MEDIDO`: el veredicto espera a que termine.
8. **Las cuentas del `total` se solapan.** `con trabajo local`, `sin medir`, `ci rojo` y
   `sin ci` cuentan filas, no particiones: un repositorio con trabajo confirmado y una frontera
   ciega aparece en dos, y uno sin CI aparece ademas en `sin medir` si sus tres fronteras de git
   no se pudieron leer. La suma supera el numero de repositorios a proposito.
9. **Una ruta que no es repositorio no es un cero.** Entra en la tabla como `NO_MEDIDO` y suma,
   nunca se descarta: descartarla convertiria una ausencia de medicion en un denominador mas
   corto.
- Remotos que no respondieron: repo-01, repo-06, repo-29.
