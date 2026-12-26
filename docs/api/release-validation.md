# Release and validation

The release subpackage owns provenance digests, the deterministic input
snapshot, the release manifest, render-determinism comparison, and the wheel
smoke test. The contracts subpackage owns five validators that return a list
of error strings; an empty list means the surface passed. Neither package
writes rendered publication artifacts: rendering needs the external template
checkout described in [development](../development.md#rendered-publication-artifacts).

## Release exports

### Provenance

| Name | Contract |
| --- | --- |
| `TEMPLATE_ROOT_ENV` | `RED_LINE_TEMPLATE_ROOT`, the environment variable naming the renderer checkout. |
| `TEMPLATE_ROOT_MARKER` | `scripts/pipeline/stage_03_render.py`, the file that proves a directory is the renderer. |
| `TemplateRootUnavailable` | `RuntimeError` raised when the external renderer cannot be located. |
| `find_template_root(root) -> Path \| None` | Search `RED_LINE_TEMPLATE_ROOT` and ancestor-relative `template` directories for the marker; return `None` rather than inventing a path. |
| `require_template_root(root) -> Path` | Return the renderer path or raise `TemplateRootUnavailable` naming what is missing. |
| `template_root_candidates(root) -> tuple[Path, ...]` | Enumerate the ancestor-relative candidate locations. |
| `sha256_file(path) -> str` | SHA-256 of one file read in bounded chunks. |
| `digest_tree(root, directory, suffixes, *, exclude_names=()) -> dict[str, str]` | Digest every matching file under one directory, keyed by root-relative path. |
| `git_revision(path) -> str \| None` | Checked-out git revision, or `None` when it cannot be read. |
| `git_dirty(path) -> bool \| None` | Checkout dirtiness without refreshing the index; unknown returns `None`. |
| `render_source_binding(root) -> dict` | Record tracked source bytes and renderer checkout state for a comparison. |

### Snapshot and manifest

| Name | Contract |
| --- | --- |
| `analysis_metrics() -> dict[str, object]` | Derive manuscript-facing numeric facts from the live analysis APIs. |
| `build_snapshot(root) -> dict[str, object]` | Return source ledger digests, the figure-registry digest, and live analysis metrics. |
| `write_snapshot(root) -> Path` | Write the deterministic snapshot to `output/data/release_inputs.json`. |
| `build_manifest(root, *, as_of=None, render_timestamp=None) -> dict` | Assemble source, artifact, and validation bindings into one manifest (schema 1.2); `as_of` pins canary freshness and `render_timestamp` makes the timestamp explicit. |
| `release_ready(manifest, *, strict=False) -> bool` | Report whether manifest validation results satisfy the publication gate. |
| `decidable_failures(manifest) -> list[str]` | Name validations that failed for a reason no render could change. |
| `undecided_before_render(manifest) -> list[str]` | Name validations that a render must run before they can be judged. |
| `candidate_ledger(root) -> dict[str, str] \| None` | Candidate ledger path and digest, or `None` when absent. |
| `candidate_validation(root) -> dict` | Report whether `data/proposed_red_lines.json` is present, valid, and digestible. |
| `template_validation(path) -> dict` | Interpret the template output-validation report as a pass/fail result; non-object reports fail. |
| `render_validation(path, *, root=None) -> dict` | Interpret the render-determinism report as a pass/fail result. |
| `RENDER_ONLY_VALIDATIONS` | Validation names that require rendered output (`template_output`, `render_determinism`). |
| `RENDERED_SURFACE_ERROR` | Error prefix used when required rendered surfaces are missing. |

### Determinism and receipt

| Name | Contract |
| --- | --- |
| `ARTIFACT_DIRECTORIES` | `('pdf', 'web', 'figures')`. |
| `ARTIFACT_SUFFIXES` | Comparable artifact suffixes: `.svg`, `.png`, `.pdf`, `.json`, `.html`. |
| `RENDER_STAGES` | `scripts/pipeline/stage_03_render.py` and `scripts/pipeline/stage_04_validate.py`. |
| `artifact_hashes(root) -> dict[str, str]` | Digest every comparable rendered artifact under `output/`. |
| `tree_digest(path) -> str` | One aggregate SHA-256 over every file under a directory; an empty directory raises rather than digesting to a stable pass. |
| `pdf_text(path) -> str \| None` | Extract laid-out PDF text, or `None` when extraction is unavailable. |
| `pdf_texts_equal(first, second, pdf_paths) -> bool` | Compare extracted text for every expected PDF across two passes. |
| `classify_nondeterminism(*, byte_identical, non_pdf_equal, pdf_text_equal) -> list[str]` | Name observed artifact drift between two passes. |
| `compare_artifacts(root, *, render=None) -> dict` | Compare two artifact passes for content-identical render output; `render=None` compares the current tree twice. |
| `template_render_passes(root) -> Callable[[], None]` | Build the callable that runs one canonical render pass in the external renderer. |
| `template_full_pipeline(root) -> Callable[[], None]` | Build the callable that runs the renderer's full core pipeline once. |
| `finalize_render_pipeline(root, pipeline, custody_directory) -> Path` | Preserve executed comparison bytes outside the project, rebuild, then bind the final artifacts; custody inside the project raises `ValueError`. |
| `render_binding_issues(root, report) -> list[str]` | Check comparison custody against current source and exact final bytes. |
| `wheel_smoke(root) -> None` | Build the wheel with `uv build --wheel`, install it with `--no-deps` into a throwaway virtual environment, and import `red_line` to assert the version and registry are present. |

## Contract validators

Each validator takes `root: Path` and returns `list[str]`; the corresponding
repository script prints `ERROR:` lines and exits 1 when the list is non-empty.

| Validator | Surface checked |
| --- | --- |
| `validate_source_claims(root)` | The machine-readable source/claim ledger against its citations and prose map. |
| `validate_claim_register(root)` | `data/claim_register.json` schema, claim ids, classes, verification modes, and its prose map in `docs/claim-register.md`. |
| `validate_proposed_red_lines(root)` | The non-adopted candidate decision ledger: six candidate ids, required fields, scope-token binding, and `docs/PROPOSED_RED_LINES.md`. |
| `validate_release_bindings(root, *, require_rendered=False)` | Code, beacon prose, README, manuscript config, CITATION, skill, registry digest, canary fixture, and optional rendered surfaces as one version-bound contract. |
| `validate_visual_bindings(root)` | Figure text/generator agreement, visualization brief, manuscript and source-ledger bindings, and the generated `output/figures/figure_registry.json`; run `scripts/build_figures.py` first. |

The structural registry invariants are on the
[registry and canary page](registry-canary.md); the CLI wrappers are on the
[command-line page](cli.md). See [standalone](../standalone.md) for the full
local gate sequence and [publication](../publication.md) for release and DOI
boundaries.
