"""frame_pools.py: each built frame's use of its two fixed pools (docs/VIEW.md, "The frame block"), read at the end of
every `BuildFrame`.

**What the game does.** A frame's block (`FrameDynamic`) holds a pool of `MATRIX_POOL_SIZE` (550) matrices and a
display list of 2,560 commands (`glist[0xA00]`, src/system/system_types.h).
- Every frame loop sets `gMatrixHead` to 0, and every draw takes the next matrix. Four kinds of effect stop at
  `EFFECT_MATRIX_LIMIT` (486); everything else takes its matrices unchecked, and a 551st would write over the
  block's look-at and then its display list.
- `BuildFrame` stores the frame's display-list length in `gDisplayListLength`, and the longest so far in
  `gLongestDisplayList`. Nothing checks either against 2,560.

**How it reads them.** A breakpoint on the instruction after `BuildFrame`'s store to `gDisplayListLength`, found in the
build's code, stops once per built frame. By then the frame's draws are done, so `gMatrixHead` and
`gDisplayListLength` are its totals, read in one batch with the retrace count. The largest of each, and where it
came, is recorded, with how many frames reached `EFFECT_MATRIX_LIMIT`.

**The positive control.** The run starts at power-on, so the instrument sees every frame. Its largest display list
must therefore equal the game's own running maximum, `gLongestDisplayList`, read at the end.

**What it costs and does not show.** One stop per built frame (at most 30 a second in the field). The figures are a
run's peaks, not the game's maximum."""
import struct

DISPLAY_LIST = 0xA00          # FrameDynamic.glist[0xA00] (src/system/system_types.h; VIEW.md: 2,560 commands)


class FramePools:
    def __init__(self, b):
        self.b = b
        s = b.elf.sym('BuildFrame')
        code = b.elf.bytes_at(s['value'], s['size'])
        target, hi, sites = b.addr('gDisplayListLength'), {}, []
        for i in range(0, len(code) - 4, 4):
            w = struct.unpack('>I', code[i:i + 4])[0]
            op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 0x0F:
                hi[rt] = imm << 16
            elif op == 0x2B and rs in hi and (hi[rs] + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF == target:
                sites.append(s['value'] + i + 4)
        if len(sites) != 1:
            raise RuntimeError('BuildFrame: %d stores to gDisplayListLength found, not one' % len(sites))
        self.site = sites[0]
        self.head, self.length = b.addr('gMatrixHead'), b.addr('gDisplayListLength')
        self.longest = b.addr('gLongestDisplayList')
        self.pool, self.limit = b.define('MATRIX_POOL_SIZE'), b.define('EFFECT_MATRIX_LIMIT')
        self.frames, self.at_limit = 0, 0
        self.peak_mtx = self.peak_dl = None       # (value, retrace, where)
        self.parts = []                            # [label, frames, at limit, peak matrices, peak commands]: mark()

    def mark(self, label):
        """From here on, keep this part of the run's peaks too, under `label` (a battle, say)."""
        self.parts.append([label, 0, 0, None, None])

    def cmds(self, vi):
        return ['m%x,4' % self.head, 'm%x,4' % self.length, 'm%x,4' % vi]

    def take(self, replies, where):
        """One frame's reads (the answers to cmds()); returns the retrace. `where()` is asked only at a new peak."""
        m, n, t = (int(x, 16) for x in replies)
        self.frames += 1
        if m >= self.limit:
            self.at_limit += 1
        if self.peak_mtx is None or m > self.peak_mtx[0]:
            self.peak_mtx = (m, t, where())
        if self.peak_dl is None or n > self.peak_dl[0]:
            self.peak_dl = (n, t, where())
        if self.parts:
            p = self.parts[-1]
            p[1] += 1
            p[2] += m >= self.limit
            if p[3] is None or m > p[3][0]:
                p[3] = (m, t)
            if p[4] is None or n > p[4][0]:
                p[4] = (n, t)
        return t

    def report(self, rep, r):
        if not self.frames:
            rep.check('the frames built seen (VIEW.md)', False, 'no stop at BuildFrame in the run')
            return
        longest = r.u32(self.longest)
        rep.check('every frame seen: the longest display list is the game\'s own gLongestDisplayList (the positive '
                  'control)', longest == self.peak_dl[0], 'the instrument\'s %d, gLongestDisplayList %d' % (
                      self.peak_dl[0], longest))
        m, t, w = self.peak_mtx
        rep.check('at most %d matrices in a frame (VIEW.md, MATRIX_POOL_SIZE)' % self.pool, m <= self.pool,
                  'at most %d, at retrace %d (%s)' % (m, t, w))
        n, t, w = self.peak_dl
        rep.check('at most %d display-list commands in a frame (VIEW.md, glist)' % DISPLAY_LIST, n <= DISPLAY_LIST,
                  'at most %d, at retrace %d (%s)' % (n, t, w))
        rep.record('the frame pools', '%d frames built; %d of them at or past EFFECT_MATRIX_LIMIT (%d)' % (
            self.frames, self.at_limit, self.limit))
        for label, n, lim, pm, pd in self.parts:
            rep.record('the frame pools in %s' % label, '%d frames; at most %d matrices (retrace %d) and %d commands '
                       '(retrace %d); %d at or past EFFECT_MATRIX_LIMIT' % ((n,) + pm + pd + (lim,)) if n else
                       'no frame')
