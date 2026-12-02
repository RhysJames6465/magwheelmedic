#!/bin/sh
# Points the social-preview URLs (og:url, og:image, twitter:image) at the origin that serves this copy of dist/.
# dist/ is committed with the production origin (DOMAIN in build.py); each STAGING host runs this after it pulls:
#   Vercel:  vercel.json buildCommand -> tools/vercel-build.sh
#   VPS:     the sync container, after each git reset
# Production on the client's domain needs no step (or: set-origin.sh https://www.magwheelmedic.com.au).
# Canonical and JSON-LD stay on the production domain on purpose; staging is noindex.
set -eu
ORIGIN="${1:?usage: set-origin.sh https://host [path/to/index.html]}"
FILE="${2:-dist/index.html}"
ORIGIN="${ORIGIN%/}"
case "$ORIGIN" in https://*) ;; *) echo "set-origin: origin must start with https://" >&2; exit 1;; esac
sed -i -E '/property="og:(url|image)"|name="twitter:image"/ s#content="https://[^/"]+/#content="'"$ORIGIN"'/#' "$FILE"
grep -E 'property="og:(url|image)"|name="twitter:image"' "$FILE"
