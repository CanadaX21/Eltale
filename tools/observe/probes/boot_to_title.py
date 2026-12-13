"""boot_to_title: the original game from power-on with no input, through the intro to the title and 10 seconds of
emulated time into it: every DMA, the RAM docs/MEMORY.md shows unused, and the audio heap. Class: natural.

**The claims** (docs/MEMORY.md, "Unused RAM", whose run with no input is this one, and "Loading", the boot's figures):
- no DMA reaches the three unused ranges (0x803AC860-0x803B5000 above the inventory palette, 0x802BB4D0-0x802DA800
  above the largest boss file, 0x80295AB0-0x802A0000 above the largest monster set) or the audio heap's top
  (0x80381550-0x8039ADB0), and nothing else writes them;
- the audio heap's cursor does not move after start-up (0x80381550);
- 61 transfers of game code and data before the title (every DMA but the audio samples' into the DMA buffers).
- At each sample transfer, the audio DMA buffers in use and the transfers in the audio frame (`audio_dma.py`):
  at most 31 in use at once (the 32nd buffer has no memory) and at most 32 transfers in a frame
  (`audDMAIOMesgBuf`'s entries), with the peaks recorded (docs/AUDIO.md's hazard table; its "Measured use, not limits"
  gives the runs' peaks).
- The audio players' event queues read right, each one's peak recorded (`event_queues.py`).
- docs/AUDIO.md, "What plays where": the intro's song starts some seconds into `MODE_SPLASH`.
- Recorded, not judged (emulator figures, which differed by one between two runs with different Vulkan drivers): the
  title about 132 s after power-on, after about 2,060 DMAs; the 760th DMA about 62 s in, in the intro (where an
  earlier run, stopped at every DMA, ended). The times are emulated: `__osViIntrCount`, the retraces counted by
  libultra, 60 a second.

**How it runs without stopping every frame:** a write watchpoint on `gGameMode` stops at each change of mode, a
breakpoint at `osPiStartDma` at each DMA, and the client interrupts the run about once a second of host time to
read the emulated time; the run ends at the first check 10 seconds after the title.

**The canaries are the probe's instrument, not a state of the game.** At the guard's stop, before the boot entry's
first instruction, the probe writes a pattern into each of the four ranges, each word derived from its own address
(so a writer that put back what it found elsewhere would still be caught). At the end it reads every word back. A
watchpoint would see only the CPU's writes; the canaries see every writer, the DMAs and the RSP's included. The DMAs
are logged at `osPiStartDma`.

**What it does not show:** anything the game does once there is input (the new game, play, the Pak manager, saving);
those are other probes'."""
import struct

from audio_dma import AudioDma
from event_queues import EventQueues

NAME = 'boot_to_title'
CLASS = 'natural'
CLAIMS = ['docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused in the run from power-on with no '
          'input to the title and past it; the heap\'s cursor unmoved',
          'docs/MEMORY.md, "Loading": 61 transfers of game code and data before the title; the title about 132 s after '
          'power-on, after about 2,060 DMAs; the 760th DMA in the intro (recorded)',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in one '
          'audio frame, in this run (the peaks recorded)',
          'docs/AUDIO.md, "What plays where": the intro\'s song starts some seconds into MODE_SPLASH']

RANGES = [(0x803AC860, 0x803B5000, 'above the inventory palette'),
          (0x802BB4D0, 0x802DA800, 'above the largest boss file'),
          (0x80295AB0, 0x802A0000, 'above the largest monster set'),
          (0x80381550, 0x8039ADB0, 'the audio heap\'s top')]
HEAP_CUR = 0x80381550
LOADS_TO_TITLE = 61   # MEMORY.md, Loading
NTH_DMA = 760          # MEMORY.md, Loading: where the earlier run ended
AFTER_TITLE = 10       # seconds run on into the title
LIMIT = 300            # seconds: the run stops here even without the title (its check then fails)
SAMPLE_BUFFERS = (0x8035DD40, 0x80367840)   # the audio DMA buffers (MEMORY.md): a sample's transfer
CHUNK = 0x800


