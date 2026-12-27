#!/bin/sh
# Run from this repository root with a trusted checkout and initialized SDK.
set -eu
repo=$(realpath "$1")
revision=${2:-experiment/intra-family-glyph-fallback}
commit=$(git -C "$repo" rev-parse --verify "$revision^{commit}")
sdk=$(git -C "$repo" rev-parse "$commit:freeink-sdk")
test "$(git -C "$repo/freeink-sdk" rev-parse HEAD)" = "$sdk"
mkdir -p build
mkdir build/witch
git -C "$repo" archive "$commit" -o "$PWD/build/reader.tar"
tar -xf build/reader.tar -C build/witch
git -C "$repo/freeink-sdk" archive "$sdk" -o "$PWD/build/sdk.tar"
tar -xf build/sdk.tar -C build/witch/freeink-sdk
printf '%s\n%s\n' "$commit" "$sdk" > build/revisions
cp tools/reader.cpp build/witch/tools/intra-family/bench.cpp
if [ -n "${READER_DEPS:-}" ]; then
    set -- "-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST=$READER_DEPS/googletest-src" \
           "-DFETCHCONTENT_SOURCE_DIR_ARDUINOJSON=$READER_DEPS/arduinojson-src" \
           "-DFETCHCONTENT_SOURCE_DIR_SDFAT=$READER_DEPS/sdfat-src"
else
    set --
fi
cmake -S build/witch/test -B build/host -G Ninja -DHOST_TEST_OPT=-O3 "$@"
cmake --build build/host --target IntraFamilyBench -j4
