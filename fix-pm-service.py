#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Let Lenovo's peripheral manager start on Android 15: fix-pm-service.py <pm-service>

Its main() keeps the Binder object "vendor.qcom.PeripheralManager" on the stack and takes a reference to it. Since Android
11, RefBase stops a program that does this when the object is in the same 4 KB page as the frame of
RefBase::incStrong(): "RefBase used with stack pointer argument". init then started the service again every 5 seconds.
The object is safe here: main() never returns while the service runs, so its frame lives as long as the process.

The check stays in libutils for every other program. Only this call goes through a few instructions, in the free space
after the code, that move the stack pointer one page down during the call."""
import hashlib
import struct
import sys

STOCK = 'db880e104db20852600052d43ce1201834625b1a089a3a182129f8c555433cb6'
FIXED = '41e89439c8723e25fb7f624aaecdd17e5957ad133aa341aebeafe6f82b274604'
CALL = 0x5870           # main(): bl RefBase::incStrong@plt
INC_STRONG = 0x3e38     # RefBase::incStrong@plt
CODE_END = 0x95f4       # end of the executable segment, in the file and in memory
STEP = 0x9600           # new code
SEGMENT = 64 + 2 * 56   # program header of the executable segment


def bl(at, to):
    return 0x94000000 | ((to - at) >> 2 & 0x3ffffff)


def main(path):
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    if hashlib.sha256(data).hexdigest() != STOCK:
        sys.exit(f'{path}: not the peripheral manager of the stock ROM')
    code = struct.pack('<6I',
                       0xa9bf7bfd,                  # stp x29, x30, [sp, #-16]!
                       0xd14007ff,                  # sub sp, sp, #4096
                       bl(STEP + 8, INC_STRONG),    # bl  RefBase::incStrong@plt
                       0x914007ff,                  # add sp, sp, #4096
                       0xa8c17bfd,                  # ldp x29, x30, [sp], #16
                       0xd65f03c0)                  # ret
    end = STEP + len(code)
    assert not any(data[CODE_END:end])
    assert struct.unpack_from('<I', data, CALL)[0] == bl(CALL, INC_STRONG)
    assert struct.unpack_from('<IIQQQQQ', data, SEGMENT) == (1, 5, 0, 0, 0, CODE_END, CODE_END)
    data[STEP:end] = code
    struct.pack_into('<I', data, CALL, bl(CALL, STEP))
    struct.pack_into('<QQ', data, SEGMENT + 32, end, end)
    if hashlib.sha256(data).hexdigest() != FIXED:
        sys.exit(f'{path}: unexpected result {hashlib.sha256(data).hexdigest()}')
    with open(path, 'wb') as f:
        f.write(data)
    print(f'{path}: starts on Android 15')


if __name__ == '__main__':
    main(sys.argv[1])
