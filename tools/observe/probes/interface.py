"""interface: what ares's GDB server does for the kit, tried against the server itself on the machine that runs the
probes. Class: emu (these are the emulator's properties, not the game's). Run it first on a new ares build: every
other probe relies on what it checks.

**What it tries,** from power-on (the guard's stop at the entry), and what ares v148 gives:
- registers: 64-bit in the `g` packet; a register written, read back, restored (`P`);
- a write watchpoint over a 16-byte range (`gAudioHeap`): it stops at the first CPU write into the range, the boot
  entry's `.bss` clear. One continue can bring more than one stop reply (one on Windows, two on Linux in the same
  run): the client keeps the extras;
- read (`Z3`) and access (`Z4`) watchpoints on `gAudioHeap.cur`: each stops at the next CPU access. Where the stop
  falls: under the recompiler (the default), at the start of the next block after the access; under the interpreter
  (`--interpreter`), on the instruction after it;
- execution breakpoints (`osPiStartDma`) and resuming from them: one stop per call, consecutive stops carrying
  different transfers;
- memory reads: the bytes of `osPiStartDma` equal the ELF's; a read of 2 or 4 bytes at an address not aligned to its
  size comes back from the server as the aligned access's bytes, and the client's read (an aligned span, sliced) is
  right;
- a memory write into RAM docs/MEMORY.md shows unused (0x803AC860), read back, restored;
- **DMA writes are not seen:** a write watchpoint over the font sheet's 0x4000 bytes while the DMA that fills them
  runs gives no stop, though the range's bytes change. Watchpoints see the CPU's accesses only, so a probe of
  memory use logs the DMAs at `osPiStartDma` and checks RAM over time.

Nothing is kept of memory but hashes and whether bytes changed."""
import hashlib
import struct

from pad import Pad

NAME = 'interface'
CLASS = 'emu'
CLAIMS = ['docs/OBSERVING.md, "What ares\'s debugger gives": each property listed there']

UNUSED_WORD = 0x803AC860     # docs/MEMORY.md, Unused RAM: 0x803AC860-0x803B5000
FONT, FONT_SIZE = 0x803245A0, 0x4000


