# Tu tablero dice «limpio» con el CI apagado

Censo fechado de 52 repositorios de mi máquina: **23 limpios**, el CI del tronco en **36 VERDE ·
5 ROJO · 11 NO_MEDIDO**. Público, y lo firma su propio código.

Cuatro fronteras encadenadas: árbol contra `HEAD`, `HEAD` contra su upstream, `HEAD` contra
`origin/main` y el CI del tronco. `limpio` exige las tres primeras en `0` **y** la cuarta en
`VERDE`. Ninguna ausencia se colapsa a cero.

La prueba es una fila que no se movió: `litellm-ttl` estaba en `4cd2b3f0811c` y salía «limpio».
Mismo commit, mismas tres fronteras en `0`; hoy sale «sin medir (ci)» porque su tronco no tiene
corridas de código. Nada cambió en el repositorio: cambió que ahora se mira.

Los cinco troncos rojos son `failure` reales, no cancelaciones; cuatro son un gate `ci-fail-closed`
que falla cerrado a propósito.

Reproduce el corte (clon, cero dependencias):

    git clone --depth 1 https://github.com/alexisromtz-lab/auditor-toolkit
    python3 auditor-toolkit/tools/panel_de_estado.py --raiz ~ --con-fetch --con-ci

Si tu tablero marca limpio un repositorio con el CI apagado, no mide lo que dice medir.
Panel y límites: `panel-de-estado.md`.
