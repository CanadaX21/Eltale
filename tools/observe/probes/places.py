"""places: a new game with the controller, then every submap of every map, entered in turn by the Return spell's
transition (`forced.py`) at its entrance 0, a second in each: every DMA with the ROM file it reads, the RAM
docs/MEMORY.md shows unused (checked after each map, so a change is placed), and the audio heap. Class: forced (after
an input prefix).

**The claims:**
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, as each place loads (one of that section's later runs; its first ones covered a few places); the
  heap's cursor does not move.
- docs/MEMORY.md, the table: `gMonsterFileBuffer` (0x8020E6F0) holds a battle area's monster set (`LoadMonsterSet`)
  up to 0x80295AB0, where the unused range above the largest set (set 1) begins, and the same address as
  `gNpcFileBuffer` holds a town's NPC area file (`LoadNPCArea`) up to 0x8026E340. Checked: the sweep loads all six
  monster sets and all seven NPC area files, and the largest of each ends at the table's address.

**The places** come from the build's own data: `gMapTable`'s 36 rows, and in each map's file its submaps. The number
of submaps is the last byte of the row (`sMapData.unk40`), which the data gives and no code reads; each submap's
number of entrances is its `entranceCount` likewise. Every submap has at least one, so entrance 0 is always there.

**What is forced:** the warps' writes, listed in the report. Brian stands where entrance 0 puts him; a message window
that opens is read as a player would, and the report lists the places where one did.

**What it does not show:** walking, battles, events that need a story flag or an item, the submaps' other entrances, or
what a place loads later (a battle's monsters are loaded on entering, so they are covered; a battle's own work is not)."""
import struct

import scenario

NAME = 'places'
CLASS = 'forced'
CLAIMS = ['docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused as every submap of every map '
          'loads; the heap\'s cursor unmoved',
          'docs/MEMORY.md, the table: the six monster sets at gMonsterFileBuffer, the largest ending at 0x80295AB0; the '
          'seven NPC area files at the same address, the largest ending at 0x8026E340',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in one '
          'audio frame, in this run (the peaks recorded; scenario.py)',
          'docs/VIEW.md, "The frame block": at most 550 matrices and 2,560 display-list commands in a frame, in this '
          'run (the peaks recorded; frame_pools.py)']

MONSTER_SETS, MONSTER_END = 6, 0x80295AB0   # gMonsterSets' 6 rows; MEMORY.md's table: monster_file's end
NPC_FILES, NPC_END = 7, 0x8026E340          # the 7 NPC area files (npc_blob_0-6); MEMORY.md's table: npc_file's end
STAY = 1                 # seconds in each place
SETTLE = 30              # seconds a place may take to settle before the run stops
LIMIT = 3600             # seconds of emulated time


