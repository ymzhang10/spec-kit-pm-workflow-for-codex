# Migration and state authority

Migration is classification first. Inspect the current project without
modifying it, classify exactly one state, and preserve the authority already
chosen by the user. The router must not silently repair, migrate, or select an
authority when evidence conflicts.

| State | Detection | Allowed action | Prohibited action |
|---|---|---|---|
| fresh | no native or legacy markers | bootstrap pinned native assets | implicit Git initialization |
| native | complete `.specify` and `speckit-*` tree | resume first unfinished stage | overwrite user artifacts |
| legacy | only `specs/constitution.md` | continue legacy governance | silent conversion to native |
| partial | incomplete native markers | block and list conflicts | auto-fill or delete |
| mixed | native and legacy authorities coexist | block and ask for an explicit authority decision | choose automatically |
| unsupported | complete non-Codex integration | preserve and report | switch integration automatically |

For `partial`, `mixed`, and `unsupported`, report the observed markers and the
blocked action. Do not silently convert a legacy project, complete a partial
tree, or switch an unsupported integration. A user decision may authorize a
separate migration plan, but it does not authorize deleting prior artifacts.

The installer only updates global skill copies. It does not migrate project
content. Existing project-local `.specify`, `.agents`, and `specs/` content
remains under the project's own backup and review policy.

## Upgrading the pinned Spec Kit bundle

An upstream bundle upgrade is a reviewed release operation, not an in-place
edit. Explicitly select an upstream tag, create a clean temporary checkout,
and verify the official ref live, for example:

```bash
git ls-remote --tags https://github.com/github/spec-kit.git
```

Resolve annotated tags as well as their tag objects where applicable. Generate
a disposable pilot from the clean checkout and record all provenance in the
new manifest:

- `source_tag` and resolved `source_commit`;
- the tag object when applicable and the generated pilot commit;
- `license_sha256` for the preserved upstream LICENSE;
- every vendored file hash and file mode; and
- the aggregate `bundle_digest`.

Replace the vendored bundle only as a complete new versioned directory. Do not
edit files inside the prior version or combine files from two versions.
Preserve the upstream LICENSE and update `THIRD_PARTY_NOTICES.md` for the new
provenance.

Rerun every source, manifest, bootstrap, install, documentation, and
public-safety gate:

```bash
bash scripts/validate.sh
```

An upgrade never rewrites existing project-local `.specify` assets. A failed
or unavailable tag lookup, failed asset generation, or any file, mode, license,
or bundle hash mismatch blocks the release.
