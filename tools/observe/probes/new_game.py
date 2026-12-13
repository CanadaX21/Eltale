"""new_game: from power-on with the controller only, as a player would: Start through the intro, New Game at the
title, A through the opening speech, until Brian stands in the first place with no window open, then 5 seconds more:
every DMA with the ROM file it reads, the RAM docs/MEMORY.md shows unused, and the audio heap. Class: input.

**The claims:**
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, through the start of a new game (the first step of the runs with the controller); the heap's cursor does not
  move (0x80381550).
- docs/GAME_FLOW.md, "A new game": the first field start is map 13, submap 17, with `FIELD_MODE_NEW_GAME`, and the
  opening speech opens a message window.
- Recorded, not judged: the files the first field start loads (docs/MEMORY.md, Loading, "In play": `gameplay_common`
  when `gCurrentMap` is -1, then the map and what it uses).

**How the input is chosen** (`scenario.new_game`): by the game's state, never by a count of frames. In `MODE_SPLASH`,
Start (each part of the splash and the intro skips on Start). In `MODE_TITLE`, Start while `gTitleMenuState` is 0
(PUSH START), and Start again once it is 2 (the menu) with `gTitleChoice` on New Game, where its cursor starts; any
other choice stops the probe. In `MODE_GAMEPLAY`, A when the front message window waits: a full page
(`MESSAGE_PAGE_FULL`) or its last page (`MESSAGE_LAST_PAGE`), never while it opens or types. The state is read at the
run's stops (`scenario.py`), so a page that waits is read after some wait, as a reader would.

**What it does not show:** anything past the first place with no input (walking, menus, other places, battles,
saving); those are other probes'."""
import scenario

NAME = 'new_game'
CLASS = 'input'
CLAIMS = ['docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused through a new game\'s start; '
          'the heap\'s cursor unmoved',
          'docs/GAME_FLOW.md, "A new game": the first field start in map 13, submap 17, with FIELD_MODE_NEW_GAME; the '
          'opening speech in a message window',
          'docs/MEMORY.md, Loading, "In play": the files a new game\'s first field start loads (recorded)',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in one '
          'audio frame, in this run (the peaks recorded; scenario.py)']

FIRST_PLACE = (13, 17)   # GAME_FLOW.md
AFTER = 5                # seconds run on once the speech is over
LIMIT = 300              # seconds of emulated time: the run stops here whatever happened (its checks then fail)


class NewGame(scenario.Scenario):
    field_start = None

    def on_mode_change(self, mode, t):
        if mode == self.MODE['gameplay'] and self.field_start is None:
            self.field_start = (t, self.r.u16(self.b.addr('gFieldMode')))


def run(s, b, rep):
    sc = NewGame(s, b, rep)
    sc.write_canaries()
    sc.run([scenario.new_game, sc.wait(AFTER, 'the first place, %d s' % AFTER)], LIMIT)
    place = sc.place()
    sc.finish()
    fs = sc.field_start
    rep.check('the first field start: FIELD_MODE_NEW_GAME (GAME_FLOW.md)', bool(fs) and fs[1] == b.define(
        'FIELD_MODE_NEW_GAME'), 'gFieldMode %s when gGameMode became MODE_GAMEPLAY%s' % (
        fs and fs[1], ' at retrace %d' % fs[0] if fs else ' (never)'))
    rep.check('the first place: map %d, submap %d (GAME_FLOW.md)' % FIRST_PLACE, place == FIRST_PLACE,
              'gCurrentMap %d, gCurrentSubmap %d at the end' % place)
    rep.check('the opening speech in a message window (GAME_FLOW.md)', bool(getattr(sc, 'seen_window', False)) and
              sc.stop_reason == 'the plan done', 'a window %s; %s' % (
                  'seen' if getattr(sc, 'seen_window', False) else 'never seen', sc.stop_reason))
    if fs:
        rep.record('the loads from the first field start', sc.describe(sc.files(since=fs[0])))
    sc.details()
