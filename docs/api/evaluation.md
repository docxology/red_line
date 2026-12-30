# Evaluation and model

Evaluation is staged and fail-closed. A missing or unverified intake reaches
`INSUFFICIENT_INFORMATION` before any policy matching; an exemption can narrow
a line only when its typed evidence requirements are verified at the review
date. The evaluator is lexical over a declared scope, not semantic over free
text. Read the [evaluator semantics](../evaluator-semantics.md) and the
[decision protocol](../decision-protocol.md) for worked behavior.

## `evaluate_action`

```python
evaluate_action(
    action: ProposedAction,
    lines: tuple[RedLine, ...] = PERSONAL_RED_LINES,
    as_of: str | date | None = None,
) -> ActionAssessment
```

- `action` is a `ProposedAction` carrying a declared scope, deployment tier, and
  required `ActionContext`.
- `lines` defaults to the live `PERSONAL_RED_LINES` registry.
- `as_of` accepts a `date` or an ASCII `YYYY-MM-DD` string. `None` uses today's
  date. A `datetime` is rejected with `TypeError`; a noncanonical or invalid
  date is rejected with `ValueError`.

Behavior:

1. **Scope normalization.** `normalize_scope` canonicalizes declared tokens
   using explicit aliases and ASCII NFKC folding. A malformed token produces
   `invalid_scope`. An empty scope, a token in
   [`UNKNOWN_SCOPE_MARKERS`](../../src/red_line/model/red_line.py) such as
   `unknown`, a declared context unknown, an ambiguity flag, or a deployment-tier
   conflict with the declared scope blocks the intake.
2. **Evidence gate.** Every `EvidenceKind` needs at least one `VERIFIED`
   record that is not stale (and not future-dated) at `as_of`. Missing,
   unresolved (self-asserted, unverified, or contradicted), and stale evidence
   are reported separately; any contradicted record remains an unresolved
   stop even if a verified duplicate exists.
3. **Intake stop.** Any intake defect returns `INSUFFICIENT_INFORMATION` with
   `reason_codes` including `intake_blocked` plus the specific defect codes.
   No policy line is matched, `implicated` is empty, and no decision trace is
   emitted.
4. **Policy matching.** For each covering line, the normalized action scope is
   combined with the action's deployment-tier token. A line is implicated when
   any canonical scope token intersects its declared scope. The line is
   narrowed only by `RedLine.applicable_exemptions(effective_scope, context,
   as_of)`, which requires a ready evidence gate, a matching exemption trigger,
   and verified required evidence. A line can be below its tier floor when
   `action.tier.oversight_rank < line.max_tier.oversight_rank`.
5. **Outcome.** An unexempted implicated line is `NON_COMPLIANT`. Otherwise a
   satisfied exemption with two or more covered prohibited dimensions, or a
   line below its tier floor, requires `REQUIRES_MODIFICATION`. If every
   implicated line is validly narrowed, the result is `COMPLIANT`; if no line
   is implicated by a complete, evidenced intake, the result is `OUTSIDE_SCOPE`.

`ActionAssessment` retains the input `action`, `classification`, implicated
`RedLine` values, human-readable `reasons`, missing/unresolved/stale evidence
kinds, `normalized_scope`, unique `reason_codes`, and per-line `decision_trace`.
Its `outside_scope` property is true only for `OUTSIDE_SCOPE`.

## Model types

### `ActionContext`

Required fields: `purpose`, `end_use`, `affected_parties`, `data_provenance`,
`legal_basis`, `human_control`, `deployment`, `downstream_transfer`, and
`capability_scope`. Optional `evidence: tuple[EvidenceRecord, ...] = ()` and
`unknowns: tuple[str, ...] = ()`. A field value may be `not_applicable` only
when a verified evidence record supports that dimension. The evaluator trims
whitespace and folds case before comparing fields with
[`_MISSING_VALUES`](../../src/red_line/model/action.py). Blank fields and
markers such as `unknown`, `unspecified` and `unclear` count as missing.

