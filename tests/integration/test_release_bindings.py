"""Executable binding checks for source claims and publication surfaces."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from red_line import __version__
from red_line.contracts import (
    validate_claim_register,
    validate_proposed_red_lines,
    validate_release_bindings,
    validate_source_claims,
    validate_visual_bindings,
)
from red_line.contracts.release_bindings import rendered_surface_errors
from red_line.release import (
    build_manifest,
    render_validation,
    render_source_binding,
    artifact_hashes,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[2]


def test_source_claim_ledger_binds_every_manuscript_citation():
    assert validate_source_claims(ROOT) == []


def test_machine_readable_claim_register_binds_documentation():
    assert validate_claim_register(ROOT) == []


def test_source_driven_figures_bind_to_briefs_manuscript_and_outputs():
    assert validate_visual_bindings(ROOT) == []


def test_machine_readable_claim_register_rejects_duplicate_ids(tmp_path: Path):
    (tmp_path / "data").mkdir()
    (tmp_path / "docs").mkdir()
    source = json.loads((ROOT / "data" / "claim_register.json").read_text(encoding="utf-8"))
    source["claims"].append(dict(source["claims"][0]))
    (tmp_path / "data" / "claim_register.json").write_text(json.dumps(source), encoding="utf-8")
    shutil.copy(ROOT / "docs" / "claim-register.md", tmp_path / "docs" / "claim-register.md")

    errors = validate_claim_register(tmp_path)
    assert any("duplicate claim_id: CLM-001" in error for error in errors)


#: The render host writes these; nothing in this repository produces them.
RENDERED_SURFACES = (
    Path("output") / "web" / "index.html",
    Path("output") / "pdf" / "_combined_manuscript.md",
)


def _missing_rendered_surfaces() -> list[str]:
    return [str(relative) for relative in RENDERED_SURFACES if not (ROOT / relative).exists()]


def test_beacon_metadata_and_registry_bindings_are_complete():
    assert validate_release_bindings(ROOT, require_rendered=False) == []

    missing = _missing_rendered_surfaces()
    if missing:
        # Positive control: strict mode must *report* the absence rather than
        # pass silently. Asserting the exact message keeps this branch bound to
        # the real behavior instead of degrading into an unconditional skip.
        assert validate_release_bindings(ROOT, require_rendered=True) == [
            f"required rendered surfaces are missing: {missing}"
        ]
        pytest.skip(f"no rendered surfaces in this checkout: {missing}")

    errors = validate_release_bindings(ROOT, require_rendered=True)
    if errors:
        # A local checkout may retain gitignored renders from an earlier
        # package version. That is stale ignored output, not a source defect.
        assert errors == rendered_surface_errors(ROOT)
        assert all("stale rendered output" in error for error in errors)
        pytest.skip("stale rendered output; re-render or remove the ignored output/ tree")
    assert errors == []


def test_rendered_surface_errors_distinguish_stale_output(tmp_path: Path):
    for relative in RENDERED_SURFACES:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("old render without the current version", encoding="utf-8")

    assert rendered_surface_errors(tmp_path) == [
        f"stale rendered output does not carry package version {__version__}: "
        "['output/web/index.html', 'output/pdf/_combined_manuscript.md']; "
        "re-render with --render or remove the ignored output/ tree"
    ]


def test_rendered_surface_errors_accept_current_version(tmp_path: Path):
    for relative in RENDERED_SURFACES:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"red_line {__version__}", encoding="utf-8")

    assert rendered_surface_errors(tmp_path) == []


def _stage_binding_tree(tmp_path: Path) -> None:
    for relative in (
        "docs/manuscript/09_red_lines.md",
        "docs/manuscript/config.yaml",
        "docs/PROPOSED_RED_LINES.md",
        "README.md",
        "CITATION.cff",
        "pyproject.toml",
        ".agents/skills/personal-red-lines/SKILL.md",
        "tests/fixtures/canary_committed.json",
    ):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / relative, destination)


def test_release_bindings_detect_beacon_version_drift(tmp_path: Path):
    _stage_binding_tree(tmp_path)
    beacon = tmp_path / "docs" / "manuscript" / "09_red_lines.md"
    beacon.write_text(
        beacon.read_text(encoding="utf-8").replace(f"at version `{__version__}`", "at version `0.0.0`"),
        encoding="utf-8",
    )

    assert validate_release_bindings(tmp_path) == [f"beacon: version {__version__} is not bound"]


def test_release_bindings_detect_proposed_red_lines_version_drift(tmp_path: Path):
    _stage_binding_tree(tmp_path)
    proposals = tmp_path / "docs" / "PROPOSED_RED_LINES.md"
    proposals.write_text(
        proposals.read_text(encoding="utf-8").replace(f"in version `{__version__}`", "in version `0.0.0`"),
        encoding="utf-8",
    )

    assert validate_release_bindings(tmp_path) == [f"PROPOSED_RED_LINES: version {__version__} is not bound"]


def test_maintained_surfaces_do_not_understate_runtime_io():
    surfaces = {
        "pyproject.toml": (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
        "docs/architecture.md": (ROOT / "docs" / "architecture.md").read_text(encoding="utf-8"),
        "docs/development.md": (ROOT / "docs" / "development.md").read_text(encoding="utf-8"),
    }
    forbidden = (
        "Pure-stdlib package (dataclasses, enum, hashlib, json, datetime, collections)",
        "is the one subpackage that performs I/O",
        "is the one subpackage that does I/O",
    )
    for label, text in surfaces.items():
        for phrase in forbidden:
            assert phrase not in text, f"{label} still contains understated runtime claim: {phrase}"


def test_proposed_candidate_ledger_remains_non_adopted():
    assert validate_proposed_red_lines(ROOT) == []


def test_release_manifest_carries_source_canary_and_artifact_hashes():
    manifest = build_manifest(
        ROOT,
        as_of="2026-07-17",
        render_timestamp="2026-07-17T00:00:00Z",
    )
    assert manifest["manifest_schema_version"] == "1.2"
    assert manifest["package_version"]
    assert len(manifest["registry_hash"]) == 64
    assert manifest["canary_statement"]["registry_digest"] == manifest["registry_hash"]
    assert manifest["candidate_ledger"]["path"] == "data/proposed_red_lines.json"
    assert len(manifest["candidate_ledger"]["sha256"]) == 64
    assert manifest["figure_hashes"]
    assert "output/reports/release_manifest.json" not in manifest["artifact_hashes"]
    assert manifest["validation_results"]["source_claims"]["passed"]
    assert manifest["validation_results"]["canary"]["passed"]
    assert manifest["publication_gate"]["status"] == "candidate"
    assert manifest["publication_gate"]["repository_availability"] == "public"
    assert manifest["publication_gate"]["external_witness"]["status"] == "not_published"
    assert manifest["publication_gate"]["external_witness"]["locator"] is None
    assert manifest["publication_gate"]["independent_reviewer"]["status"] == "not_obtained"
    assert manifest["publication_gate"]["independence_verified"] is False
    render_report = ROOT / "output" / "reports" / "render_determinism.json"
    render_determinism = manifest["validation_results"]["render_determinism"]
    if render_report.exists():
        assert render_validation(render_report)["passed"]
        report = json.loads(render_report.read_text())
        if render_determinism["passed"]:
            assert report["schema_version"] == "2.0"
            assert report["render_pass_count"] == 2
            assert report["input_binding"] == render_source_binding(ROOT)
            binding = json.loads((ROOT / "output/reports/render_comparison_binding.json").read_text())
            assert binding["comparison_sha256"] == sha256_file(render_report)
            assert binding["artifact_hashes"] == artifact_hashes(ROOT)
        else:
            assert render_determinism["errors"]
            if report.get("schema_version") != "2.0":
                assert any("two successful render passes" in error for error in render_determinism["errors"])
    else:
        assert render_determinism["passed"] is False
        assert render_determinism["errors"] == ["render determinism report is missing"]
