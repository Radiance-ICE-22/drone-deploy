# ADR-0002: `uv` and `ruff` Development Environment & CI

- **Status:** Proposed
- **Date:** 2026-12-24
- **Deciders:** Maintainers (`Radiance-ICE-22/drone-deploy`)
- **Related:** PR #1 (`chore/dev-env-setup`)

## Context

As `drone-deploy` grows to include Python deployment packages (`sv_deploy`),
automation scripts, and future on-device build pipelines, contributors need a
fast, deterministic local development environment and automated code quality
checks on every pull request.

## Decision

Adopt `uv` with a committed [`uv.lock`](../uv.lock) and PEP 621
[`pyproject.toml`](../pyproject.toml) (`hatchling` build backend targeting
`sv_deploy`) for local Python development, and `ruff` as the single linter and
formatter (`E`, `W`, `F`, `I`, `B`, `UP`, `SIM`, `RUF` rules; line length `88`).
Enforce `ruff check` and `ruff format --check` in GitHub Actions via
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) using a dedicated
`lint` job that future on-device build jobs (e.g., via Tailscale) can depend on.

## Alternatives Considered

- **pip + requirements-dev.txt + flake8/black/isort:** Familiar, but slower,
  splits configuration across multiple tools, and lacks a built-in lockfile.
- **Poetry:** Full-featured, but heavier and slower in CI than `uv` + `ruff`.

## Consequences

### Positive
- Sub-second dependency resolution and linting locally and in GitHub Actions.
- Single source of truth for lint/format rules in `pyproject.toml`.
- CI installs only the `dev` group (`--only-group dev`) for linting, keeping
  checks fast without compiling runtime native dependencies.

### Negative / Trade-offs
- Runtime dependencies are currently listed in both `pyproject.toml` (for dev)
  and `requirements-deploy.txt` (for the L4T Docker build) until container
  builds are unified.

## References

- [`pyproject.toml`](../pyproject.toml)
- [`uv.lock`](../uv.lock)
- [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)
