#!/usr/bin/env python3
"""check_main_data.py: main's game data is C: no name resolves into one of main's binary pieces but the ones listed.

    python3 tools/check_main_data.py [MAP [YAML]]   (from the project root, after a build; exit 1 on any problem;
                                                     MAP and YAML default to build/eltail.jp.map and eltail.jp.yaml)

Main's image (the `main` segment of eltail.jp.yaml) still holds pieces kept as binary (`bin` subsegments). Six are
binary by design, the RSP microcode and the SDK's data (SYSTEM_PIECES); the names that resolve into them are theirs
(SYSTEM_NAMES: the microcode's text bounds, the SDK's variables and its disassembly's labels). The others are the
game's: small pieces stored between the interface textures (the end-command words, the sprite stubs, two
stored blocks of the menu sheet; docs/INTERFACE.md, docs/ASSETS.md). A name the build resolves into a piece (a link name from
undefined_syms.jp.txt, or a symbol) that is not listed means code or data reaches into bytes no C defines: a game
variable left in a binary piece, which belongs in its unit as C. The checks, on the linker map (each piece's address
and size as built) and the yaml:
  1. every name that resolves into a binary piece of main is the build's own (a piece's or a section's bounds), one of
     the system pieces' own names (SYSTEM_NAMES), or one KEPT lists in a game piece, each with its reason;
  2. every name the lists hold still resolves into a piece of its kind, and every piece SYSTEM_PIECES lists is still
     a binary piece: a piece that becomes C takes its entries off the lists;
  3. main's assembly data (`data` subsegments, assembly .data) is the SDK's that SDK_DATA lists, nothing else.
Standard library only."""
import collections
import re
import sys

GENERATED = re.compile(r'^(_[0-9A-Fa-f]+_bin|_binary_\w+_(start|end|size)|\w+_(ROM_START|ROM_END|VRAM|VRAM_END|'
                       r'TEXT_START|TEXT_END|TEXT_SIZE|DATA_START|DATA_END|DATA_SIZE|RODATA_START|RODATA_END|'
                       r'RODATA_SIZE|BSS_START|BSS_END|BSS_SIZE))$')
SYSTEM_PIECES = {                         # ROM start -> what it is (binary by design)
    0x4C580: 'the RSP microcode: rspboot, then F3DEX 1.23',
    0x4C7B0: 'the RSP microcode: F3DEX 1.23 continued, then aspMain',
    0x6D920: "the SDK's data: the PI manager",
    0x6D950: "the SDK's data: osViModeTable and the library's state after it",
    0x6F360: "the SDK's data: the running thread, the VI state",
    0x6F400: "the SDK's data: the library's tables after the VI state",
}
_UCODE = "a microcode's text bound, which the game's graphics and audio tasks name"
_SDK = "the SDK's, read only by the SDK's code"
SYSTEM_NAMES = {                          # a name in a system piece -> whose it is
    'rspbootTextStart': _UCODE, 'rspbootTextEnd': _UCODE, 'gspF3DEXTextStart': _UCODE, 'aspMainTextStart': _UCODE,
    'osViModeTable': "the SDK's VI modes, which mainproc names through the SDK's header",
    'D_8006CDF0': 'osViModeTable[OS_VI_NTSC_LAN1] (+0xA0, the mode a Japanese console sets): a link name no code uses '
                  '(mainproc forms the address from osViModeTable)',
    'D_8006D6B0': 'osViModeTable[OS_VI_MPAL_LAN1] (+0x960): a link name no code uses (mainproc forms the address from '
                  'osViModeTable)',
}
for _n in ('__osPiDevMgr', 'D_8006CD28', 'D_8006DED0', 'D_8006DEEC', 'D_8006DEF0', 'D_8006E6EE', 'D_8006E6F0',
           'D_8006E700', 'D_8006E710', 'D_8006E720', '__osRunningThread', 'D_8006E764', '__osPiAccessQueueEnabled',
           'vi', 'D_8006E800', 'D_8006E824', 'D_8006E850', 'D_8006E8B8', 'D_8006E940', 'D_8006E968', 'D_8006E990',
           'D_8006E9B8', 'D_8006E9E0', 'D_8006EADE', 'D_8006EAE0', 'D_8006EB20', 'D_8006EB30', 'D_8006EB40',
           'D_8006EB44', 'D_8006EB50', 'D_8006EBA0', 'D_8006EBF0', 'D_8006EC40', 'D_8006EC54'):
    SYSTEM_NAMES[_n] = _SDK
_STORED = 'interface bytes stored between the textures, which no load reads as an image of their size'
KEPT = {                                  # a name in a game piece -> why (docs/INTERFACE.md)
    'D_80061DE8': _STORED + ": image 3 of the window frame's five (D_800616D0.tex[3]), drawn 1x1 at its first byte "
                            "(D_800616E4.e[3]); 16 bytes stored",
}
for _k in (2, 3, 8, 9, 31, 52, 53, 62, 64, 65):
    KEPT['gMenuSprite%02d' % _k] = _STORED + ': a sprite stub, 8 bytes stored; drawn at its size it reads on'
