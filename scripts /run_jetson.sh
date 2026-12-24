#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG="${IMAGE_TAG:-sv-deploy-nano}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(dirname "${SCRIPT_DIR}")"

docker run -it --rm \
    --runtime nvidia \
    --network host \
    -v "${DEPLOY_DIR}:/workspace/deploy" \
    "${IMAGE_TAG}" \
    "$@"