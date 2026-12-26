# Analysis and figures

`red_line.analysis` is read-only, pure-compute analytics over the live
registry and evaluator. Output ordering is deterministic and nothing in the
package changes registry content, evaluator semantics, enum vocabularies, or
the canonical canary hash. These views describe the registry's *shape* and
evaluator consistency; they are not safety scores, accreditations, or
permission mechanisms. The derived composition prose is in
[`docs/manuscript/09a_registry_composition.md`](../manuscript/09a_registry_composition.md).

## Analysis exports

Every function below takes `lines: tuple[RedLine, ...] = PERSONAL_RED_LINES`
unless a signature says otherwise.

### Registry metrics (`registry_metrics`)

- `exemption_evidence_matrix` returns `ExemptionEvidenceRow` rows (one per
  exemption with its required evidence kinds/count and match mode).
- `evidence_kind_demand` returns per-`EvidenceKind` requirement counts across
  exemptions.
- `line_summaries` returns `LineSummary` records with scope size, carve-out
  count, exemption counts, and mode counts.
- `severity_distribution` and `tier_floor_distribution` return mappings of
  declared severity or tier floor to line counts.
- `scope_token_frequency` returns normalized token counts; the related
  `scope_token_membership` returns per-token line membership.
- `unevidenced_exemptions` returns exemptions with no required evidence (a
  free-pass detector; empty on the live registry).

### Outcome coverage (`outcome_coverage`)

`BATTERY_AS_OF = "2026-07-15"` fixes the review date for the canonical
battery. `canonical_battery()` returns five `CoverageCase` fixtures, one per
classification. `run_outcome_coverage()` executes them through the real
`evaluate_action` and returns an `OutcomeCoverageReport` whose `CaseResult`
entries carry the actual classification and reason codes, plus `reached`,
`complete`, and `all_matched` summaries.

### Monotonicity (`monotonicity`)

`TIERS_BY_DESCENDING_OVERSIGHT` is `(hosted, connected, air_gapped)` and
`STRICTNESS_ORDER` maps each `Classification` to a strictness rank.
`strictness_is_monotone(verdicts)` reports whether strictness never decreases
along a descending-oversight row. `run_monotonicity_sweep()` evaluates every
live line/keyword slot at all three tiers and returns a `MonotonicityReport`
with `KeywordStrictnessRow` entries, keyword/evaluation counts, `inversion_count`,
and `monotone`.

### Evidence sensitivity (`evidence_sensitivity`)

`BASELINE_SCOPE`, `BASELINE_TIER`, and `PERTURBATIONS` (`absent`,
`self_asserted`, `unverified`, `contradicted`, `stale`) declare the sweep.
`run_evidence_sensitivity()` degrades one intake dimension at a time on an
otherwise-compliant baseline and returns an `EvidenceSensitivityReport` of
`SensitivityCell` records showing what the real evaluator returned. A baseline
that is not `COMPLIANT` raises rather than producing a misleading report.

### Trigger semantics (`trigger_semantics`)

`PROBE_TIER` sets the probe deployment tier. `run_trigger_semantics()` probes
every typed exemption with one trigger token and with all trigger tokens
beside an anchor from its own line's coverage scope, returning a
`TriggerSemanticsReport` with `TriggerRow` and `TriggerProbe` records. A
reserved deployment-tier token runs at its matching tier; incompatible tier
declarations are reported as explicit tier conflicts.

## Figure exports

- `FIGURE_TEXT` maps each figure label to its `filename`, `caption`, `alt`
  text, `source`, and optional `source_ids`.
- `GENERATORS` maps the same figure labels to callables returning deterministic
  SVG text.
- `build_figures(project_root, *, rasterizer=None) -> list[Path]` writes all 18
  SVG and PNG figures plus `output/figures/figure_registry.json` (schema 2.0)
  and returns the generated PNG paths. Rasterization resolves `rsvg-convert`
  before writing unless a rasterizer path is injected; a missing rasterizer or
  empty PNG fails loudly.

The morphing surfaces are the source-derived scholarship plates, the
analysis-derived plates, and the schematic diagrams, mapped in
[`src/red_line/figures/registry.py`](../../src/red_line/figures/registry.py).
The visual contract and caption boundaries are in
[`docs/visualization-briefs.md`](../visualization-briefs.md); the CLI wrapper
is [`scripts/build_figures.py`](../../scripts/build_figures.py) and the
visual-bindings validator is described on the
[release and validation page](release-validation.md).
