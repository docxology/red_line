# Red Line standalone guide

`red_line` is developed inside the author's private projects tree and published
as its own repository, [`docxology/red_line`](https://github.com/docxology/red_line).
This top-level guide is the operating entry point for a separated checkout:
install the tools, verify the source and canary, run the local quality gate, and
know which steps still need the external renderer. The full boundary statement
is in [docs/standalone.md](docs/standalone.md); contributor detail and the
pinned render recipe are in [docs/development.md](docs/development.md).

## What runs standalone

- The package source is [`src/red_line/`](src/red_line/) and the tests are
  [`tests/`](tests/). The runtime is Python 3.11 or newer and uses only the
  standard library.
- No sibling line project (`black_line`, `golden_line`, `white_line`,
  `line_set`, or another line) is imported or required at runtime. Nothing here
  fetches references or calls a network service.
- The only third-party installs are `pytest`, `pytest-cov`, and `ruff`, all
  declared under `[project.optional-dependencies].dev` in
  [`pyproject.toml`](pyproject.toml).
- External executables used by specific gates are `uv` (environment sync and
  wheel smoke), `rsvg-convert` (figure rasterization), `git` (provenance and
  tracked-file checks), and optionally `pdftotext` (PDF text comparison during
  render determinism).

## Install

Use Python 3.11 or later and `uv`. Install `rsvg-convert` (the `librsvg2-bin`
package on Debian) before building figures or running the quality gate.

```bash
uv sync --locked --extra dev
```

This creates `.venv` from the repository's own lock file and installs the
development tools. The commands below use `.venv/bin/python`; the `uv run`
equivalents are shown in [docs/development.md](docs/development.md).

## Verify a checkout

Run the full test suite with the coverage floor:

```bash
.venv/bin/python -m pytest tests/ --cov=red_line --cov-fail-under=90
```

Check the generated API index:

```bash
.venv/bin/python scripts/build_api_docs.py --check
```

Build the deterministic figures before the visual-bindings validator, which
reads the generated `output/figures/` tree:

```bash
.venv/bin/python scripts/build_figures.py
.venv/bin/python scripts/validate_visual_bindings.py
```

Run the four input-free contract validators:

```bash
.venv/bin/python scripts/validate_source_claims.py
.venv/bin/python scripts/validate_claim_register.py
.venv/bin/python scripts/validate_proposed_red_lines.py
.venv/bin/python scripts/validate_release_bindings.py
```

Verify the committed canary against the live registry. Pass an explicit date
for a reproducible freshness check; the committed prior is
`tests/fixtures/canary_committed.json`:

```bash
.venv/bin/python scripts/check_canary.py --as-of 2026-11-09
```

Print the current canary statement and registry hash without writing a file:

```bash
.venv/bin/python scripts/build_canary.py 2026-11-09
```

The canary build honors the committed prior. If the registry has drifted, it
refuses to silently re-attest unless you pass `--rationale` to issue a dated
successor statement (or `--no-prior` to bypass the guard deliberately).

## Quality gate

The project quality gate sequences the local checks above, verifies byte
determinism of the figure build, and runs the wheel smoke test:

```bash
.venv/bin/python scripts/quality_gate.py --as-of 2026-11-09
```

It requires `uv`, `rsvg-convert`, and `git`, and runs:

1. `scripts/build_figures.py` and `scripts/validate_visual_bindings.py`;
2. `python -m ruff check .`;
3. `python -m pytest tests/ --cov=red_line --cov-fail-under=90`;
4. the five contract validators (`validate_source_claims.py`,
   `validate_claim_register.py`, `validate_proposed_red_lines.py`,
   `validate_release_bindings.py`, and `validate_visual_bindings.py`);
5. `scripts/check_canary.py --as-of <date>`;
6. a second figure build compared by tree digest;
7. the wheel smoke test (`uv build --wheel`, clean-venv install, import).

The release-input snapshot and manifest can also be checked directly:

```bash
.venv/bin/python scripts/build_release_data.py
.venv/bin/python scripts/build_release_manifest.py --as-of 2026-11-09
```

Before a render, the manifest reports the rendered surfaces as deferred instead
of failing. After a render, pass `--strict`:

```bash
.venv/bin/python scripts/build_release_manifest.py --as-of 2026-11-09 --strict
```

## What needs the external renderer

Nothing in this repository writes `output/pdf/` or `output/web/`. PDF and HTML
typesetting runs in a separate checkout of
[`docxology/template`](https://github.com/docxology/template), named by
`RED_LINE_TEMPLATE_ROOT`; the pinned invocation is in
[docs/development.md](docs/development.md#rendered-publication-artifacts). The
render gate adds the two-pass comparison and strict manifest:

```bash
export RED_LINE_TEMPLATE_ROOT="<path-to-template-checkout>"
.venv/bin/python scripts/quality_gate.py --as-of 2026-11-09 --render
```

Without the renderer, the comparison script can still check an already-built
artifact tree:

```bash
.venv/bin/python scripts/compare_render_artifacts.py --hash-only
```

The manifest records `template_root: null` for a source-only copy, and a strict
publication gate cannot pass without genuine rendered artifacts. That is the
intended state, not a defect to work around. See
[docs/standalone.md](docs/standalone.md) for the full separation rationale and
[docs/publication.md](docs/publication.md) for citation and DOI boundaries.

## Boundaries

The package is evidence-gated auditability, not enforcement, legal compliance,
semantic safety classification, or external certification. The canary is the
pattern of absence-as-signal, not a legal warrant canary; its committed prior
lives in this repository and is self-referential until published on a surface
the author cannot rewrite. Read the limitations in
[README.md](README.md#limitations-read-this), the trust model in
[docs/canary-and-trust-model.md](docs/canary-and-trust-model.md), and the
verification guidance in [docs/VERIFY.md](docs/VERIFY.md).

## Documentation map

- [Documentation index](docs/README.md)
- [Standalone rationale and link checks](docs/standalone.md)
- [Development setup and render commands](docs/development.md)
- [Python API and command reference](docs/api/README.md)
- [Publication and citation](docs/publication.md)
- [Human-readable beacon](docs/manuscript/09_red_lines.md)
