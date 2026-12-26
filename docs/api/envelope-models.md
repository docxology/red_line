# Envelopes, oversight, and intake

This page covers the cross-instrument report envelope, durable review findings,
transparency aggregation, and the restricted intake snapshot used for replay.
The envelope points at a complete canonical finding by digest; it never copies
or reinterprets the finding's fields, and envelopes from different instruments
must not be compared, ranked, averaged, or merged on `native_status`. See the
[review dispositions](../review-20261020.md) and
[correspondence](../correspondence.md) for the design record.

## Envelope constants and records

| Name | Contract |
| --- | --- |
| `ENVELOPE_SCHEMA` | `line.report-envelope/1.0`, the shared cross-instrument envelope shape. |
| `RED_LINE_ID` | `red_line`, this instrument's identity inside an envelope. |
| `REPORT_SCHEMA` | `red-line.report/2.0`, the bound canonical report document digested by `report_ref`. |
| `UNBOUND_REPORT_SCHEMA` | `red-line.report/1.0`, the original unbound report field set and bytes. |
| `SCOPE_AND_NONCLAIMS` | Tuple of non-claims every envelope must carry. |

`ReportEnvelope` is a frozen dataclass with `schema_version`, `line_id`,
`subject_id`, `review_date`, `registry_version`, `registry_digest`,
`native_status`, `report_ref`, `source_snapshot_refs`, and
`scope_and_nonclaims`. Scalar fields must be strings; snapshot refs and
non-claims must be nonblank string collections. Caller provenance is recorded,
not authenticated.

## Envelope functions

| Function | Behavior |
| --- | --- |
| `canonical_report(finding) -> str` | Serialize a `ReviewFinding` as canonical JSON. Bound findings use schema 2 and include registry digest, evaluator version/id, intake digest, and decision trace; unbound findings use schema 1 and keep the original field set. Raises `TypeError` for a non-finding. |
| `report_digest(finding) -> str` | SHA-256 of `canonical_report(finding)`; the pointer an envelope carries. |
| `finding_envelope(finding, subject_id="", source_snapshot_refs=(), lines=None) -> ReportEnvelope` | Copy review-time provenance into an envelope. Requires a bound finding; rejects a supplied registry that does not match the finding's digest; copies `native_status` from the finding classification and `report_ref` from the canonical digest. |
| `canonical_envelope(envelope) -> str` | Stable sorted-key JSON bytes of the envelope. |
| `envelope_digest(envelope) -> str` | SHA-256 of the canonical envelope. |
| `report_pointer_matches_finding(envelope, finding, lines=None) -> bool` | Narrow agreement on `report_ref`, `review_date`, `native_status`, and `registry_digest` (and an optional supplied registry). Does not validate the envelope contract or archive integrity. `envelope_matches_finding` is an alias. |
| `envelope_contract_issues(envelope) -> tuple[str, ...]` | Validate schema string, instrument identity, mandatory nonclaims subset, SHA-256 digest shapes, canonical ASCII calendar date, known native status, and nonblank registry version. |
| `envelope_finding_issues(envelope, finding) -> tuple[str, ...]` | Precise local agreement diagnostics against a finding; disagreement does not identify which side was edited. An unbound finding is reported. |
| `archive_envelope_issues(envelope, trusted_digest) -> tuple[str, ...]` | Compare all envelope bytes with an independently retained prior digest. Invalid trusted digests raise `ValueError`; no signature is implied. |

Pointer agreement, contract validation, and independently retained archive
digest comparison are separate checks. None verifies source facts or grants
permission. Store `canonical_report(finding)` beside the envelope.

## Oversight records

- `ReviewAuthorization(authorized_by, authority, rationale, recorded_on)` is a
  named escalation or remediation record. It requires nonblank text fields and
  an ISO date, and never releases a blocking finding.
- `ReviewFinding` is a frozen record with `engagement`, `classification`,
  `implicated_ids`, `finding`, `reviewed_on`, and optional `authorization`,
  `declared_scope`, `tier`, `ambiguous`, `reason_codes`, `missing_evidence`,
  `unresolved_evidence`, `stale_evidence`, `normalized_scope`,
  `registry_digest`, `evaluator_version`, `evaluator_id`, `intake_digest`, and
  `decision_trace`. Authorization is valid only on blocking findings (not
  `COMPLIANT` or `OUTSIDE_SCOPE`). Provenance bindings are all present or all
  absent; digests are SHA-256; a decision trace requires a bound finding. Its
  `blocks` property is true for every classification except `COMPLIANT` and
  `OUTSIDE_SCOPE`.
- `review_engagement(action, reviewed_on=None, lines=PERSONAL_RED_LINES,
  authorization=None) -> ReviewFinding` produces a written finding. The review
  date defaults to today and is validated as an ISO calendar date; the supplied
  registry is sorted canonically and evaluated at that date. The finding binds
  the registry digest, package evaluator version, evaluator id, and intake
  digest, and renders reason codes plus advisory undeclared-scope hints when
  the description mentions a line scope token that the declared scope omits.
- `replay_finding(finding, snapshot, lines=PERSONAL_RED_LINES) -> tuple[str,
  ...]` reports unavailable provenance or replay disagreement. It checks the
  finding is bound, the snapshot is present and matches `intake_digest`, the
  registry digest matches, and the evaluator identity matches this runtime,
  then reconstructs the action and reruns `review_engagement`. An empty tuple
  means no disagreement; local replay does not verify source facts.
- `transparency_report(findings, period=None) -> TransparencyReport`
  aggregates findings into total, classification counts, authorizations on
  blocking findings, and blocked count. `TransparencyReport(period, total,
  by_classification, authorizations, blocked)` validates non-negative counts
  and exposes `render() -> str`; `period` defaults to `as of <today>`.

## Restricted intake snapshots

| Name | Contract |
| --- | --- |
| `INTAKE_SCHEMA` | `red-line.intake/1.0`. |
| `EVALUATOR_ID` | `red_line.evaluate_action/2`. |
| `canonical_intake(action) -> str` | Deterministic JSON carrying schema version, description, sorted scope, tier, ambiguity flag, and the full context including evidence records. Archive under access controls, never inside a public envelope. |
| `intake_digest(snapshot) -> str` | SHA-256 of the canonical snapshot string. |
| `action_from_snapshot(snapshot) -> ProposedAction` | Parse a restricted snapshot and reject unsupported schemas, unknown fields, or noncanonical content before returning the reconstructed action. |

## Version

`__version__` is the package version string, equal to
`red_line.version.PROJECT_VERSION` and the static `[project].version` declared
in `pyproject.toml`. See [publication and citation](../publication.md) for the release
metadata contract and [README limitations](../../README.md#limitations-read-this)
for what findings and envelopes can claim.
