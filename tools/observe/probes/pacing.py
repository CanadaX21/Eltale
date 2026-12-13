"""pacing: how many frames a second the game's logic runs at, in the field and in the Start menu; and the Start menu
opened while a spirit window waits. Class: forced (the spirit window's bit).

**The claims:**
- docs/VIEW.md, "Pacing", and docs/PORTING.md: the field's loop builds at most 30 frames a second, waiting for two
  retraces each; the Start menu's loop builds 60. Each frame reads the controller once, so the probe counts those reads
  against the retraces over a few seconds in each.
- docs/GAME_FLOW.md, "The Start menu": Start opens the menu while the spirit window is waiting for its element, and the
  window's bit in `gGameState` (`GAME_STATE_SPIRIT_WINDOW`) is still set in the menu and after it.

**What is forced:** that bit, set as a spirit's pickup sets it, with Brian standing; no spirit is picked up. The rest is
the controller: a new game, Start to open the menu, Start to close it.

**What it does not show:** a busy frame, which can take longer than two retraces; here the field is a small room. The
emulator models the graphics processor's time only roughly, so the figures are its own (docs/OBSERVING.md)."""
import struct

import scenario

NAME = 'pacing'
CLASS = 'forced'
CLAIMS = ['docs/VIEW.md, "Pacing", and docs/PORTING.md: at most 30 frames a second in the field, 60 in the Start menu',
          'docs/GAME_FLOW.md, "The Start menu": Start opens the menu during a spirit window, and the window\'s bit '
          'survives it',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the run']

SPAN = 4                # seconds counted in each


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    r, bit = s.r, b.define('GAME_STATE_SPIRIT_WINDOW')
    got, st = {}, {}

    def count(name):
        def step(sc, t):
            if name not in st:
                st[name] = [sc.now(), 0]

                def poll():
                    st[name][1] += 1
                    return 0, 0
                sc.hold_stick(poll, 'the controller idle, its reads counted: %s' % name)
                return False
            t0, n = st[name]
            if t < t0 + SPAN * 60:
                return False
            sc.release()
            got[name] = (n, sc.now() - t0)
            return True
        step.why = '%d s counted, %s' % (SPAN, name)
        return step

    def menu(open_, why):
        def step(sc, t):
            if (sc.mode == sc.MODE['menu']) == open_ and (open_ or sc.settled() or r.u32(sc.gs) & bit):
                return sc.pending is None and t > st.setdefault(why, t) + 60
            st.pop(why, None)
            if sc.pending is None and (open_ and sc.mode == sc.MODE['gameplay'] or not open_ and sc.mode == sc.MODE['menu']):
                if t - st.get('pressed', -99) > 40:
                    st['pressed'] = t
                    sc.press(sc.START, 'Start: ' + why)
            return False
        step.why = why
        return step

    def raise_window(sc, t):
        if 'bit' not in st:
            if sc.settled() and sc.pending is None:
                st['bit'] = t
                sc.at_poll(lambda: sc.forced.write('gGameState |= GAME_STATE_SPIRIT_WINDOW', sc.gs, struct.pack(
                    '>I', r.u32(sc.gs) | bit)), 'the spirit window\'s bit')
            return False
        return sc.pending is None
    raise_window.why = 'a spirit window waiting'

    def look(name):
        def step(sc, t):
            got[name] = (sc.mode, bool(r.u32(sc.gs) & bit))
            return True
        step.why = 'the bit read ' + name
        return step

    sc.write_canaries()
    sc.run([scenario.new_game, count('the field'), menu(True, 'the menu opened'), count('the Start menu'),
            menu(False, 'the menu closed'), raise_window, menu(True, 'the menu opened over the spirit window'),
            look('in the menu'), menu(False, 'the menu closed again'), look('after it')], 300)
    sc.finish()

    for name, most, least in (('the field', 30.5, 25), ('the Start menu', 60.5, 55)):
        n, v = got[name]
        fps = 60.0 * n / v
        rep.check('%s runs %s frames a second (VIEW.md)' % (name, 'at most 30' if most < 40 else '60'),
                  least <= fps <= most, '%d frames in %d retraces: %.1f a second' % (n, v, fps))
    rep.check('Start opens the menu during a spirit window (GAME_FLOW.md)', got['in the menu'][0] == sc.MODE['menu'],
              'gGameMode %d' % got['in the menu'][0])
    rep.check('the spirit window\'s bit survives the menu (GAME_FLOW.md)', got['in the menu'][1] and got['after it'][1],
              'set in the menu: %s; after it: %s' % (got['in the menu'][1], got['after it'][1]))