SDK_DATA = {0x6D940: '__osCurrentHandle', 0x6F350: '__osThreadTail, __osRunQueue, __osActiveQueue',
            0x6F3E0: '__osViCurr, __osViNext, __osTimerList'}   # the SDK's pointer windows (assembly .data)


def main_subsegments(path):
    """main's subsegments other than .bss: (ROM start, type, note)"""
    lines = open(path, encoding='utf-8').read().split('\n')
    start = next(i for i, l in enumerate(lines) if l == '  - name: main')
    subs = []
    for l in lines[start + 1:]:
        if l.startswith('  - name:'):
            break
        m = re.match(r'\s+- \[(0x[0-9A-Fa-f]+),\s*([\w.]+)', l)
        if m:
            subs.append((int(m.group(1), 16), m.group(2), l.split('#', 1)[1].strip() if '#' in l else ''))
    return sorted(subs)


def main():
    mapfile = sys.argv[1] if len(sys.argv) > 1 else 'build/eltail.jp.map'
    yamlfile = sys.argv[2] if len(sys.argv) > 2 else 'eltail.jp.yaml'
    subs = main_subsegments(yamlfile)
    bins = dict((a, note) for a, t, note in subs if t == 'bin')
    sections, names = {}, collections.defaultdict(set)
    for l in open(mapfile, encoding='utf-8', errors='replace'):
        m = re.match(r'^ \.data\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+build/assets/([0-9A-F]+)\.bin\.o$', l.rstrip())
        if m:
            sections[int(m.group(3), 16)] = (int(m.group(1), 16), int(m.group(2), 16))
            continue
        m = re.match(r'^\s+(0x[0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*(=.*)?$', l)
        if m:
            names[int(m.group(1), 16) & 0xFFFFFFFF].add(m.group(2))
    sections = dict((a, v) for a, v in sections.items() if a in bins)   # main's pieces (other segments have theirs)
    problems = []
    for a in sorted(a for a in bins if a not in sections):
        problems.append('0: the binary piece at ROM 0x%X has no section in the map (build/assets/%X.bin.o)' % (a, a))
    seen = {'system': set(), 'game': set()}
    generated, n_game = 0, 0
    for a in sorted(sections):
        s, size = sections[a]
        system = a in SYSTEM_PIECES
        n_game += 0 if system or not size else 1
        for addr in sorted(x for x in names if s <= x < s + size):
            for n in sorted(names[addr]):
                if GENERATED.match(n):
                    generated += 1
                elif system and n in SYSTEM_NAMES:
                    seen['system'].add(n)
                elif not system and n in KEPT:
                    seen['game'].add(n)
                else:
                    problems.append('1: %s (0x%08X) resolves into the binary piece at ROM 0x%X (%s) but is not one of '
                                    'its listed names: the data it names has no C definition' % (
                                        n, addr, a, SYSTEM_PIECES.get(a) or bins[a] or 'no note'))
    for n in sorted(set(SYSTEM_NAMES) - seen['system']):
        problems.append('2: %s is listed as a system piece\'s name but resolves into none: take it off SYSTEM_NAMES' % n)
    for n in sorted(set(KEPT) - seen['game']):
        problems.append('2: %s is kept as a name in a game piece but resolves into none: take it off KEPT' % n)
    for a in sorted(set(SYSTEM_PIECES) - set(bins)):
        problems.append('2: ROM 0x%X (%s) is no longer a binary piece of main: take it off SYSTEM_PIECES' % (
            a, SYSTEM_PIECES[a]))
    for a, t, note in subs:
        if t == 'data' and a not in SDK_DATA:
            problems.append('3: assembly data at ROM 0x%X (%s) in main: game data belongs in its unit as C' % (
                a, note or 'no note'))
    for a in sorted(set(SDK_DATA) - set(a for a, t, n in subs if t == 'data')):
        problems.append('3: ROM 0x%X (%s) is no longer assembly data in main: take it off SDK_DATA' % (a, SDK_DATA[a]))
    print('check_main_data: %d binary pieces in main (%d bytes): %d the microcode\'s and the SDK\'s, by design (%d of '
          'their %d listed names); %d the game\'s (%d of %d kept names, each with its reason); %d names the build\'s '
          'own; main\'s assembly data: %d SDK pointer windows' % (
              len(sections), sum(v[1] for v in sections.values()), len(set(SYSTEM_PIECES) & set(sections)),
              len(seen['system']), len(SYSTEM_NAMES), n_game, len(seen['game']), len(KEPT), generated, len(SDK_DATA)))
    for p in problems[:50]:
        print('  ' + p)
    if len(problems) > 50:
        print('  ... and %d more' % (len(problems) - 50))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
