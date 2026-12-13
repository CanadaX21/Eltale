"""event_queues.py: how full the audio players' event queues get (docs/AUDIO.md: one sound player with 32 events, two
music players with 64 each), measured over a whole run with no stop of its own.

**What the game does.** Every sound request ends as events posted to the sound player's queue (`alEvtqPostEvent`, the
SDK's, kept as assembly in `asm/42D30.s`): a play, a stop, a pitch, a volume. The player posts events of its own: its
tick, every 16,000 microseconds, and the timed end of each sound. A queue shares a fixed set of events between a free
list and a list of pending ones. A post takes the free list's first event; with none free it returns at once, and the
post is dropped with no error and no count. The music players work the same way on queues of their own.

**How it is measured.** The free list is a stack. A post takes its head, and everything that gives an event back
(`alEvtqNextEvent`, the two flushes, each player's own removal) puts it at the head again. So an event deep in the list
is taken only when every one above it is in use, and the events a run ever takes are exactly the most it had in use at
once. A post copies its 16 bytes over the event's contents, and nothing reads those contents before that. So the
instrument writes a mark into every free event's contents once, and reads them back at the end: an event that still
holds its mark was never taken. The peak is the queue's size less those. No post can pass unseen, so it is the run's
true peak, and a queue that never had every event in use dropped no post.

A battle's own peak takes a second set of marks, written at its start (`mark`).

**When the marks are safe to write.** The marks go into events no list but the free list holds, at a stop of the game's
thread. Every change to a queue is made with interrupts masked, so no stop of another thread can fall inside one.

**Its self-checks, for each queue:**
- when it is marked, the two lists hold every event once, in one block of memory;
- when it is read, they do again, and the events never taken are the bottom of the free list, in the order they had
  when marked. That is the stack argument itself, tested on every run;
- at least one event was taken: each player's tick takes one about 60 times a second.

**What it does not show.** The peak is a run's, not the game's maximum. When a queue does fill, the marks do not say
whether a post came while it was full: the report says so."""
import struct

SDK = ('PR/libaudio.h',)
A0 = 4
MARK_TOP = 0xE7E7                      # a mark's first halfword, where an event's type goes: no event has it


def queue_offset(b, new_func):
    """Where a player keeps its queue: the offset in `addiu a0, player, offset`, the first argument `new_func` gives
    `alEvtqNew`, found in the build's code (the library is older than the SDK headers here, so its layout is read from
    what it does, not from them)."""
    fn = b.elf.sym(new_func)
    code = b.elf.bytes_at(fn['value'], fn['size'], section=fn['section'])
    jal = (3 << 26) | ((b.addr('alEvtqNew') >> 2) & 0x3FFFFFF)
    hits = [i for i in range(0, len(code), 4) if struct.unpack_from('>I', code, i)[0] == jal]
    if len(hits) != 1:
        raise RuntimeError('%s calls alEvtqNew %d times in the build, not once' % (new_func, len(hits)))
    for i in [hits[0] + 4] + list(range(hits[0] - 4, -4, -4)):     # the delay slot, then back to the setter
        w = struct.unpack_from('>I', code, i)[0]
        op, rt = w >> 26, (w >> 16) & 31
        if i != hits[0] + 4 and op in (2, 3):
            break
        if op == 9 and rt == A0:
            return ((w & 0xFFFF) ^ 0x8000) - 0x8000
        if (op == 0 and (w >> 11) & 31 == A0) or (op not in (0, 1, 4, 5, 6, 7, 0x28, 0x29, 0x2B) and rt == A0):
            break                                                   # a0 written some other way
    raise RuntimeError('%s: the queue argument of alEvtqNew is not an addiu a0, reg, offset' % new_func)


class Queue:
    """One player's queue. `free` and `used` are its lists as last read: the events' numbers in their block, in order."""

    def __init__(self, name, addr, lay):
        self.name, self.addr, self.lay = name, addr, lay
        self.lo = self.n = None
        self.problems, self.parts = [], []      # parts: [label, the free list when marked, the peak or None]
        self.free = self.used = None

    def find(self, r):
        """Its events' block, from its two lists; a fault when they are not one whole block."""
        nodes = []
        for off in (self.lay['free'], self.lay['alloc']):
            a = r.u32(self.addr + off)
            while a and len(nodes) < 1024:
                nodes.append(a)
                a = r.u32(a + self.lay['next'])
        size = self.lay['item']
        self.lo, self.n = min(nodes), len(nodes)
        if sorted(nodes) != [self.lo + i * size for i in range(self.n)]:
            self.problems.append('its %d events are not one block of %d bytes each' % (self.n, size))

    def mark_of(self, i):
        a = self.lo + i * self.lay['item']
        return struct.pack('>HHIII', MARK_TOP, i, a, a ^ 0xFFFFFFFF, 0x5EED0B1E)

    def read(self, r):
        """The queue whole, in one batch: the two lists walked from those bytes."""
        size, total = self.lay['item'], self.n * self.lay['item']
        got = r.batch(['m%x,%x' % (self.addr, self.lay['head'])] +
                      ['m%x,%x' % (self.lo + o, min(0x400, total - o)) for o in range(0, total, 0x400)])
        head, self.data = bytes.fromhex(got[0].decode()), b''.join(bytes.fromhex(x.decode()) for x in got[1:])
        lists = []
        for off in (self.lay['free'], self.lay['alloc']):
            a, out = struct.unpack_from('>I', head, off)[0], []
            while a:
                i, rem = divmod(a - self.lo, size)
                if rem or not 0 <= i < self.n or i in out:
                    self.problems.append('a link to 0x%08X' % a)
                    break
                out.append(i)
                a = struct.unpack_from('>I', self.data, i * size + self.lay['next'])[0]
            lists.append(out)
        self.free, self.used = lists
        if sorted(self.free + self.used) != list(range(self.n)):
            self.problems.append('the two lists hold %d and %d of its %d events' % (len(self.free), len(self.used), self.n))

    def close_part(self):
        """The peak since the last marks, from the lists just read."""
        if not self.parts or self.parts[-1][2] is not None:
            return
        part, size, evt = self.parts[-1], self.lay['item'], self.lay['evt']
        kept = [i for i in part[1] if self.data[i * size + evt:i * size + evt + 16] == self.mark_of(i)]
        if kept != part[1][len(part[1]) - len(kept):] or kept != self.free[len(self.free) - len(kept):]:
            self.problems.append('the events never taken are not the bottom of the free list (%s)' % part[0])
        part[2] = self.n - len(kept)
        part.append(len(part[1]) - len(kept))

    def mark(self, r, label):
        self.read(r)
        self.close_part()
        for i in range(0, len(self.free), 16):
            for j, reply in zip(self.free[i:i + 16], r.batch(
                    ['M%x,10:%s' % (self.lo + k * self.lay['item'] + self.lay['evt'], self.mark_of(k).hex())
                     for k in self.free[i:i + 16]])):
                if reply != b'OK':
                    raise IOError('a mark in event %d: %r' % (j, reply))
        self.parts.append([label, list(self.free), None])

    def peak(self):
        return max(p[2] for p in self.parts)


