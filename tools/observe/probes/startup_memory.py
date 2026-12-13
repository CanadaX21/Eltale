"""startup_memory: what the original game puts in RAM from power-on until the first mode loads the intro overlay.
Class: natural (power-on, no input).

**The claims** (docs/MEMORY.md):
- "Loading", the boot: the first DMAs after power-on, in order, are the sequence bank's header and both
  bank files into the audio heap (0x8037B600-0x80380250), the Controller Pak manager to 0x80100000, the text
  palettes, the font sheet (0x803245A0), segment 1, the spell bank (0x800C0000) and the resident bank (0x8039ADB0).
  Then the outer loop's set-up loads Brian's model, the item icons' palettes, the text palettes and the font sheet
  again, and the first mode loads the intro overlay.
- The same paragraph: 31 DMA buffers of 0x500 bytes, 0x8035DD40-0x80367840, allocated one after another by
  `__amDmaNew`; the 32nd has no memory.
- "One allocator": 321,440 of the audio heap's 425,984 bytes are allocated at start-up.

**What the run adds** (recorded; the docs do not state it): how much `InitAudio` itself allocates, and which calls
allocate the rest before the intro. A write watchpoint on the heap's cursor from `InitAudio`'s return names them.
Under ares's recompiler a watchpoint stop falls at the start of the next block, so a stop after an allocation is
reported in the allocator's caller, after its return: the stops name the callers of `alHeapAlloc`.

**The positive control:** RAM at `osPiStartDma` and `InitAudio` equals the ELF's bytes, so the build's addresses
are the running ROM's.

**What it does not show:** anything after the intro overlay's first DMA (the title, play: probe `unused_ram`), or
the audio heap's use during play."""
import hashlib
import struct

NAME = 'startup_memory'
CLASS = 'natural'
CLAIMS = ['docs/MEMORY.md, "Loading": the boot DMAs in order; 31 DMA buffers of 0x500 from 0x8035DD40, '
          'the 32nd with no memory',
          'docs/MEMORY.md, "One allocator": 321,440 of 425,984 bytes allocated at start-up']

# the claims' numbers, as docs/MEMORY.md gives them
HEAP_LEN, HEAP_USED = 425984, 321440
BANKS = (0x8037B600, 0x80380250)
ORDER = [('the bank data', lambda v: BANKS[0] <= v < BANKS[1]), ('the Controller Pak manager', 0x80100000),
         ('the font sheet', 0x803245A0), ('the spell bank', 0x800C0000), ('the resident bank', 0x8039ADB0)]
FONT = 0x803245A0
BUF_FIRST, BUF_SIZE, BUF_COUNT = 0x8035DD40, 0x500, 31


