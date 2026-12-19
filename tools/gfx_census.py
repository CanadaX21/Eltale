#!/usr/bin/env python3
"""gfx_census.py: what the game's display lists use, read with one F3DEX 1.x decoder (docs/VIEW.md, "The graphics
census").

  .venv/bin/python3 tools/gfx_census.py static . OUT.tsv
      (PyYAML reads the splat configuration: the build's .venv has it; the other two modes need only the standard
      library.) What part of the ROM holds: every `gfx` subsegment of eltail.jp.yaml (the typed display-list files of the
      maps, the shared world blocks, the NPC files, the monster sets, the bosses, Brian's model and segment 1's sky lists), each decoded from its start in
      baserom.jp.z64 to its G_ENDDL, and the segment-1 lists that the modules' headers name (`extern Gfx ...[];   /* segment 1:`),
      decoded from segment 1's ROM start. Each list counts once, however often the game draws it, and a list is not
      followed into the lists it calls or branches to. Not decoded: the Gfx arrays typed inside record files
      (`gfxrecords`, `spellrecords`, `maprecords`: Brian's branching lists, the spell bank's effect lists, the maps'
      prop lists), and the lists the shared blocks keep as raw pieces (models no map draws).
  python3 tools/gfx_census.py code . OUT.tsv
      The commands the game's C builds: every gSP*/gDP* macro in src/ (the six libultra units excepted), per unit and
      function, and how many sites pass a value the code computes.
  python3 tools/gfx_census.py runtime . DIR OUT.tsv
      What the game sent in captured frames: for each DIR/rdram_<name>.bin (RDRAM from 0x80000000, at least
      0x400000 bytes) with its DIR/task_<name>.bin (the frame's OSTask, 0x40 bytes, as osSpTaskStartGo received
      it), the graphics task's list walked from its data_ptr, following G_DL calls and branches through the segment
      table the list sets itself (G_MOVEWORD G_MW_SEGMENT); calls and branches are counted apart. Image addresses (G_SETTIMG, G_SETCIMG, G_SETZIMG) are
      classed against gFramebuffer0, gFramebuffer1 and gDepthBuffer (symbol_addrs.txt).

The decoder knows F3DEX 1.x, gbi.h with F3DEX_GBI (the build's define): G_SPNOOP 0, G_MTX 1, G_MOVEMEM 3, G_VTX 4, G_DL
6; the immediate commands from G_TRI1 0xBF down to G_LOAD_UCODE 0xAF; the RDP's 0xC0-0xFF. A render-mode word is
named as a pair of gbi.h's cycle-1 and cycle-2 macros where one pair gives it. Output rows: scope, key, value, count.
A G_SETTIMG row gives the image as it is set up for its load (gDPLoadTextureTile_4b sets a 4-bit texture's image as
8-bit, and a palette load sets an RGBA16 image); a texture's own format is its render tile's ("texture format",
from each G_SETTILE of a tile other than G_TX_LOADTILE).

What it does not do: a static count says what the data holds, not what a frame draws; a runtime count covers only
the frames captured; G_BRANCH_Z (none in this game's data) is not followed and G_CULLDL is not evaluated, so every
command a list holds is counted; nothing here renders, so a renderer's coverage of the game is not shown by it.
Read-only."""
import collections
import os
import re
import struct
import sys

IMM = {0xBF: 'TRI1', 0xBE: 'CULLDL', 0xBD: 'POPMTX', 0xBC: 'MOVEWORD', 0xBB: 'TEXTURE', 0xBA: 'SETOTHERMODE_H',
       0xB9: 'SETOTHERMODE_L', 0xB8: 'ENDDL', 0xB7: 'SETGEOMETRYMODE', 0xB6: 'CLEARGEOMETRYMODE', 0xB5: 'LINE3D',
       0xB4: 'RDPHALF_1', 0xB3: 'RDPHALF_2', 0xB2: 'MODIFYVTX', 0xB1: 'TRI2', 0xB0: 'BRANCH_Z', 0xAF: 'LOAD_UCODE'}
