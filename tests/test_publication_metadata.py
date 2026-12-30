"""Version agreement, canonical citation URLs, and disclosure boundaries."""

from __future__ import annotations

from datetime import date
import importlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from red_line import __version__
from red_line.version import PROJECT_VERSION

ROOT = Path(__file__).resolve().parents[1]
CITATION = ROOT / "CITATION.cff"
ZENODO = ROOT / ".zenodo.json"
CODEMETA = ROOT / "codemeta.json"
CONFIG = ROOT / "docs" / "manuscript" / "config.yaml"
STANDALONE = ROOT / "STANDALONE.md"
DOCS = ROOT / "docs"
API_DIR = DOCS / "api"

SELF = "red_line"

API_MODULES = (
    "red_line",
    "red_line.evaluation",
    "red_line.registry",
    "red_line.canary",
    "red_line.contracts",
    "red_line.envelope",
    "red_line.release",
    "red_line.model",
    "red_line.oversight",
    "red_line.invariants",
    "red_line.analysis",
    "red_line.figures",
)


def _relative_links(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    targets = re.findall(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", text)
    return [target for target in targets if not target.startswith(("http://", "https://", "mailto:", "#"))]


def _api_pages_text() -> str:
    pages = sorted(API_DIR.glob("*.md"))
    assert pages, "docs/api has no Markdown pages"
    return "\n".join(page.read_text(encoding="utf-8") for page in pages)


def _config_paper_version() -> str:
    text = CONFIG.read_text(encoding="utf-8")
    in_paper = False
    for line in text.splitlines():
        if line.strip() and not line.startswith((" ", "#")):
            in_paper = line.strip() == "paper:"
            continue
        if in_paper:
            match = re.match(r'\s+version:\s*"([^"]+)"\s*$', line)
            if match:
                return match.group(1)
    raise AssertionError("paper.version not found in docs/manuscript/config.yaml")


def _cff_field(name: str) -> str:
    for line in CITATION.read_text(encoding="utf-8").splitlines():
        match = re.match(rf'{name}:\s*"([^"]+)"\s*$', line)
        if match:
            return match.group(1)
    raise AssertionError(f"{name} not found in CITATION.cff")


def test_the_version_statements_agree() -> None:
    """Package, manuscript, CITATION.cff, .zenodo.json, and codemeta.json agree."""

    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    codemeta = json.loads(CODEMETA.read_text(encoding="utf-8"))
    assert _cff_field("version") == __version__ == PROJECT_VERSION
    assert zenodo["version"] == __version__
    assert codemeta["version"] == __version__
    assert _config_paper_version() == __version__
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["version"] == PROJECT_VERSION
    packages = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    assert [item["version"] for item in packages if item["name"] == "red-line"] == [PROJECT_VERSION]
    assert re.fullmatch(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}", PROJECT_VERSION)
    date.fromisoformat(PROJECT_VERSION.replace(".", "-"))


def test_the_citation_names_this_repository_exactly() -> None:
    expected = f"https://github.com/docxology/{SELF}"
    assert _cff_field("repository-code") == expected
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    supplements = [
        item["identifier"] for item in zenodo["related_identifiers"] if item["relation"] == "isSupplementTo"
    ]
    assert supplements == [expected]


def test_codemeta_mirrors_citation_and_zenodo_metadata() -> None:
    codemeta = json.loads(CODEMETA.read_text(encoding="utf-8"))
    zenodo = json.loads(ZENODO.read_text(encoding="utf-8"))
    assert codemeta["@context"] == "https://doi.org/10.5063/schema/codemeta-2.0"
    assert codemeta["@type"] == "SoftwareSourceCode"
    assert codemeta["name"] == zenodo["title"] == _cff_field("title")
    assert codemeta["description"].startswith("A versioned, evidence-gated personal security boundary")
    config = CONFIG.read_text(encoding="utf-8")
    status = re.findall(r"^  release_status: (\S+)$", config, re.MULTILINE)
    assert status in (["unreleased"], ["released"])
    if status == ["unreleased"]:
        draft = PROJECT_VERSION.replace(".", "-")
        assert codemeta["dateModified"] == draft
        assert f'  date: "{draft}"' in config.splitlines()
        assert "datePublished" not in codemeta
        assert not re.search(r"^(date-released|doi):", CITATION.read_text(encoding="utf-8"), re.MULTILINE)
        assert "doi" not in zenodo and "publication_date" not in zenodo
        assert not re.search(r"^  doi:", config, re.MULTILINE)
        latest = next(
            line for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("## ") and line != "## [Unreleased]"
        )
        assert latest == f"## [{PROJECT_VERSION}] (planned)"
    else:
        released = _cff_field("date-released")
        assert date.fromisoformat(released).isoformat() == released
        assert codemeta["datePublished"] == codemeta["dateModified"] == released
    repository = f"https://github.com/docxology/{SELF}"
    assert codemeta["codeRepository"] == codemeta["repository"] == codemeta["url"] == repository
    assert codemeta["identifier"] == repository
    assert codemeta["keywords"] == zenodo["keywords"]
    assert codemeta["programmingLanguage"] == "Python"
    assert codemeta["license"] == [
        "https://spdx.org/licenses/MIT",
        "https://spdx.org/licenses/CC-BY-4.0",
    ]
    authors = codemeta["author"]
    assert len(authors) == 1
    author = authors[0]
    assert author["givenName"] == "Daniel Ari"
    assert author["familyName"] == "Friedman"
    assert author["@id"] == "https://orcid.org/0000-0001-6232-9096"
    assert author["affiliation"]["name"] == "Active Inference Institute"
    serialized = json.dumps(codemeta)
    assert "10.5281/zenodo.24069256" not in serialized
    assert "10.5281/zenodo.21754240" not in serialized


def test_standalone_guide_is_operational_and_discoverable() -> None:
    text = STANDALONE.read_text(encoding="utf-8")
    assert len(text.splitlines()) >= 40
    for required in (
        "uv sync --locked --extra dev",
        ".venv/bin/python -m pytest tests/ --cov=red_line --cov-fail-under=90",
        ".venv/bin/python scripts/quality_gate.py --as-of",
        ".venv/bin/python scripts/check_canary.py --as-of",
        ".venv/bin/python scripts/build_figures.py",
        ".venv/bin/python scripts/validate_visual_bindings.py",
        ".venv/bin/python scripts/build_release_manifest.py",
        "docs/standalone.md",
        "docs/development.md",
        "docs/api/README.md",
    ):
        assert required in text
    for target in _relative_links(STANDALONE):
        assert (STANDALONE.parent / target.split("#", 1)[0]).exists(), target


def test_documentation_indexes_standalone_and_api_reference() -> None:
    docs_index = (DOCS / "README.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "../STANDALONE.md" in docs_index
    assert "api/README.md" in docs_index
    assert "docs/api/README.md" in agents
    assert "STANDALONE.md" in readme
    assert "docs/api/README.md" in readme
    assert (API_DIR / "README.md").is_file()
    assert (API_DIR / "AGENTS.md").is_file()
    for page in API_DIR.glob("*.md"):
        for target in _relative_links(page):
            assert (page.parent / target.split("#", 1)[0]).exists(), (page.name, target)


def test_api_docs_cover_every_public_export() -> None:
    text = _api_pages_text()
    missing = []
    for module_name in API_MODULES:
        module = importlib.import_module(module_name)
        for name in getattr(module, "__all__", ()):
            if name not in text:
                missing.append(f"{module_name}.{name}")
    assert missing == [], f"public exports missing from docs/api: {missing}"


def test_api_cli_docs_cover_every_script_entry_point() -> None:
    cli_text = (API_DIR / "cli.md").read_text(encoding="utf-8")
    scripts = sorted(path.name for path in (ROOT / "scripts").glob("*.py") if path.name != "__init__.py")
    assert scripts
    missing = [name for name in scripts if name not in cli_text]
    assert missing == [], f"scripts missing from docs/api/cli.md: {missing}"


def test_pyproject_license_matches_citation_and_license_files() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["license"] == "MIT AND CC-BY-4.0"
    assert pyproject["project"]["license-files"] == ["LICENSE"]
    assert any(
        requirement.startswith("setuptools>=77") for requirement in pyproject["build-system"]["requires"]
    )
    citation = CITATION.read_text(encoding="utf-8")
    assert "  - MIT\n  - CC-BY-4.0" in citation
    assert "SPDX identifiers: `MIT` (code), `CC-BY-4.0`" in (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_generated_api_index_is_current() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_api_docs.py"), "--check"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_active_docs_do_not_use_compliance_name() -> None:
    active = [
        ROOT / "CONTRIBUTING.md",
        ROOT / "docs" / "verification.md",
        ROOT / "docs" / "documentation-index.md",
    ]
    active.extend(sorted((ROOT / "docs" / "api").glob("*.md")))
    active.extend(sorted((ROOT / "docs" / "guides").glob("*.md")))
    active.extend(sorted((ROOT / "docs" / "releases").glob("*.md")))
    offenders = [
        str(path.relative_to(ROOT)) for path in active if "compliance-" in path.read_text(encoding="utf-8")
    ]
    assert offenders == [], f"compliance- prefix in active docs: {offenders}"


def test_no_absolute_local_path_is_shipped() -> None:
    """A path from the author's machine is both noise and a small leak."""

    skip_dirs = {
        ".git",
        ".venv",
        "output",
        "htmlcov",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        "node_modules",
    }
    text_suffixes = {".py", ".md", ".toml", ".cff", ".json", ".yaml", ".yml", ".bib", ".txt", ".sh", ".cfg"}
    offenders = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in text_suffixes:
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.name == "test_publication_metadata.py":
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Derive the machine-local prefix at runtime to avoid hardcoding
        # a path literal that would trip the lexical no-local-path guards.
        _home_parent = str(Path.home().parent) + "/"
        if _home_parent in content:
            offenders.append(str(path.relative_to(ROOT)))
    assert not offenders, f"absolute local paths in: {offenders}"
