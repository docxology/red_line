# Command-line entry points

Every script under [`scripts/`](../../scripts/) is a thin orchestrator: it
parses arguments, calls one package function, prints what came back, and
chooses an exit code from a value the package computed. Run scripts from the
repository root with `.venv/bin/python` after `uv sync --locked --extra dev`
(see [standalone](../../STANDALONE.md) and
[development](../development.md)). An unrecognized argument exits 2 through
argparse.

## Local gates and canary

| Entry point | Flags and behavior |
| --- | --- |
| [`scripts/quality_gate.py`](../../scripts/quality_gate.py) | `--as-of DATE` pins canary freshness; `--render` runs the canonical render comparison, full template pipeline, and strict release manifest. Sequences figure build → visual bindings → API-doc check → Ruff → pytest with coverage → source claims → claim register → proposed lines → release bindings → canary → byte-determinism figure rebuild → wheel smoke. Requires `uv`, `rsvg-convert`, and `git`. Exits nonzero on the first failed step. |
| [`scripts/build_figures.py`](../../scripts/build_figures.py) | No arguments. Writes the 18 deterministic SVG/PNG figures and `output/figures/figure_registry.json`; requires `rsvg-convert`; prints the count written and exits 0. |
| [`scripts/build_api_docs.py`](../../scripts/build_api_docs.py) | `--write` regenerates `docs/api/index.md` from the package AST; `--check` exits 1 when the committed index differs. |
| [`scripts/check_canary.py`](../../scripts/check_canary.py) | `--prior PATH` (default `tests/fixtures/canary_committed.json`) and `--as-of ISO_DATE`. Prints the verification detail and exits 0 only when the canary is intact (unchanged registry, fresh attestation, consistent metadata); otherwise 1. Invalid `--as-of` exits 2. |
| [`scripts/build_canary.py`](../../scripts/build_canary.py) | `[ISO_DATE]` optional positional (default today), `--json`, `--prior PATH`, `--no-prior`, `--rationale TEXT`. Loads the committed prior by default so a drifted registry requires a rationale for a successor statement; invalid date exits 2. Prints the statement and hash, or deterministic JSON with `--json`; writes no file. |

## Validators

Each validator takes no arguments, validates the repository root, prints
`ERROR:` lines and exits 1 when it finds errors, and prints a valid message
and exits 0 otherwise.

| Entry point | Contract validator |
| --- | --- |
| [`scripts/validate_source_claims.py`](../../scripts/validate_source_claims.py) | `red_line.contracts.validate_source_claims` |
| [`scripts/validate_claim_register.py`](../../scripts/validate_claim_register.py) | `red_line.contracts.validate_claim_register` |
| [`scripts/validate_proposed_red_lines.py`](../../scripts/validate_proposed_red_lines.py) | `red_line.contracts.validate_proposed_red_lines` |
| [`scripts/validate_release_bindings.py`](../../scripts/validate_release_bindings.py) | `red_line.contracts.validate_release_bindings` (source-bound, without requiring rendered surfaces) |
| [`scripts/validate_visual_bindings.py`](../../scripts/validate_visual_bindings.py) | `red_line.contracts.validate_visual_bindings`; requires generated `output/figures/` from `build_figures.py` |

## Release assembly and render comparison

| Entry point | Flags and behavior |
| --- | --- |
| [`scripts/build_release_data.py`](../../scripts/build_release_data.py) | No arguments. Writes the deterministic release-input snapshot to `output/data/release_inputs.json` and prints its path. |
| [`scripts/build_release_manifest.py`](../../scripts/build_release_manifest.py) | `--output PATH` (default `output/reports/release_manifest.json`), `--as-of DATE`, `--render-timestamp TIMESTAMP`, `--strict`. Writes the manifest and prints its path. Before a render without `--strict`, reports the absent rendered surfaces as deferred and returns 1 only for render-independent failures. With `--strict`, requires every validation to pass and clean source and renderer checkouts. |
| [`scripts/compare_render_artifacts.py`](../../scripts/compare_render_artifacts.py) | `--output PATH` (default `output/reports/render_determinism.json`) and `--hash-only`. Runs two canonical render passes through the external renderer and compares artifact bytes and PDF text; `--hash-only` compares the current artifact tree twice without invoking the renderer. Exits 1 when the template root is unavailable or the passes differ, 0 when identical. |

The package functions behind these scripts, including the template-root
environment variables and render custody rules, are documented on the
[release and validation page](release-validation.md). The full render recipe
is in [development](../development.md#rendered-publication-artifacts).