DMA = {0x00: 'SPNOOP', 0x01: 'MTX', 0x02: 'RESERVED0', 0x03: 'MOVEMEM', 0x04: 'VTX', 0x05: 'RESERVED1', 0x06: 'DL',
       0x07: 'RESERVED2'}
RDP = {0xC0: 'NOOP', 0xC8: 'TRI_FILL', 0xC9: 'TRI_FILL_Z', 0xCA: 'TRI_TXTR', 0xCB: 'TRI_TXTR_Z', 0xCC: 'TRI_SHADE',
       0xCD: 'TRI_SHADE_Z', 0xCE: 'TRI_SHADE_TXTR', 0xCF: 'TRI_SHADE_TXTR_Z', 0xE4: 'TEXRECT', 0xE5: 'TEXRECTFLIP',
       0xE6: 'LOADSYNC', 0xE7: 'PIPESYNC', 0xE8: 'TILESYNC', 0xE9: 'FULLSYNC', 0xEA: 'SETKEYGB', 0xEB: 'SETKEYR',
       0xEC: 'SETCONVERT', 0xED: 'SETSCISSOR', 0xEE: 'SETPRIMDEPTH', 0xEF: 'RDPSETOTHERMODE', 0xF0: 'LOADTLUT',
       0xF2: 'SETTILESIZE', 0xF3: 'LOADBLOCK', 0xF4: 'LOADTILE', 0xF5: 'SETTILE', 0xF6: 'FILLRECT',
       0xF7: 'SETFILLCOLOR', 0xF8: 'SETFOGCOLOR', 0xF9: 'SETBLENDCOLOR', 0xFA: 'SETPRIMCOLOR', 0xFB: 'SETENVCOLOR',
       0xFC: 'SETCOMBINE', 0xFD: 'SETTIMG', 0xFE: 'SETZIMG', 0xFF: 'SETCIMG'}
