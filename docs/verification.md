# Verification — red_line

Run these checks from a clean checkout:

```bash
uv run --no-sync python scripts/build_api_docs.py --check
uv run --no-sync python scripts/build_figures.py
uv run --no-sync python scripts/validate_visual_bindings.py
uv run --no-sync python scripts/validate_source_claims.py
uv run --no-sync python scripts/validate_claim_register.py
uv run --no-sync python scripts/validate_proposed_red_lines.py
uv run --no-sync python scripts/validate_release_bindings.py
uv run --no-sync python scripts/check_canary.py --as-of 2026-11-09
uv run --no-sync python -m pytest -q
```

| Surface | Verified by |
| --- | --- |
| Tests | `python -m pytest -q` |
| API reference | `scripts/build_api_docs.py --check` |
| Manuscript sources and figures | `scripts/build_figures.py` and `scripts/validate_visual_bindings.py` |
| Claim and release bindings | `scripts/validate_source_claims.py`, `scripts/validate_claim_register.py`, `scripts/validate_proposed_red_lines.py`, `scripts/validate_release_bindings.py` |
| Canary | `scripts/check_canary.py --as-of 2026-11-09` |
| Documentation | `docs/` pages and local links resolve |
| Versioning | version `0.5.2` is consistent across `pyproject.toml`, `src/red_line/version.py`, `CITATION.cff`, and `CHANGELOG.md` |

## Expected results

Tests pass and the repository satisfies the required checks of
`docs/repository-standard.md`. Record exact command output when changing
results, figures, or manuscript claims.
