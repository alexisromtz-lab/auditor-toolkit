<!-- HUELLA-README-AUDITOR-TOOLKIT-EN-20261021 -->
# Auditor-Toolkit — metrological verification and falsifiers

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24293665.svg)](https://doi.org/10.5281/zenodo.24293665)

<!-- PLATINO-LABS-ARCHITECTURE-AUDIT:START -->
[![Static Python scan: 52 modules, 0 cyclic SCC — observation, not a certification](https://img.shields.io/badge/static%20scan-52%20modules%20%C2%B7%200%20cyclic%20SCC-6C48B1)](https://github.com/alexisromtz-lab/auditor-toolkit/actions/runs/46356614230)

### Static architecture scan · observed metrics (not a certification)

| Observed metric | Value |
|---|---:|
| Python modules | 52 |
| Cyclic components (SCC) | 0 |
| Python source bytes | 979,606 bytes |

Commit: `2473fe12e97e2b9a4ef1fb9ef026ca7f0e0859c4` · Observed at: `2026-11-30T04:59:09Z` (UTC) · [Workflow run](https://github.com/alexisromtz-lab/auditor-toolkit/actions/runs/46356614230)

**What this shows.** How many tracked Python files are eligible for static analysis, how many of their dependency components close a cycle, and how many bytes they total — measured on the single commit cited above.

**What this does not show.** It is not a security audit, not a quality score, not a certification, not an endorsement and not a comparison against other repositories. Zero cyclic components does not mean the code is safe; cycles do not mean it is unsound. The numbers are produced by the workflow run linked above; if that run is older than the commit you are reading, the workflow is not running and these numbers are stale.
<!-- PLATINO-LABS-ARCHITECTURE-AUDIT:END -->
Instruments to audit artifacts, manifests and CI **without trusting the author's word**.

Most benchmarks measure the average. These instruments measure **the limit of the instrument**:
what it can see, where it is blind, and what it returns when it cannot decide.

Every piece follows four rules, and the README shows them instead of swearing them:

1. **Negative control** — every instrument ships the mutant that *must* fail.
2. **Declared limit** — it states where the instrument is blind. An instrument without a declared limit is just another black box.
3. **Provenance** — every number travels with the command that produces it.
4. **Reproducibility** — one command, no network, reproduces the table.

If a number in this README lacks its command, that is a README error: report it with the `sha256` of the file involved.

Spanish version: [`README.es.md`](./README.es.md).

---

## Live demos — no clone, no install

**[→ open the demos](https://alexisromtz-lab.github.io/auditor-toolkit/)**

Hire the audit behind them: **[CI forensics — fixed scope, published price](https://alexisromtz-lab.github.io/auditor-toolkit/oferta.html)**.

Each demo is one self-contained page. None of them is a mock-up: the arithmetic
running in your browser is a line-by-line port of a Python engine, and each
`demo/<name>/` folder ships the frozen answer key plus the falsifier that proves
the port never drifted from it. No network calls, no build step, no dependencies.

| Demo | What it answers | Answer key |
|---|---|---|
| [Electromagnetic field classifier](https://alexisromtz-lab.github.io/auditor-toolkit/demo/clasificador-de-campos/) | Which algebraic class does a field `(E, B)` belong to — and what survives every change of frame? | 66 cases + 8 border controls |
| [Does your null have teeth?](https://alexisromtz-lab.github.io/auditor-toolkit/demo/nulo-con-dientes/) | Is this permutation test a null for the invariant it claims to destroy? Five resamplers, two invariants, four states. | 140 cases |
| [The detection floor: ε is not a tolerance](https://alexisromtz-lab.github.io/auditor-toolkit/demo/piso-de-deteccion/) | A gate with a constant ε is not choosing a precision — it is choosing between two blindnesses. Drag δ and watch the local gate see what the constant one approves. | 80 bit-exact fields + 108 gates |
| [The threshold: the attempt pays, and do you survive to collect?](https://alexisromtz-lab.github.io/auditor-toolkit/demo/umbral-economico/) | An attempt costs `C` and pays `V` with probability `p`. Two questions that look like one — does it pay on average, and will you still have attempts left when it finally lands? | 250 frozen states · 4 270 exact values |

Every page ends by saying what it does **not** prove. That block is not decoration:
`tools/verificar_limites.py` fails closed with `RC 1` if a page loses it, empties it,
drops below two declared limits, or leaves a translation behind. A page that cannot
name its own limit is not finished here.

The engines the first three ports were taken from live in a private repository. The
fourth ships its own: `demo/umbral-economico/umbral.py` **is** the oracle, stdlib
only, and it runs from anywhere. What is public — and enough — is the answer key and
the check that re-runs each port against it:

```
python3 demo/clasificador-de-campos/verificar_paridad.py   # parity against the frozen key
node    demo/clasificador-de-campos/verificar_ui.js        # the page actually starts
python3 demo/nulo-con-dientes/verificar_paridad.py         # same, for the resampling null
node    demo/nulo-con-dientes/verificar_ui.js
python3 demo/piso-de-deteccion/verificar_paridad.py        # same, for the detection floor
node    demo/piso-de-deteccion/verificar_ui.js
python3 demo/umbral-economico/verificar_paridad.py         # same, for the economic threshold
node    demo/umbral-economico/verificar_ui.js
python3 demo/umbral-economico/umbral.py --self-test        # the oracle, alone, no imports beyond stdlib
python3 -m pytest tests/ -q                                # all of the above, plus the mutants
```

### What "did not drift" means, exactly

The second piece states its own limit instead of claiming more than it can prove.
Every **discrete** output — state, return code, both verdicts, sample count — is
identical on all 140 frozen cases. Floats are compared by ULP distance and stay
within **1 ULP measured, 4 declared**. The bound is not a fudge: CPython routes
`x**2` to the system `libm`, which is not correctly rounded, so `x**2 != x*x` for
about 1 in 800 doubles on this machine — no cross-language port can be bit-exact
there without reimplementing the host libm, which would pin the answer key to one
machine. The page therefore claims **identical verdicts**, never "bit-identical",
and the falsifier fails if a discrete field ever moves.

The third piece adds a **second** declared tier, because its quantities are worse
conditioned than piece 2's. Its 16 profile fields per case are compared **bit for
bit** — 80 of 80 exact, 0 ULP — and its 108 gates are compared as exact integers.
But three of its diagnostics are a quotient of a difference that cancels:
`τ = |div_central − div_exacta|`, so a single ULP in `div` becomes a large relative
error in `τ`, and `τ̂/τ` amplifies it. `Math.exp` (V8/fdlibm) and `np.exp` (libm)
differ on 908 of 9 216 nodes by exactly 1 ULP; the quotient lands at **5.6e-13
measured, 1e-11 declared**. That is not drift in the port — it is the
conditioning of the quantity — and the page says so instead of hiding a fudge
factor. What makes the numbers a visitor reads trustworthy is separate and
checkable: in all 108 frozen gates **no node sits within 1e-9 relative of its
threshold** (`cerca_del_umbral == 0`), so every count the page displays is exact
across implementations, not merely close.

Two of this piece's defects were invisible to it until the page was opened in a
browser. A slider declared `step="0.02"` **rounded the preset `δ = 0.25` to `0.26`**:
the number on screen was consistent with the picture and both were wrong about the
preset's name. And the canvas axis label plus every row label of the measurements
table stayed in Spanish in the English view — the same defect piece 1 had, one layer
down. Both are assertions now: the DOM stub applies the browser's step-snapping
rule, and any painted string or table cell containing prose must exist in the
active language's dictionary. **Ten mutations, one per assertion, must each return
`RC 1`** — a verifier that has never failed is a decoration.

### What the fourth piece changes: there was nothing to port

The first three demos are **ports**. An engine existed; the work was to prove the
browser copy never drifted from it. The fourth had no engine to port — there is none
in the corpus — so it was written twice, independently, and its falsifier compares
**two computations of the same number**: the term-by-term sum of `E[K]` against its
closed form `(1 − uᵐ)/p`, and the JavaScript motor against the Python oracle. The
tolerance is **0.0**, not a bound, because nothing in this motor is transcendental —
there is no last ULP to argue about. 250 states, 4 270 values, 0 discrepancies.

Two consequences worth naming:

- **The oracle is public, and that is measured.** `fixture.json` declares
  `fuente_publica: true` — the one claim the first three pieces could not make —
  because `demo/umbral-economico/umbral.py` ships in the same folder. The test suite
  proves the claim instead of asserting it: it copies that single file into a temp
  directory and runs `python3 -I umbral.py --self-test` there, with `-I` ignoring
  `PYTHONPATH` and user site, so a hidden dependency on the corpus would fail the run
  rather than hide in it.
- **The claim is about the sign, not about survival.**
  `EV_política = q·(V − C/p)` with `q = 1 − (1−p)ᵐ` is a positive multiple of
  `pV − C`, so the sign can never depend on `m`; `m` only sets
  `P(ruina) = (1−p)ᵐ`. The four presets are exactly that 2×2: *al filo* pays +0.5 per
  attempt with 57.4 % ruin, *sólido* pays +25 with 3.2 %, *bajo el umbral*
  **survives in order to lose** (−4 at 0.2 % ruin), and *una bala* pays +400 while
  flipping a coin on whether it collects at all.

Six frozen states sit exactly on `p·V = C`, where the sign claim has to hold with no
margin whatsoever (`cerca_del_umbral == 6`, band `1e-12·max(V,C)`). If they stopped
landing in that band, the answer key would return `RC 5` and name what moved — the
oracle, the motor, or the values — instead of quietly weakening the claim the page
makes.

#### What looking at the page found that the verifier could not

Everything above is measured by code. Four defects below were **not** — they were
found by rendering the page in a headless browser and reading the PNG, and each one
is now an assertion so the same class cannot come back silently:

| what the render showed | why the verifier was blind | assertion |
|---|---|---|
| the English view painted an "off the map" message **in Spanish** | `fuera_mapa` was declared **twice** inside the `TEXTO.en` object, so the Spanish string *was* in the English dictionary. "Is this string in the dictionary" cannot see it | **A16** scans each language block for a key declared twice |
| switching ES → EN left the Spanish labels **underneath** the English ones | neither painter called `clearRect`, and the DOM stub's `clearRect` was a no-op — a painter that never clears looked correct | **A18** repaints after a language switch *without* clearing by hand; the stub now erases for real |
| the ruin chart's x axis had **no numbers**, and the `m` title collided with the `200` tick | canvas text was only checked for being *translated*, never for *where* it lands | ticks at `10 / 50 / 100 / 200`, title centred, checked by the two cases A7 now paints |
| the map's two plaques `EV < 0` / `EV > 0` **touched each other**, hiding the very frontier they explain | A7 asks what is painted, not what is legible | 32 px gap; both are still in the dictionary |

The piece also **published figures nobody counted**: the footer claimed *26 880
analytic values and 40 simulation states* while the fixture held **4 270 values over
250 states, 4 of them with a Monte Carlo block**. A page can be bit-exact and lie in
its own footer. `verificar_paridad.py` now reads the number printed in each language
and compares it with the count it just made: **RC 8**, *the footer announces figures
nobody counted*.

#### What CI found that the local run could not

The first push went red on `ubuntu-latest` / Python 3.12 while the same suite was green
on the laptop, and the failure was not a defect of the engine: `procedencia.python` —the
interpreter that recorded the fixture— was part of the bytes being compared. Measured:
**3.9.6 and 3.12.13 produce the same 4 270 values, bit for bit**; the only difference
between the two files is the string `3.9.6` → `3.12.13`, two bytes. The falsifier was
measuring the observer.

`--check` now compares the **subject** — everything except the fields that only describe
who measured — and prints what it left out, so the exemption is visible instead of
implied. A test pins both halves: crossing the interpreter stays green, and moving the
seed is `RC 5` naming `cambió el contrato del Monte Carlo`.

The same session caught a harness flake: `node` (24.15.0, macOS 26.5.2) hangs on
shutdown in 3 of 150 runs of one *mutated* page — `sample` finds it inside
`WorkerThreadsTaskRunner::Shutdown()`, after the failure was already printed. Pristine
page: 0 of 200. The mutation bench of piece 3 now retries once and warns; a real hang
hangs the retry too. The retry has already fired once on a real run — the suite ended
green with one `UserWarning`, which is the whole point: the claim is not "it never hangs".

#### What the fourth piece cost

Hand-written lines, generated data excluded, same measure for all four:

| piece | hand-written lines | of which the oracle | mutation rows in `pytest` |
|---|---|---|---|
| 1 · field classifier | 1 406 | 0 (ported) | 0 — the test only invokes the two verifiers |
| 2 · resampling null | 1 802 | 0 (ported) | 6 |
| 3 · detection floor | 1 827 | 0 (ported) | 10 |
| **4 · economic threshold** | **2 387** | **630** (`umbral.py` + `generar_fixture.py`) | **18** (5 parity layers + 13 UI) |

The assertion count is deliberately **not** a column: the four verifiers do not count
in the same unit (piece 1 reports "32 ids · 18 readouts · 8 canvas methods", piece 3
reports "14 comprobaciones"). Mutation rows are comparable because each one is a named
break that must redden the assertion that owns it.

The fourth costs **about a third more**, and the third is exactly the part the first
three did not have to write: an engine to port from. Subtract those 630 lines and the
factory is flat — 1 757 against 1 802 and 1 827. What grew without being asked is the
**verifier** (607 lines against 296–523), because every defect found by looking became
an assertion. That is the trade this showcase makes on purpose: the page is cheap, the
proof that the page is right is not.

Elapsed time is **not measured** here: the sessions were not instrumented, and a
number typed from memory would be the same defect the footer had.

The first CI run, after publishing, cost **121 more lines** that no column above
records: 43 prose, 40 test, 38 code — none in the page. A defect in the falsifier does
not make the piece expensive; it makes the proof expensive, which is what this showcase
sells.

---

## Public catalog — one command per instrument

These are separate public repositories, all measured `PUBLIC` on GitHub. Every command below was
run before it was published and returned `RC 0` with its own usage printed. `uvx` is handed the full
`git+https` URL because **none of these packages is on PyPI**: a bare package name would resolve to
somebody else's code or to nothing, and a command that only works on the author's machine is not a
command.

```bash
uvx --from git+https://github.com/alexisromtz-lab/fsm-ledger-guard       fsm-ledger-guard       --help
uvx --from git+https://github.com/alexisromtz-lab/git-complement-audit   git-complement-audit   --help
uvx --from git+https://github.com/alexisromtz-lab/test-ordinal-ratchet   test-ordinal-ratchet   --help
uvx --from git+https://github.com/alexisromtz-lab/merge-lattice-governor merge-lattice-governor --help
uvx --from git+https://github.com/alexisromtz-lab/red-green-sandbox     redgreen-sandbox       --help
```

The fifth line carries two different names on purpose — the distribution is `red-green-sandbox`
and the executable is `redgreen-sandbox` — and `uvx` says so when the names disagree instead of
failing quietly. A sixth piece, [`ts-py-anchor-guard`](https://github.com/alexisromtz-lab/ts-py-anchor-guard),
is deliberately absent from this block: its `pyproject.toml` declares no `[project.scripts]`, so it
is a GitHub Action whose exit codes are the contract, not a CLI. It is declared here rather than
given a `uvx` line that would break on paste.

| Repository | The question it answers |
|---|---|
| [`fsm-ledger-guard`](https://github.com/alexisromtz-lab/fsm-ledger-guard) | Does a financial state machine conserve its balance, or is there a cycle that leaks it? |
| [`git-complement-audit`](https://github.com/alexisromtz-lab/git-complement-audit) | Which paths does git keep outside `HEAD`, before `worktree prune` or `gc --prune` destroys them? |
| [`test-ordinal-ratchet`](https://github.com/alexisromtz-lab/test-ordinal-ratchet) | Do two tests overwrite each other's name, and how much inherited debt is nobody seeing? |
| [`merge-lattice-governor`](https://github.com/alexisromtz-lab/merge-lattice-governor) | In what exact order do branches land under prefix solvency? |
| [`red-green-sandbox`](https://github.com/alexisromtz-lab/red-green-sandbox) | Does the patch resolve the issue (`RC != 0` → `RC == 0`) without mutating the exam? |

## The census — what the instrument says about itself

[`panel-de-estado.md`](./panel-de-estado.md) is a **dated cut**, not a live state: 52 repositories on
one machine, each with its four frontiers measured separately — `sucio` (tree vs `HEAD`),
`sin_empujar` (`HEAD` vs its upstream), `sin_fusionar` (`HEAD` vs `origin/main`) and `ci` (does the
commit on `origin/main` pass its own checks) — plus the table of limits and the one command that
reproduces the cut. When a frontier cannot be measured the row says `NO_MEDIDO` and the panel counts
it in its own column: **an absent reference is never collapsed to zero**, which is the failure mode
the whole toolkit audits in others.

Most dashboards call a repository clean when `git status` is empty, even when its CI is switched off.
This one cannot: `limpio` requires `sucio = sin_empujar = sin_fusionar = 0` **and** `ci = VERDE`. The
cut at `2026-11-30T03:07:14Z` returns **RC 1** — **23** repositories clean, CI split **36 VERDE ·
4 ROJO · 12 NO_MEDIDO** — and the proof that the fourth frontier is not decoration is a row that did
not move: `litellm-ttl` sat at `4cd2b3f0811c` in the previous cut and was published `limpio`; at the
same commit, with the same three git frontiers at `0`, it now publishes `sin medir (ci)` because its
trunk has no code runs to look at. Five rows land in that position — `0 | 0 | 0` and no measured CI —
two because their repository declares no workflow at all, two because the trunk carries no code run,
and one because the API did not answer in this cut. One public repository is worth the whole
exercise: nothing about it changed, and the verdict flipped from clean to unknown, which is what a
measurement is for.

The red trunks are real and the row carries the receipt: `1 rojas de 1` and `5 rojas de 5`, counted
against the runs that actually completed. The frontier calls a trunk red on any failing, cancelled
or never-started conclusion, and it does not confuse failure with silence — a trunk with no run is
`NO_MEDIDO`, never `ROJO` and never `VERDE`. Private repositories in the population are published as
`repo-NN` aliases with their branches withheld: the census is reproducible without turning someone's
working inventory into public text.

## Piece 1 · `pre-write-gate` (A2.1) — does this write have the right to happen?

A gate that runs **before** writing: it does not measure the result, it measures whether the write is authorized.
Four-parameter contract — `TARGET · BLOB_PRE · HUELLA · LINEAS_PRE`.

- **Piece.** Authorizes or blocks a write by comparing the declared blob against the blob on disk, the marker against the file, and the lines against the contract. On mismatch it exits with an **imprinted cause**, not an adjective.
- **Negative control.** `--self-test` runs the bench: **20 cases**, of which **12 must redden** (marker already present `11`, mutated blob `12`, dirty tree `13`, different lines `15`, incomplete contract `20`, absent repo `14`, undeclared subtraction `16`, orphan retirement `18`) and **8 stay green by design** (`0` ×5, `10` ×2, `17` ×1) — a bench with no green is as blind as a test with no red. Measured, not asserted: `pre-write-gate --self-test` on 2026-10-21 ⇒ `CASOS: 20, VERDES: 20, ROJOS: 0`, plus **1 declared not measured** (`RC 15` with `LINEAS_PRE` undeclared). The shipped engine declares **13** causes in `CAUSAS`; the figure `n_ramas=8` belongs to the **bash referent** (`tools/gate_pre_escritura.sh`, 8 distinct `exit N`) and is **not** the port's denominator: the two are not merged. One of the 20 cases (`B20_PARIDAD`) measures the port **against** that referent: if the twin is absent the bench returns `ROJOS: 1`, `19/20`, `RC 2` — it fails closed instead of passing without a twin.
<!-- HUELLA-CORRECCION-BANCO-20-CAUSAS-13-20261021 -->
<!-- HUELLA-EXTRACCION-GEMELO-B20-20261021 -->
- **Declared limit.** It **does not write** and **does not authorize by itself**: `RC 0` means *the tuple is coherent with the object at this instant*, not *the content is correct*. It does not measure intent. `LINEAS_PRE` counts `0x0A` bytes, not logical lines. `RC 13` **does not redden** on a git-ignored object: there, `RC 0` is *latent green*. `RC 10` is a wide label (it also fires when `TARGET` is a non-existent directory).
- **Command.**

```bash
pre-write-gate TARGET BLOB_PRE HUELLA LINEAS_PRE   # one operation
pre-write-gate --plan tuplas.declaradas.tsv        # batch; 0 tuples ⇒ RC 31, not green
pre-write-gate --self-test                         # must-fail bench
```

Full cause table (`0 · 10 · 11 · 12 · 13 · 14 · 15 · 16 · 17 · 18 · 20 · 30 · 31`) in [`pre-write-gate/README.md`](./pre-write-gate/README.md) *(in Spanish)*. The pre-commit hook is the **commit half** and has its **own vocabulary** (`10` `13` `16`): the same number does not mean the same thing in the two tables, and they are not merged.

Blocking order of the guards: `20 → 10 → 11 → 14 → 12 → 13 → 15 → 17 → 0`.

---

## Piece 2 · `verify_claims` — does the prose say the number the data contains?

The manifest apparatus proves that a `.json` parses and that a `.md` has lines. It does **not** prove that the published number is the number the data holds. This verifier measures that and nothing else: each claim declares the statement, the datum it comes from, and the expression that derives it; **derived vs asserted** is compared under a declared polarity.

- **Piece.** Prose↔data cross-check, with a digit probe that detects numbers no computation supports.
- **Negative control.** `--falsador-dato` injects the falsified datum; the verifier must redden the claim. Without that mutant, a green does not distinguish "the number is correct" from "I am not looking at it".
- **Declared limit.** When there is not enough power to decide, **it does not sign red**: it returns `PODER_INSUFICIENTE`. `DIGITO_MUERTO`, `SIN_DIGITO_VIVO` and `PODER_INSUFICIENTE` are distinct states, counted separately: a zero of `DIGITO_MUERTO` is not a zero of everything.
- **Command.**

```bash
python3 verify_claims/verify_claims.py REPO [REPO ...]
python3 verify_claims/verify_claims.py --sonda-digitos REPO [REPO ...] [--presupuesto N|todo]
python3 verify_claims/verify_claims.py --falsador-dato REPO [REPO ...]
python3 verify_claims/verify_claims.py --json
```

---

## Piece 3 · `barrido_limite_bytes` — is the cap measured prudence or decree?

Measures the real cost of a content hook as a function of the indexed file size, to decide whether `LIMITE_BYTES = 2 MiB` is a **measured** boundary or a round number.

- **Piece.** Each point is measured in **two regimes over the same file**: `TOPE` (the real hook, which **does not scan** above the limit) and `RSS`/passes (the effective scan). Default sizes: `0.5 · 1 · 2 · 4 · 6 · 12` MiB, minimum of `--reps` repetitions.
- **Negative control.** The `TOPE` regime **is** the control: timing only the real hook measures the rejection branch (constant, ~1 s) and would conclude "cost is flat, the cap is superstition" — *the instrument would be measuring its own exception*. `--solo-pases` and `--solo-rss` isolate each half so the difference is visible.
- **Declared limit.** It measures the **hook**, not the file system. It takes the **minimum** of the repetitions (declared with `--declaro-reps`), not the mean: the minimum is the reproducible cost, the mean carries machine noise. The `--force-*` flags (`--force-sello`, `--force-ventana`, `--force-curva`, `--force-regimen`) exist to **break** the curve on purpose, not to publish a prettier number. It **does not guess the hook**: if the hook is missing, or does not declare `LIMITE_BYTES=<cap>` exactly once, it fails closed (`RC 5`) instead of measuring something else. Here the hook ships at `tools/hooks/pre-commit`; `--hook` exists to measure a **copy** without touching the real one.
- **Command.**

```bash
python3 barrido_limite_bytes/barrido_limite_bytes_20261021.py --repo . --solo-pases
python3 barrido_limite_bytes/barrido_limite_bytes_20261021.py --repo . \
  --sizes 0.5,1,2,4,6,12 --reps 2 --json puntos.json
```
<!-- HUELLA-EXTRACCION-HOOK-DEFAULT-20261021 -->
<!-- HUELLA-EXTRACCION-RUTAS-AUDITOR-TOOLKIT-20261021 -->

---

## Piece 4 · `ci_sweep.py` — what do the current paginated PR checks say?

Inventories open PRs and classifies the configured CI shards against each PR's current head SHA.

- **Piece.** Paginated PR listing and check-run retrieval; records `ROJO`, `VERDE`, `PENDIENTE`, `SIN_CHECKS`, or `NO_VERIFICABLE` with the measured SHA and timestamp.
- **Negative control.** `--self-test` checks five synthetic outcomes, including missing checks and a cancelled run; neither can become green.
- **Declared limit.** `--limit` is a cap, not a census. The default cache is local and expires after 900 seconds; retry backoff is bounded. `CANDIDATA_FUERA_DEL_DIFF` means only that the case-study file is absent from the PR diff—it is not causal proof. The sweep does not download logs or recreate historical measurements.
- **Command.**

```bash
python3 ci_sweep.py --repo tenstorrent/tt-metal --out ci-sweep.json --limit 1000
python3 ci_sweep.py --self-test
```

<!-- HUELLA-CI-SWEEP-README-EN-20261021 -->

---

## Piece 5 · `auditar_supply_chain.py` — does a workflow grant more than it needs?

Reads GitHub Actions workflows and reports what the gate finds, one code per finding, grouped by policy: **SC-1** (what `permissions` grants at the workflow root — explicit scopes, inherited `write`), **SC-2** (remote action refs pinned to a full SHA), **SC-3** (`pull_request_target` / `workflow_run` reaching a privileged context with untrusted input). An empty universe is not a clean bill of health: a root with no workflows returns `UNIVERSO_VACIO`, never `PASS`.

- **Piece.** A rule table plus a caller: the verdicts come from `gate_workflows_ci.py`, a 711-line port of the private gate, vendored here so the auditor stands alone.
- **Negative control.** `--self-test` runs 19 synthetic workflows — one per code, plus the shapes that must stay silent — and fails if any expected code is missing or any unexpected code appears.
- **Declared limit.** It reads the workflow files of the checkout or repository you point it at; it does not authenticate against the GitHub API on its own, and it does not judge whether a job's code is trustworthy. A finding is a statement about the declared permission surface, not about runtime. An empty universe is **not** a clean bill of health: a root with no workflows returns `UNIVERSO_VACIO`, never `PASS`.
- **Dependency.** `PyYAML` (see `requirements.txt`). Without it the auditor does not guess: it stops with `UNVERIFIABLE` and `DEPENDENCIA_GATE_AUSENTE_RC_30`.
- **Command.**

```bash
python3 -m pip install -r requirements.txt
python3 auditar_supply_chain.py --self-test
python3 auditar_supply_chain.py --repo alexisromtz-lab/git-preflight-gate
```

<!-- HUELLA-PORT-SUPPLY-AUDITOR-TOOLKIT-20261031 -->

---

## Piece 6 · `calculate_arch_index.py` — how many cycles does your own graph have?

Turns a static ingest into the two numbers an architecture claim rests on: how many **cyclic strongly connected components (SCC)** the import graph has, and how many **physical lines of code** sit behind them. `LOC` counts physical lines that carry Python tokens other than comments and blanks; the ingest and the checkout are bound by the **SHA-256** of each file and by the Git commit, so a report cannot describe a tree other than the one it names.

- **Piece.** `tools/ingesta_ast_v2.py` walks the tracked Python files and emits an `ingesta_ast/v2` document that also declares the `graph-input/1` projection `--graph-sensitivity` consumes; `tools/calculate_arch_index.py` projects it and reports; `tools/publish_architecture_snapshot.py` writes the badge and the table inside the `PLATINO-LABS-ARCHITECTURE-AUDIT` block near the top of this file.
- **Negative control.** `--self-test` runs Tarjan's minimum check on a synthetic graph plus a condensation case: it must find the cycles the fixture declares and stay silent on a DAG. Measured on a clean clone of this repository, `2026-11-12`, `RC 0` ⇒ `SELF-TEST OK: 4 SCC, 2 cyclic SCC` and `SELF-TEST CONDENSACION OK: DAG aciclico, 2 aristas, SCC maximo 2, 1 modulo expuesto`.
- **Declared limit.** It measures **static** imports of Python files in one commit: runtime and dynamic imports, other languages, and files the ingest excludes are outside its universe. A component counts as cyclic when its size is greater than 1 or it is a self-loop. `0 cyclic SCC` is an observation about one commit — not a quality verdict, a score or a threshold.
- **Two readings, and why one number is not enough.** A large cyclic component is usually the package root expanded: every `from .sub import X` also counts as an edge back to `__init__.py`, so the root joins the component without any two of those modules importing each other. `--graph-sensitivity` re-projects **the same document** without that expansion, and the component that survives is the one that is a cycle rather than an artifact of the root. Measured `2026-11-13` over five public libraries at their `HEAD`, each over its **importable package directory** (`requests` 19 modules, `click` 17, `httpx` 23, `attrs` 13, `rich` 100): `httpx` `b5addb64` **19 → 2** modules, `requests` `3c7baaa0` **13 → 7**, `click` `e38188e9` **1 component of 14 → 3 components of 8, 2 and 2**, while `attrs` `9d9f94a0` **7 → 7** and `rich` `3a109ccd` **56 → 53** barely move. In `click` the second reading puts **2 modules the first one accused into no cycle at all**, and the first one hides three knots behind one; in `httpx` the first reading reports **0** modules exposed to a cycle where the second reports **15**. Every row carries its module count and its corpus SHA-256, so a different measurement can be told from a wrong one: [`case_studies/arch-two-readings-20261113.md`](./case_studies/arch-two-readings-20261113.md) — which also records the **correction** to the first version of this table, whose `click` and `rich` rows had been measured over the whole repository instead of the package.
- **Dependency.** Python **3.9** or newer, **measured**: on a clean clone of this repository with the `python3` that ships with macOS (**3.9.6**), the four commands below return `RC 0` (`2026-11-13`). Below that floor the ingest refuses with `INTERPRETE_INSUFICIENTE` and `RC 30`, naming the interpreter, instead of raising a `TypeError`. The previous version of this line declared **3.12**, which was not a property of the code but of one `Path.write_text(newline=...)` call — it was replaced by `open(..., newline="\n")`, and the `floor-python` CI job runs this pipeline on 3.9 so the declaration has a reader. No third-party packages.
- **Command.** The negative control is one command; the table is three; the second reading is one more.

```bash
python3 tools/calculate_arch_index.py --self-test

# reproduce the snapshot table for HEAD
python3 tools/ingesta_ast_v2.py . "$(git rev-parse HEAD)" --source-root . \
  --package audited_project --output /tmp/ingesta.json
python3 tools/calculate_arch_index.py /tmp/ingesta.json --repo <owner>/<repo> \
  --repo-root . --commit "$(git rev-parse HEAD)" > /tmp/architecture.json
python3 tools/publish_architecture_snapshot.py --report /tmp/architecture.json \
  --readme README.md --run-url <workflow-run-url> --observed-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# the second reading: the same ingest, without initializer expansion
python3 tools/calculate_arch_index.py /tmp/ingesta.json --graph-sensitivity
```

<!-- HUELLA-PIEZA6-ARCH-INDEX-20261112 -->

---

## Case study · tt-metal (CI) — the sweep that avoided a false zero

Measured on 2026-10-19T05:42Z over `tenstorrent/tt-metal`. Full evidence, with one URL per PR: [`case_studies/tt-metal.md`](./case_studies/tt-metal.md).

**What was measured, and what was NOT:**

- Universe: **1000** open PRs — **pagination cap**, not a total census. The cap is declared, not presented as the universe.
- **12** PRs with `sim_wh_n150` or `sim_bh_p150` in red.
- **8** confirmed with the cause **outside their own diff**.
- **6** job logs downloaded: in all 6, **a single node** fails, and it is the same one.
- **229** PRs inventoried.

**The correction that gives the method its value:** the API rollup cuts at **100 entries**, and in **143** PRs that cut **hid the red shard**. A sweep that reads only the first window reports a **false zero**. That false zero was caught at home first.

**Root cause: one, not twelve.** `tests/ttnn/unit_tests/operations/transformers/test_prefetcher_worker_pipes.py` lacks `@skip_for_slow_dispatch`; it landed with PR #59955 and blocks PRs whose diff does not touch it. That is why this document says **12 PRs red by shard**, not "12 failures": twelve symptoms, one cause.

**What is NOT there:** **0** competing PRs opened, **0** merges, **0** bounties collected. The public trail is **12** diagnostic comments, each with its URL.

---

## Roadmap — declared absent, not promised

What **does not exist yet** is said here instead of appearing as a "piece" in the tables above:

- **Atomic checkpoint / object guardian.** No published implementation. The requirement is clear: `os.replace` write, negative control with `kill -9` mid-process, and the resulting file must hold the partial items (**not 0 bytes**). Until the script and its `kill -9` exist, there is no piece.
- **Full historical CI reproduction.** `ci_sweep.py` measures current checks and applies the absent-file criterion, but it does not download logs or regenerate the historical 2026-10-19 evidence.
<!-- HUELLA-CI-SWEEP-ROADMAP-EN-20261021 -->
- **D4B driver packaging.** It exists as a research driver with its seeds and declared blobs, **not** as a command-line instrument. Flags are not invented for it.

---

## Optional · Platino Labs architecture snapshot

Install the automated audit in about a minute:

1. Copy [`.github/workflows/architecture-audit.yml`](./.github/workflows/architecture-audit.yml) to the same path in your repository.
2. In **Settings → Actions → General**, allow the repository `GITHUB_TOKEN` to have **Read and write permissions**.
3. Push the workflow to your default branch. On its next run, it adds the badge and replaces the metrics block near the top of `README.md`.

The workflow reports observed **Python module count**, **cyclic strongly connected components (SCCs)**, and **bytes in eligible Python source files**, alongside the analyzed commit and UTC observation time. It does not assign a coupling level, score, or quality threshold. The badge links to the workflow run; it denotes an automated static snapshot, not a certification.

The badge text is built from the measured counts — `static scan: N modules · M cyclic SCC` — so it carries its own denominator and cannot be read as a generic quality or security claim. A badge without numbers is not produced by this workflow.

**Scope and limits:** tracked Python files in the default-branch snapshot; hidden directories and `__pycache__` are excluded. The engine uses Python 3.12 to parse imports and does not measure runtime/dynamic imports or other languages. The workflow writes only the aggregate snapshot to `README.md`. Repositories whose branch rules block GitHub Actions pushes must allow this workflow to update that file. The engine is fetched from `main` by default; for immutable supply-chain pinning, replace `TOOLKIT_REF: main` in the workflow with a reviewed full commit SHA.

## Collaboration principles

- We do not ask for bounties: we ask for **datasets** and **merges**.
- If you find a failure in this toolkit, attach the **`sha256` of the mutant** that proves it.
- A report without a declared limit reads as an opinion. A report with a declared limit can be re-audited — and that is all this repo offers.

## Licence

The code in this repository is [Apache License 2.0](LICENSE). That is the licence the
published snapshots `v0.1.0` and `v0.2.0` carry, and it cannot be revoked for them.

Apache 2.0 was chosen because the prize here is adoption: a maintainer can read, run
and cite these instruments without a legal review. If you audit something with them,
you owe nothing but the measurement.

Products built on these instruments — network services, not libraries — ship under
**AGPL-3.0 from their first commit**. The rule, and the contribution terms (DCO, no
CLA), are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Writing

- [Encontré 2 bugs reales en Django y decidí no reportarlos](https://dev.to/alexisromtz7/encontre-2-bugs-reales-en-django-y-decidi-no-reportarlos-la-razon-es-mas-interesante-que-el-bug-3b7n) — the three-stage funnel behind [`research/frontera-import/`](research/frontera-import), including the three of my own instruments it had to refute on the way.

## How to cite

The DOI [`10.5281/zenodo.24293665`](https://doi.org/10.5281/zenodo.24293665) resolves to the latest deposited version; each release carries its own. `CITATION.cff` feeds GitHub's *Cite this repository* button.
