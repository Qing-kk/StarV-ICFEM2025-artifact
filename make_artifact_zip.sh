#!/usr/bin/env bash
# Package the ICFEM 2025 artifact for Zenodo.
#
# Produces, in ./dist/:
#   StarV-ICFEM2025-artifact.zip        source code, benchmark models, scripts, docs sources, manual
#   StarV-ICFEM2025-artifact-docs.zip   pre-built HTML documentation (if docs/_build/html exists)
#   icfem_artifact_image.tar              the pre-built Docker image (copied, uploaded as a separate file)
#   README.md, manual.pdf, <paper>.pdf   copied so that they are readable on Zenodo
#                                          without downloading the archive
#
# Usage:  bash make_artifact_zip.sh [--full]
#   --full  also include the two large image datasets (VGG16 models and CIFAR-10, ~3 GB in
#           StarV/util/data/nets/vggnet16 and .../cifardata). No test, tutorial or ICFEM 2025
#           experiment needs them; all other network files are always included.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
NAME="$(basename "$ROOT")"
DIST="$ROOT/dist"
FULL=0
[ "${1:-}" = "--full" ] && FULL=1

mkdir -p "$DIST"
rm -f "$DIST/StarV-ICFEM2025-artifact.zip" "$DIST/StarV-ICFEM2025-artifact-docs.zip"

EXCLUDES=(
  "$NAME/.git/*" "$NAME/.git"
  "$NAME/*/__pycache__/*" "$NAME/*__pycache__*"
  "$NAME/*.egg-info/*" "$NAME/*.egg-info"
  "$NAME/dist/*"
  "$NAME/docs/_build/*"
  "$NAME/icfem_artifact_image.tar"
  "$NAME/gurobi.lic"
  "$NAME/*.py~" "$NAME/*~"
  "$NAME/artifacts/ICFEM2025_Massive_LS_ProbStarTL/results/*"
  "$NAME/artifacts/ICFEM2025_Massive_LS_ProbStarTL/*.png"
  "$NAME/artifacts/ICFEM2025_Massive_LS_ProbStarTL/*.tex"
)
[ $FULL -eq 0 ] && EXCLUDES+=("$NAME/StarV/util/data/nets/vggnet16/*" "$NAME/StarV/util/data/nets/cifardata/*")

echo "Creating $DIST/StarV-ICFEM2025-artifact.zip ..."
( cd "$ROOT/.." && zip -q -r "$DIST/StarV-ICFEM2025-artifact.zip" "$NAME" -x "${EXCLUDES[@]}" )

if [ -d "$ROOT/docs/_build/html" ]; then
  echo "Creating $DIST/StarV-ICFEM2025-artifact-docs.zip ..."
  ( cd "$ROOT/docs/_build" && zip -q -r "$DIST/StarV-ICFEM2025-artifact-docs.zip" html )
fi

for f in README.md manual.pdf Quantitative_Verification_for_Temporal_Properties_of_Massive_Linear_Systems.pdf; do
  [ -f "$ROOT/$f" ] && cp "$ROOT/$f" "$DIST/"
done
[ -f "$ROOT/icfem_artifact_image.tar" ] && cp "$ROOT/icfem_artifact_image.tar" "$DIST/"

echo "Done. Upload every file in $DIST as a separate file of the Zenodo record:"
ls -lh "$DIST"
