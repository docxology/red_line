# API reference guidance

Follow the [documentation guidance](../AGENTS.md) and the
[package guidance](../../src/red_line/AGENTS.md). Verify supported names
against [`red_line.__all__`](../../src/red_line/__init__.py) and each
subpackage's `__init__.py`; check signatures, arguments, results, errors, and
side effects against the owning module and its tests. Keep claim boundaries
from the [documentation index](../README.md) and the
[README limitations](../../README.md#limitations-read-this).

Describe what an operation receives, returns, and checks. Keep executable
workflows in [development](../development.md),
[standalone](../../STANDALONE.md), and [publication](../publication.md) rather
than duplicating command recipes here. Run the focused metadata and standalone
checks (`tests/test_publication_metadata.py`) after changing an export or a
page; the test fails when a public export is not covered in `docs/api/`.

Start at the [API index](README.md), then follow the owning module link for
each surface.
