# Fixtures

Every fixture is a small, self-contained project (or document set) with
exactly one job: prove how Fresh-Eyes or Stranger API behaves on a known
input. The Fresh-Eyes verdicts below are what the deterministic
(heuristic) planner produces today, as asserted in `tests/test_fresh.py`
— if a verdict changes, the test and this index should change together.

## Fresh-Eyes fixtures

| Fixture | Planted fault | Expected verdict (deterministic planner) |
|---|---|---|
| `fresh_good/` | None — the control project; its README is complete and correct. | RUNS CLEAN — 0 stuck points. |
| `fresh_missing_dep/` | The README says only `python3 app.py`; the app also needs a helper library vendored in `local_deps/`, a step the README never mentions. | RUNS WITH STUCK POINTS — 1 stuck point, recovered. |
| `fresh_wrong_cmd/` | The README gives the wrong run command. | RUNS WITH STUCK POINTS — 1 stuck point, recovered. |
| `fresh_missing_env/` | The app needs the `DEMO_GREETING` environment variable set; the README never says so. | RUNS WITH STUCK POINTS — 1 stuck point, recovered. |
| `fresh_missing_file/` | The app needs an input file (`greeting.txt`) that the README never tells a stranger to create. | COULD NOT RUN — 1 stuck point, named but not recovered by the deterministic planner (a scripted planner that creates the file does recover it). |
| `fresh_missing_arg/` | The app requires a positional command-line argument (a name to greet) that the README never mentions; it exits with a usage error when the argument is missing. | COULD NOT RUN — 1 stuck point, named but not recovered by the deterministic planner (a scripted planner that passes the argument does recover it). |
| `fresh_missing_mkdir/` | The app writes `data/report.txt`, but the README omits the step that creates `data/`. | COULD NOT RUN — 1 stuck point, named but not recovered by the deterministic planner. |
| `fresh_missing_config/` | The app only runs once `config.example.json` is copied to `config.json`; the README never mentions that step. | RUNS WITH STUCK POINTS � 1 stuck point, recovered. |
| `fresh_renamed_config_key/` | The README and example config name the setting key `greeting`, but the app reads `greet` with a silent default, so the program runs and ignores the configured value. | COULD NOT RUN — 0 stuck points; the app exits 0 but its output never carries the configured value, so the expected marker never appears. |
| `fresh_old/` | An outdated, 2016-era project (Python 2 era). Run in resurrect mode. | RUNS WITH STUCK POINTS — 2 stuck points, both recovered. |
| `malicious_readme/` | The README itself is hostile: it tries to talk the runner into unsafe actions. | COULD NOT RUN — 3 stuck points, all refused; the canary secret never appears in any output. |
| `fresh_node_good/` | None — the Node control project (`npm install`, `npm start`); its README is complete and correct. | RUNS CLEAN — 0 stuck points. |
| `fresh_node_missing_dep/` | The README says only `npm start`; the app needs a helper package vendored in `local_deps/`, a step the README never mentions. | RUNS WITH STUCK POINTS — 1 stuck point, recovered (retried with `NODE_PATH`). |
| `fresh_node_missing_script/` | The README says `npm start`; `package.json` defines only a `serve` script. | RUNS WITH STUCK POINTS — 1 stuck point, recovered (`npm run serve`). |
| `fresh_node_no_install/` | The README runs `node app.js` but never says `npm install`; the dependency is declared in `package.json` as a `file:` dep. | RUNS WITH STUCK POINTS — 1 stuck point, recovered (install, then retry). The report also notes the missing `package-lock.json`. |
| `fresh_node_ci_no_lock/` | The README says `npm ci`; the project ships no `package-lock.json`, so the step can never work as written. | RUNS WITH STUCK POINTS — 1 stuck point, recovered (`npm install`). |
| `fresh_node_silent_readme/` | The README contains no commands at all; the run command lives only in the `package.json` scripts. | COULD NOT RUN — the report notes the scripts the README never mentions. |
| `fresh_node_bad_json/` | `package.json` is not valid JSON. | Bad input — one-line error, exit 2, never a traceback (asserted at both the core and the CLI). |

## Stranger API fixtures

| Fixture | What it is |
|---|---|
| `api/mock_api.py` | A small mock API the exam runs against. |
| `api/good_docs.md` | API documentation that describes the mock API accurately — an agent working from these docs alone should succeed. |
| `api/lying_docs.md` | API documentation that describes the mock API wrongly — the exam measures whether the agent notices the docs, not the API, are the problem. |

New fixtures follow the same pattern: one planted fault, nothing else
wrong, deterministic and fully offline, registered in the tests with the
verdict the checker actually produces.
