#!/usr/bin/env python3
"""Generate the API reference index from the package AST."""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUTPUT = ROOT / "docs" / "api" / "index.md"

AUTHORED_PAGES = (
    ("README.md", "API overview, import inventory, and authored page map"),
    ("evaluation.md", "Evaluation, model records, and classification behavior"),
    ("registry-canary.md", "Registry, canary issuance/verification, and invariants"),
    ("envelope-models.md", "Envelopes, oversight reports, findings, and restricted intake"),
    ("release-validation.md", "Release manifests, contract validators, and render comparison"),
    ("cli.md", "Command-line entry points and their flags/exit codes"),
    ("analysis-figures.md", "Derived analytics and deterministic figure generation"),
)

PAGE_BY_PREFIX = (
    ("red_line.evaluation", "evaluation.md"),
    ("red_line.model", "evaluation.md"),
    ("red_line.registry", "registry-canary.md"),
    ("red_line.canary", "registry-canary.md"),
    ("red_line.invariants", "registry-canary.md"),
    ("red_line.envelope", "envelope-models.md"),
    ("red_line.oversight", "envelope-models.md"),
    ("red_line.contracts", "release-validation.md"),
    ("red_line.release", "release-validation.md"),
    ("red_line.analysis", "analysis-figures.md"),
    ("red_line.figures", "analysis-figures.md"),
)


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    signature: str
    summary: str


@dataclass(frozen=True)
class ModuleRecord:
    name: str
    doc: str
    exports: tuple[str, ...]
    defs: dict[str, ast.AST]
    imports: dict[str, tuple[str, str]]


def _summary(doc: str | None) -> str:
    if not doc:
        return ""
    for line in doc.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def _module_name(path: Path) -> str:
    relative = path.relative_to(SRC).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _resolve_relative(module: str, is_package: bool, level: int, target: str | None) -> str:
    if level == 0:
        return target or ""
    package_parts = module.split(".") if is_package else module.split(".")[:-1]
    anchor = package_parts[: max(len(package_parts) - (level - 1), 0)]
    if target:
        anchor.extend(target.split("."))
    return ".".join(part for part in anchor if part)


def _literal_strings(node: ast.AST) -> tuple[str, ...] | None:
    if isinstance(node, (ast.List, ast.Tuple)):
        values = []
        for element in node.elts:
            if not isinstance(element, ast.Constant) or not isinstance(element.value, str):
                return None
            values.append(element.value)
        return tuple(values)
    return None