class EventQueues:
    def __init__(self, b):
        Q, I, L = b.layout('ALEventQueue', sdk=SDK), b.layout('ALEventListItem', sdk=SDK), b.layout('ALLink', sdk=SDK)
        nxt = L.member('next').offset
        self.lay = dict(head=Q.size, item=I.size, free=Q.member('freeList').offset + nxt,
                        alloc=Q.member('allocList').offset + nxt, next=I.member('node').offset + nxt,
                        evt=I.member('evt').offset)
        self.b, self.queues, self.r = b, [], None
        self.sound_at = b.addr('gSndPlayer') + queue_offset(b, 'alSndpNew')
        self.music_off = queue_offset(b, 'alCSPNew')
        self.handlers = {b.addr('_sndpVoiceHandler'): 'the sound player', b.addr('__CSPVoiceHandler'): 'a music player'}
        self.synth = b.addr('gAudioGlobals')      # ALGlobals begins with the synthesizer, whose first word heads its
        self.config_max = b.addr('gSndpConfig') + b.layout('ALSndpConfig', sdk=SDK).member('maxEvents').offset
        self.slots = (b.addr('gMusicSlots'), b.elf.sym('gMusicSlots')['size'] // 2)

    def arm(self, r):
        """Find the players on the synthesizer's list of clients (each `ALPlayer`: next, its data, its handler) and
        mark their queues, once the boot has set them up."""
        self.r = r
        p, seen = r.u32(self.synth), 0
        while p and seen < 8:
            nxt, data, handler = struct.unpack('>III', r.read(p, 12))
            kind = self.handlers.get(handler)
            if kind == 'the sound player':
                self.queues.append(Queue('the sound player', self.sound_at, self.lay))
            elif kind:
                name = 'music slot %d' % ((data - self.slots[0]) // self.slots[1])
                self.queues.append(Queue(name, data + self.music_off, self.lay))
            p, seen = nxt, seen + 1
        self.queues.sort(key=lambda q: (q.name != 'the sound player', q.name))
        for q in self.queues:
            q.find(r)
            q.mark(r, 'the run')
        self.max_events = r.u32(self.config_max)

    def mark(self, label):
        """From here on, a part's own peak, under `label` (a battle, say): the peak so far is read, then new marks."""
        for q in self.queues:
            q.mark(self.r, label)

    def finish(self):
        for q in self.queues:
            q.read(self.r)
            q.close_part()

    def report(self, rep):
        if not self.queues or self.queues[0].name != 'the sound player':
            rep.check('the audio players\' event queues found', False, '%d players on the synthesizer\'s list' % len(
                self.queues))
            return
        self.finish()
        snd = self.queues[0]
        if snd.n != self.max_events:
            snd.problems.append('%d events, gSndpConfig.maxEvents %d' % (snd.n, self.max_events))
        for q in self.queues:
            if not any(p[3] for p in q.parts):
                q.problems.append('no event taken, not even the tick\'s')
        bad = ['%s: %s' % (q.name, p) for q in self.queues for p in q.problems[:3]]
        rep.check('the audio players\' event queues read right: the positive control', not bad, '; '.join(bad) or
                  '; '.join('%s at 0x%08X, %d events' % (q.name, q.addr, q.n) for q in self.queues) +
                  '; each event in one list once, and those never taken the bottom of the free list')
        for q in self.queues:
            n = q.peak()
            rep.record('%s\'s event queue (AUDIO.md: %d events)' % (q.name, q.n), 'at most %d in use at once; %s%s' % (
                n, 'never full, so no post was dropped' if n < q.n else
                'FULL at some time: a post made then was dropped (the marks do not say whether one came)',
                ''.join('; %s: %d' % (p[0], p[2]) for p in q.parts) if len(q.parts) > 1 else ''))
