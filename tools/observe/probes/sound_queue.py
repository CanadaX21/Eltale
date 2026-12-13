"""sound_queue: how near play comes to filling the sound player's 32-event queue, and what a full queue does. A long random
battle with spells; then a second run, in which one post of the player's own tick finds no free event, as in a full
queue. Class: forced (the way to the field; the full queue).

**The questions** (docs/AUDIO.md, "The sound player's queue"): `alEvtqPostEvent` drops a post silently when every one of
the queue's 32 events is in use. Does play come near that? And what is lost if it does?

**The first run: a battle with many sounds.** A new game, the Return spell's transition to a field, a battle walked into
(`battle.py`), and spells on Brian's turns, each element in turn, up to his 15 MP: the spells' launches and hits, the
enemies' attacks, his hits, steps and the menus' sounds. Every probe that plays measures the queue's peak
(`event_queues.py`); this one gives it the most to do. Recorded, not judged: no claim says the queue cannot fill.

**Why a full queue loses the tick.** Between two calls the player holds its next event, taken out of the queue
(`ALSndPlayer.nextEvent`). When requests pile up that event is its own tick, 16,000 microseconds of output after the
last. The first thing the next call does with a tick is to post it again, and the waiting events still fill the queue
then. So the tick's post is the one that fails.

**The second run: that post, made to fail.** At the opening speech, where the typing sounds keep events in the queue, the
probe stops at the tick's post (`alEvtqPostEvent`, called by `_sndpVoiceHandler` with that delay) while a sound's events
are waiting, and hides the free list from it: the list's head set to 0, which is how a full queue looks. It puts the head
back at the player's next call of `alEvtqNextEvent`, before anything else has touched the list. So exactly one post is
dropped, the one a full queue drops, and the queue is otherwise as the game had it.

The player then handles the events that wait, and finds the queue empty. `alEvtqNextEvent` gives back a wait of 0 and an
event of type -1, which no case handles, and `_sndpVoiceHandler`'s loop goes round as long as the wait is 0. The audio
thread is above the game's, so the game stops too.

**What it checks there.** For two seconds before the dropped post and six after, it counts the audio frames
(`audFrameCt`) and the game's reads of the controller (`ReadController`, once a frame of the game's thread), and reads
where the CPU is at each interrupt, the running thread and the audio thread's state.

**What it does not show:** a queue filled by the game itself. Fewer events waited than a full queue holds, which changes how
long the player takes to empty it, not what it finds then. Boosted spells, spells of two or three presses, more enemies,
boss battles and other places make other sounds."""
import os

import battle
import scenario
from session import Session

