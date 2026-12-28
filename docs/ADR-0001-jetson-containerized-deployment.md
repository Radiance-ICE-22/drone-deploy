# ADR-0001: Containerized Jetson Deployment via L4T PyTorch

- **Status:** Proposed
- **Date:** 2026-12-24
- **Deciders:** Maintainers (`Radiance-ICE-22/drone-deploy`)
- **Related:** Commit `eae061a` (`init-container`)

## Context

`drone-deploy` targets NVIDIA Jetson onboard hardware where CUDA, PyTorch, and
system library versions are tightly coupled to the host JetPack / L4T release.
Installing Python and native dependencies directly on the Jetson host makes
environments fragile and hard to reproduce across devices.

## Decision

Package the onboard deployment runtime in a Docker image defined by
[`Dockerfile.jetson`](../Dockerfile.jetson) based on
`nvcr.io/nvidia/l4t-pytorch:r32.7.1-pth1.10-py3` (configurable via `BASE_IMAGE`
build arg), installing minimal system dependencies (`libxml2-dev`,
`libxslt1-dev`) and runtime Python packages from
[`requirements-deploy.txt`](../requirements-deploy.txt) (`pyyaml`, `pymavlink`).
Launch containers on the device with `--runtime nvidia` and `--network host`
via the Jetson helper script.

## Alternatives Considered

- **Bare-metal Python virtualenv on Jetson:** Avoids Docker overhead, but
  breaks reproducibility across JetPack upgrades and risks system package drift.
- **Generic ARM64 Python base image:** Smaller base image, but loses prebuilt
  NVIDIA L4T CUDA/PyTorch integration.

## Consequences

### Positive
- Reproducible onboard runtime aligned with NVIDIA L4T GPU acceleration.
- `--network host` simplifies MAVLink / local telemetry networking without
  manual port forwarding.
- `BASE_IMAGE` build arg allows migrating to newer JetPack/L4T images later.

### Negative / Trade-offs
- `r32.7.1-pth1.10-py3` pins an older Ubuntu/Python stack inside the Jetson
  container compared to modern development machines.
- Requires NVIDIA Container Runtime on the target Jetson device.

## References

- [`Dockerfile.jetson`](../Dockerfile.jetson)
- [`requirements-deploy.txt`](../requirements-deploy.txt)
