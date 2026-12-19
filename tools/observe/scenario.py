"""scenario.py: the observation kit's runs that play the game: a plan of steps, input chosen by the game's state, the
memory instruments of docs/MEMORY.md, and the checks every such run ends with.

**The instruments** (as in `boot_to_title`):
- canaries in the four unused ranges, written at the entry and read back at the end (they catch every writer, the DMAs
  and the RSP included, which a watchpoint would not);
- every DMA logged at `osPiStartDma`, with its cartridge source named by the build's segments;
- at each of those that `__amDma` starts, the audio DMA buffers in use and the transfers in the audio frame
  (`audio_dma.py`), in the same batch of reads, so at no extra stop; a probe may leave it out (`audio=False`);
- the audio players' event queues, marked at the first change of mode and read at the end, so each queue's peak over
  the run comes at no stop (`event_queues.py`); a probe may leave them out (`events=False`);
- on request (`frames=True`), at the end of every built frame, the matrices and display-list commands it used
  (`frame_pools.py`): one stop per frame, which also serves as a point to consult the plan, so a step acts at other
  retraces than it would without it. It makes a run 1.5 to 3.5 times as long, so only the probes whose question it
  answers turn it on;
- the audio heap's cursor, read at the end.

**How a run proceeds.** A plan is a list of steps, each a function of the scenario and the emulated time (retraces)
that acts and returns True once its goal is reached. The game runs free between stops; the current step is consulted at
its stops, at most every `STEP` retraces: each DMA (the audio samples stream often), each change of `gGameMode` (a write
watchpoint), each poll while the stick is held, and the client's interrupt when nothing else has stopped the run for
`TICK` seconds of host time.

**Input** is one poll per press, given at the controller's poll (`pad.py`); the poll breakpoint is armed only while a
press or a forced write is pending, or while the stick is held (`hold_stick`: a function gives its x and y at every
poll, from the game's state then, until `release`). A forced write (`forced.py`) is made at that same stop, between
two frames, where the main thread is at the start of its frame and holds none of the game's state in registers."""
import struct

from audio_dma import AudioDma
from event_queues import EventQueues
from forced import Forced
from frame_pools import FramePools
from pad import Pad

RANGES = [(0x803AC860, 0x803B5000, 'above the inventory palette'),
          (0x802BB4D0, 0x802DA800, 'above the largest boss file'),
          (0x80295AB0, 0x802A0000, 'above the largest monster set'),
          (0x80381550, 0x8039ADB0, 'the audio heap\'s top')]
HEAP_CUR = 0x80381550
SAMPLE_BUFFERS = (0x8035DD40, 0x80367840)   # the audio DMA buffers (MEMORY.md): a sample's transfer, not a load
TICK = 0.5
STEP = 10
CHUNK = 0x800
DMA_PIECE = 0x4000                            # dma_write's piece (src/system/dma.c)
NWIN = 4                                      # gMessageWindows[4] (src/interface/message.h)


def pattern(lo, hi):
    return b''.join(struct.pack('>I', ((a * 0x9E3779B1) ^ 0x5EED0B1E) & 0xFFFFFFFF) for a in range(lo, hi, 4))


class Named:
    """A probe's report, each line under the name of one of its runs."""

    def __init__(self, rep, name):
        self.rep, self.name = rep, name

    def check(self, what, ok, detail):
        self.rep.check(self.name + what, ok, detail)

    def record(self, what, value):
        self.rep.record(self.name + what, value)


