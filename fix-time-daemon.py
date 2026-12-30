#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Let Lenovo's time service accept its clients on every boot: fix-time-daemon.py <time_daemon>

It calls accept() with the address of a length that it never sets. The value left on the stack decides: when it is
negative, the kernel answers EINVAL, the length stays as it is, and every client of this boot is refused ("Unable to
accept connection:time_genoff"). The client is then stopped by SIGPIPE when it sends its request too late. This is how
qseecomd stopped while it served Widevine, which then fell back to L3.

The service never reads the address of the client, so accept() gets no address and no length, as accept(2) allows."""
import hashlib
import struct
import sys

STOCK = 'fb48afe3f86d8a66895c2a35ee5aa5e2887e6cb1cc3b2f392c2e9966e01d6c67'
FIXED = 'c00079d0b7d07c6be03f5bfbc5ab66834cba3b7f5fb17839f807572c5e4cbdf6'
ARGUMENTS = 0x4a98      # add x1, sp, #0x10 (address), then sub x2, x29, #0x48 (length), before bl accept@plt


def main(path):
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    if hashlib.sha256(data).hexdigest() != STOCK:
        sys.exit(f'{path}: not the time service of the stock ROM')
    assert struct.unpack_from('<2I', data, ARGUMENTS) == (0x910043e1, 0xd10123a2)
    struct.pack_into('<2I', data, ARGUMENTS,
                     0xaa1f03e1,    # mov x1, xzr
                     0xaa1f03e2)    # mov x2, xzr
    if hashlib.sha256(data).hexdigest() != FIXED:
        sys.exit(f'{path}: unexpected result {hashlib.sha256(data).hexdigest()}')
    with open(path, 'wb') as f:
        f.write(data)
    print(f'{path}: accepts its clients on every boot')


if __name__ == '__main__':
    main(sys.argv[1])