def pattern(lo, hi):
    return b''.join(struct.pack('>I', ((a * 0x9E3779B1) ^ 0x5EED0B1E) & 0xFFFFFFFF) for a in range(lo, hi, 4))


def run(s, b, rep):
    r = s.r
    for lo, hi, _ in RANGES:
        data = pattern(lo, hi)
        for o in range(0, len(data), CHUNK):
            r.write(lo + o, data[o:o + CHUNK])
    rep.record('canaries written', '%d bytes in %d ranges, at the entry' % (sum(h - l for l, h, _ in RANGES), len(RANGES)))
    OSPI = b.addr('osPiStartDma')
    mode_addr, title = b.addr('gGameMode'), b.define('MODE_TITLE')
    vi = b.addr('__osViIntrCount')
    HEAP = b.addr('gAudioHeap')
    cur_off = b.layout(b.var_type('gAudioHeap'), sdk=('PR/libaudio.h',)).member('cur').offset
    st = dict(dmas=[], into=[], title=None, modes=[], checks=0, started=False, song=None)
    song_at, opening = b.addr('gMusicPlaying'), b.define('SONG_OPENING')
    audio, queues = AudioDma(b), EventQueues(b)
    names = dict((b.define(m), m) for m in ('MODE_NONE', 'MODE_GAMEPLAY', 'MODE_MENU', 'MODE_TITLE', 'MODE_SPLASH'))

    def where():
        m = st['modes'][-1][0] if st['modes'] else None
        return 'before the first gGameMode' if m is None else names.get(m, 'gGameMode %d' % m)

    def on_dma(stop):
        regs = r.regs()
        sample = audio.is_sample(regs)
        got = r.batch(['m%x,8' % (regs['sp'] + 0x10), 'm%x,4' % vi, 'm%x,1' % song_at] + (audio.cmds() if sample else []))
        va, n = struct.unpack('>II', bytes.fromhex(got[0].decode()))
        retraces = int(got[1], 16)
        st['dmas'].append((va, n, retraces))
        song = int(got[2], 16)
        if song == opening and st['song'] is None:             # gMusicPlaying is 0, a song's number, until the boot sets it
            st['song'] = (song, retraces, where())
        if sample:
            audio.take(got[3:], va, regs['a3'], retraces, where)
        for lo, hi, what in RANGES:
            if va < hi and va + n > lo:
                st['into'].append('DMA %d: 0x%08X+0x%X into %s' % (len(st['dmas']) - 1, va, n, what))
        return done(retraces)

    def done(retraces):
        if retraces >= LIMIT * 60:
            return True
        return st['title'] is not None and retraces >= st['title'][1] + AFTER_TITLE * 60

    def on_mode(stop):                       # a write of gGameMode (a write watchpoint on it)
        mode = struct.unpack('>H', r.read(mode_addr, 2))[0]
        retraces = r.u32(vi) if st['started'] else None     # the boot's .bss clear writes gGameMode first
        if st['started'] and queues.r is None:
            queues.arm(r)                                   # the boot has set the audio players up
        st['started'] = True
        if not st['modes'] or st['modes'][-1][0] != mode:
            st['modes'].append((mode, retraces))
        if mode == title and st['title'] is None:
            st['title'] = (len(st['dmas']), retraces)
        return False

    def on_time(stop):                       # the client's interrupt, about once a second of host time
        st['checks'] += 1
        return done(r.u32(vi))

    r.break_at(OSPI)
    if r.point(2, mode_addr, 2) != 'OK':
        rep.check('a write watchpoint on gGameMode', False, 'refused')
    r.interrupt_after = 1.0
    s.run({OSPI: on_dma, 'watch': on_mode, 'interrupt': on_time})
    r.interrupt_after = None
    retraces = r.u32(vi)
    r.point(2, mode_addr, 2, on=False)
    r.unbreak(OSPI)

    rep.record('the modes, in order', ', '.join('%d from %s' % (m, 'the .bss clear' if v is None else 'retrace %d' % v)
                                                 for m, v in st['modes']))

    def counts(limit):
        ds = [d for d in st['dmas'] if d[2] < limit]
        smp = sum(1 for va, n, _ in ds if SAMPLE_BUFFERS[0] <= va < SAMPLE_BUFFERS[1])
        return len(ds), len(ds) - smp, smp
    if st['title']:
        n, loads, smp = counts(st['title'][1])
        rep.record('to the first write of MODE_TITLE', '%d DMAs (%d of game code and data, %d audio samples); %.1f s '
                   'emulated (%d retraces) (MEMORY.md: about 132 s, about 2,060 DMAs; not judged)' % (
                       n, loads, smp, st['title'][1] / 60.0, st['title'][1]))
        rep.check('%d transfers of game code and data before the title (MEMORY.md)' % LOADS_TO_TITLE,
                  loads == LOADS_TO_TITLE, '%d before the first write of MODE_TITLE' % loads)
    if len(st['dmas']) >= NTH_DMA:
        v = st['dmas'][NTH_DMA - 1][2]
        rep.record('the %dth DMA' % NTH_DMA, 'retrace %d, %.1f s emulated, %s (MEMORY.md: about 62 s in, in the intro; '
                   'not judged)' % (v, v / 60.0, 'before the title' if st['title'] and v < st['title'][1]
                                    else 'not before the title'))
    rep.check('the intro\'s song starts in MODE_SPLASH (AUDIO.md)', st['song'] is not None and st['song'][2] == 'MODE_SPLASH',
              'song %d from retrace %d, %.1f s after the mode began' % (st['song'][0], st['song'][1], (
                  st['song'][1] - next((v for m, v in st['modes'] if m == b.define('MODE_SPLASH') and v), 0)) / 60.0)
              if st['song'] else 'no song')
    rep.check('the title reached with no input', st['title'] is not None, 'MODE_TITLE %s' % (
        'at retrace %d' % st['title'][1] if st['title'] else 'not reached in %d s' % LIMIT))
    rep.record('the run', 'ended at retrace %d, %d DMAs in all, %d time checks by interrupt' % (
        retraces, len(st['dmas']), st['checks']))
    rep.record('unexpected stops', '; '.join(s.unexpected[:5]) or 'none')
    rep.check('no DMA into the unused ranges (MEMORY.md)', not st['into'], '; '.join(st['into'][:5]) or
              '%d DMAs, none overlapping the four ranges' % len(st['dmas']))
    for lo, hi, what in RANGES:
        want = pattern(lo, hi)
        got = b''.join(r.read(lo + o, min(CHUNK, hi - lo - o)) for o in range(0, hi - lo, CHUNK))
        bad = [lo + i for i in range(0, len(want), 4) if got[i:i + 4] != want[i:i + 4]]
        rep.check('canaries intact: %s (MEMORY.md)' % what, not bad, '0x%08X-0x%08X: %s' % (
            lo, hi, 'every word as written' if not bad else '%d words changed, the first at 0x%08X' % (len(bad), bad[0])))
    cur = r.u32(HEAP + cur_off)
    rep.check('the heap\'s cursor unmoved (MEMORY.md)', cur == HEAP_CUR, 'gAudioHeap.cur 0x%08X at the end (retrace %d)' % (
        cur, retraces))
    audio.report(rep)
    queues.report(rep)
    for i, (va, n, v) in enumerate(st['dmas']):
        rep.detail('  DMA %4d  retrace %5d  ram 0x%08X  0x%-6X bytes  %s' % (i, v, va, n, b.label(va)))
