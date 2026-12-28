#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Correct Lenovo's camera HAL, front flash and HAL3: fix-camera.py <camera.msm8953.so>

Flash

Lenovo replaced the body of QCameraParameters::setFlash(const char *) by the log "Invalid flash value,tab5_m10 not support
flash" and an error, for every camera: the mode chosen in the camera app was lost. This writes the code of Qualcomm
again, in the same place: look up the mode, keep it in mFlashValue, record the parameter. updateFlash() then sends it.
The compiler knew that the old body used no argument, so its three callers do not pass any. The one that follows the app
gets them. The two others lose the call: initDefaultParameters(), where the constructor already chose "off", and
updateFlashMode(), a tuning tool, which goes on to its error message as before.

HAL3
QCamera2Factory reads persist.camera.HAL3.enabled, then ignores it: Lenovo compiled "version 1.0" for every camera. The
rest of Qualcomm's HAL3 is there: cameraDeviceOpen() has its branch, getCamInfo() announces the version 3.4. Android 15
no longer has HAL1 and refused both cameras. This writes the version 3.0 in the table, which selects that branch."""
import hashlib
import sys

STOCK = '075c4007924b80a4b3e136fe8d6f06b6dd0962ad82e8e2d937cc29c06de73835'
FIXED = '43e437c594de78b8b101afe994bc9a26c4f954073017b2feac069777159a8b36'
# Offset in the file, old bytes, new bytes (Thumb-2)
CHANGES = [
    # setFlash(const char *): addresses are 0x1000 above the offsets
    (0xa3944, '0b4878440068006a78b180b582b00948094a012141f6f64378447a440090012019f04cfe02b0bde880406ff01500'
              '7047e6f00300c35f0300',
              'b0b505460c46'              # push {r4, r5, r7, lr}; mov r5, r0; mov r4, r1
              '0a48784404212246fcf783fa'  # r0 = lookupAttr(FLASH_MODES_MAP, 4, r4)
              '811c09d0'                  # if (r0 == NAME_NOT_FOUND) goto bad
              'c5f8f002'                  # mFlashValue = r0
              '06497944096822462846fbf71cff'  # r0 = updateParamEntry(KEY_FLASH_MODE, r4), always NO_ERROR
              'b0bd'                      # return r0
              '6ff01500b0bd'              # bad: return BAD_VALUE
              '6ceb0300e8f40300'),        # distances to FLASH_MODES_MAP and to the pointer to KEY_FLASH_MODE
    # setFlash(const QCameraParameters &), after a change by the app: return setFlash(str)
    (0xa3932, '1ef005fb6ff0150070bd', '2846214600f005f870bd'),
    # initDefaultParameters(), updateFlashMode(): bl to nop
    (0xaaf88, '16f0daff', 'aff30080'),
    (0xacf06, '15f01bf8', 'aff30080'),
    # QCamera2Factory(): mov.w r1, #CAMERA_DEVICE_API_VERSION_1_0 (0x100) to 3_0 (0x300)
    (0x4b3f2, '4ff48071', '4ff44071'),
]


def main(path):
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    if hashlib.sha256(data).hexdigest() != STOCK:
        sys.exit(f'{path}: not the camera HAL of the stock ROM')
    for offset, old, new in CHANGES:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert len(new) == len(old) and data[offset:offset + len(old)] == old, hex(offset)
        data[offset:offset + len(new)] = new
    if hashlib.sha256(data).hexdigest() != FIXED:
        sys.exit(f'{path}: unexpected result')
    with open(path, 'wb') as f:
        f.write(data)
    print(f'{path}: front flash and HAL3 enabled')


if __name__ == '__main__':
    main(sys.argv[1])