def run(s, b, rep):
    r = s.r
    OSPI, INITA = b.addr('osPiStartDma'), b.addr('InitAudio')
    HEAP, HEAPMEM = b.addr('gAudioHeap'), b.addr('gAudioHeapMemory')
    heap_t = b.layout(b.var_type('gAudioHeap'), sdk=('PR/libaudio.h',))
    CUR = HEAP + heap_t.member('cur').offset
    OVL = b.elf.by_name['.intro_overlay']['addr']
    BUFS = b.addr('dmaBuffs')
    buf_t = b.layout('AMDMABuffer', sdk=('PR/libaudio.h',))
    nbufs = b.elf.sym('dmaBuffs')['size'] // buf_t.size

    def heap():
        return b.decode(heap_t, r.read(HEAP, heap_t.size))

    r.break_at(OSPI)
    r.break_at(INITA)
    st = s.next()
    ret, prev, first = None, None, True
    steps, dmas, h_init, h_ovl = [], [], None, None
    while True:
        if st.kind == 'watch':
            cur = r.u32(CUR)
            steps.append((prev, cur, st.pc))
            prev = cur
            st = s.next()
            continue
        if st.pc == INITA:
            ret = r.regs()['ra']
            rep.note('InitAudio called from %s' % b.label(ret))
            r.unbreak(INITA)
            r.break_at(ret)
            st = s.next()
            continue
        if ret is not None and st.pc == ret:
            h_init = heap()
            r.unbreak(ret)
            ret = None
            if r.point(2, CUR, 4) != 'OK':
                rep.check('the write watchpoint on the heap cursor', False, 'refused')
            prev = h_init['cur']
            st = s.next()
            continue
        if st.pc == OSPI:
            regs = r.regs()
            va, n = struct.unpack('>II', r.read(regs['sp'] + 0x10, 8))
            if first:
                first = False
                for name in ('osPiStartDma', 'InitAudio'):
                    a, size = b.addr(name), b.elf.sym(name)['size']
                    ram, mine = r.read(a, size), b.elf.bytes_at(a, size)
                    rep.check('positive control: %s' % name, ram == mine, 'RAM sha256 %s, the ELF\'s %s (%d bytes)' % (
                        hashlib.sha256(ram).hexdigest()[:16], hashlib.sha256(mine).hexdigest()[:16], size))
            dmas.append((va, n, regs['a3'] & 0x0FFFFFFF))
            if va == OVL:
                h_ovl = heap()
                break
            st = s.next(at=OSPI)
            continue
        rep.note('an unexpected stop: %r at %s' % (st, b.label(st.pc)))
        st = s.next()
    r.point(2, CUR, 4, on=False)

    # the heap
    if h_init is not None:
        rep.record('InitAudio allocates', '%d bytes (the cursor at 0x%08X on its return)' % (
            h_init['cur'] - h_init['base'], h_init['cur']))
    rep.check('the heap at start-up (MEMORY.md)', h_ovl is not None and h_ovl['base'] == HEAPMEM
              and h_ovl['len'] == HEAP_LEN and h_ovl['cur'] - h_ovl['base'] == HEAP_USED,
              'at the intro overlay\'s first DMA: base 0x%08X (gAudioHeapMemory 0x%08X), len %d, %d allocated' % (
                  h_ovl['base'], HEAPMEM, h_ovl['len'], h_ovl['cur'] - h_ovl['base']) if h_ovl else 'not reached')
    total = sum(c - p for p, c, _ in steps if p is not None)
    rep.record('the allocations after InitAudio', '%d steps, %d bytes; each stop names the allocator\'s caller' % (
        len(steps), total))
    for p, c, pc in steps:
        rep.detail('  0x%08X -> 0x%08X  +%-6d %s' % (p, c, c - p, b.label(pc)))
    # the DMA buffers
    bufs = []
    for i in range(nbufs):
        rec = b.decode(buf_t, r.read(BUFS + i * buf_t.size, buf_t.size))
        bufs.append(rec['ptr'])
    want = [BUF_FIRST + i * BUF_SIZE for i in range(BUF_COUNT)]
    rep.check('the DMA buffers (MEMORY.md)', bufs[:BUF_COUNT] == want and all(p == 0 for p in bufs[BUF_COUNT:]),
              '%d entries in dmaBuffs; the first %d at 0x%08X + 0x%X each; the rest null: %s' % (
                  nbufs, BUF_COUNT, BUF_FIRST, BUF_SIZE, all(p == 0 for p in bufs[BUF_COUNT:])))
    # the DMA order
    loads = [v for v, _, _ in dmas]
    idx = []
    for name, test in ORDER:
        f = test if callable(test) else (lambda v, w=test: v == w)
        hit = next((i for i in range(len(loads)) if f(loads[i])), None)
        idx.append((name, hit))
    last_res = idx[-1][1]
    again = next((i for i in range(last_res + 1, len(loads)) if loads[i] == FONT), None) if last_res is not None else None
    idx.append(('the font sheet again', again))
    idx.append(('the intro overlay', len(loads) - 1 if loads and loads[-1] == OVL else None))
    pos = [i for _, i in idx]
    rep.check('the boot DMAs\' order (MEMORY.md)', None not in pos and pos == sorted(pos) and len(set(pos)) == len(pos),
              '; '.join('%s at %s' % (n, i) for n, i in idx))
    for i, (v, n, rom) in enumerate(dmas):
        rep.detail('  DMA %2d  ram 0x%08X  0x%-6X bytes  rom 0x%07X  %s' % (i, v, n, rom, b.label(v)))
