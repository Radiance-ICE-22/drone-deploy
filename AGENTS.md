# Repository Agent Guidelines (`AGENTS.md`)

This repository contains the onboard deployment package (`sv_deploy`), container
definitions, and automation for `drone-deploy`. All agents working in this repo
must follow these guidelines.

## Development Workflow

- Use `uv` for Python environment management (`uv sync --locked`).
- Before committing Python changes, run:
  - `uv run ruff check .`
  - `uv run ruff format --check .`

## Architecture Decision Records (ADRs)

All significant architectural decisions are recorded as human-reviewable
Markdown documents in `docs/`, indexed in `docs/README.md`.

### Naming and Structure

- Store each ADR at `docs/ADR-NNNN-short-kebab-title.md` (zero-padded 4-digit
  sequence, e.g. `docs/ADR-0003-tailscale-on-device-build.md`).
- Follow the structure in `docs/template.md`:
  - Metadata header (`Status`, `Date`, `Deciders`, `Related`)
  - `Context` (problem statement and constraints)
  - `Decision` (what we chose and why)
  - `Alternatives Considered` (concrete options and why they were not chosen)
  - `Consequences` (positive outcomes, trade-offs, and follow-up risks)
  - `References` (links to files, commits, or PRs)
- Always update the index table in `docs/README.md` whenever an ADR is added or
  its status changes.

### Human-Reviewable Standards

- **Never self-approve:** Agent-authored ADRs must start with
  `Status: Proposed`. A human reviewer promotes an ADR to `Accepted` during PR
  review.
- **Keep it scannable:** Prefer concrete facts, short paragraphs, and bullet
  lists over boilerplate. Link directly to the relevant files and commits.
- **Immutable history:** Do not silently rewrite an `Accepted` ADR. To change a
  past decision, create a new ADR (`Supersedes: ADR-NNNN`) and update the old
  ADR's status to `Superseded by ADR-MMMM`.

### When to Create an ADR (Significance Criteria)

Create a new `Proposed` ADR **only** when a commit introduces a meaningful
architectural change, such as:

- Deployment topology, container base images, target hardware, or OS/runtime
  constraints (e.g., Jetson L4T images, Tailscale on-device build pipeline).
- Core tooling, package/dependency management, build systems, or CI/CD
  architecture.
- Communication protocols, telemetry links, or external system boundaries
  (e.g., MAVLink transport, networking/Tailscale auth).
- Package/module boundaries, process lifecycle, concurrency model, or
  persistent configuration/data formats.

**Do NOT** create an ADR for:

- Routine bug fixes that preserve existing architecture.
- Formatting, linting, comment, or minor documentation edits.
- Small internal refactors, renaming, or test-only updates.
- Patch/minor dependency version bumps without behavioral or architectural
  impact.

### Antigravity Harness Integration

This repository uses the Antigravity customization harness in `.agents/` to
scan commits automatically and gate ADR creation:

- **Lifecycle hooks (`.agents/hooks.json`)**:
  - `SessionStart` and `Stop` invoke `.agents/hooks/adr_commit_check.py` to
    scan commits since the last reviewed SHA (stored locally in
    `.git/adr-last-scanned`).
  - Trivial commits are auto-cleared without interrupting the workflow.
  - Commits matching architectural signals prompt the agent to run the
    `adr-review` skill before finishing.
- **Review skill (`.agents/skills/adr-review/SKILL.md`)**:
  - Guides the agent through inspecting commit diffs, deciding whether an ADR
    is truly warranted, drafting a `Proposed` ADR if needed, and marking
    commits reviewed via `python3 .agents/hooks/adr_commit_check.py --mark-reviewed`.
