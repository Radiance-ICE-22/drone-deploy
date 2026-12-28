# ADR-0003: Antigravity Harness for Commit-Driven ADR Governance

- **Status:** Proposed
- **Date:** 2026-12-24
- **Deciders:** Maintainers (`Radiance-ICE-22/drone-deploy`)
- **Related:** Branch `feat/add-agent-config-adr`

## Context

Architectural decisions often go undocumented when developers and coding agents
move quickly across containerization, CI/CD, and onboard deployment work.
Conversely, forcing an ADR on every commit creates noisy documentation that
humans stop reading. We need a lightweight, automated mechanism that inspects
commits and proposes human-reviewable ADRs **only** when a meaningful
architectural change occurs.

## Decision

Adopt the Antigravity customization harness in `.agents/` alongside root
[`AGENTS.md`](../AGENTS.md) rules and a `docs/` ADR directory indexed by
[`docs/README.md`](./README.md):

1. **Always-on policy ([`AGENTS.md`](../AGENTS.md))**: Defines human-reviewable
   ADR structure (`Status: Proposed` by default, never self-approved) and clear
   significance criteria.
2. **Lifecycle hooks ([`.agents/hooks.json`](../.agents/hooks.json))**: Wire
   `SessionStart` and `Stop` events to
   [`.agents/hooks/adr_commit_check.py`](../.agents/hooks/adr_commit_check.py).
   The script tracks the last reviewed commit SHA in `.git/adr-last-scanned`
   and runs a fast deterministic heuristic pre-filter (container/deployment
   files, dependency/build configs, CI workflows, new `sv_deploy/` modules, or
   large multi-file diffs). Trivial commits auto-clear with zero agent
   interruption; flagged commits prompt the agent to evaluate the diff.
3. **Review skill ([`.agents/skills/adr-review/SKILL.md`](../.agents/skills/adr-review/SKILL.md))**:
   Gives the agent a repeatable procedure to inspect flagged diffs, decide
   whether an ADR is truly warranted, draft a `Proposed` ADR if so, and record
   the commit as reviewed (`--mark-reviewed`).

## Alternatives Considered

- **GitHub Actions bot generating ADRs on push:** Adds CI token/model secret
  management overhead and runs asynchronously after code is already pushed,
  rather than during active development before PR review.
- **Blocking git `pre-commit` hook requiring an ADR file:** High friction and
  prone to false positives since deterministic scripts alone cannot judge
  architectural significance.
- **Unfiltered `PostToolUse` LLM check on every commit:** Noisy and wasteful on
  bug fixes, formatting commits, and small refactors.

## Consequences

### Positive
- Zero interruption on routine commits (deterministic pre-filter auto-clears
  non-architectural diffs).
- Two-stage filter (deterministic path/diff heuristics + LLM judgment via
  `adr-review` skill) keeps ADRs high-signal.
- All agent-drafted ADRs enter as `Proposed` so humans retain final approval
  authority in PR review.
- State lives in `.git/adr-last-scanned` (untracked), avoiding noisy state
  commits in git history.

### Negative / Trade-offs
- Commits made entirely outside Antigravity are scanned on the next
  `SessionStart` (or manually via `--scan`) unless a developer also invokes the
  scanner from a local git `post-commit` hook.
- Heuristic path patterns in `adr_commit_check.py` may need occasional tuning
  as the repository structure evolves.

## References

- [`AGENTS.md`](../AGENTS.md)
- [`.agents/hooks.json`](../.agents/hooks.json)
- [`.agents/hooks/adr_commit_check.py`](../.agents/hooks/adr_commit_check.py)
- [`.agents/skills/adr-review/SKILL.md`](../.agents/skills/adr-review/SKILL.md)
