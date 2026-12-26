# Red Line API

Red Line is a Python 3.11+ package with no runtime dependencies. Import
supported names from [`red_line`](../../src/red_line/__init__.py); the
package's `__all__` is the public import inventory. The pages below group those
names by the module that implements them and record the behavior callers rely
on; the generated [API index](index.md) lists every module and public symbol
from the package source.

| Task | Reference |
| --- | --- |
| Submit an intake and read its classification, reasons, and decision trace | [Evaluation and model](evaluation.md) |
| Read the red-line registry, issue or verify canaries, run structural invariants | [Registry, canary, and invariants](registry-canary.md) |
| Build report envelopes, oversight findings, and restricted intake snapshots | [Envelopes, oversight, and intake](envelope-models.md) |
| Assemble release manifests, run contract validators, compare render determinism | [Release and validation](release-validation.md) |
| Run the repository scripts and understand their flags and exit codes | [Command-line entry points](cli.md) |
| Read derived analytics or build the deterministic figures | [Analysis and figures](analysis-figures.md) |

Every package function is pure computation over supplied records except the
explicit filesystem and subprocess boundaries named on the release, figures,
and CLI pages. A classification or finding describes one supplied intake
against one dated registry; it is not enforcement, legal compliance, semantic
safety classification, or external certification. Read the
[honesty boundary](../README.md#honesty-boundary), the
[module boundaries](../architecture.md), and the
[standalone operating guide](../../STANDALONE.md).

## Quick import

```python
from red_line import PERSONAL_RED_LINES, evaluate_action, registry_hash

print(registry_hash(PERSONAL_RED_LINES))
```

Subpackages expose their own `__all__` inventories:

| Subpackage | Owning page |
| --- | --- |
| [`red_line.evaluation`](../../src/red_line/evaluation/__init__.py) | [Evaluation and model](evaluation.md) |
| [`red_line.model`](../../src/red_line/model/__init__.py) | [Evaluation and model](evaluation.md) |
| [`red_line.registry`](../../src/red_line/registry/__init__.py) | [Registry, canary, and invariants](registry-canary.md) |
| [`red_line.canary`](../../src/red_line/canary/__init__.py) | [Registry, canary, and invariants](registry-canary.md) |
| [`red_line.invariants`](../../src/red_line/invariants/__init__.py) | [Registry, canary, and invariants](registry-canary.md) |
| [`red_line.envelope`](../../src/red_line/envelope.py) | [Envelopes, oversight, and intake](envelope-models.md) |
| [`red_line.oversight`](../../src/red_line/oversight/__init__.py) | [Envelopes, oversight, and intake](envelope-models.md) |
| [`red_line.contracts`](../../src/red_line/contracts/__init__.py) | [Release and validation](release-validation.md) |
| [`red_line.release`](../../src/red_line/release/__init__.py) | [Release and validation](release-validation.md) |
| [`red_line.analysis`](../../src/red_line/analysis/__init__.py) | [Analysis and figures](analysis-figures.md) |
| [`red_line.figures`](../../src/red_line/figures/__init__.py) | [Analysis and figures](analysis-figures.md) |

See the [documentation index](../README.md), [API editing guidance](AGENTS.md),
[development guide](../development.md), and [project README](../../README.md).