def run(s, b, rep):
    r = s.r
    rep.record('qSupported', r.supported)
    n = r.g_packet_bytes()
    rep.check('registers are 64-bit', n >= 38 * 8, '%d bytes in the g packet' % n)
    old = r.regs()['t0']
    pkt = r.set_reg('t0', old ^ 0x5A5A5A5A)
    back = r.regs()['t0']
    r.set_reg('t0', old)
    rep.check('register write', back == old ^ 0x5A5A5A5A and r.regs()['t0'] == old,
              'written with %s, read back, restored' % pkt)

    HEAP = b.addr('gAudioHeap')
    heap_t = b.layout(b.var_type('gAudioHeap'), sdk=('PR/libaudio.h',))
    CUR = HEAP + heap_t.member('cur').offset
    rep.record('Z2 over gAudioHeap (16 bytes)', r.point(2, HEAP, heap_t.size))
    st = s.next()
    rep.check('a range watchpoint stops on a CPU write', st.kind == 'watch' and HEAP <= (st.addr or 0) < HEAP + heap_t.size,
              '%s on 0x%08X at %s; %d more stop replies for that continue' % (
                  st.watch, st.addr or 0, b.label(st.pc), len(r.extra_stops)))
    r.point(2, HEAP, heap_t.size, on=False)
    for kind, name, reply in ((3, 'read', 'rwatch'), (4, 'access', 'awatch')):
        rep.record('Z%d on gAudioHeap.cur' % kind, r.point(kind, CUR, 4))
        st = s.next()
        rep.check('%s %s watchpoint stops' % ('an' if name[0] in 'aeiou' else 'a', name), st.watch == reply and st.addr == CUR,
                  '%s at %s (%s)' % (st.watch, b.label(st.pc), 'the interpreter: the instruction after the access'
                                     if s.interpreter else 'the recompiler: the start of the next block'))
        r.point(kind, CUR, 4, on=False)

    OSPI = b.addr('osPiStartDma')
    r.break_at(OSPI)
    st = s.next()
    seen, font_before, font_dma, watched = [], None, None, None
    while st.pc == OSPI or st.kind == 'watch':
        if st.kind == 'watch':
            if font_before is not None and FONT <= (st.addr or 0) < FONT + FONT_SIZE:
                watched = (watched or 0) + 1
            st = s.next()
            continue
        regs = r.regs()
        va, size = struct.unpack('>II', r.read(regs['sp'] + 0x10, 8))
        seen.append((va, size, regs['a3']))
        if len(seen) == 1:
            ram, mine = r.read(OSPI, 0x40), b.elf.bytes_at(OSPI, 0x40)
            rep.check('memory read (aligned)', ram == mine, 'osPiStartDma\'s first 0x40 bytes: sha256 %s' %
                      hashlib.sha256(ram).hexdigest()[:16])
            for n_, off in ((2, 1), (4, 2)):
                a = OSPI + off
                raw, fixed = r.read_raw(a, n_), r.read(a, n_)
                want, aligned = b.elf.bytes_at(a, n_), b.elf.bytes_at(a & ~(n_ - 1), n_)
                rep.check('an unaligned %d-byte read' % n_, fixed == want,
                          'the server returns %s; the client\'s read is right' % (
                              'the aligned access\'s bytes' if raw == aligned and raw != want else
                              ('the right bytes' if raw == want else 'other bytes')))
            o = r.read(UNUSED_WORD, 4)
            r.write(UNUSED_WORD, bytes(x ^ 0xA5 for x in o))
            ok = r.read(UNUSED_WORD, 4) == bytes(x ^ 0xA5 for x in o)
            r.write(UNUSED_WORD, o)
            rep.check('memory write', ok and r.read(UNUSED_WORD, 4) == o, '0x%08X written, read back, restored' %
                      UNUSED_WORD)
        if va == FONT and font_before is None:
            font_before = hashlib.sha256(r.read(FONT, FONT_SIZE)).digest()
            font_dma = len(seen) - 1
            rep.record('Z2 over the font sheet (0x4000 bytes)', r.point(2, FONT, FONT_SIZE))
        elif font_before is not None:
            changed = hashlib.sha256(r.read(FONT, FONT_SIZE)).digest() != font_before
            r.point(2, FONT, FONT_SIZE, on=False)
            rep.check('a DMA\'s writes are not seen by a watchpoint', changed and not watched,
                      'DMA %d filled the range (changed: %s); watchpoint stops while it ran: %d' % (
                          font_dma, changed, watched or 0))
            break
        st = s.next(at=OSPI)
    dup = sum(1 for x, y in zip(seen, seen[1:]) if x == y)
    rep.check('resuming from a breakpoint', len(seen) > 2 and dup == 0,
              '%d stops at osPiStartDma, %d consecutive ones with the same transfer' % (len(seen), dup))
    r.unbreak(OSPI)
    # the controller the game sees (osContInit's status for port 1), with ares's input driver None
    cs_t = b.layout('OSContStatus', sdk=('PR/os.h',))
    cs = b.decode(cs_t, r.read(b.addr('gContStatus'), cs_t.size))
    bits = r.read(b.addr('gControllerBits'), 1)[0]
    rep.check('a standard controller with a pak in port 1', bool(bits & 1) and cs['type'] == 0x0005
              and bool(cs['status'] & 0x01) and cs['errno'] == 0, 'gControllerBits 0x%02X; gContStatus[0]: type 0x%04X (CONT_TYPE_NORMAL 0x0005), '
              'status 0x%02X (CONT_CARD_ON 0x01), errno %d' % (bits, cs['type'], cs['status'], cs['errno']))
    # input: Start pressed during the intro reaches the title (AUDIO.md: the title that Start skips to)
    pad = Pad(s)
    mode_addr, splash, title = b.addr('gGameMode'), b.define('MODE_SPLASH'), b.define('MODE_TITLE')
    start = pad.button('START_BUTTON')
    st = dict(polls=0, splash_at=None, pressed=None, title_at=None)

    def poll(stop):
        st['polls'] += 1
        mode = struct.unpack('>H', r.read(mode_addr, 2))[0]
        if mode == splash and st['splash_at'] is None:
            st['splash_at'] = st['polls']
        if mode == title:
            st['title_at'] = st['polls']
            return True
        press = st['splash_at'] is not None and st['splash_at'] + 120 <= st['polls'] < st['splash_at'] + 123
        if press and st['pressed'] is None:
            st['pressed'] = st['polls']
        pad.give(start if press else 0)
        return st['polls'] > 3000

    pad.arm()
    s.run({pad.site: poll, OSPI: lambda stop: False, 'watch': lambda stop: False})
    pad.disarm()
    ok = st['title_at'] is not None and st['pressed'] is not None and st['title_at'] - st['pressed'] < 300
    rep.check('input reaches the game', ok, 'Start held for 3 polls from poll %s (%s polls into MODE_SPLASH); '
              'MODE_TITLE at poll %s' % (st['pressed'], 120 if st['pressed'] else None, st['title_at']))
    rep.record('exception stops', ', '.join('%s %s' % (e['reply'], e['where']) for e in s.exceptions) or 'none')
