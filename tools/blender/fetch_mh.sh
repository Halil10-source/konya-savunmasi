#!/bin/bash
# MakeHuman (MPFB2, CC0 varlıkları) verisinden karakter üretimi için gereken alt küme -> tex/mh
set -e
D=$(cd "$(dirname "$0")" && pwd)/tex/mh
SRC=${MPFB:-/home/user/makehumancommunity/mpfb2}
if [ ! -d "$SRC/src/mpfb/data" ]; then
  git clone --depth 1 https://github.com/makehumancommunity/mpfb2 "$SRC"
fi
S=$SRC/src/mpfb/data
mkdir -p "$D"
cp "$S/3dobjs/base.obj" "$D/"
cp "$S/rigs/standard/rig.game_engine.json" "$S/rigs/standard/weights.game_engine.json" "$D/"
mkdir -p "$D/targets"
cp -r "$S/targets/macrodetails" "$S/targets/stomach" "$S/targets/torso" "$S/targets/head" "$S/targets/neck" \
      "$S/targets/arms" "$S/targets/legs" "$S/targets/hip" "$S/targets/buttocks" "$S/targets/expression" "$D/targets/" 2>/dev/null || true
cp "$SRC/LICENSE.ASSETS.md" "$D/"
echo "ok $D"
