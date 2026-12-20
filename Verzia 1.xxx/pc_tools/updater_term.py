#!/usr/bin/env python3
# v0.06f / v0.06g: test client for the updater terminal (USB CDC). Needs pyserial (pip install pyserial).
#   updater_term.py /dev/ttyACM0 cmd "ls firmware Atlan & PECO"
#   updater_term.py /dev/ttyACM0 put local.bin "firmware Atlan & PECO/scope v1.01m0.bin"
#   updater_term.py /dev/ttyACM0 get "firmware Atlan & PECO/backup/data_001.cal" data_001.cal
#   updater_term.py /dev/ttyACM0 cmd "upload scope -y"      (v0.06g; also "cfg show")
import sys, time, zlib, serial

def read_line(s, timeout=10.0):
    end = time.time() + timeout
    buf = b""
    while time.time() < end:
        c = s.read(1)
        if not c:
            continue
        if c == b"\n":
            return buf.decode("latin-1").rstrip("\r")
        buf += c
    raise TimeoutError("no answer")

def read_until_end(s, show=True):
    ok = False
    while True:
        l = read_line(s, 300.0)     # v0.06g: upload and a question on the screen can take long
        if show and l:
            print(l)
        if l.startswith("#OK"):
            ok = True
        if l.startswith("#ERR"):
            ok = False
        if l == "#END":
            return ok

def read_exact(s, n):
    data = bytearray()
    while len(data) < n:
        d = s.read(n - len(data))
        if not d:
            raise TimeoutError("data stopped after %d of %d bytes" % (len(data), n))
        data += d
    return bytes(data)

def cmd(s, line):
    s.write((line + "\n").encode("latin-1"))
    return read_until_end(s)

def put(s, local, remote):
    data = open(local, "rb").read()
    crc = zlib.crc32(data) & 0xFFFFFFFF
    s.write(("put %s %d %08X\n" % (remote, len(data), crc)).encode("latin-1"))
    l = read_line(s)
    if not l.startswith("#READY"):
        print(l)
        return read_until_end(s)
    blk = int(l.split()[1])
    t0 = time.time()
    pos = 0
    while pos < len(data):
        s.write(data[pos:pos + blk])
        pos += min(blk, len(data) - pos)
        l = read_line(s)
        if not l.startswith("#ACK"):
            print(l)
            return read_until_end(s)
        if int(l.split()[1]) != pos:
            print("ACK mismatch:", l)
            return False
        sys.stdout.write("\r%d / %d" % (pos, len(data)))
    print("\n%.1f s" % (time.time() - t0))
    return read_until_end(s)

def get(s, remote, local):
    s.write(("get %s\n" % remote).encode("latin-1"))
    l = read_line(s)
    if not l.startswith("#GET"):
        print(l)
        return read_until_end(s)
    n = int(l.split()[1])
    data = read_exact(s, n)
    read_line(s)                      # new line after the data
    l = read_line(s)                  # #CRC xxxxxxxx
    ok = read_until_end(s, False)
    crc = zlib.crc32(data) & 0xFFFFFFFF
    good = ok and l.startswith("#CRC") and int(l.split()[1], 16) == crc
    if good:
        open(local, "wb").write(data)
    print("%s: %d bytes, crc %08X %s" % (local, n, crc, "OK" if good else "BAD (not saved)"))
    return good

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__ or "see the comment at the top")
        sys.exit(1)
    s = serial.Serial(sys.argv[1], 115200, timeout=0.2)
    s.reset_input_buffer()
    what = sys.argv[2]
    if what == "cmd":
        r = cmd(s, sys.argv[3])
    elif what == "put":
        r = put(s, sys.argv[3], sys.argv[4])
    elif what == "get":
        r = get(s, sys.argv[3], sys.argv[4])
    else:
        r = False
    sys.exit(0 if r else 2)
