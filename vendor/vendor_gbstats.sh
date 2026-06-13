#!/usr/bin/env bash
#
# Re-vendor GrowthBook's stats engine (packages/stats) into vendor/gbstats.
#
# Reproducible: pulls a pinned commit, copies the package, applies our cleanups,
# and rewrites the provenance note in the vendored README. Re-run with a newer
# commit to upgrade:
#
#     ./vendor/vendor_gbstats.sh                 # re-vendor the pinned SHA below
#     ./vendor/vendor_gbstats.sh <git-sha>       # vendor a different commit
#
# Cleanups applied (keep this list in sync with the code below):
#   - remove gbstats/gen_notebook.py  -> drops the heavy `nbformat` dependency
#     (nothing in the engine imports it; it is notebook-export only)
#   - drop the nbformat line from pyproject.toml dependencies
#   - remove packaging/dev cruft not needed for a vendored copy:
#     package.json, poetry.lock, dev-requirements.txt
#   - keep: gbstats/ (engine), tests/, requirements.txt, pyproject.toml,
#     LICENSE, README.md (annotated with source + SHA)

set -euo pipefail

REPO_URL="https://github.com/growthbook/growthbook.git"
SUBDIR="packages/stats"
# Pinned upstream commit. Bump this (or pass a SHA as $1) to re-vendor.
DEFAULT_SHA="73039b1b4adf3912921af5f87c50da790c9be965"
SHA="${1:-$DEFAULT_SHA}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$SCRIPT_DIR/gbstats"

workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

echo ">> cloning $REPO_URL @ $SHA (sparse: $SUBDIR)"
git clone --quiet --filter=blob:none --no-checkout "$REPO_URL" "$workdir/repo"
git -C "$workdir/repo" sparse-checkout set --no-cone "$SUBDIR"
git -C "$workdir/repo" checkout --quiet "$SHA"

resolved_sha="$(git -C "$workdir/repo" rev-parse HEAD)"
src="$workdir/repo/$SUBDIR"

echo ">> copying into $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"
cp -r "$src/." "$DEST/"

echo ">> applying cleanups"
# 1) drop notebook export -> removes the nbformat dependency
rm -f "$DEST/gbstats/gen_notebook.py"
# 2) drop the nbformat dependency line from pyproject
if [ -f "$DEST/pyproject.toml" ]; then
    sed -i.bak '/^nbformat[[:space:]]*=/d' "$DEST/pyproject.toml" && rm -f "$DEST/pyproject.toml.bak"
fi
# 3) remove packaging/dev cruft we do not need in a vendored copy
rm -f "$DEST/package.json" "$DEST/poetry.lock" "$DEST/dev-requirements.txt"

echo ">> writing provenance note into README"
note="$workdir/note.md"
cat > "$note" <<EOF
> **Vendored copy — do not edit in place.** GrowthBook's stats engine
> (\`$SUBDIR\`), copied into this repository as a self-contained third-party
> project by \`vendor/vendor_gbstats.sh\`.
>
> - Source: https://github.com/growthbook/growthbook/tree/$resolved_sha/$SUBDIR
> - Commit (SHA): \`$resolved_sha\`
> - Pulled: $(date -u +%Y-%m-%d)
> - License: MIT (see \`LICENSE\` in this directory)
> - Local cleanups: removed gen_notebook.py (drops nbformat), package.json,
>   poetry.lock, dev-requirements.txt. To upgrade, re-run the vendor script with
>   a newer SHA — never hand-edit here.

EOF
# README.md may already start with a prior note block; strip leading '> ' lines
# plus following blanks before re-prepending, so re-runs do not stack notes.
if [ -f "$DEST/README.md" ]; then
    awk 'BEGIN{skip=1} skip && (/^>/ || /^[[:space:]]*$/){next} {skip=0; print}' \
        "$DEST/README.md" > "$workdir/readme_body.md"
else
    : > "$workdir/readme_body.md"
fi
cat "$note" "$workdir/readme_body.md" > "$DEST/README.md"

echo ">> done. vendored $SUBDIR @ $resolved_sha into $DEST"
