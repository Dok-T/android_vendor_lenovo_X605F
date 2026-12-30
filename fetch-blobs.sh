#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")"
command -v patchelf > /dev/null || { echo "patchelf is missing (apt install patchelf)" >&2; exit 1; }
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
# The front camera has a flash: the notification LED, that the kernel drives as the flash of a PMIC (leds-x605f-flash.c).
# The camera service asks the kernel for a flash only when the module names one. The rear camera has none.
config="$tmp/proprietary/vendor/etc/camera/camera_config.xml"
sed -i 's|^\([[:blank:]]*\)<Position>FRONT</Position>|\1<FlashName>pmic</FlashName>\n&|' "$config"
test "$(grep -c '<FlashName>pmic</FlashName>' "$config")" = "$(($(grep -c '<Position>FRONT</Position>' "$config") + 1))"
# Lenovo's camera HAL refuses every flash mode, and only offers HAL1, which Android 15 no longer has
python3 -I fix-camera.py "$tmp/proprietary/vendor/lib/hw/camera.msm8953.so"
# Peripheral manager: RefBase of Android 15 stops it, because it keeps its Binder object on the stack
python3 -I fix-pm-service.py "$tmp/proprietary/vendor/bin/pm-service"
# Time service: it calls accept() with a length that it never sets, so it refuses every client on some boots. Its
# client qseecomd then stopped while it served Widevine.
python3 -I fix-time-daemon.py "$tmp/proprietary/vendor/bin/time_daemon"
# Data port mapper: Android 15 has no strdup8to16() and strndup16to8() in libcutils. LineageOS keeps them in
# libcutils_shim (hardware/lineage/compat, in device.mk).
for lib in lib lib64; do
  patchelf --add-needed libcutils_shim.so "$tmp/proprietary/$lib/libdpmframework.so"
  patchelf --print-needed "$tmp/proprietary/$lib/libdpmframework.so" | grep -x libcutils_shim.so > /dev/null
done
# Launch boost: Lenovo also sets sched_spill_nr_run and sched_restrict_cluster_spill, of the scheduler of the 3.18
# kernel. The 4.19 has neither, so each launch wrote six errors. The rest of the boost stays.
boosts="$tmp/proprietary/vendor/etc/perf/perfboostsconfig.xml"
sed -i 's/, 0x40C2C000, 0x1, 0x40C34000, 0x0" /" /' "$boosts"
if grep -q -e 0x40C2C000 -e 0x40C34000 "$boosts"; then echo "The launch boost has changed" >&2; exit 1; fi
# Display: libsdmcore and hwcomposer.qcom are built from the LineageOS 22.2 sources, where a layer takes 3104 bytes.
# Lenovo's Android 9 libsdmextension was built for 2072 bytes: it reads empty layers and refuses every composition, even
# by the GPU alone (error 2, "Composition strategies exhausted"). Use the copy that LineageOS 22.2 ships with the same
# sources for the msm8937 and msm8953 family (Xiaomi mithorium-common), and its libscalar.
# Same story for libsdm-color, which reads the panel calibration of Lenovo (qdcm_calib_data_*.xml). The 22.2 sources give
# it the panel name at byte 744 and the feature versions at byte 1000 (field pixel_formats). Lenovo's library reads them
# at 737 and 996: it finds no calibration, gives no colour mode and refuses every colour matrix ("Apply PCC for
# SetTransform FAILED"), so the night light is drawn by the GPU.
muppets=e264bd19f6158e9882efa1d7afe28e34bfd8ee4d
while read -r sum name; do
  curl -fsSL --retry 3 -o "$tmp/proprietary/vendor/lib64/$name" \
    "https://raw.githubusercontent.com/TheMuppets/proprietary_vendor_xiaomi_mithorium-common/$muppets/proprietary/vendor/lib64/$name"
  echo "$sum  $tmp/proprietary/vendor/lib64/$name" | sha256sum -c --quiet
done <<'EOF'
c9fef375b7425dc619e4a107322401f58d7557f8504ef496e7e4f8ced76a8d66 libsdmextension.so
25137b1b2b2ce0c76f4641062b9805b2d9a340b617c23154c592542e7587f4ad libscalar.so
b46130a00b485e91f6a015a06015dfd88938384e018db4a5fafc9e94bfb724f8 libsdm-color.so
EOF
mv "$tmp/proprietary" .
echo "X605F vendor tree $tree"
