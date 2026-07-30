#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: ./scripts/push-images.sh <dockerhub-username> [tag]"
  exit 1
fi

USER_NAME="$1"
TAG="${2:-latest}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BACKEND_IMAGE="$USER_NAME/education-leads-backend:$TAG"
FRONTEND_IMAGE="$USER_NAME/education-leads-frontend:$TAG"

echo "Building backend image: $BACKEND_IMAGE"
docker build -t "$BACKEND_IMAGE" ./backend

echo "Building frontend image: $FRONTEND_IMAGE"
docker build -t "$FRONTEND_IMAGE" ./frontend

echo "Pushing backend image"
docker push "$BACKEND_IMAGE"

echo "Pushing frontend image"
docker push "$FRONTEND_IMAGE"

echo "Done."
echo "Set these on target machine:"
echo "  DOCKERHUB_USERNAME=$USER_NAME"
echo "  IMAGE_TAG=$TAG"
