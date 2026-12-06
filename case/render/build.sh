#!/bin/sh
# Render case V3 to case/render/out/. Needs the case .venv (build123d) and, once:
#   uv venv --python 3.11 case/render/.venv && VIRTUAL_ENV=case/render/.venv uv pip install bpy==5.0.1
set -e
cd "$(dirname "$0")/../.."
.venv/bin/python -m case.render.export_meshes case/render/out/mesh
case/render/.venv/bin/python case/render/render.py case/render/out/mesh case/render/out "$@"
