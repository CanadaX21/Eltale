#!/usr/bin/env python3
"""check_raw_pieces.py: every piece of the ROM that the build copies as it is has a reason to be copied as it is.

    python3 tools/check_raw_pieces.py            (from the project's root, with baserom.jp.z64; exit 1 if a piece has none)
    python3 tools/check_raw_pieces.py list       every piece, by what it is

eltail.jp.yaml splits the ROM into source the build makes again (C, records, pictures, sounds, text) and pieces it copies (`bin`). This check reads
each copied piece's bytes from your ROM and sorts it:
- **zeros**: nothing but zero bytes: padding, or the unused end of a colour table, with an end-command word after it or without;
- **end command**: nothing but 8-byte words that end a display list, stored between two items, which no list or pointer reaches
  (docs/ASSETS.md, "How the original stored its graphics");
- **listed** in tools/raw_pieces.tsv: the SDK's code and data, the fill at the ROM's end, and the pieces that hold something nothing in the game
  reads, each with what it looks like and how that was found.
Anything else is a piece somebody should look at: content that the game may load, not yet source. A listed piece that is no longer copied, or whose
size has changed, fails too, so the list cannot go stale. Python's standard library only."""
import bisect
import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG, LIST, ROM = 'eltail.jp.yaml', os.path.join('tools', 'raw_pieces.tsv'), 'baserom.jp.z64'
KINDS = ('sdk', 'fill', 'unread')
END = bytes.fromhex('B800000000000000')


def pieces(text, size):
    """[(start, end, segment, name)] of the `bin` pieces: a piece runs to the next start in the configuration"""
    starts, bins, seg = [], [], None
    for line in text.split('\n'):
        m = re.match(r'  - name: (\S+)', line)
        if m:
            seg, kind = m.group(1), None
            continue
        m = re.match(r'    type: (\S+)', line)
        if m:
            kind = m.group(1)
            continue
        m = re.match(r'    start: (0x[0-9A-Fa-f]+)', line)
        if m:
            starts.append(int(m.group(1), 16))
            if kind == 'bin':
                bins.append((starts[-1], seg, ''))
            continue
        m = re.match(r'\s+- \[(0x[0-9A-Fa-f]+)(?:, *([.\w]+))?(?:, *([^\],]+))?', line) or re.match(r'\s+- (?:\{ *)?start: *(0x[0-9A-Fa-f]+)()()', line)
        if m:
            starts.append(int(m.group(1), 16))
            if m.group(2) == 'bin':
                bins.append((starts[-1], seg, (m.group(3) or '').strip()))
    starts = sorted(set(starts) | {size})
    return [(a, starts[bisect.bisect_right(starts, a)], s, n) for a, s, n in bins]


def sort_of(b, at):
    """what the bytes of a piece at `at` alone show, or None"""
    if not any(b):
        return 'zeros'
    if len(b) % 8 == 0 and b == END * (len(b) // 8):
        return 'end command'
    body = b.rstrip(b'\0')
    if body.endswith(END[:1]) and not any(body[:-1]) and (at + len(body) - 1) % 8 == 0:
        return 'zeros'                                   # zeros, then an end-command word (on 8 bytes, as every one is)
    return None


def read_list(text):
    out = {}
    for n, line in enumerate(text.split('\n'), 1):
        if not line or line.startswith('#') or line.startswith('start\t'):
            continue
        c = line.split('\t')
        if len(c) != 5 or c[2] not in KINDS or not c[3] or not c[4]:
            raise SystemExit('%s:%d: not "start, size, kind, what it looks like, why it stays raw"' % (LIST, n))
        out[int(c[0], 16)] = (int(c[1]), c[2], c[3], c[4])
    return out


def check(config, rom, listed):
    """(the problems, {sort: [(start, size, segment, name, what)]})"""
    bad, out, seen = [], collections.OrderedDict((k, []) for k in ('zeros', 'end command') + KINDS), set()
    for a, e, seg, name in pieces(config, len(rom)):
        what = '0x%X, %d bytes (%s%s)' % (a, e - a, seg, ' ' + name if name else '')
        s = sort_of(rom[a:e], a)
        if a in listed:
            seen.add(a)
            size, kind, looks, _ = listed[a]
            if size != e - a:
                bad.append('%s: %s says %d bytes' % (what, LIST, size))
            elif s and kind != 'sdk':                        # (a library variable may well start at zero)
                bad.append('%s: listed in %s, but it is nothing but %s' % (what, LIST, s))
            out[kind].append((a, e - a, seg, name, looks))
        elif s:
            out[s].append((a, e - a, seg, name, ''))
        else:
            bad.append('%s: content that no one has accounted for: make it source, or list it in %s with what it looks like and why nothing reads it' % (what, LIST))
    for a in sorted(set(listed) - seen):
        bad.append('0x%X: in %s, but the configuration copies no piece there' % (a, LIST))
    return bad, out


def main():
    if len(sys.argv) > 2 or sys.argv[1:] not in ([], ['list']):
        raise SystemExit(__doc__)
    read = lambda f: open(os.path.join(ROOT, f), encoding='utf-8').read()
    rom = open(os.path.join(ROOT, ROM), 'rb').read()
    bad, out = check(read(CONFIG), rom, read_list(read(LIST)))
    if sys.argv[1:]:
        for k, v in out.items():
            for a, n, seg, name, looks in v:
                print('%-11s 0x%06X %6d  %s%s%s' % (k, a, n, seg, ' ' + name if name else '', ': ' + looks if looks else ''))
    for x in bad:
        print('check_raw_pieces: ' + x)
    print('check_raw_pieces: %s' % '; '.join('%s %d (%s bytes)' % (k, len(v), format(sum(x[1] for x in v), ',')) for k, v in out.items()))
    print('RESULT: %s' % ('FAILED' if bad else 'OK'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
