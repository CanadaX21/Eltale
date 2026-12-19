"""audio_dma.py: the synthesizer's sample buffers (docs/AUDIO.md: "The synthesizer reads samples through `__amDma`"
and its hazard table), read at each transfer `__amDma` starts.

**What the game does** (src/audio/audio.c):
- `__amDmaNew` links 32 buffers (`dmaBuffs`) into a free list in index order and gives memory to the first 31, 0x500
  bytes each from 0x8035DD40; the 32nd keeps a NULL buffer.
- `__amDma` serves a read of sample data from a buffer in use that already holds it. Otherwise it takes the free
  list's head, links it into the used list (kept in ROM-address order) and starts its transfer with
  `osPiStartDma(&audDMAIOMesgBuf[nextDMA++], ...)`.
- `__clearAudioDMA`, once each audio frame, returns to the free list every buffer not used in the last three frames
  (each goes in after the list's head), then sets `nextDMA` to 0 and counts the frame in `audFrameCt`.

The buffer with no memory starts last in the free list, and freed buffers go in after the head, so it is taken only
when the other 31 are all in use: a 32nd buffer needed at once, whose transfer would write 0x500 bytes to address 0.
`audDMAIOMesgBuf` has 32 entries, so a 33rd transfer in one audio frame would run past it.

**How it reads them.** The probe already stops at `osPiStartDma` for every DMA. A stop whose return address lies in
`__amDma` is a sample transfer. That test does not depend on the destination, so it also catches a transfer into
the NULL buffer. At that stop the new buffer is already linked and `nextDMA` already counted, and the console is
halted. Two memory reads, sent in the same batch as the probe's own, give a consistent picture: `dmaState` with
`dmaBuffs` after it, and `nextDMA` with `audFrameCt`. Both lists are walked here, from those bytes. The number in use
rises only when `__amDma` takes a buffer, which always means a transfer and therefore a stop. The largest number seen
at these stops is therefore the run's true peak, not a sample of it.

**Self-checks.**
- At the first read, the 31 buffers' memory must tile 0x8035DD40-0x80367840 at 0x500 apart, and the 32nd's must be
  NULL: the positive control, MEMORY.md's figures read through this instrument.
- At every read, the two lists must hold the 32 buffers between them, each once, or the reading is wrong rather than
  the game.

**What it does not show.** The figures are a run's, not the game's maximum. The number of transfers in one audio
frame also depends on the frame's size, which follows the audio interface's timing, here ares's (AUDIO.md, "The
audio interface")."""
import struct
from collections import Counter

FIRST, PIECE = 0x8035DD40, 0x500          # MEMORY.md: 31 buffers of 0x500 bytes from 0x8035DD40
SDK = ('PR/libaudio.h',)


