# Lenovo TB-X605F · LineageOS 22.2 vendor

Place this tree at `vendor/lenovo/X605F` and run `bash fetch-blobs.sh` once from this directory. The script checks the Git tree ID before installing files. It refuses to overwrite an existing extraction.

The makefiles come from [AndroidBlobs](https://github.com/AndroidBlobs/vendor_lenovo_X605F/tree/dcbe10c605a06eaa5346814d20ddd342d5d6b172) for tab5_m10_row_wifi, Android 9 PKQ1.190319.001. The exact S210097 firmware match has not been established. Proprietary binaries are excluded from this repository and CI artifacts. The nine CNE HIDL libraries shipped in both /system/lib64 and /vendor/lib64 are byte-identical in this dump. Their vendor modules use a `_vendor` suffix with `LOCAL_MODULE_STEM`, so both copies keep their stock file names. Use only with rights to the firmware. For a local dump use the companion device tree's extract-files.sh in a LineageOS 22.2 workspace instead.

LineageOS 22.2 is Android 15. The proprietary files stay the Android 9 ones, from the same dump. `Android.mk` turns the `<uses-library>` check off for the Lenovo apps (`LOCAL_ENFORCE_USES_LIBRARIES`): they are not compiled in advance, and their libraries are not known to the build.

`fetch-blobs.sh` also gives the front camera its flash back: name in `camera_config.xml`, and `fix-camera.py` for the camera HAL. The same script turns on HAL3, that Lenovo had switched off in the code: Android 15 no longer has HAL1.

For Android 15, it also changes these files, and needs `patchelf`:

- `pm-service`: `fix-pm-service.py` lets it start, although it keeps its Binder object on the stack.
- `libdpmframework.so`: it loads `libcutils_shim` of LineageOS, which has the two functions that `libcutils` lost.
- `libsdmextension.so`, `libscalar.so` and `libsdm-color.so` (64-bit): the copies of
  [TheMuppets, mithorium-common](https://github.com/TheMuppets/proprietary_vendor_xiaomi_mithorium-common/tree/e264bd19f6158e9882efa1d7afe28e34bfd8ee4d),
  made for the display sources of LineageOS 22.2. The copies of Lenovo refuse every image there, and every colour matrix.
  The calibration of the panels stays the one of Lenovo. The display module of
  Lenovo (`hwcomposer.msm8953.so`) and the 32-bit extension are not installed.

`fix-time-daemon.py` corrects a fault of the time service that exists on every Android version: on some boots it refused all its clients, and one of them, `qseecomd`, could stop.

The validation job checks the downloaded files against the copy rules used by the build. After it passes, the `latest-<branch>` prerelease is updated, as LibreHU publishes its trees: makefiles snapshot, list of copied files and checksums, without any proprietary file. No ROM is installed here.

The original copy rule for `bin/iwpriv` has no corresponding blob. The companion device tree adds a source-built iwpriv for the init scripts. Do not copy a second binary over it.