def submap_lists(b):
    """(map, [entrance counts]) for every row of gMapTable, from the build's bytes."""
    t = b.elf.sym('gMapTable')
    L, S = b.layout('sMapData'), b.layout('Submap')
    raw = b.elf.bytes_at(t['value'], t['size'], section=t['section'])
    off = {m.name: m.offset for m in S.members}
    out = []
    for m in range(t['size'] // L.size):
        row = raw[m * L.size:(m + 1) * L.size]
        h = b.decode(L, row)
        n = row[L.member('unk40').offset + 3]
        sec = '.' + b.rom_label(h['romStart'])
        d = b.elf.bytes_at(h['submaps'], S.size * n, section=sec)
        out.append((m, [struct.unpack_from('>H', d, k * S.size + off['entranceCount'])[0] for k in range(n)]))
    return out


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, frames=True)
    sc.write_canaries()
    maps = submap_lists(b)
    buf = b.addr('gMonsterFileBuffer')
    seen, broken = {}, []

    def enter(m, k):
        def step(sc, t):
            st = seen.setdefault((m, k), {})
            if 'asked' not in st:
                if sc.settled() and sc.forced.can_warp():
                    st['asked'] = t
                    sc.at_poll(lambda: sc.forced.warp(m, k, 0), 'the warp to map %d, submap %d' % (m, k))
                    return False
                sc.read_windows(t)
                if sc.step_start is None:
                    sc.step_start = t
                if t >= sc.step_start + SETTLE * 60:
                    raise RuntimeError('before map %d, submap %d: the place did not settle in %d s' % (m, k, SETTLE))
                return False
            if sc.pending is not None:
                return False
            wins, state = sc.windows()
            if sc.mode == sc.MODE['gameplay'] and sc.place() == (m, k) and not state & (
                    sc.GS['MAP_CHANGE'] | sc.GS['LOAD_NEXT']):
                st['arrived'] = t
                return True
            if t >= st['asked'] + SETTLE * 60:
                raise RuntimeError('map %d, submap %d: not arrived in %d s (now map %d, submap %d, mode %s)' % (
                    m, k, SETTLE, sc.place()[0], sc.place()[1], sc.mode))
            return False
        step.why = 'map %d, submap %d entered' % (m, k)
        return step

    def stay(m, k, last):
        def step(sc, t):
            st = seen[(m, k)]
            if sc.step_start is None:
                sc.step_start = t
            if sc.read_windows(t):
                st['window'] = True
            if t >= sc.step_start + STAY * 60:
                if last:                               # the map's last submap: the canaries read back
                    bad = sc.canaries_changed()
                    if bad and not broken:
                        broken.append('after map %d: %s' % (m, '; '.join(bad)))
                return True
            return False
        step.why = 'map %d, submap %d, %d s' % (m, k, STAY)
        return step

    plan = [scenario.new_game]
    for m, ents in maps:
        for k in range(len(ents)):
            plan += [enter(m, k), stay(m, k, k == len(ents) - 1)]
    sc.run(plan, LIMIT)
    sc.finish()
    done = [p for p, st in seen.items() if 'arrived' in st]
    total = sum(len(e) for _, e in maps)
    rep.check('every submap of every map entered', len(done) == total, '%d of %d (%d maps)' % (
        len(done), total, len(maps)))
    rep.check('the canaries after each map (MEMORY.md)', not broken, broken[0] if broken else
              'every word as written after each of the %d maps' % len(maps))
    files = {}                                          # what each place loaded into the shared buffer
    for p in done:
        st = seen[p]
        nxt = min([seen[q]['asked'] for q in done if seen[q]['asked'] > st['asked']] or [sc.t_end + 1])
        for f in sc.files(since=st['asked'], until=nxt):
            if f['va'] == buf:
                files.setdefault(b.rom_label(f['dev']), (f['n'], f['va'] + f['n'], p))
    for prefix, what, count, end, doc in (
            ('monsters_', 'monster sets (LoadMonsterSet)', MONSTER_SETS, MONSTER_END, '"monster_file" ends 0x%08X'),
            ('npc_blob_', 'NPC area files (LoadNPCArea)', NPC_FILES, NPC_END, '"npc_file" ends 0x%08X')):
        got = {k: v for k, v in files.items() if k.startswith(prefix)}
        rep.record('the %s loaded at 0x%08X' % (what, buf), '%d: ' % len(got) + '; '.join(
            '%s 0x%X bytes, ending 0x%08X (first at map %d, submap %d)' % (name, n, e, p[0], p[1])
            for name, (n, e, p) in sorted(got.items(), key=lambda x: -x[1][0])))
        top = max((v[1] for v in got.values()), default=None)
        rep.check('every one of the %d %s, the largest ending at MEMORY.md\'s 0x%08X' % (count, what, end),
                  len(got) == count and top == end, '%d seen, the largest ending at %s (MEMORY.md\'s table: %s)' % (
                      len(got), '0x%08X' % top if top else 'none', doc % end))
    others = sorted(k for k in files if not k.startswith(('monsters_', 'npc_blob_')))
    if others:
        rep.record('other files loaded at 0x%08X' % buf, ', '.join(others))
    rep.record('the places where a window opened', ', '.join(
        '%d/%d' % p for p in sorted(done) if seen[p].get('window')) or 'none')
    sc.details()
