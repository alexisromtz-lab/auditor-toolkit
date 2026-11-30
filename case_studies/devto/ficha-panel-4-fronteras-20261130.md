# Tu tablero dice «limpio» con el CI apagado

Censo fechado de 52 repositorios de mi máquina: **23 limpios**, el CI del tronco en **36 VERDE ·
4 ROJO · 12 NO_MEDIDO**. Público, y lo firma su propio código.

Cuatro fronteras encadenadas: árbol contra `HEAD`, `HEAD` contra su upstream, `HEAD` contra
`origin/main` y el CI del tronco. `limpio` exige las tres primeras en `0` **y** la cuarta en
`VERDE`. Ninguna ausencia se colapsa a cero.

La prueba es una fila que no se movió: `litellm-ttl` estaba en `4cd2b3f0811c` y salía «limpio».
Mismo commit, mismas tres fronteras en `0`; hoy sale «sin medir (ci)» porque su tronco no tiene
corridas de código. Nada cambió en el repositorio: cambió que ahora se mira.

Los troncos rojos llevan recibo: `1 rojas de 1` y `5 rojas de 5` sobre las corridas completadas. Un
tronco sin corridas dice `NO_MEDIDO`, nunca `ROJO` ni `VERDE`.

Reproduce el corte (clon, cero dependencias):

    git clone --depth 1 https://github.com/alexisromtz-lab/auditor-toolkit
    python3 auditor-toolkit/tools/panel_de_estado.py --raiz ~ --con-fetch --con-ci

Si tu tablero marca limpio un repositorio con el CI apagado, no mide lo que dice.
Panel y límites: `panel-de-estado.md`.
