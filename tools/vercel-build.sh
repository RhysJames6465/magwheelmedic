#!/bin/sh
# Vercel build step (no compile; dist/ is committed). Production deployments get the project's production
# domain (magwheelmedic.vercel.app today; a custom domain automatically once one is added in Vercel).
set -eu
if [ "${VERCEL_ENV:-}" = "production" ]; then HOST="${VERCEL_PROJECT_PRODUCTION_URL:-magwheelmedic.vercel.app}"
else HOST="${VERCEL_BRANCH_URL:-${VERCEL_URL:-magwheelmedic.vercel.app}}"; fi
sh tools/set-origin.sh "https://$HOST" dist/index.html
