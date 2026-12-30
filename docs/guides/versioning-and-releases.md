# Versioning and releases

The unreleased development version is `2026.12.30`. Use a zero-padded
`YYYY.MM.DD` in [version.py](../../src/red_line/version.py), the source
of truth. Keep the package export, `pyproject.toml`, local `uv.lock` entry,
public skill descriptor, [planned changelog heading](../../CHANGELOG.md),
citation, CodeMeta, Zenodo metadata and [manuscript](../manuscript/config.yaml)
aligned. Record the same version in the abstract, README, beacon introduction
and [proposal notes](../PROPOSED_RED_LINES.md).

A version labels the evaluator that produced a finding. Use its original
version to replay the finding. Keep earlier decisions, registry digests
and canary dates intact. The [November 9 record](../releases/v0.5.2.md)
describes 0.5.2. Its tag and [earlier archives](../publication.md) retain
their identities.

For an unreleased draft, set `publication.release_status` to `unreleased`.
Use `paper.date` and `dateModified` for the draft date. Omit `date-released`,
`datePublished` and any current DOI. For an authorized release, record
`released` and the confirmed date in both publication records. Regenerate
derived documentation, run the [checks](../verification.md), and add release
notes under `docs/releases/`. Tag only with maintainer authorization.
Never move or delete tags or minted DOIs.
