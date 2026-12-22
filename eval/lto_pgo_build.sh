#!/bin/sh
#
# Build the four binaries the LTO/PGO A/B compares, plus a byte-identical
# copy of the plain build as the noise control:
#
#   sh eval/lto_pgo_build.sh OUTDIR [g++|clang++]
#   python3 eval/lto_pgo_ab.py OUTDIR 30
#
# plain   the Makefile's own optimisation flags, no LTO, no PGO
# plain2  a copy of plain: whatever it reads is measurement noise
# lto     + link-time optimisation (-flto=auto under g++, -flto=thin
#         under clang)
# pgo     + profile-guided optimisation, trained by the workload below
# ltopgo  both
#
# Each module is compiled to its own object at a FIXED path. That matters for
# g++: its .gcda profile files are named after the object, so building the
# instrumented and the optimised binary in one `g++ src/*.cc -o NAME` each
# names the profiles after two different binaries, the optimised build finds
# none, and -Wno-missing-profile hides that it ran unprofiled. Clang needs
# libclang-rt-<ver>-dev for -fprofile-instr-generate.
#
# The training workload covers the same code paths as tests/bench.sh plus the
# recommended -K recipe, on DIFFERENT text and keys (German prose, wheels
# 241, rings AAC), so the profile is not fitted to the benchmark inputs.
#
# Warnings are off (-w): this builds measurement binaries, not the product,
# and the Makefile's warning set is checked by `make` and CI.

# Flag strings are split into words on purpose ($F, $2, $X, $(use ...)).
# shellcheck disable=SC2086,SC2046

set -eu

OUT=${1:?usage: lto_pgo_build.sh OUTDIR [g++|clang++]}
CXX=${2:-g++}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
cd "$ROOT"

F="-std=c++17 -O3 -pthread -ffp-contract=off -w"

build() # name extra-flags output
{
  _d="$OUT/obj-$1"
  rm -rf "$_d"
  mkdir -p "$_d"
  for _f in src/*.cc
  do
    "$CXX" $F $2 -c "$_f" -o "$_d/$(basename "$_f" .cc).o"
  done
  "$CXX" $F $2 "$_d"/*.o -o "$3"
}

train() # binary
{
  _b=$1
  _pt=$(head -c 600 eval/corpus-german-prose.txt | tr -cd 'A-Za-z' \
        | tr '[:lower:]' '[:upper:]' | head -c 300)
  enc() { printf '%s' "$1" | "$_b" -i -u B -w 241 -r AAC -g QEV -s "$2" \
          2>/dev/null; }
  _p80=$(printf '%s' "$_pt" | cut -c1-80)
  _p120=$(printf '%s' "$_pt" | cut -c1-120)
  _crib=$(printf '%s' "$_pt" | cut -c21-32)
  _c0=$(enc "$_p80" "")
  _c10=$(enc "$_p120" "AQ BW CE DR FT GZ HU IJ KO LP")
  _k="-u B -w 241 -r AAC -g Q.."
  printf '%s' "$_c0" | "$_b" -q -u B -w ... -g ... -x 3 -l german \
    >/dev/null 2>&1
  printf '%s' "$_c0" | "$_b" -i -u B -w ... -g ... -x 3 >/dev/null 2>&1
  printf '%s' "$_c10" | "$_b" -q -c $_k -l german >/dev/null 2>&1
  printf '%s' "$_c10" | "$_b" -f -c $_k -l german >/dev/null 2>&1
  printf '%s' "$_c10" | "$_b" -c -S k4f10 -K --polish -f -l german $_k -R 3 \
    >/dev/null 2>&1
  printf '%s' "$_c0" | "$_b" -q -u B -w ... -g ... -x 4 -r AAC -l german \
    --crib "$_crib" --crib-at 21 >/dev/null 2>&1
}

case "$CXX" in
  *clang*)
    LTO="-flto=thin"
    gen() { echo "-fprofile-instr-generate=$OUT/raw-$1/%m.profraw"; }
    use()
    {
      llvm-profdata merge -o "$OUT/$1.profdata" "$OUT/raw-$1"/*.profraw
      echo "-fprofile-instr-use=$OUT/$1.profdata"
    }
    ;;
  *)
    LTO="-flto=auto"
    gen() { echo "-fprofile-generate -fprofile-update=atomic"; }
    use() { echo "-fprofile-use -fprofile-partial-training"; }
    ;;
esac

build plain "" "$OUT/plain"
cp "$OUT/plain" "$OUT/plain2"
build lto "$LTO" "$OUT/lto"
for v in pgo ltopgo
do
  X=""
  if [ "$v" = ltopgo ]
  then
    X=$LTO
  fi
  rm -rf "$OUT/raw-$v"
  build "$v" "$X $(gen "$v")" "$OUT/$v-gen"
  train "$OUT/$v-gen"
  # g++ reads the .gcda files left beside the objects, so the optimised
  # build must reuse the same object directory without clearing it first.
  if [ "$CXX" = "${CXX#*clang}" ]
  then
    _d="$OUT/obj-$v"
    for _f in src/*.cc
    do
      "$CXX" $F $X $(use "$v") -c "$_f" -o "$_d/$(basename "$_f" .cc).o"
    done
    "$CXX" $F $X $(use "$v") "$_d"/*.o -o "$OUT/$v"
  else
    build "$v" "$X $(use "$v")" "$OUT/$v"
  fi
done
echo "built plain plain2 lto pgo ltopgo in $OUT"
