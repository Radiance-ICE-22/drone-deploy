# Architecture Decision Records (ADRs)

This directory contains the Architecture Decision Records (ADRs) for
`drone-deploy`. ADRs capture **why** key technical and architectural choices
were made, what alternatives were weighed, and what trade-offs we accept.

## Index

| ID | Title | Status | Date | Summary |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](./ADR-0001-jetson-containerized-deployment.md) | Containerized Jetson Deployment via L4T PyTorch | Proposed | 2026-12-24 | Package onboard drone runtime in an NVIDIA L4T PyTorch Docker container with host networking and a wrapper run script. |
| [ADR-0002](./ADR-0002-uv-ruff-dev-environment-and-ci.md) | `uv` and `ruff` Development Environment & CI | Proposed | 2026-12-24 | Standardize local Python development and GitHub Actions linting/formatting on `uv` and `ruff`. |
| [ADR-0003](./ADR-0003-antigravity-adr-harness.md) | Antigravity Harness for Commit-Driven ADR Governance | Proposed | 2026-12-24 | Use Antigravity `SessionStart`/`Stop` hooks and the `adr-review` skill to scan commits and propose ADRs only for meaningful architectural changes. |

## Status Lifecycle

- **Proposed**: Drafted (by a human or agent) and awaiting human review in a PR.
- **Accepted**: Reviewed and approved by maintainers as the active decision.
- **Deprecated**: No longer recommended, though not directly replaced.
- **Superseded**: Replaced by a newer ADR (linked in the status field).

## Adding or Reviewing an ADR

1. Copy [`template.md`](./template.md) to `docs/ADR-NNNN-short-kebab-title.md`.
2. Fill in the Context, Decision, Alternatives Considered, and Consequences.
3. Set `Status: Proposed` and add a row to the index table above.
4. Open a pull request for human review; maintainers update `Status` to
   `Accepted` upon approval.

See [`../AGENTS.md`](../AGENTS.md) for the architectural significance criteria
and automated Antigravity commit-scanning harness.