NAME = 'sound_queue'
CLASS = 'forced'
CLAIMS = ['docs/AUDIO.md, "The sound player\'s queue": the queue\'s peak in a battle with spells (recorded)',
          'docs/AUDIO.md, "The sound player\'s queue": the player\'s tick dropped while a sound\'s events wait, as a full '
          'queue drops it, leaves the audio thread in its event loop, and the game stops (forced)',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the battle']

FIELD = (2, 0)          # as battle_spells: a field with random encounters
SPELLS = 15             # a new game's MP (15) at one MP a spell
AFTER = 5               # seconds after the last cast
LIMIT = 900             # seconds of emulated time
BEFORE, SPAN = 2, 6     # seconds of emulated time watched before and after the dropped tick


def drop_tick(s, b, rep, sc):
    """One tick dropped while a sound's events wait. The game does not come back from this."""
    r, q = s.r, sc.events.queues[0]
    post, nxt, vi = b.addr('alEvtqPostEvent'), b.addr('alEvtqNextEvent'), b.addr('__osViIntrCount')
    h = b.elf.sym('_sndpVoiceHandler')
    handler = (h['value'], h['value'] + h['size'])
    tick = b.define('AL_USEC_PER_FRAME', sdk=('PR/libaudio.h',))
    frames, running, audio = b.addr('audFrameCt'), b.addr('__osRunningThread'), b.addr('gAudioThread')
    state_at = audio + b.layout('OSThread', sdk=('PR/os.h',)).member('state').offset
    stopped = b.define('OS_STATE_STOPPED', sdk=('PR/os.h',))
    free = q.addr + q.lay['free']
    st = dict(polls=0, head=None, dropped=None, t=None, where=[], threads=[], ticks=0)

    def on_poll(stop):
        st['polls'] += 1
        if st['polls'] % 8 == 0:
            sc.pad.give(sc.A, at=stop.pc)                      # the speech goes on to its next page
        return st['until'] is not None and r.u32(vi) >= st['until']

    def on_time(stop):
        st['where'].append(b.label(stop.pc).split(' ')[0].split('+')[0])
        st['threads'].append(r.u32(running))
        return r.u32(vi) >= st['until']

    def span(seconds):
        """Run `seconds` of emulated time: (audio frames, controller reads, retraces) in them."""
        t, f, st['polls'] = r.u32(vi), r.u32(frames), 0
        st['until'] = t + seconds * 60
        r.break_at(sc.pad.site)
        r.interrupt_after = 0.5
        s.run({sc.pad.site: on_poll, 'interrupt': on_time})
        r.interrupt_after = None
        r.unbreak(sc.pad.site)
        return r.u32(frames) - f, st['polls'], r.u32(vi) - t

    def on_post(stop):
        g = r.regs()
        if g['a0'] != q.addr or g['a2'] != tick or not handler[0] <= g['ra'] < handler[1]:
            return False
        st['ticks'] += 1
        q.read(r)
        if not q.used and st['ticks'] < 600:
            return False
        st['pending'] = len(q.used)
        st['head'], st['t'] = r.u32(free), r.u32(vi)
        r.write(free, b'\0\0\0\0')
        r.break_at(nxt)
        return False

    def on_next(stop):
        if st['head'] is None or r.regs()['a0'] != q.addr:
            return False
        st['dropped'] = r.u32(free) == 0                       # nothing took or gave back an event in between
        r.write(free, st['head'].to_bytes(4, 'big'))
        r.unbreak(post)
        r.unbreak(nxt)
        return True

    before = span(BEFORE)
    st['until'] = None
    r.break_at(post)
    r.break_at(sc.pad.site)
    s.run({post: on_post, nxt: on_next, sc.pad.site: on_poll})
    r.unbreak(sc.pad.site)
    rep.check('one post of the sound player\'s tick dropped', bool(st['dropped']) and bool(st['pending']),
              'at retrace %s, %d event(s) of sounds waiting: the free list\'s head hidden at alEvtqPostEvent and put back at '
              'the next alEvtqNextEvent' % (st['t'], st['pending']))
    st['where'], st['threads'], faults = [], [], len(s.exceptions)
    after = span(SPAN)
    rep.record('before and after', 'in %d retraces before: %d audio frames, %d reads of the controller; in %d after: %d '
               'and %d' % (before[2], before[0], before[1], after[2], after[0], after[1]))
    new, state = s.exceptions[faults:], r.u16(state_at)
    rep.record('the audio thread after', '%s; its state %d%s; where the CPU was at %d interrupts: %s, the running thread '
               'the audio thread at %d of them' % (
                   'an exception at %s (%s)' % (new[-1]['where'], new[-1]['reply']) if new else 'no exception', state,
                   ' (stopped)' if state == stopped else '', len(st['where']), ', '.join(sorted(set(st['where']))) or '-',
                   sum(x == audio for x in st['threads'])))
    lived = before[0] > 0 and before[1] > 0 and after[2] >= SPAN * 60
    rep.check('the audio thread never leaves its event loop, and the game stops (AUDIO.md)', lived and after[0] <= 1 and
              after[1] == 0 and bool(st['threads']) and set(st['threads']) == {audio} and not new,
              '%d audio frames and %d controller reads in the %d retraces after it' % (after[0], after[1], after[2]))


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    bt = battle.Battle(sc)
    sc.write_canaries()
    sc.run([scenario.new_game, bt.field(FIELD), bt.encounter(), bt.cast(SPELLS), sc.wait(AFTER, 'after the casts')], LIMIT)
    out = bt.outcome()
    sc.finish()
    sc.details()
    bt.report_start(rep)
    bt.report_casts(rep, out)
    s.close()

    s2 = Session(s.build, s.ares, s.rom, os.path.join(s.out, 'speech'), s.port, s.interpreter, s.show, s.extra)
    try:
        s2.start()
        named = scenario.Named(rep, 'the full queue: ')
        sc2 = scenario.Scenario(s2, b, named, audio=False)

        def typing(sc, t):
            """To the opening speech, a page of it being typed."""
            if sc.mode != sc.MODE['gameplay']:
                return scenario.new_game(sc, t)
            return any(w & sc.F['OPEN'] and not w & (sc.F['PAGE_FULL'] | sc.F['LAST_PAGE']) for w in sc.windows()[0])
        typing.why = 'the opening speech being typed'
        sc2.run([typing], 300)
        drop_tick(s2, b, named, sc2)
    finally:
        s2.close()