class Scenario:
    def __init__(self, s, b, rep, audio=True, frames=False, events=True):
        self.s, self.b, self.rep, self.r = s, b, rep, s.r
        self.pad, self.forced = Pad(s), Forced(s)
        self.audio = AudioDma(b) if audio else None
        self.frames = FramePools(b) if frames else None
        self.events = EventQueues(b) if events else None
        self.other_pads = []          # pads of code that reads the controllers itself (pad.py), registered by a probe
        self.canaries = False         # written (write_canaries, at the entry)
        self.breaks = {}              # a probe's own breakpoints: address -> handler(stop), True to end the run
        self.asleep = {}              # handlers of breakpoints a probe sets and lifts itself during the run
        self.on_read = None           # a probe's handler for the stops of read watchpoints it sets itself
        self.guard = None             # a probe's own check, made at every decision: it raises when the run has stood still too long
        D = b.define
        self.D = D
        self.MODE = dict((n, D('MODE_' + n.upper())) for n in (
            'none', 'gameplay', 'menu', 'title', 'splash', 'epilogue', 'ending', 'staff_credits'))
        self.F = dict((n, D('MESSAGE_' + n)) for n in ('FRONT', 'OPEN', 'OPENING', 'CLOSING', 'PAGE_FULL', 'LAST_PAGE'))
        self.GS = dict((n, D('GAME_STATE_' + n)) for n in ('MESSAGE', 'MAP_CHANGE', 'LOAD_NEXT', 'FADE_IN'))
        self.START, self.A = self.pad.button('START_BUTTON'), self.pad.button('A_BUTTON')
        self.ospi = b.addr('osPiStartDma')
        self.mode_addr, self.vi, self.gs = b.addr('gGameMode'), b.addr('__osViIntrCount'), b.addr('gGameState')
        self.cur_map, self.cur_sub = b.addr('gCurrentMap'), b.addr('gCurrentSubmap')
        msg = b.layout('Message')
        self.win, self.win_size, self.flags_off = b.addr('gMessageWindows'), msg.size, msg.member('flags').offset
        self.heap = b.addr('gAudioHeap')
        self.cur_off = b.layout(b.var_type('gAudioHeap'), sdk=('PR/libaudio.h',)).member('cur').offset
        self.dmas, self.into, self.modes, self.presses, self.notes = [], [], [], [], []
        self.mode, self.started, self.decided, self.checks = None, False, -STEP, 0
        self.pending = None          # ('press', button, why) or ('write', function, why)
        self.hold, self.held = None, []   # a held stick: (function giving x, y at each poll, why); its spans
        self.plan, self.stop_reason, self.limit = [], None, 0
        self.step_start = None
        self.flags_seen = []

    # ---- the instruments
    def write_canaries(self):
        self.canaries = True
        for lo, hi, _ in RANGES:
            data = pattern(lo, hi)
            for o in range(0, len(data), CHUNK):
                self.r.write(lo + o, data[o:o + CHUNK])
        self.rep.record('canaries written', '%d bytes in %d ranges, at the entry' % (
            sum(h - l for l, h, _ in RANGES), len(RANGES)))

    def now(self):
        return self.r.u32(self.vi)

    def place(self):
        return self.r.u32(self.cur_map), self.r.u32(self.cur_sub)

    def where(self):
        """The game's state in words: the mode, and in play the place."""
        if self.mode is None:
            return 'before the first gGameMode'
        name = next(('MODE_' + k.upper() for k, v in self.MODE.items() if v == self.mode), 'gGameMode %d' % self.mode)
        return name + (', map %d submap %d' % self.place() if self.mode == self.MODE['gameplay'] else '')

    def windows(self):
        """The four windows' flags and gGameState, in one batch of reads."""
        got = self.r.batch(['m%x,4' % (self.win + i * self.win_size + self.flags_off) for i in range(NWIN)]
                           + ['m%x,4' % self.gs])
        v = [int(x, 16) for x in got]
        return v[:NWIN], v[NWIN]

    # ---- input and forced writes, at the next poll
    def press(self, button, why, pad=None, x=0, y=0):
        """One poll of `button` (0 for none) and the stick at `x`, `y` at the next read of `pad` (the game's
        `ReadController` unless another is given). The poll after it reads the idle controller, so a stick pushed here
        is a single push."""
        if self.pending is None:
            pad = pad or self.pad
            self.pending = ('press', (button, x, y), why, pad)
            pad.arm()

    def hold_stick(self, fn, why):
        """The stick held from the next poll until `release`: at every poll of the game's controller `fn()` gives
        its x and y, worked out from the game's state at that moment, as a player steers, and, when it adds a third
        value, the buttons down at that poll. A press made meanwhile takes its poll instead."""
        if self.hold is None:
            self.hold = (fn, why)
            self.held.append([self.now(), None, why, 0])
            self.pad.arm()

    def release(self):
        if self.hold is not None:
            self.hold = None
            self.held[-1][1] = self.now()
            if self.pending is None:
                self.pad.disarm()

    def at_poll(self, fn, why):
        if self.pending is None:
            self.pending = ('write', fn, why, self.pad)
            self.pad.arm()

    def on_poll(self, stop):
        if self.pending is None or stop.pc not in self.pending[3].sites:
            if self.hold is not None and stop.pc in self.pad.sites:
                x, y, *buttons = self.hold[0]()
                self.pad.give(buttons[0] if buttons else 0, x, y, at=stop.pc)
                self.held[-1][3] += 1
                # a held stick stops the run at every poll, so in a silent place (no DMA) nothing else ever would: the
                # plan and the time limit are consulted here too
                t = self.now()
                if self.mode is not None and t - self.decided >= STEP:
                    return self.decide(t)
            return False                          # another pad's site, still armed by no one: nothing to give
        kind, x, why, pad = self.pending
        if kind == 'press':
            pad.give(*x, at=stop.pc)
            self.presses.append((self.now(), why))
        else:
            x()
            self.notes.append((self.now(), why))
        self.pending = None
        if not (self.hold is not None and pad is self.pad):
            pad.disarm()
        return False

    # ---- the steps every play needs
    def read_windows(self, t):
        """A as a reader: at a page that waits (MESSAGE_PAGE_FULL) or a text's last page (MESSAGE_LAST_PAGE) of the
        front window, never while it opens or types. Returns True while a window is up or the message state holds
        play."""
        F = self.F
        wins, state = self.windows()
        live = [w for w in wins if w & (F['OPEN'] | F['OPENING'] | F['CLOSING'])]
        for w in live:
            if w not in self.flags_seen and len(self.flags_seen) < 24:
                self.flags_seen.append(w)
        front = next((w for w in live if w & F['FRONT']), 0)
        if front and front & F['OPEN'] and front & (F['PAGE_FULL'] | F['LAST_PAGE']) and not front & F['CLOSING']:
            self.press(self.A, 'A at a waiting page (flags 0x%08X)' % front)
        return bool(live) or bool(state & self.GS['MESSAGE'])

    def settled(self):
        """In the field with nothing under way: no change of place, no load to come, no window."""
        wins, state = self.windows()
        F = self.F
        return (self.mode == self.MODE['gameplay'] and not state & (
            self.GS['MAP_CHANGE'] | self.GS['LOAD_NEXT'] | self.GS['MESSAGE'])
            and not any(w & (F['OPEN'] | F['OPENING'] | F['CLOSING']) for w in wins))

    def wait(self, seconds, why):
        """A step: let the game run `seconds` of emulated time, reading any window that opens."""
        def step(sc, t):
            if sc.step_start is None:
                sc.step_start = t
            sc.read_windows(t)
            return t >= sc.step_start + seconds * 60
        step.why = why
        return step

    def goto(self, write, place, why, limit=20):
        """A step: `write`, a forced transition, at the next poll where Brian can make it; then `place` (map, submap)
        entered and settled, within `limit` seconds."""
        st = {}

        def step(sc, t):
            if 'asked' not in st:
                if sc.pending is None and sc.settled() and sc.forced.can_warp():
                    st['asked'] = t
                    sc.at_poll(write, why)
                else:
                    sc.read_windows(t)
                return False
            if sc.pending is None and sc.place() == place and sc.settled():
                return True
            if t > st['asked'] + limit * 60:
                raise RuntimeError('%s: not at map %d, submap %d after %d s' % ((why,) + place + (limit,)))
            return False
        step.why = why
        return step

    def through_door(self, m, sub, door):
        """A step: the Wings' transition sets Brian down on `door` (a `MapDoor`, rooms.py) facing its way, and the game
        takes him through it."""
        d = tuple(door['dest'][:2])
        return self.goto(lambda: self.forced.wings(m, sub, door['x'], door['z'], door['angle']), d,
                         'a door of map %d, submap %d, to map %d, submap %d' % ((m, sub) + d))

    # ---- the run
    def decide(self, t):
        self.decided = t
        if self.guard is not None:
            self.guard(t)
        if t >= self.limit * 60:
            self.stop_reason = 'the limit (%d s) reached in step %r' % (self.limit, getattr(self.plan[0], 'why', '?'))
            return True
        if self.pending is not None:
            return False
        while self.plan:
            if not self.plan[0](self, t):
                return False
            self.notes.append((t, 'done: %s' % getattr(self.plan[0], 'why', '?')))
            self.plan.pop(0)
            self.step_start = None
        self.stop_reason = 'the plan done'
        return True

    def run(self, plan, limit):
        self.plan, self.limit = list(plan), limit
        r = self.r

        def on_dma(stop):
            regs = r.regs()
            sample = self.audio is not None and self.audio.is_sample(regs)
            got = r.batch(['m%x,8' % (regs['sp'] + 0x10), 'm%x,4' % self.vi] + (self.audio.cmds() if sample else []))
            va, n = struct.unpack('>II', bytes.fromhex(got[0].decode()))
            t = int(got[1], 16)
            self.dmas.append((va, n, regs['a3'], t))
            if sample:
                self.audio.take(got[2:], va, regs['a3'], t, self.where)
            for lo, hi, what in RANGES:
                if va < hi and va + n > lo:
                    self.into.append('DMA %d: 0x%08X+0x%X into %s' % (len(self.dmas) - 1, va, n, what))
            if self.mode is not None and t - self.decided >= STEP:
                return self.decide(t)
            return t >= self.limit * 60

        def on_mode(stop):
            if self.on_read is not None and stop.watch == 'rwatch':
                self.on_read(stop)
                return False
            mode = struct.unpack('>H', r.read(self.mode_addr, 2))[0]
            t = self.now() if self.started else None      # the boot's .bss clear writes gGameMode first
            self.started = True
            if t is not None and self.events is not None and self.events.r is None:
                self.events.arm(r)        # the first change of mode after the clear: the boot has set the players up
            if mode != self.mode:
                self.modes.append((mode, t))
                self.mode = mode
                self.on_mode_change(mode, t)
            return self.decide(t) if t is not None else False

        def on_time(stop):
            self.checks += 1
            return self.decide(self.now())

        def on_frame(stop):
            t = self.frames.take(r.batch(self.frames.cmds(self.vi)), self.where)
            if self.mode is not None and t - self.decided >= STEP:
                return self.decide(t)
            return t >= self.limit * 60

        r.break_at(self.ospi)
        if r.point(2, self.mode_addr, 2) != 'OK':
            self.rep.check('a write watchpoint on gGameMode', False, 'refused')
        r.interrupt_after = TICK
        handlers = {self.ospi: on_dma, 'watch': on_mode, 'interrupt': on_time}
        if self.frames is not None:
            r.break_at(self.frames.site)
            handlers[self.frames.site] = on_frame
        for pad in [self.pad] + self.other_pads:
            for site in pad.sites:
                handlers[site] = self.on_poll
        for a, h in self.breaks.items():
            r.break_at(a)
            handlers[a] = h
        handlers.update(self.asleep)
        self.s.run(handlers)
        r.interrupt_after = None
        self.t_end = self.now()
        if self.hold is not None:
            self.release()
        if self.pending is not None:
            self.pending[3].disarm()
        r.point(2, self.mode_addr, 2, on=False)
        r.unbreak(self.ospi)
        if self.frames is not None:
            r.unbreak(self.frames.site)
        for a in list(self.breaks) + [a for a in self.asleep if a in r.bps]:
            r.unbreak(a)

    def on_mode_change(self, mode, t):
        """For a probe to record what a change of mode shows (the default records nothing more)."""

    def changed(self, lo, hi):
        """The addresses of the canary words in [lo, hi) that no longer hold the pattern."""
        want = pattern(lo, hi)
        got = b''.join(self.r.read(lo + o, min(CHUNK, hi - lo - o)) for o in range(0, hi - lo, CHUNK))
        return [lo + i for i in range(0, len(want), 4) if got[i:i + 4] != want[i:i + 4]]

    def canaries_changed(self):
        """Each range whose canaries changed, described; empty when every word is as written."""
        out = []
        for lo, hi, what in RANGES:
            bad = self.changed(lo, hi)
            if bad:
                out.append('%s: %d words changed, the first at 0x%08X' % (what, len(bad), bad[0]))
        return out

    # ---- the end
    def finish(self):
        rep, r = self.rep, self.r
        rep.record('the modes, in order', ', '.join(
            '%d from %s' % (m, 'the .bss clear' if v is None else 'retrace %d' % v) for m, v in self.modes))
        rep.record('the presses', '%d: ' % len(self.presses) + '; '.join(
            'retrace %d %s' % p for p in self.presses[:60]))
        rep.record('the steps', '; '.join('retrace %d %s' % n for n in self.notes[:80]) or 'none')
        if self.held:
            rep.record('the stick held', '; '.join('retrace %d to %s, %d polls: %s' % (
                a, 'the end' if b is None else b, n, why) for a, b, why, n in self.held))
        self.forced.report(rep)
        rep.record('the run', 'ended at retrace %d (%s), %d DMAs, %d time checks by interrupt' % (
            self.t_end, self.stop_reason or 'a DMA past the limit', len(self.dmas), self.checks))
        rep.record('unexpected stops', '; '.join(self.s.unexpected[:5]) or 'none')
        rep.record('the windows\' flags seen', ', '.join('0x%08X' % w for w in self.flags_seen) or 'none')
        rep.check('no DMA into the unused ranges (MEMORY.md)', not self.into, '; '.join(self.into[:5]) or
                  '%d DMAs, none overlapping the four ranges' % len(self.dmas))
        if not self.canaries:
            rep.check('the canaries written at the entry', False, 'this probe never wrote them (write_canaries): a fault of '
                      'the probe, which says nothing of the RAM')
        for lo, hi, what in RANGES if self.canaries else ():
            bad = self.changed(lo, hi)
            rep.check('canaries intact: %s (MEMORY.md)' % what, not bad, '0x%08X-0x%08X: %s' % (
                lo, hi, 'every word as written' if not bad else '%d words changed, the first at 0x%08X' % (
                    len(bad), bad[0])))
        cur = r.u32(self.heap + self.cur_off)
        rep.check('the heap\'s cursor unmoved (MEMORY.md)', cur == HEAP_CUR, 'gAudioHeap.cur 0x%08X at the end' % cur)
        if self.audio is not None:
            self.audio.report(rep)
        if self.frames is not None:
            self.frames.report(rep, r)
        if self.events is not None:
            self.events.report(rep)

    def files(self, since=0, until=None):
        """The loads (every DMA but the samples' transfers) from retrace `since`, a file's pieces joined: `dma_write`
        (src/system/dma.c) moves a file in pieces of 0x4000 bytes and a last smaller one, each following the last in the ROM
        and in RAM. A piece joins the one before only after a full piece, so two small files that happen to lie
        together stay apart (a file of exactly 0x4000 bytes followed by such a neighbour would still be joined)."""
        out = []
        for va, n, dev, v in self.dmas:
            if v < since or (until is not None and v >= until) or SAMPLE_BUFFERS[0] <= va < SAMPLE_BUFFERS[1]:
                continue
            f = out[-1] if out else None
            if f and f['last'] == DMA_PIECE and f['dev'] + f['n'] == dev and f['va'] + f['n'] == va:
                f['n'] += n
                f['dmas'] += 1
                f['last'] = n
            else:
                out.append(dict(dev=dev, va=va, n=n, dmas=1, retrace=v, last=n))
        return out

    def describe(self, files):
        return '%d files in %d DMAs: ' % (len(files), sum(f['dmas'] for f in files)) + '; '.join(
            '%s, 0x%X bytes to 0x%08X' % (self.b.rom_label(f['dev']), f['n'], f['va']) for f in files[:40])

    def details(self):
        for i, (va, n, dev, v) in enumerate(self.dmas):
            self.rep.detail('  DMA %4d  retrace %5d  ram 0x%08X  0x%-6X bytes  from %-28s  %s' % (
                i, v, va, n, self.b.rom_label(dev), self.b.label(va)))