def _module_record(path: Path) -> ModuleRecord:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    module = _module_name(path)
    is_package = path.name == "__init__.py"
    exports: tuple[str, ...] | None = None
    defs: dict[str, ast.AST] = {}
    imports: dict[str, tuple[str, str]] = {}

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if target.id == "__all__":
                        parsed = _literal_strings(node.value)
                        if parsed is not None:
                            exports = parsed
                    elif target.id.isupper():
                        defs[target.id] = node
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id == "__all__" and node.value is not None:
                parsed = _literal_strings(node.value)
                if parsed is not None:
                    exports = parsed
            elif node.target.id.isupper():
                defs[node.target.id] = node
        elif isinstance(node, ast.ImportFrom):
            absolute = _resolve_relative(module, is_package, node.level, node.module)
            for alias in node.names:
                if alias.name == "*":
                    continue
                imports[alias.asname or alias.name] = (absolute, alias.name)

    if exports is None:
        public = [
            name
            for name in defs
            if not name.startswith("_")
            and (
                isinstance(defs[name], (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                or name.isupper()
            )
        ]
        exports = tuple(public)

    return ModuleRecord(
        name=module,
        doc=_summary(ast.get_docstring(tree)),
        exports=exports,
        defs=defs,
        imports=imports,
    )


def _function_signature(name: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    arguments = ast.unparse(node.args)
    returns = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    return f"{prefix} {name}({arguments}){returns}"


def _class_signature(name: str, node: ast.ClassDef) -> str:
    bases = ", ".join(ast.unparse(base) for base in node.bases)
    suffix = f"({bases})" if bases else ""
    init = next(
        (item for item in node.body if isinstance(item, ast.FunctionDef) and item.name == "__init__"),
        None,
    )
    if init is None:
        return f"class {name}{suffix}"
    args = list(init.args.args)
    if args and args[0].arg == "self":
        args = args[1:]
    rendered = ", ".join(arg.arg for arg in args)
    return f"{name}({rendered})"


def _symbol_info(
    module: ModuleRecord,
    name: str,
    records: dict[str, ModuleRecord],
    seen: set[tuple[str, str]] | None = None,
) -> Symbol:
    seen = set() if seen is None else seen
    key = (module.name, name)
    if key in seen:
        return Symbol(name, "imported", "", "")
    seen.add(key)

    node = module.defs.get(name)
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return Symbol(name, "function", _function_signature(name, node), _summary(ast.get_docstring(node)))
    if isinstance(node, ast.ClassDef):
        return Symbol(name, "class", _class_signature(name, node), _summary(ast.get_docstring(node)))
    if node is not None:
        return Symbol(name, "data", "", "")

    imported = module.imports.get(name)
    if imported is not None:
        target_module, original = imported
        target = records.get(target_module)
        if (
            target is not None
            and original in target.exports
            or (target is not None and original in target.defs)
        ):
            resolved = _symbol_info(target, original, records, seen)
            return Symbol(name, resolved.kind, resolved.signature, resolved.summary)
        return Symbol(name, "imported", "", "")

    return Symbol(name, "exported", "", "")


def _page_for(module: str) -> str | None:
    if module == "red_line":
        return "README.md"
    for prefix, page in PAGE_BY_PREFIX:
        if module == prefix or module.startswith(prefix + "."):
            return page
    return None


def _escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render() -> str:
    records = {}
    for path in sorted(SRC.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        record = _module_record(path)
        records[record.name] = record

    lines = [
        "# API reference index",
        "",
        "Generated by `scripts/build_api_docs.py` from the Python source AST. "
        "Do not edit this file by hand; run `uv run python scripts/build_api_docs.py --write` "
        "after changing public modules or exports.",
        "",
        "This index covers every module under `src/red_line/` and every symbol in a "
        "module's `__all__` (or public top-level definitions when no `__all__` is declared). "
        "Authored pages add behavior notes and examples:",
        "",
        "| Authored page | Scope |",
        "| --- | --- |",
    ]
    for page, description in AUTHORED_PAGES:
        lines.append(f"| [{page}]({page}) | {description} |")
    lines.append("")

    for module_name in sorted(records):
        record = records[module_name]
        lines.append(f"## `{module_name}`")
        lines.append("")
        if record.doc:
            lines.append(record.doc)
            lines.append("")
        page = _page_for(module_name)
        if page is not None:
            lines.append(f"Authored reference: [{page}]({page})")
            lines.append("")
        if not record.exports:
            lines.append("No public symbols declared.")
            lines.append("")
            continue
        lines.append("| Symbol | Kind | Signature | Summary |")
        lines.append("| --- | --- | --- | --- |")
        for name in record.exports:
            symbol = _symbol_info(record, name, records)
            signature = f"`{_escape(symbol.signature)}`" if symbol.signature else ""
            lines.append(f"| `{name}` | {symbol.kind} | {signature} | {_escape(symbol.summary)} |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and check the Red Line API index.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="write docs/api/index.md")
    mode.add_argument("--check", action="store_true", help="fail if docs/api/index.md is stale")
    args = parser.parse_args(argv)
    if not args.write and not args.check:
        parser.error("one of the arguments --write --check is required")

    content = render()
    if args.write:
        OUTPUT.write_text(content, encoding="utf-8")
        print(f"wrote {OUTPUT.relative_to(ROOT)}")
        return 0

    try:
        current = OUTPUT.read_text(encoding="utf-8")
    except OSError as error:
        print(f"API index missing: {error}", file=sys.stderr)
        return 1
    if current != content:
        print(
            "API index is stale; run `uv run python scripts/build_api_docs.py --write`",
            file=sys.stderr,
        )
        return 1
    print("API index is current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