class AudioDma:
    def __init__(self, b):
        self.b = b
        amdma = b.elf.sym('__amDma')
        self.code = (amdma['value'], amdma['value'] + amdma['size'])
        self.state, self.buffs = b.addr('dmaState'), b.addr('dmaBuffs')
        B, S, L = (b.layout(t, sdk=SDK) for t in ('AMDMABuffer', 'AMDMAState', 'ALLink'))
        self.bsize = B.size
        self.n = b.elf.sym('dmaBuffs')['size'] // B.size
        self.o_next = B.member('node').offset + L.member('next').offset
        self.o_start, self.o_ptr = B.member('startAddr').offset, B.member('ptr').offset
        self.o_used, self.o_free = S.member('firstUsed').offset, S.member('firstFree').offset
        self.span = self.buffs + self.n * self.bsize - self.state
        self.next_dma, self.frame = b.addr('nextDMA'), b.addr('audFrameCt')
        self.transfers, self.levels = 0, Counter()
        self.peak = self.peak_reads = None        # (value, retrace, where)
        self.parts = []                            # [label, peak, peak_reads, transfers]: mark()
        self.frames = None                         # (first audio frame seen, last)
        self.control, self.bad, self.unmatched = None, [], []

    def mark(self, label):
        """From here on, keep this part of the run's peaks too, under `label` (a battle, say)."""
        self.parts.append([label, None, None, 0])

    def is_sample(self, regs):
        return self.code[0] <= regs['ra'] < self.code[1]

    def cmds(self):
        return ['m%x,%x' % (self.state, self.span), 'm%x,4' % self.next_dma, 'm%x,4' % self.frame]

    def _index(self, p):
        i, rem = divmod(p - self.buffs, self.bsize)
        return i if p and rem == 0 and 0 <= i < self.n else None

    def _walk(self, data, head):
        out, p = [], head
        while p:
            i = self._index(p)
            if i is None or i in out or len(out) > self.n:
                return out, 'a link to 0x%08X' % p
            out.append(i)
            p = struct.unpack_from('>I', data, self.buffs - self.state + i * self.bsize + self.o_next)[0]
        return out, None

    def take(self, replies, va, dev, t, where):
        """One sample transfer's reads (`replies`, the answers to cmds()), its destination `va` and ROM address `dev`,
        at retrace `t`; `where()` names the game's state, asked only at a new peak."""
        data = bytes.fromhex(replies[0].decode())
        reads, frame = int(replies[1], 16), int(replies[2], 16)
        self.transfers += 1
        self.frames = (self.frames or (frame, frame))[0], frame
        base = self.buffs - self.state

        def field(i, off):
            return struct.unpack_from('>I', data, base + i * self.bsize + off)[0]
        if self.control is None:
            ptrs = [field(i, self.o_ptr) for i in range(self.n)]
            want = [FIRST + i * PIECE for i in range(self.n - 1)] + [0]
            self.control = (ptrs == want, 'buffers 0-%d at 0x%08X-0x%08X, 0x%X apart; buffer %d: 0x%08X' % (
                self.n - 2, ptrs[0], ptrs[self.n - 2] + PIECE, ptrs[1] - ptrs[0], self.n - 1, ptrs[-1]) if ptrs == want
                else 'the buffers\' memory: ' + ' '.join('%08X' % p for p in ptrs))
        used, e1 = self._walk(data, struct.unpack_from('>I', data, self.o_used)[0])
        free, e2 = self._walk(data, struct.unpack_from('>I', data, self.o_free)[0])
        if e1 or e2 or sorted(used + free) != list(range(self.n)):
            if len(self.bad) < 5:
                self.bad.append('retrace %d: used %s, free %s%s' % (t, used, free, '; ' + (e1 or e2) if e1 or e2 else ''))
        mine = [i for i in used if field(i, self.o_ptr) == va]
        if va == 0 or not mine or field(mine[0], self.o_start) != dev & ~1:
            if len(self.unmatched) < 5:
                self.unmatched.append('retrace %d: a transfer to 0x%08X from ROM 0x%X, buffer %s' % (
                    t, va, dev, mine or 'none in use with that memory'))
        k = len(used)
        self.levels[k] += 1
        if self.peak is None or k > self.peak[0]:
            self.peak = (k, t, where())
        if self.peak_reads is None or reads > self.peak_reads[0]:
            self.peak_reads = (reads, t, where())
        if self.parts:
            p = self.parts[-1]
            p[3] += 1
            if p[1] is None or k > p[1][0]:
                p[1] = (k, t)
            if p[2] is None or reads > p[2][0]:
                p[2] = (reads, t)

    def report(self, rep):
        if not self.transfers:
            rep.check('the audio DMA buffers seen (AUDIO.md)', False, 'no transfer by __amDma in the run')
            return
        rep.check('the audio DMA buffers read right: the positive control (MEMORY.md)', self.control[0], self.control[1])
        rep.check('the audio DMA buffers\' two lists hold all %d at every transfer' % self.n, not self.bad,
                  '; '.join(self.bad) or '%d transfers, each with every buffer in one list once' % self.transfers)
        k, t, w = self.peak
        rep.check('at most %d audio DMA buffers in use at once, the one with no memory never taken (AUDIO.md)' % (
            self.n - 1), k <= self.n - 1 and not self.unmatched, '; '.join(self.unmatched) or
            'at most %d in use, at retrace %d (%s)' % (k, t, w))
        k, t, w = self.peak_reads
        rep.check('at most %d sample transfers in one audio frame (AUDIO.md, audDMAIOMesgBuf)' % self.n, k <= self.n,
                  'at most %d, at retrace %d (%s); emulator-dependent: a frame\'s size follows the audio interface\'s '
                  'timing' % (k, t, w))
        rep.record('the audio DMA buffers', '%d sample transfers by __amDma in audio frames %d-%d; buffers in use '
                   'just after each transfer: %s' % (self.transfers, self.frames[0], self.frames[1], ', '.join(
                       '%d: %d' % (lv, self.levels[lv]) for lv in sorted(self.levels))))
        for label, pk, pr, n in self.parts:
            rep.record('the audio DMA buffers in %s' % label, '%d sample transfers; at most %d in use (retrace %d), at '
                       'most %d transfers in one audio frame (retrace %d)' % ((n,) + pk + pr) if n else 'no transfer')
