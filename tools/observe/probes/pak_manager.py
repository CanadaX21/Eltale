"""pak_manager: the boot-time Controller Pak manager entered as a player does, Start held at power-on, then left with A;
then a new game's start as in `new_game`: every DMA, the RAM docs/MEMORY.md shows unused, and the audio heap.
Class: input.

**The claims:**
- docs/SAVE.md, the boot-time Controller Pak manager: `ControllerPakMenu` shows its menu when Start is held at
  power-on; on a pak with no notes its first screen is the top row with the hand on the right (終了), where A returns.
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, through the manager's menu (one of that section's later runs) and the start of a new game; the
  heap's cursor does not move.

**How the input is given.** The manager reads the controllers itself, before the scheduler starts: once at its entry,
which decides whether the menu is shown, and once a frame in its loop, each into an array on its stack (`Pad` finds
both calls and the array in the code). Start is given at the entry's read, as if held at power-on. A is given at the
loop's read once `gPakMenuState` is `PAK_MENU_TOP_ROW` with the hand drawn on the right (`gPakMenuHandX` 0xBA). The manager's
breakpoints are armed only while those presses wait: its code's addresses are `gameplay_common`'s later.

**The pak** is the one ares gives every controller, kept in the run's own `saves/` folder, emptied before each run:
this probe sees an empty pak, so it shows nothing of the note list, deleting a note or repairing a pak.

**What it does not show:** the manager's other ten states, saving and loading."""
import scenario
from pad import Pad

NAME = 'pak_manager'
CLASS = 'input'
CLAIMS = ['docs/SAVE.md, the boot-time Controller Pak manager: the menu with Start held at power-on; with no notes, '
          'the hand on the right, where A returns',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused through the manager\'s menu and a '
          'new game\'s start; the heap\'s cursor unmoved',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in one '
          'audio frame, in this run (the peaks recorded; scenario.py)']

HAND_RIGHT = 0xBA        # gPakMenuHandX with the hand on the right (src/interface/pak_menu/pak_menu.c, PAK_MENU_TOP_ROW)
AFTER = 5
LIMIT = 300


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    pak = Pad(s, 'ControllerPakMenu', buffer=None, check_skip=False)
    sc.other_pads.append(pak)
    state_addr, hand_x, choice = b.addr('gPakMenuState'), b.addr('gPakMenuHandX'), b.addr('gPakMenuChoice')
    free = b.addr('gPakMenuFreePages')
    seen = dict(states=[], menu=None, left=None)
    sc.write_canaries()

    def hold_start(sc, t):
        if 'asked' not in seen:
            seen['asked'] = t
            sc.press(sc.START, 'Start at the manager\'s first read (held at power-on)', pad=pak)
            return False
        return sc.pending is None
    hold_start.why = 'Start held at power-on'

    def menu(sc, t):
        st = struct_s16(sc.r.read(state_addr, 2))
        if not seen['states'] or seen['states'][-1][0] != st:
            seen['states'].append((st, t))
        if st == 1 and struct_s16(sc.r.read(hand_x, 2)) == HAND_RIGHT:
            seen['menu'] = dict(retrace=t, choice=struct_s16(sc.r.read(choice, 2)), free=sc.r.u32(free))
            sc.press(sc.A, 'A on the right of the top row (PAK_MENU_TOP_ROW)', pad=pak)
            return True
        return False
    menu.why = 'the manager\'s top row'

    def leave(sc, t):
        if sc.pending is None and sc.mode == sc.MODE['splash']:
            seen['left'] = t
            return True
        return False
    leave.why = 'the manager left: the intro (MODE_SPLASH)'

    sc.run([hold_start, menu, leave, scenario.new_game, sc.wait(AFTER, 'the first place, %d s' % AFTER)], LIMIT)
    sc.finish()
    rep.record('the manager\'s states', ', '.join('%d from retrace %d' % x for x in seen['states']) or 'none seen')
    m = seen['menu']
    rep.check('the menu with Start held at power-on (SAVE.md)', bool(m),
              'gPakMenuState 1 at retrace %d; gPakMenuChoice %d; %d free pages' % (m['retrace'], m['choice'], m['free'])
              if m else 'the top row never seen')
    rep.check('no notes: the hand on the right, where A returns (SAVE.md)', bool(m) and m['choice'] == 1 and
              seen['left'] is not None, 'gPakMenuChoice %s; the intro %s' % (
                  m and m['choice'], 'from retrace %d' % seen['left'] if seen['left'] else 'never reached'))
    rep.check('a new game after the manager', sc.stop_reason == 'the plan done', sc.stop_reason or '')
    sc.details()


def struct_s16(b2):
    v = int.from_bytes(b2, 'big')
    return v - 0x10000 if v & 0x8000 else v