Methods:

| Method | Behavior |
| --- | --- |
| `values()` | Map each `EvidenceKind` to the corresponding context string. |
| `evidence_for(kind)` | Return all records for one `EvidenceKind`, including duplicates. |
| `has_verified_evidence(kind, as_of=None, max_age_days=180)` | True when a `VERIFIED` record is present and not stale at `as_of`. |
| `missing_fields(as_of=None, max_age_days=180)` | Return kinds with a missing value or no verified record. |
| `stale_evidence(as_of, max_age_days=180)` | Return kinds with any future-dated or over-age record. |
| `unresolved_evidence(as_of=None, max_age_days=180)` | Return kinds with self-asserted, unverified, or contradicted records that are not resolved by verified evidence (contradictions always remain). |
| `evidence_gate(as_of)` | Return an `EvidenceGate` snapshot. |
| `complete(as_of=None)` | True when the gate is ready at `as_of` (today when omitted). |

`DEFAULT_EVIDENCE_MAX_AGE_DAYS = 180`. `EvidenceGate` carries `missing`,
`unresolved`, `stale`, and `unknowns`; its `ready` property is true only when
all four are empty.

### `EvidenceRecord`

`EvidenceRecord(kind: EvidenceKind, reference: str, summary: str, status:
EvidenceStatus, recorded_on: str)`. `kind` and `status` require their declared
enums; `recorded_on` is an ISO date. References reject raw secret material
(`password=`, `token=`, `secret=`, `bearer `, `sk-` keys) and raw personal
identifiers (email addresses and SSN-shaped strings). `is_stale(as_of,
max_age_days=180)` reports future-dated or older-than-window records.

### `ProposedAction`

`ProposedAction(description: str, scope: frozenset[str], context: ActionContext,
tier: DeploymentTier = DeploymentTier.HOSTED, ambiguous: bool = False)`.
The description is nonempty text and is never evidence. `scope` is a set-like
collection of nonempty strings, normalized to a frozenset of canonical tokens.
`context` is mandatory; `ambiguous=True` is an intake stop.

### `LineDecision` and `ActionAssessment`

`LineDecision(line_id, coverage_hits, matched_exemption_ids,
supported_exemption_ids, below_tier_floor)` records one line's policy match:
covered scope tokens, exempted triggers, evidence-supported exemptions, and
the tier-floor flag. `ActionAssessment` is the `evaluate_action` result
described above.

### Enums

| Enum | Values |
| --- | --- |
| `DeploymentTier` | `hosted`, `connected`, `air_gapped`; `oversight_rank` is 2, 1, 0 respectively. |
| `Severity` | `canary`, `absolute`, `strong`. |
| `Classification` | `compliant`, `requires_modification`, `non_compliant`, `outside_scope`, `insufficient_information`. |
| `EvidenceStatus` | `verified`, `self_asserted`, `unverified`, `contradicted`. |
| `EvidenceKind` | `purpose`, `end_use`, `affected_parties`, `data_provenance`, `legal_basis`, `human_control`, `deployment`, `downstream_transfer`, `capability_scope`. |
| `ExemptionMatchMode` | `any`, `all`. |
| `AssessmentReasonCode` | `intake_blocked`, `missing_evidence`, `unresolved_evidence`, `stale_evidence`, `invalid_scope`, `tier_scope_conflict`, `undeclared_unknown`, `unknown_scope`, `empty_scope`, `ambiguous_intake`, `verified_exemption`, `multiple_prohibited_dimensions`, `below_tier_floor`, `unexempted_line`, `all_lines_narrowed`, `outside_scope`. |

## Scope normalization

`normalize_token(token)` performs NFKC Unicode normalization, case folding, and
explicit alias lookup; non-ASCII tokens are rejected and there is no heuristic
pluralization or stemming. `normalize_scope(scope)` returns the canonical
frozenset. `SCOPE_ALIASES` is the reviewed alias table; adding a synonym is a
deliberate registry change, not an evaluator guess.
