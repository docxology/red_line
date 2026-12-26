# Registry, canary, and invariants

The registry is the *beacon*: the author's dated, first-person, revisable
red-line commitments. The canary is a content-hash attestation over that
registry whose staleness or drift is itself a signal. The registry source of
truth is [`src/red_line/registry/lines.py`](../../src/red_line/registry/lines.py),
not the documentation. Read the
[canary and trust model](../canary-and-trust-model.md) and the
[external verification guidance](../VERIFY.md).

## Registry exports

| Name | Contract |
| --- | --- |
| `PERSONAL_RED_LINES` | Live `tuple[RedLine, ...]` registry. It is the author's current, non-exhaustive selection. |
| `REGISTRY_IS_EXHAUSTIVE` | `False`: the author may add lines and absence is not endorsement. |
| `SOURCE_FRAMEWORK` | Citation string for Alex Turner's red-line framework. |
| `SOURCE_URL` | `https://turntrout.com/red-line-framework`. |
| `SOURCE_DATE` | `2026-07-15`, the source framework date. |

### `RedLine`

`RedLine(id, title, standard, rationale, scope, carve_outs, max_tier,
severity, stated_by="Daniel Ari Friedman", stated_on="2026-07-15",
exemptions=())`. Identifier is a lowercase hyphenated slug; `standard` is a
first-person commitment beginning with `I `; `stated_on` is an ISO date;
`scope` and `carve_outs` are non-empty string collections; `max_tier` and
`severity` use their declared enums; `exemptions` contains `Exemption` values.

| Method | Behavior |
| --- | --- |
| `covers(action_scope)` | True when any canonical scope token intersects the action's normalized scope. |
| `matching_exemptions(action_scope)` | Return declared exemptions whose trigger matches the action scope. |
| `applicable_exemptions(action_scope, context, as_of)` | Return exemptions whose trigger matches and whose context evidence is verified at `as_of`. This is a dated context predicate, not action readiness. |

### `Exemption`

`Exemption(id, description, trigger_scope, required_evidence, match_mode=
ExemptionMatchMode.ANY)`. A named, evidence-bearing narrowing of one red line.
`matches(action_scope)` evaluates `ANY` (nonempty intersection) or `ALL`
(trigger subset) over normalized scope tokens. `applicable(action_scope,
context, as_of)` additionally requires a ready context evidence gate and a
verified record for every required `EvidenceKind` at `as_of`.

The enums `DeploymentTier`, `Severity`, `ExemptionMatchMode`, `EvidenceKind`,
and `EvidenceStatus` live in
[`src/red_line/model/enums.py`](../../src/red_line/model/enums.py) and are
described on the [evaluation page](evaluation.md).

## Structural invariants

All checks take `lines: tuple[RedLine, ...]` and return
`list[InvariantResult]`, where `InvariantResult(name, passed, detail)` records
one check. `all_invariants(lines=PERSONAL_RED_LINES)` runs the full battery;
`invariants_pass(lines=PERSONAL_RED_LINES)` is true only when every result
passes. `STANDARD_ANALOG_IDS` is the frozen set of the two Turner Standard
analog ids (`s1-human-control-force` and `s2-untargeted-profiling`).

| Check | Property |
| --- | --- |
| `check_unique_ids` | Registry ids are unique. |
| `check_each_has_carve_out` | Every line has at least one content-bearing carve-out clause. |
| `check_typed_exemptions` | Every exemption has a nonblank id/description, a nonempty trigger scope, required evidence, and a valid match mode. |
| `check_exemption_triggers_disjoint` | No exemption trigger token repeats its own line's prohibited scope. |
| `check_nonempty_scope` | Every line has at least one scope keyword. |
| `check_standard_analogs_not_air_gapped` | CANARY-grade Standard-analog lines never permit air-gapped release. |
| `check_has_both_standards` | Registry includes at least one Standard-1 analog (force) and Standard-2 analog (profiling). |
| `check_standard_analogs_are_canary` | Standard-analog lines keep `CANARY` severity. |
| `check_enum_field_types` | Enum fields survive corrupted or reconstructed records. |
| `check_nonempty_standard_text` | Standards remain nonempty first-person text. |

## Canary exports

### Hashing

- `registry_hash(lines=PERSONAL_RED_LINES) -> str` returns the deterministic
  SHA-256 over canonical JSON of the sorted registry: line payloads sorted by
  id, with scope, carve-outs, exemptions, and required evidence sorted inside
  each record. There are no timestamps or environment inputs.
- `line_digest(rl) -> str` returns the SHA-256 over one line's canonical
  payload using the same atom as the registry hash.
- `_line_payload(rl) -> dict` is that canonical per-line dict. It is exported
  from `red_line.canary` for digest compatibility; treat it as a frozen
  serialization atom because changing its keys or normalization changes every
  registry and per-line digest.

### Statement and verification

```python
CanaryStatement(
    statement: str,
    issued_on: str,
    registry_digest: str,
    line_ids: tuple[str, ...],
    line_digests: tuple[tuple[str, str, str], ...] = (),
)
```

`issued_on` is an ISO date; `registry_digest` and each line digest are
lowercase SHA-256 hex strings; `line_ids` are unique nonempty strings;
`line_digests` are `(id, severity, digest)` triples whose id set matches
`line_ids` when present. An empty `line_digests` tuple preserves compatibility
with aggregate-only historical statements.

`DEFAULT_CANARY_TEXT` is the standard warrant-pattern statement.
`DEFAULT_MAX_AGE_DAYS = 180` is the freshness window.

```python
issue_canary(
    issued_on: str,
    lines: tuple[RedLine, ...] = PERSONAL_RED_LINES,
    statement: str = DEFAULT_CANARY_TEXT,
    *,
    prev: CanaryStatement | None = None,
    rationale: str | None = None,
) -> CanaryStatement
```

When `prev` is supplied and the registry digest changed, re-issuing silently
is refused: the call raises `ValueError` unless `rationale` is supplied, in
which case it emits a successor statement naming the superseded digest,
removed and added ids, and the rationale. `prev=None` is the explicit bypass;
an unchanged digest uses `statement` verbatim. The result binds issue-time
line ids and per-line digests.

```python
verify_canary(
    prev: CanaryStatement | None,
    lines: tuple[RedLine, ...] = PERSONAL_RED_LINES,
    as_of: str | None = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
) -> CanaryVerification
```

`CanaryVerification` carries `intact`, `drift`, `stale`, `removed_ids`,
`added_ids`, `detail`, `modified_ids`, `metadata_consistent`, and
`canary_altered_ids`. `intact` is true only when the digest is unchanged, the
attestation is fresh, line ids and optional per-line digests agree with the
live registry, and no line was removed, added, or modified. Freshness is
always evaluated: `as_of` defaults to today; a missing, future-dated, or
unparseable attestation is stale (fail closed). `canary_altered_ids` names
issue-time `CANARY`-severity lines that were removed or modified.

`detect_line_removal(prev_ids, lines) -> tuple[str, ...]` returns ids present
in `prev_ids` but absent from `lines`. `is_stale(prev, as_of=None,
max_age_days=180) -> bool` reports whether there is no fresh attestation as of
`as_of`; a missing canary is stale by definition.

Honesty limit: this uses the *pattern* of a warrant canary (absence or
staleness of an affirmation is the signal), not the legal instrument. The
committed prior statement lives in this repository, so verification is
self-referential until a copy is stored and checked outside the author's
control. See [VERIFY.md](../VERIFY.md).