def new_game(sc, t):
    """A step: from power-on to a new game's first place with the opening speech read and no window open: Start in
    MODE_SPLASH; Start at PUSH START (gTitleMenuState 0) and on New Game (state 2, gTitleChoice TITLE_CHOICE_NEW_GAME,
    where its cursor starts); A at each waiting page of the speech. Any other title choice stops the run."""
    b, r = sc.b, sc.r
    if sc.mode == sc.MODE['splash']:
        sc.press(sc.START, 'Start in MODE_SPLASH')
    elif sc.mode == sc.MODE['title']:
        ms, ch = r.u32(b.addr('gTitleMenuState')), r.read(b.addr('gTitleChoice'), 1)[0]
        if ms == 0:
            sc.press(sc.START, 'Start at PUSH START (gTitleMenuState 0)')
        elif ms == 2:
            if ch & sc.D('TITLE_CHOICE_MASK') == 0:
                return False      # no choice yet: the menu's draw sets it on its first frame in state 2 (title_menu.c)
            if ch & sc.D('TITLE_CHOICE_MASK') != sc.D('TITLE_CHOICE_NEW_GAME'):
                raise RuntimeError('the title menu is on choice 0x%02X, not New Game' % ch)
            sc.press(sc.START, 'Start on New Game (gTitleMenuState 2, gTitleChoice 0x%02X)' % ch)
    elif sc.mode == sc.MODE['gameplay']:
        if sc.read_windows(t):
            sc.seen_window = True
            sc.step_start = None
        elif getattr(sc, 'seen_window', False):
            if sc.step_start is None:
                sc.step_start = t                      # the speech over (a gap between two windows resets it)
            return t >= sc.step_start + 30             # half a second with no window: over
    return False


new_game.why = 'a new game: the intro skipped, New Game, the opening speech read'
