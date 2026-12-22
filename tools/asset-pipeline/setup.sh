#!/usr/bin/env bash
# Installs what the asset pipeline needs. For Debian or Ubuntu 24.04.
#   bash setup.sh            Python packages only: enough for textures and GLB
#   bash setup.sh blender    also Blender 4 (for .blend, .obj, .fbx, --reduce)
#   bash setup.sh engine     also what builds and runs the game off screen
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
packages=()
for part in "$@"; do
    case $part in
        # Blender of Ubuntu uses the system Python, which needs numpy for glTF.
        blender) packages+=(blender python3-numpy) ;;
        engine) packages+=(git make gcc g++ cmake autoconf libtool imagemagick
            webp wget libsdl2-dev libsdl2-net-dev libogg-dev libvorbis-dev
            libjpeg-dev libgl-dev libgl1-mesa-dri libglx-mesa0 xvfb xauth) ;;
        *) echo "unknown part: $part" >&2; exit 2 ;;
    esac
done
if ((${#packages[@]})); then
    root=(); ((EUID == 0)) || root=(sudo)
    "${root[@]}" apt-get update -q
    "${root[@]}" env DEBIAN_FRONTEND=noninteractive \
        apt-get install -y -q --no-install-recommends "${packages[@]}"
fi
python3 -m pip install -q -r "$here/requirements.txt"
