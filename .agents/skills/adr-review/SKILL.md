---
name: adr-review
description: >-
  Scan recent git commits for meaningful architectural changes and draft a
  human-reviewable Proposed ADR in docs/ (updating docs/README.md) only when an
  architectural decision occurred. Activate when the adr-commit-watcher hook
  flags unscanned commits or when the user asks to review commits for ADRs.
---

# ADR Commit Review Workflow

Use this skill to evaluate recent commits and decide whether a new Architecture
Decision Record (ADR) is warranted.

## Steps

1. **Run the commit scanner** to see unscanned commits and matched signals:

   ```bash
   python3 .agents/hooks/adr_commit_check.py --scan
   ```

2. **Inspect the actual diff** for the flagged commit(s):

   ```bash
   git log --stat -n 5
   git show <commit-sha>
   ```

3. **Apply the significance criteria** in [`AGENTS.md`](../../../AGENTS.md):
   - **Draft an ADR** only if the change alters deployment topology, container
     or runtime constraints, core tooling/CI, communication protocols, or
     module/system boundaries.
   - **Skip an ADR** for bug fixes, formatting, refactors, minor version bumps,
     or doc/test-only updates.

4. **If an ADR is warranted:**
   - Find the highest existing number in `docs/ADR-*.md` and increment by 1.
   - Create `docs/ADR-NNNN-short-kebab-title.md` following
     [`docs/template.md`](../../../docs/template.md).
   - Set `Status: Proposed` (never `Accepted` — humans approve ADRs in PR
     review).
   - Add the new entry to the index table in
     [`docs/README.md`](../../../docs/README.md).
   - Ensure the prose is concise, concrete, and links to affected files/commits.

5. **Mark the commit as reviewed** so the hook does not re-prompt on the same
   commit:

   ```bash
   python3 .agents/hooks/adr_commit_check.py --mark-reviewed
   ```

6. **Report to the human reviewer:**
   - If you created an ADR, share its path and highlight key trade-offs for
     human review.
   - If no ADR was needed, state briefly why the change did not cross the
     architectural threshold.
