#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
out=$(realpath -m -- "${1:-dist}")
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bundle="$work/bloodium-linux-x86_64"
mkdir -p "$bundle/bin"
export BLOOD_JOBS="${BLOOD_JOBS:-2}"
export BLOOD_DB="${BLOOD_DB:-$work/db}"
blood --version | grep -F 'blood 0.0.28 '
blood check --offline
blood test --offline
for target in headless renderer session_renderer broker network embed_demo extension_inspect extension_lab extension_registry_lab extension_profile_lab sandbox_probe; do
    bin=${target//_/-}
    blood build --offline --release "app.$target.main" -o "$bundle/bin/bloodium-$bin"
done
export EMBED_DEMO="$bundle/bin/bloodium-embed-demo" BIN="$bundle/bin/bloodium-headless" RENDERER="$bundle/bin/bloodium-renderer" SESSION_RENDERER="$bundle/bin/bloodium-session-renderer" BROKER="$bundle/bin/bloodium-broker" NETWORK="$bundle/bin/bloodium-network" INSPECTOR="$bundle/bin/bloodium-extension-inspect" EXTENSION_LAB="$bundle/bin/bloodium-extension-lab" REGISTRY_LAB="$bundle/bin/bloodium-extension-registry-lab" PROFILE_LAB="$bundle/bin/bloodium-extension-profile-lab" SANDBOX_PROBE="$bundle/bin/bloodium-sandbox-probe"
python3 -B tests/reference_bundle_test.py
for suite in integration ipc_integration sandbox_integration raster_integration object_fit_reference grid_percentage_reference grid_named_areas_reference session_integration dom_event_phases_reference embed_integration embed_multi_integration embed_pending_integration embed_input_integration embed_interleaved_integration embed_fleet_integration embed_suspend_integration embed_snapshot_integration embed_budget_integration embed_guarded_integration embed_disposal_integration embed_notice_integration link_integration viewport_integration scroll_patch_integration network_integration public_web_integration extensions_integration extension_realm_integration extension_registry_integration extension_profile_integration; do
    python3 "tests/$suite.py"
done
cp -a examples "$bundle/examples"
cp docs/RELEASES.md "$bundle/RELEASES.md"
cp -a docs/licenses "$bundle/licenses"
git rev-parse HEAD > "$bundle/SOURCE_COMMIT"
archive=bloodium-linux-x86_64.tar.gz
tar -C "$work" -czf "$out/$archive" bloodium-linux-x86_64
(cd "$out" && sha256sum "$archive" > "$archive.sha256")