NAMES = {**DMA, **IMM, **RDP}
FMT = ['RGBA', 'YUV', 'CI', 'IA', 'I', '?5', '?6', '?7']
SIZ = ['4b', '8b', '16b', '32b']
CC_A = ['COMBINED', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', '1', 'NOISE'] + ['0'] * 8
CC_B = ['COMBINED', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', 'CENTER', 'K4'] + ['0'] * 8
CC_C = ['COMBINED', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', 'SCALE', 'COMBINED_ALPHA',
        'TEXEL0_ALPHA', 'TEXEL1_ALPHA', 'PRIMITIVE_ALPHA', 'SHADE_ALPHA', 'ENV_ALPHA', 'LOD_FRACTION',
        'PRIM_LOD_FRAC', 'K5'] + ['0'] * 16
CC_D = ['COMBINED', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', '1', '0']
AC_ABD = ['COMBINED', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', '1', '0']
AC_C = ['LOD_FRACTION', 'TEXEL0', 'TEXEL1', 'PRIMITIVE', 'SHADE', 'ENVIRONMENT', 'PRIM_LOD_FRAC', '0']
GEOM = [(0x1, 'ZBUFFER'), (0x4, 'SHADE'), (0x200, 'SHADING_SMOOTH'), (0x1000, 'CULL_FRONT'), (0x2000, 'CULL_BACK'),
        (0x10000, 'FOG'), (0x20000, 'LIGHTING'), (0x40000, 'TEXTURE_GEN'), (0x80000, 'TEXTURE_GEN_LINEAR'),
        (0x100000, 'LOD'), (0x800000, 'CLIPPING')]
OMH = {4: 'ALPHADITHER', 6: 'RGBDITHER', 8: 'COMBKEY', 9: 'TEXTCONV', 12: 'TEXTFILT', 14: 'TEXTLUT', 16: 'TEXTLOD',
       17: 'TEXTDETAIL', 19: 'TEXTPERSP', 20: 'CYCLETYPE', 22: 'COLORDITHER', 23: 'PIPELINE'}
OMH_VALUES = {'CYCLETYPE': {0: '1CYCLE', 1: '2CYCLE', 2: 'COPY', 3: 'FILL'},
              'TEXTFILT': {0: 'POINT', 2: 'BILERP', 3: 'AVERAGE'},
              'TEXTLUT': {0: 'NONE', 2: 'RGBA16', 3: 'IA16'},
              'TEXTPERSP': {0: 'NONE', 1: 'PERSP'}, 'TEXTLOD': {0: 'TILE', 1: 'LOD'},
              'TEXTDETAIL': {0: 'CLAMP', 1: 'SHARPEN', 2: 'DETAIL'},
              'TEXTCONV': {0: 'CONV', 5: 'FILTCONV', 6: 'FILT'}}
# gbi.h's render-mode macros (libultra 2.0I, F3DEX_GBI): the cycle-1 and the cycle-2 halves a mode word is made of
RM1 = {0xC8000000: 'G_RM_FOG_SHADE_A', 0xC4000000: 'G_RM_FOG_PRIM_A', 0x0C080000: 'G_RM_PASS', 0x00000000: 'G_RM_NOOP',
       0x00442078: 'G_RM_AA_ZB_OPA_SURF', 0x00442038: 'G_RM_RA_ZB_OPA_SURF', 0x004049D8: 'G_RM_AA_ZB_XLU_SURF',
       0x00442D58: 'G_RM_AA_ZB_OPA_DECAL', 0x00442D18: 'G_RM_RA_ZB_OPA_DECAL', 0x00404DD8: 'G_RM_AA_ZB_XLU_DECAL',
       0x00442478: 'G_RM_AA_ZB_OPA_INTER', 0x00442438: 'G_RM_RA_ZB_OPA_INTER', 0x004045D8: 'G_RM_AA_ZB_XLU_INTER',
       0x00407858: 'G_RM_AA_ZB_XLU_LINE', 0x00407F58: 'G_RM_AA_ZB_DEC_LINE', 0x00443078: 'G_RM_AA_ZB_TEX_EDGE',
       0x00443478: 'G_RM_AA_ZB_TEX_INTER', 0x00442278: 'G_RM_AA_ZB_SUB_SURF', 0x0040007B: 'G_RM_AA_ZB_PCL_SURF',
       0x00402078: 'G_RM_AA_ZB_OPA_TERR', 0x00403078: 'G_RM_AA_ZB_TEX_TERR', 0x00402278: 'G_RM_AA_ZB_SUB_TERR',
       0x00442048: 'G_RM_AA_OPA_SURF', 0x00442008: 'G_RM_RA_OPA_SURF', 0x004041C8: 'G_RM_AA_XLU_SURF',
       0x00407048: 'G_RM_AA_XLU_LINE', 0x00407248: 'G_RM_AA_DEC_LINE', 0x00443048: 'G_RM_AA_TEX_EDGE',
       0x00442248: 'G_RM_AA_SUB_SURF', 0x0040004B: 'G_RM_AA_PCL_SURF', 0x00402048: 'G_RM_AA_OPA_TERR',
       0x00403048: 'G_RM_AA_TEX_TERR', 0x00402248: 'G_RM_AA_SUB_TERR', 0x00442230: 'G_RM_ZB_OPA_SURF',
       0x00404A50: 'G_RM_ZB_XLU_SURF', 0x00442E10: 'G_RM_ZB_OPA_DECAL', 0x00404E50: 'G_RM_ZB_XLU_DECAL',
       0x00404B50: 'G_RM_ZB_CLD_SURF', 0x00404F50: 'G_RM_ZB_OVL_SURF', 0x0C080233: 'G_RM_ZB_PCL_SURF',
       0x0C084000: 'G_RM_OPA_SURF', 0x00404240: 'G_RM_XLU_SURF', 0x00404340: 'G_RM_CLD_SURF', 0x0C087008: 'G_RM_TEX_EDGE',
       0x0C084203: 'G_RM_PCL_SURF', 0x04484340: 'G_RM_ADD', 0x0C844040: 'G_RM_VISCVG'}
RM2 = {0x00112078: 'G_RM_AA_ZB_OPA_SURF2', 0x00112038: 'G_RM_RA_ZB_OPA_SURF2', 0x001049D8: 'G_RM_AA_ZB_XLU_SURF2',
       0x00112D58: 'G_RM_AA_ZB_OPA_DECAL2', 0x00112D18: 'G_RM_RA_ZB_OPA_DECAL2', 0x00104DD8: 'G_RM_AA_ZB_XLU_DECAL2',
       0x00112478: 'G_RM_AA_ZB_OPA_INTER2', 0x00112438: 'G_RM_RA_ZB_OPA_INTER2', 0x001045D8: 'G_RM_AA_ZB_XLU_INTER2',
       0x00107858: 'G_RM_AA_ZB_XLU_LINE2', 0x00107F58: 'G_RM_AA_ZB_DEC_LINE2', 0x00113078: 'G_RM_AA_ZB_TEX_EDGE2',
       0x00113478: 'G_RM_AA_ZB_TEX_INTER2', 0x00112278: 'G_RM_AA_ZB_SUB_SURF2', 0x0010007B: 'G_RM_AA_ZB_PCL_SURF2',
       0x00102078: 'G_RM_AA_ZB_OPA_TERR2', 0x00103078: 'G_RM_AA_ZB_TEX_TERR2', 0x00102278: 'G_RM_AA_ZB_SUB_TERR2',
       0x00112048: 'G_RM_AA_OPA_SURF2', 0x00112008: 'G_RM_RA_OPA_SURF2', 0x001041C8: 'G_RM_AA_XLU_SURF2',
       0x00107048: 'G_RM_AA_XLU_LINE2', 0x00107248: 'G_RM_AA_DEC_LINE2', 0x00113048: 'G_RM_AA_TEX_EDGE2',
       0x00112248: 'G_RM_AA_SUB_SURF2', 0x0010004B: 'G_RM_AA_PCL_SURF2', 0x00102048: 'G_RM_AA_OPA_TERR2',
       0x00103048: 'G_RM_AA_TEX_TERR2', 0x00102248: 'G_RM_AA_SUB_TERR2', 0x00112230: 'G_RM_ZB_OPA_SURF2',
       0x00104A50: 'G_RM_ZB_XLU_SURF2', 0x00112E10: 'G_RM_ZB_OPA_DECAL2', 0x00104E50: 'G_RM_ZB_XLU_DECAL2',
       0x00104B50: 'G_RM_ZB_CLD_SURF2', 0x00104F50: 'G_RM_ZB_OVL_SURF2', 0x03020233: 'G_RM_ZB_PCL_SURF2',
       0x03024000: 'G_RM_OPA_SURF2', 0x00104240: 'G_RM_XLU_SURF2', 0x00104340: 'G_RM_CLD_SURF2',
       0x03027008: 'G_RM_TEX_EDGE2', 0x03024203: 'G_RM_PCL_SURF2', 0x01124340: 'G_RM_ADD2', 0x03214040: 'G_RM_VISCVG2',
       0x03020000: 'G_RM_OPA_CI2'}


def render_mode(w):
    """a G_SETOTHERMODE_L render-mode word as its gbi.h pair where one pair gives it, else in hex: a 1-cycle mode's own
    pair first (G_RM_X, G_RM_X2), then a 2-cycle pair whose first cycle is a pass or a fog blender"""
    first = ('G_RM_PASS', 'G_RM_FOG_SHADE_A', 'G_RM_FOG_PRIM_A', 'G_RM_NOOP')
    pairs = sorted(((n2 != n1 + '2', n1 not in first, n1, n2) for v1, n1 in RM1.items() for v2, n2 in RM2.items()
                    if v1 | v2 == w))
    return ('0x%08X (%s, %s)' % (w, pairs[0][2], pairs[0][3])) if pairs else '0x%08X' % w


def combine(w0, w1):
    """G_SETCOMBINE's words as cycle 1 colour, cycle 1 alpha ; cycle 2 colour, cycle 2 alpha, each (a-b)*c+d"""
    a0, c0, Aa0, Ac0 = (w0 >> 20) & 0xF, (w0 >> 15) & 0x1F, (w0 >> 12) & 7, (w0 >> 9) & 7
    a1, c1 = (w0 >> 5) & 0xF, w0 & 0x1F
    b0, b1, Aa1, Ac1 = (w1 >> 28) & 0xF, (w1 >> 24) & 0xF, (w1 >> 21) & 7, (w1 >> 18) & 7
    d0, Ab0, Ad0 = (w1 >> 15) & 7, (w1 >> 12) & 7, (w1 >> 9) & 7
    d1, Ab1, Ad1 = (w1 >> 6) & 7, (w1 >> 3) & 7, w1 & 7
    f = lambda a, b, c, d: '(%s-%s)*%s+%s' % (a, b, c, d)
    return '%s, %s ; %s, %s' % (f(CC_A[a0], CC_B[b0], CC_C[c0], CC_D[d0]), f(AC_ABD[Aa0], AC_ABD[Ab0], AC_C[Ac0], AC_ABD[Ad0]),
                               f(CC_A[a1], CC_B[b1], CC_C[c1], CC_D[d1]), f(AC_ABD[Aa1], AC_ABD[Ab1], AC_C[Ac1], AC_ABD[Ad1]))


class Tally:
    def __init__(self):
        self.c = collections.Counter()

    def add(self, scope, key, value, n=1):
        self.c[(scope, key, value)] += n

    def note(self, scope, w0, w1):
        op = w0 >> 24
        self.add(scope, 'command', NAMES.get(op, 'UNKNOWN_%02X' % op))
        if op == 0x06:
            self.add(scope, 'display list', 'branch (no push)' if (w0 >> 16) & 0xFF else 'call (push)')
        elif op == 0x01:
            p = (w0 >> 16) & 0xFF
            self.add(scope, 'matrix', '%s %s %s' % ('PROJECTION' if p & 1 else 'MODELVIEW', 'LOAD' if p & 2 else 'MUL',
                                                    'PUSH' if p & 4 else 'NOPUSH'))
        elif op == 0x04:
            self.add(scope, 'vertices', 'loaded', (w0 >> 10) & 0x3F)
        elif op in (0xBF, 0xB1):
            self.add(scope, 'triangles', 'drawn', 1 if op == 0xBF else 2)
        elif op == 0x03:
            idx = (w0 >> 16) & 0xFF
            name = {0x80: 'VIEWPORT', 0x82: 'LOOKATY', 0x84: 'LOOKATX'}.get(idx)
            self.add(scope, 'movemem', name or ('LIGHT %d' % ((idx - 0x86) >> 1) if 0x86 <= idx <= 0x94 else '0x%02X' % idx))
        elif op == 0xBC:
            idx = w0 & 0xFF
            self.add(scope, 'moveword', {0: 'MATRIX', 2: 'NUMLIGHT', 4: 'CLIP', 6: 'SEGMENT', 8: 'FOG', 0xA: 'LIGHTCOL',
                                         0xC: 'POINTS', 0xE: 'PERSPNORM'}.get(idx, '0x%02X' % idx))
        elif op in (0xB7, 0xB6):
            self.add(scope, 'geometry ' + ('set' if op == 0xB7 else 'clear'),
                     '|'.join(n for b, n in GEOM if w1 & b) or '0')
        elif op == 0xBA:
            sft, ln = (w0 >> 8) & 0xFF, w0 & 0xFF
            name = OMH.get(sft, 'H%d' % sft)
            v = (w1 >> sft) & ((1 << ln) - 1)
            self.add(scope, 'othermode_h ' + name, OMH_VALUES.get(name, {}).get(v, str(v)))
        elif op == 0xB9:
            sft = (w0 >> 8) & 0xFF
            if sft == 3:
                self.add(scope, 'render mode', render_mode(w1))
            elif sft == 0:
                self.add(scope, 'alpha compare', {0: 'NONE', 1: 'THRESHOLD', 3: 'DITHER'}.get(w1 & 3, str(w1 & 3)))
            elif sft == 2:
                self.add(scope, 'z source', 'PRIM' if w1 & 4 else 'PIXEL')
            else:
                self.add(scope, 'othermode_l', 'shift %d: 0x%08X' % (sft, w1))
        elif op == 0xFC:
            self.add(scope, 'combiner', combine(w0 & 0xFFFFFF, w1))
        elif op == 0xFD:
            self.add(scope, 'image as set up for its load', '%s %s' % (FMT[(w0 >> 21) & 7], SIZ[(w0 >> 19) & 3]))
        elif op == 0xF5:
            mode = lambda m: ('WRAP', 'MIRROR', 'CLAMP', 'MIRROR+CLAMP')[m]
            if (w1 >> 24) & 7 != 7:
                self.add(scope, 'texture format', '%s %s' % (FMT[(w0 >> 21) & 7], SIZ[(w0 >> 19) & 3]))
                self.add(scope, 'texture addressing', 's %s, t %s' % (mode((w1 >> 8) & 3), mode((w1 >> 18) & 3)))
            else:
                self.add(scope, 'load tile', '%s %s' % (FMT[(w0 >> 21) & 7], SIZ[(w0 >> 19) & 3]))
        elif op in (0xE4, 0xF6):
            self.add(scope, 'rectangles', 'TEXRECT' if op == 0xE4 else 'FILLRECT')
        elif op == 0xED:
            self.add(scope, 'scissor', '(%d,%d)-(%d,%d)' % (((w0 >> 12) & 0xFFF) >> 2, (w0 & 0xFFF) >> 2,
                                                             ((w1 >> 12) & 0xFFF) >> 2, (w1 & 0xFFF) >> 2))

    def write(self, path):
        with open(path, 'w', encoding='utf-8') as t:
            t.write('scope\tkey\tvalue\tcount\n')
            for (s, k, v), n in sorted(self.c.items()):
                t.write('%s\t%s\t%s\t%d\n' % (s, k, v, n))


def words(data, off):
    return struct.unpack_from('>II', data, off)


def static(fork, out):
    import yaml
    rom = open(os.path.join(fork, 'baserom.jp.z64'), 'rb').read()
    segs = yaml.safe_load(open(os.path.join(fork, 'eltail.jp.yaml')))['segments']
    T, lists, seg1 = Tally(), 0, None
    for s in segs:
        if not isinstance(s, dict):
            continue
        if s.get('name') == 'segment1_gfx':
            seg1 = s['start']
        ents = []
        for x in s.get('subsegments') or []:
            if isinstance(x, list) and x and isinstance(x[0], int):
                ents.append((x[0], x[1] if len(x) > 1 else 'bin'))
            elif isinstance(x, dict) and isinstance(x.get('start'), int):
                ents.append((x['start'], x.get('type')))
        name = s['name']
        family = ('maps' if name.startswith('map_') else 'bosses' if name.startswith('boss_') else
                  'monster sets' if name.startswith('monsters_') else
                  'NPC files' if name.startswith(('npc_', 'shannon_')) else re.sub(r'_\d+$', '', name))
        for j, (a, typ) in enumerate(ents):
            if typ != 'gfx':
                continue
            b = ents[j + 1][0] if j + 1 < len(ents) else a + 0x10000
            lists += 1
            T.add('static ' + family, 'lists', 'decoded')
            T.add('static all', 'lists', 'decoded')
            for o in range(a, b, 8):
                w0, w1 = words(rom, o)
                T.note('static ' + family, w0, w1)
                T.note('static all', w0, w1)
                if w0 >> 24 == 0xB8:
                    break
    heads = ''.join(open(os.path.join(dp, f), encoding='utf-8').read() for dp, _, fs in os.walk(os.path.join(fork, 'src')) for f in sorted(fs) if f.endswith('.h'))
    place = dict(re.findall(r'(?m)^(\w+) = 0x01([0-9A-F]{6});', open(os.path.join(fork, 'symbol_addrs.txt'), encoding='utf-8').read()))
    names = sorted(set(re.findall(r'extern Gfx (\w+)\[\]; +/\* segment 1:', heads)), key=lambda n: place[n])
    for n in names:
        scope = 'segment 1 ' + n
        for o in range(seg1 + int(place[n], 16), seg1 + 0x4000, 8):
            w0, w1 = words(rom, o)
            T.note(scope, w0, w1)
            T.note('static all', w0, w1)
            if w0 >> 24 == 0x03 and (w0 >> 16) & 0xFF == 0x80 and w1 >> 24 == 1:
                vp = struct.unpack_from('>8h', rom, seg1 + (w1 & 0xFFFFFF))
                T.add(scope, 'viewport', 'scale %s translate %s (quarter pixels)' % (vp[0:3], vp[4:7]))
            if w0 >> 24 == 0xBC and (w0 & 0xFF) == 4:
                T.add(scope, 'clip ratio', '0x%04X at %d' % (w1 & 0xFFFF, (w0 >> 8) & 0xFFFF))
            if w0 >> 24 == 0xB8:
                break
    T.write(out)
    print('static: %d typed display lists and %d named segment-1 lists -> %s' % (lists, len(names), out))


CONSTANT = re.compile(r'^(G_\w+|TEXEL[01]|SHADE|PRIMITIVE|ENVIRONMENT|COMBINED|CENTER|SCALE|NOISE|K[45]|ENV_ALPHA|'
                      r'SHADE_ALPHA|PRIMITIVE_ALPHA|TEXEL[01]_ALPHA|COMBINED_ALPHA|LOD_FRACTION|PRIM_LOD_FRAC|'
                      r'gDisplayListHead|GPACK_RGBA5551|GPACK_ZDZ|NULL|sizeof|Gfx|Mtx|Vtx|u8|u16|u32|s32|f32)$')


def code(fork, out):
    T, sites = Tally(), 0
    for dp, dn, fn in os.walk(os.path.join(fork, 'src')):
        for f in sorted(fn):
            if not f.endswith('.c'):
                continue
            path = os.path.join(dp, f)
            unit = os.path.relpath(path, os.path.join(fork, 'src')).replace('\\', '/')
            if re.match(r'^37[0-9A-F]{3}\.c$', unit):
                continue
            txt = re.sub(r'/\*.*?\*/', '', open(path, encoding='utf-8', errors='replace').read(), flags=re.S)
            func = '(file scope)'
            for line in txt.split('\n'):
                m = re.match(r'^[A-Za-z_][\w \*]*\b([A-Za-z_]\w*)\s*\([^;]*\)\s*\{', line)
                if m:
                    func = m.group(1)
                for mm in re.finditer(r'\b(g(s?)(SP|DP)\w+)\s*\(', line):
                    rest, depth, i = line[mm.end():], 1, 0
                    while i < len(rest) and depth:
                        depth += {'(': 1, ')': -1}.get(rest[i], 0)
                        i += 1
                    name = re.sub(r'^gs', 'g', mm.group(1))
                    kind = 'static data' if mm.group(2) else 'built per frame'
                    T.add('code all', 'macro (%s)' % kind, name)
                    T.add('code ' + unit, 'macro (%s)' % kind, name)
                    T.add('code ' + unit, 'function', func)
                    if not mm.group(2) and [x for x in re.findall(r'[A-Za-z_]\w*', rest[:i - 1]) if not CONSTANT.match(x)]:
                        T.add('code all', 'computed arguments', name)
                    sites += 1
    T.write(out)
    print('code: %d GBI macro sites in the game\'s C -> %s' % (sites, out))


def runtime(fork, d, out):
    syms = open(os.path.join(fork, 'symbol_addrs.txt'), encoding='utf-8').read()
    addr = lambda n: int(re.search(r'^%s = 0x([0-9A-Fa-f]+);' % n, syms, re.M).group(1), 16) & 0x00FFFFFF
    buffers = [(addr('gFramebuffer0'), 'framebuffer 0'), (addr('gFramebuffer1'), 'framebuffer 1'),
               (addr('gDepthBuffer'), 'depth buffer')]

    def image_class(p):
        for lo, n in buffers:
            if lo <= p < lo + 320 * 240 * 2:
                return n
        return 'elsewhere'

    T = Tally()
    names = sorted(f[6:-4] for f in os.listdir(d) if f.startswith('rdram_') and f.endswith('.bin'))
    for name in names:
        ram = open(os.path.join(d, 'rdram_%s.bin' % name), 'rb').read()
        data_ptr, = struct.unpack_from('>I', open(os.path.join(d, 'task_%s.bin' % name), 'rb').read(), 0x30)
        scope, seg, stack = 'runtime ' + name, [0] * 16, []
        pc, depth, deepest, steps, inside, branches = data_ptr & 0x00FFFFFF, 0, 0, 0, 0, 0
        while steps < 200000:
            steps += 1
            w0, w1 = words(ram, pc)
            op = w0 >> 24
            T.note(scope, w0, w1)
            T.note('runtime all', w0, w1)
            if op == 0x01 and depth > 0 and not ((w0 >> 16) & 1):
                inside += 1
            if op == 0xBC and (w0 & 0xFF) == 6:
                seg[((w0 >> 8) & 0xFFFF) // 4] = w1 & 0x00FFFFFF
            if op in (0xFD, 0xFE, 0xFF):
                key = {0xFD: 'texture image in', 0xFE: 'depth image in', 0xFF: 'colour image in'}[op]
                where = image_class((seg[(w1 >> 24) & 0xF] + (w1 & 0x00FFFFFF)) & 0x00FFFFFF)
                T.add(scope, key, where)
                T.add('runtime all', key, where)
            pc += 8
            if op == 0x06:
                if not ((w0 >> 16) & 0xFF):
                    stack.append(pc)
                    depth += 1
                    deepest = max(deepest, depth)
                else:
                    branches += 1
                pc = (seg[(w1 >> 24) & 0xF] + (w1 & 0x00FFFFFF)) & 0x00FFFFFF
            elif op == 0xB8:
                if not stack:
                    break
                pc = stack.pop()
                depth -= 1
        T.add(scope, 'walk', 'commands', steps)
        T.add(scope, 'walk', 'deepest call', deepest)
        T.add(scope, 'walk', 'branches followed', branches)
        T.add('runtime all', 'walk', 'branches followed', branches)
        T.add(scope, 'walk', 'modelview matrices loaded inside a called list', inside)
        T.add('runtime all', 'walk', 'modelview matrices loaded inside a called list', inside)
        print('runtime %s: %d commands, calls %d deep, %d branches, %d modelview loads inside called lists'
              % (name, steps, deepest, branches, inside))
    T.add('runtime all', 'walk', 'frames', len(names))
    T.write(out)
    print('runtime: %d frames -> %s' % (len(names), out))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] in ('static', 'code'):
        (static if a[0] == 'static' else code)(a[1], a[2])
    elif len(a) == 4 and a[0] == 'runtime':
        runtime(a[1], a[2], a[3])
    else:
        sys.exit(__doc__)
