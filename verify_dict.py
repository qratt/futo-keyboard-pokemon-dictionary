#!/usr/bin/env python3
"""Independent reader/validator for FUTO Keyboard binary dictionaries (AOSP v202).

Re-implements the file layout documented in the FUTO repo's
java/src/org/futo/inputmethod/latin/makedict/FormatSpec.java from scratch --
shares no code with the Java encoder -- and walks the Patricia trie, printing
every unigram word with its probability.

Usage: verify_dict.py <file.dict>
Exit 0 on success, non-zero on any structural problem.
"""
import sys

MAGIC = 0x9BC13AFE
VERSION_202 = 202

FLAG_CHILDREN_MASK = 0xC0
FLAG_CHILDREN_1BYTE = 0x40
FLAG_CHILDREN_2BYTE = 0x80
FLAG_CHILDREN_3BYTE = 0xC0
FLAG_HAS_MULTIPLE_CHARS = 0x20
FLAG_IS_TERMINAL = 0x10
FLAG_HAS_SHORTCUT_TARGETS = 0x08
FLAG_HAS_BIGRAMS = 0x04
FLAG_IS_NOT_A_WORD = 0x02
FLAG_IS_POSSIBLY_OFFENSIVE = 0x01

PTNODE_CHARACTERS_TERMINATOR = 0x1F
MIN_ONE_BYTE_CHAR = 0x20
MAX_ONE_BYTE_CHAR = 0xFF
MAX_PTNODES_ONE_BYTE = 0x7F


class Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0

    def byte(self) -> int:
        if self.pos >= len(self.data):
            raise EOFError(f"out of data at {self.pos}")
        b = self.data[self.pos]
        self.pos += 1
        return b

    def uint(self, n: int) -> int:
        v = 0
        for _ in range(n):
            v = (v << 8) | self.byte()
        return v


def read_char(r: Reader) -> int:
    """AOSP char format: byte in [0x20,0xFF] = latin-1 char; 0x1F = string
    terminator; 0x00..0x1E starts a 3-byte char (0x00 + 2 bytes, big-endian,
    low 16 bits of the code point)."""
    b = r.byte()
    if b == PTNODE_CHARACTERS_TERMINATOR:
        return -1
    if MIN_ONE_BYTE_CHAR <= b <= MAX_ONE_BYTE_CHAR:
        return b
    hi = r.byte()
    lo = r.byte()
    return (b << 16) | (hi << 8) | lo


def read_string(r: Reader) -> str:
    cps = []
    while True:
        cp = read_char(r)
        if cp == -1:
            break
        cps.append(cp)
    return "".join(chr(cp) for cp in cps)


def read_ptnode_count(r: Reader) -> int:
    msb = r.byte()
    if msb <= MAX_PTNODES_ONE_BYTE:
        return msb
    return ((msb & 0x7F) << 8) | r.byte()


def children_address_size(flags: int) -> int:
    t = flags & FLAG_CHILDREN_MASK
    if t == FLAG_CHILDREN_1BYTE:
        return 1
    if t == FLAG_CHILDREN_2BYTE:
        return 2
    if t == FLAG_CHILDREN_3BYTE:
        return 3
    return 0


def main() -> int:
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print("Usage: verify_dict.py <file.dict> [--dump]", file=sys.stderr)
        return 2
    with open(sys.argv[1], "rb") as f:
        data = f.read()
    r = Reader(data)
    magic = r.uint(4)
    if magic != MAGIC:
        print(f"FAIL: bad magic 0x{magic:08x}", file=sys.stderr)
        return 1
    version = r.uint(2)
    r.uint(2)  # option flags (unused)
    header_size = r.uint(4)
    print(f"magic OK, version={version}, headerSize={header_size}, "
          f"fileSize={len(data)}")
    if version != VERSION_202:
        print(f"WARN: unexpected version {version}", file=sys.stderr)

    # Header attributes: encoded key/value string pairs until header_size.
    attrs: dict[str, str] = {}
    while r.pos < header_size:
        key = read_string(r)
        val = read_string(r)
        if not key:
            break
        attrs[key] = val
    print("attributes:", attrs)

    words: list[tuple[str, int, bool, bool]] = []
    stack: list[tuple[int, str]] = [(header_size, "")]  # (node-array pos, prefix)
    seen_arrays: set[int] = set()
    while stack:
        pos, prefix = stack.pop()
        if pos in seen_arrays:
            continue
        seen_arrays.add(pos)
        r.pos = pos
        count = read_ptnode_count(r)
        for _ in range(count):
            node_start = r.pos
            flags = r.byte()
            is_terminal = bool(flags & FLAG_IS_TERMINAL)
            # characters
            chars: list[int] = []
            if flags & FLAG_HAS_MULTIPLE_CHARS:
                while True:
                    cp = read_char(r)
                    if cp == -1:
                        break
                    chars.append(cp)
            else:
                cp = read_char(r)
                if cp != -1:
                    chars.append(cp)
            word = prefix + "".join(chr(cp) for cp in chars)
            freq = r.byte() if is_terminal else None
            addr_size = children_address_size(flags)
            addr_field_pos = r.pos
            child_rel = r.uint(addr_size) if addr_size else 0
            if is_terminal and (flags & FLAG_HAS_BIGRAMS):
                raise ValueError(f"unexpected bigrams at node {node_start}")
            if is_terminal and (flags & FLAG_HAS_SHORTCUT_TARGETS):
                raise ValueError(f"unexpected shortcuts at node {node_start}")
            if is_terminal:
                words.append((word, freq,
                              bool(flags & FLAG_IS_NOT_A_WORD),
                              bool(flags & FLAG_IS_POSSIBLY_OFFENSIVE)))
            if addr_size:
                # children address is relative to the position of the address
                # field itself (BinaryDictEncoderUtils.getChildrenPosition)
                child_abs = addr_field_pos + child_rel
                stack.append((child_abs, word))
    covered = 0
    # every byte of the body must belong to exactly one node array
    for pos in seen_arrays:
        covered += 1
    # re-walk each array to compute its exact extent and confirm full coverage
    extents: list[tuple[int, int]] = []
    for pos in sorted(seen_arrays):
        r.pos = pos
        cnt = read_ptnode_count(r)
        start = pos
        for _ in range(cnt):
            flags = r.byte()
            if flags & FLAG_HAS_MULTIPLE_CHARS:
                while read_char(r) != -1:
                    pass
            else:
                read_char(r)
            if flags & FLAG_IS_TERMINAL:
                r.byte()
            asz = children_address_size(flags)
            if asz:
                r.uint(asz)
        extents.append((start, r.pos))
    extents.sort()
    cursor = header_size
    for start, end in extents:
        if start != cursor:
            print(f"FAIL: gap/overlap at {cursor} (array at {start})", file=sys.stderr)
            return 1
        cursor = end
    if cursor != len(data):
        print(f"FAIL: body ends at {cursor}, file size {len(data)}", file=sys.stderr)
        return 1
    print(f"coverage OK: {len(extents)} node arrays span {header_size}..{len(data)}")
    print(f"words: {len(words)}")
    limit = len(words) if "--dump" in sys.argv else 25
    for w, f_, naw, off in sorted(words, key=lambda x: -x[1])[:limit]:
        flags = []
        if naw:
            flags.append("not_a_word")
        if off:
            flags.append("offensive")
        print(f"  {w} f={f_} {' '.join(flags)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
