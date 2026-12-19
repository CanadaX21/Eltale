"""bosses: a new game with the controller (`scenario.new_game`), then each of the eight boss rooms entered in turn by
the Return spell's transition with the room as its destination (`forced.py`), 5 seconds in each: every DMA with the ROM
file it reads, the RAM docs/MEMORY.md shows unused, and the audio heap. Class: forced (after an input prefix).

**The claims:**
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, while each boss's file is loaded (one of that section's later runs; its first ones covered Guilty's room only);
  the heap's cursor does not move.
- docs/MEMORY.md, the table: 0x802BB4D0-0x802DA800 lies above the largest boss file (Mammon's): each boss file loads
  at `gBossVAddr` and ends below the range (recorded per boss; the DMA check covers it).
- `LoadMapBoss` (src/actors/boss.c): a room in `gBossPlacements` whose story flag is clear loads its boss, and `gBossLoaded`
  is the placement's index + 1. A new game has every boss's flag clear.

**What is forced:** only the warp's writes, listed in the report. The rooms are read from `gBossPlacements` in RAM
(the resident bank, loaded at the boot). Brian arrives at the room's entrance 0 and stands; any message window that
opens is read as a player would, and the report says whether one did and whether a battle began.

**What it does not show:** the fights (nothing here approaches a boss), the way to each room, or the rooms'
other submaps."""
import scenario

NAME = 'bosses'
CLASS = 'forced'
CLAIMS = ['docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused with each of the eight bosses\' '
          'files loaded; the heap\'s cursor unmoved',
          'docs/MEMORY.md, the table: each boss file at gBossVAddr ends below 0x802BB4D0 (recorded)',
          'src/actors/boss.c, LoadMapBoss: each boss room on a new game loads its boss (gBossLoaded = placement + 1)',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in one '
          'audio frame, in this run (the peaks recorded; scenario.py)',
          'docs/VIEW.md, "The frame block": at most 550 matrices and 2,560 display-list commands in a frame, in this '
          'run (the peaks recorded; frame_pools.py)']

STAY = 5                 # seconds in each room
LIMIT = 900              # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, frames=True)
    sc.write_canaries()
    rooms, seen = [], {}
    L = b.layout('BossPlacement')
    base, count = b.addr('gBossPlacements'), b.elf.sym('gBossPlacements')['size'] // L.size
    loaded_addr, battle = b.addr('gBossLoaded'), b.addr('gBattleState')

    def read_rooms(sc, t):
        raw = sc.r.read(base, L.size * count)
        for i in range(count):
            p = b.decode(L, raw[i * L.size:(i + 1) * L.size])
            rooms.append((i, p['bossMap'], p['bossSubmap'], p['bossNumber']))
        return True
    read_rooms.why = 'the boss rooms read from gBossPlacements'

    def enter(i):
        def step(sc, t):
            st = seen.setdefault(i, {})
            _, m, sub, num = rooms[i]
            if 'asked' not in st:
                if sc.settled() and sc.forced.can_warp():
                    st['asked'] = t
                    sc.at_poll(lambda: sc.forced.warp(m, sub, 0), 'the warp to boss room %d (map %d, submap %d)' % (
                        i, m, sub))
                else:
                    sc.read_windows(t)
                return False
            if sc.pending is not None:
                return False
            wins, state = sc.windows()
            if sc.mode == sc.MODE['gameplay'] and sc.place() == (m, sub) and not state & (
                    sc.GS['MAP_CHANGE'] | sc.GS['LOAD_NEXT']):
                st['arrived'] = t
                st['loaded'] = sc.r.u32(loaded_addr)
                return True
            return False
        step.why = 'boss room %d entered' % i
        return step

    def stay(i):
        def step(sc, t):
            st = seen[i]
            if sc.step_start is None:
                sc.step_start = t
            if sc.read_windows(t):
                st['window'] = True
            if t >= sc.step_start + STAY * 60:
                st['battle'] = sc.r.u16(battle)
                return True
            return False
        step.why = 'boss room %d, %d s' % (i, STAY)
        return step

    plan = [scenario.new_game, read_rooms]
    for i in range(count):
        plan += [enter(i), stay(i)]
    sc.run(plan, LIMIT)
    sc.finish()
    boss_va = b.addr('gBossVAddr')
    ok = len(seen) == count and all('arrived' in seen[i] for i in range(count))
    rep.check('every boss room entered', ok, '%d of %d' % (sum(1 for v in seen.values() if 'arrived' in v), count))
    bad = []
    for i, m, sub, num in rooms:
        st = seen.get(i, {})
        if 'arrived' not in st:
            continue
        fs = [f for f in sc.files(since=st['asked'], until=st['arrived'] + 1) if f['va'] == boss_va]
        size = sum(f['n'] for f in fs)
        if st.get('loaded') != i + 1:
            bad.append('room %d: gBossLoaded %s' % (i, st.get('loaded')))
        rep.record('boss room %d: map %d, submap %d, boss %d' % (i, m, sub, num),
                   'gBossLoaded %s; its file %s; %s; gBattleState 0x%04X after %d s' % (
                       st.get('loaded'), ', '.join('%s, 0x%X bytes to 0x%08X-0x%08X' % (
                           b.rom_label(f['dev']), f['n'], f['va'], f['va'] + f['n']) for f in fs) or 'none loaded',
                       'a window opened' if st.get('window') else 'no window', st.get('battle', 0), STAY))
        if not fs:
            bad.append('room %d: no load to gBossVAddr' % i)
    rep.check('each boss room loads its boss (LoadMapBoss)', ok and not bad, '; '.join(bad) or
              'gBossLoaded = placement + 1 in every room, each with its file loaded at gBossVAddr')
    sc.details()
