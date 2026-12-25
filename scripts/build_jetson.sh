#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG="${IMAGE_TAG:-sv-deploy-nano}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(dirname "${SCRIPT_DIR}")"

BUILD_ARGS=()
if [[ -n "${BASE_IMAGE:-}" ]]; then
    BUILD_ARGS+=(--build-arg "BASE_IMAGE=${BASE_IMAGE}")
fi

docker build \
    -f "${DEPLOY_DIR}/Dockerfile.jetson" \
    -t "${IMAGE_TAG}" \
    ${BUILD_ARGS[@]+"${BUILD_ARGS[@]}"} \
    "$@" \
    "${DEPLOY_DIR}"
