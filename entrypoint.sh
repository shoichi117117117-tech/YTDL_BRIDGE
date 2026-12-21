#!/bin/bash
# Entrypoint for ytdl-bridge container
# Injects AcoustID API key into beets config before starting gunicorn

set -e

# Create beets config directory under /data (writable)
mkdir -p /data/beets

# Copy the template config to /data (avoid mutating host-mounted /config/beets)
cp -n /config/beets/config.yaml /data/beets/config.yaml 2>/dev/null || true

# Inject AcoustID API key (replaces placeholder in config.yaml)
if [ -n "$ACOUSTID_API_KEY" ]; then
    sed -i "s/ACOUSTID_API_KEY_PLACEHOLDER/${ACOUSTID_API_KEY}/" /data/beets/config.yaml
    echo "✓ AcoustID API key injected into beets config"
else
    echo "⚠️  WARNING: ACOUSTID_API_KEY not set - beets fingerprinting will fail" >&2
fi

# Set BEETSDIR to point to our writable config
export BEETSDIR=/data/beets

# Start gunicorn
exec gunicorn --workers 1 --threads 4 --bind 0.0.0.0:5000 ytdl_bridge.app:app
