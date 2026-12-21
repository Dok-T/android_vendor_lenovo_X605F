#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")"
rev=dcbe10c605a06eaa5346814d20ddd342d5d6b172
tree=39e9cea8992d4e8056e912475dd0dafda233d707
if [[ -e proprietary || -L proprietary ]]; then
  echo "Refusing to overwrite an existing proprietary directory" >&2
  exit 1
fi
tmp=$(mktemp -d .fetch-X605F.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" fetch --no-tags --depth=1 https://github.com/AndroidBlobs/vendor_lenovo_X605F.git "$rev"
test "$(git -C "$tmp" rev-parse FETCH_HEAD:proprietary)" = "$tree"
git -C "$tmp" checkout -q FETCH_HEAD -- proprietary
test -s "$tmp/proprietary/vendor/lib64/hw/vulkan.msm8953.so" || test -s "$tmp/proprietary/vendor/lib64/libadsprpc.so"
# Fixup, as LineageOS extract-utils blob fixups do: some stock XML declare version 2.0, which the
# build's xmllint check refuses ("Unsupported version '2.0'"). The content is XML 1.0.
grep -rlZ --include='*.xml' '<?xml version="2.0"' "$tmp/proprietary" | xargs -0 -r sed -i 's/<?xml version="2.0"/<?xml version="1.0"/'
mv "$tmp/proprietary" .
echo "X605F vendor tree $tree"
