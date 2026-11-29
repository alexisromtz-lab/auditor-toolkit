# Panel de estado — tres fronteras

**Instrumento:** `tools/estado_de_repos.py`, blob `77b55a9ae781221667f39722889d209300c9dda9`.
**Arbol:** `auditor-toolkit` · rama `main` · HEAD `3c9ae69a5f3e`.
**Medido:** `2026-11-29T06:57:30Z` (UTC) · `git fetch` previo: si, en 50 repositorios (3 fallidos).
**Resultado:** RC 1 · `50 repositorios | 12 con trabajo local | 8 sin medir | pendiente`.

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
python3 tools/panel_de_estado.py --raiz /Users/marlene --con-fetch
```

Anade `--nombres` para leer los nombres de **tu** maquina: lo que se publica aqui va redactado.

## Salida

```text
repo-01 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | sin medir (viaje/fusión)
repo-02 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
alexisromtz-lab | HEAD c1000a808993 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-03 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-04 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-05 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
auditor-toolkit | HEAD 3c9ae69a5f3e | rama main | sucio 2 | sin_empujar 0 | sin_fusionar 0 | sucio
repo-06 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | sin medir (viaje/fusión)
repo-07 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-08 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-09 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-10 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | sin medir (viaje)
repo-11 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-12 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-13 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
fsm-ledger-guard | HEAD e2e33a483be4 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
git-complement-audit | HEAD 3ba833020e39 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-14 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-15 | sucio 29 | sin_empujar 0 | sin_fusionar 0 | sucio
repo-16 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | sin medir (viaje)
la-auditora | HEAD 77664d935ebd | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-17 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | sin medir (viaje)
repo-18 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar 0 | sin medir (viaje)
repo-19 | sucio 0 | sin_empujar 0 | sin_fusionar 1 | sin fusionar
repo-20 | sucio 0 | sin_empujar 1 | sin_fusionar 1 | sin empujar y sin fusionar
litellm-ttl | HEAD 4cd2b3f0811c | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
merge-lattice-governor | HEAD 72a8a01ae4eb | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-21 | sucio 1 | sin_empujar 1 | sin_fusionar 1 | sin empujar y sin fusionar y sucio
repo-22 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-23 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-24 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-25 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-26 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-27 | sucio 0 | sin_empujar NO_MEDIDO | sin_fusionar NO_MEDIDO | sin medir (viaje/fusión)
repo-28 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-29 | sucio 15 | sin_empujar 20 | sin_fusionar 20 | sin empujar y sin fusionar y sucio
repo-30 | sucio 25 | sin_empujar 2 | sin_fusionar 2 | sin empujar y sin fusionar y sucio
repo-31 | sucio 0 | sin_empujar 3 | sin_fusionar 3 | sin empujar y sin fusionar
repo-32 | sucio 269 | sin_empujar NO_MEDIDO | sin_fusionar 54 | sin medir (viaje) y sin fusionar y sucio
repo-33 | sucio 6 | sin_empujar 15 | sin_fusionar 15 | sin empujar y sin fusionar y sucio
repo-34 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
protocol-core | HEAD a74af0b38330 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-35 | sucio 1 | sin_empujar 0 | sin_fusionar 0 | sucio
repo-36 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
red-green-sandbox | HEAD d15e64940eb4 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-37 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
repo-38 | sucio 135 | sin_empujar 0 | sin_fusionar 0 | sucio
repo-39 | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
test-ordinal-ratchet | HEAD 36e8b272fd35 | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
ts-py-anchor-guard | HEAD b63e5c203f5c | rama main | sucio 0 | sin_empujar 0 | sin_fusionar 0 | limpio
total | 50 repositorios | 12 con trabajo local | 8 sin medir | pendiente
```

## Limites declarados

1. **Sin `git fetch`, `sin_fusionar` es una copia.** Lee `refs/remotes/origin/main` local; sin
   actualizarla, sobre-cuenta trabajo sin fusionar. Erra del lado que hace mirar, no del que
   tranquiliza.
2. **La foto envejece.** El corte nombra su instante y el blob del instrumento; si el
   instrumento cambia, los numeros de arriba dejaron de ser suyos.
3. **`sucio` cuenta rutas, no bytes**, y una reescritura de historia del lado del servidor no
   aparece aqui.
4. **No mide correccion.** Que un repositorio este limpio dice que su trabajo llego al tronco;
   no dice que el trabajo sea bueno.
5. **El panel no puede medirse a si mismo sin ensuciarse.** Se mide antes de escribirse, asi que
   su propia fila publica el estado **previo** al commit que lo publica: la fila
   `auditor-toolkit` de este corte no es la del lector. La sonda de la seccion anterior, corrida
   despues del commit, si lo es.
6. **Los nombres son parte del sujeto, y por eso se redactan.** Un repositorio privado conserva su
   conteo y pierde su nombre, su `HEAD` y su rama: la rama de un repositorio privado es el asunto
   que se esta trabajando. Los publicos conservan nombre y `HEAD`, porque el lector puede ir a
   verlos. El seudonimo `repo-NN` es estable entre cortes (orden alfabetico sobre el universo).
   Para ver los nombres en tu propia maquina: `--nombres`.
- Remotos que no respondieron: repo-01, repo-06, repo-27.
