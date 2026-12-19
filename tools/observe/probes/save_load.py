"""save_load: a save at an inn, the console powered off and on, and the save loaded from the title's Continue, every
saved field checked against what was saved; the RAM docs/MEMORY.md shows unused watched through both. Class: forced (the
way to the inn).

**The claims:**
- docs/SAVE.md, "Original and modified builds": in ares, a save of the original loads with every saved field
  restored. The fields are the build's own definition, `tools/save_format.json` (made from the source by
  `tools/save_format.py`): each field's bytes are read from the variable it is saved from (`saved_from`) as the save
  is made, and from the variable it is restored into (`restored_into`) as the load has restored them. `cleared` is one
  bit of `gGameState` (`GAME_STATE_CLEARED`), compared as that bit.
- docs/SAVE.md, "How the game uses it": the inn's Yes rests Brian and opens the save pages; A on the list's new row
  takes a new note and saves (`SaveToPak`), then asks whether to continue (prompt 23); the title's Continue opens them
  to load, and A on the save's row loads it (`LoadSaveSlot`, `ReadSaveRecord`) and enters play.
- docs/SAVE.md and docs/PORTING.md: each part of the note is written in its full size from a smaller variable, so it
  carries the RAM after that variable along. Every write of the note (`osPfsReadWriteFile`) is read in RAM as the game
  makes it, and compared with the note in the pak: the parts' last bytes among them.
- docs/SAVE.md: the save list's name test compares a 17th byte that nothing writes (`CompareBytes`); 0x00 in ares.
- docs/MEMORY.md, "Unused RAM": no DMA reaches the three unused ranges or the audio heap's top, and nothing else writes
  them, through a save and a load (one of that section's later runs); the heap's cursor does not move.

**How it runs.** Two sessions, as a player would: the console is switched off after the save and on again.
1. `scenario.new_game`, then the Return spell's transition to the inn's room (`INN`), at entrance 0.
2. The innkeeper is the room's NPC whose record's `talkType` is `NPC_TALK_INN` (`gNpcs`, read in RAM). Brian is put in
   front of it, facing it, by the Wings' transition to that point (`forced.wings`): close enough for `FindTalkTarget`
   (15 units, 25 for an NPC with `NPC_WIDE_TALK`), tried on the NPC's four sides in turn until the game itself picks
   the innkeeper as `gTalkTarget`.
3. Brian stands there until `gPlayTime` counts its first minute (1,501 of `UpdateTimeOfDay`'s calls in one room),
   so that the saved play time differs from a fresh console's. Then A to talk; A at each waiting page; A on Yes in the
   choice box. The rest and the save pages follow by themselves.
4. A on the list's new row; at prompt 23, the hand moved to No (one push of the stick) and A, which closes the pages.
   The saved variables are read at `SaveToPak`'s entry, where `WriteSaveRecord` has yet to copy them.
5. Brian stays in the inn until ares has written the Controller Pak's image, which it does by itself every 30 seconds
   (ending the session writes nothing), and the session ends. The image's note table must hold one note
   with the game's codes and name (`save_format.json`'s `note`), and that note, its pages followed through the pak's
   page table, must hold each field at the format's offset as the variables held it at `SaveToPak`: the save reached
   the file, laid out as the format says.
6. A second session starts with a copy of that image: Start through the splash and PUSH START, the stick once to the
   right (Continue), Start; A on the save's row. The variables are read at `LoadSaveSlot`'s entry, and again at the
   instruction after its call of `ReadSaveRecord`, found in the build's code: every field is restored there, and
   nothing after the load (`RespawnAtSavePoint` sets Brian's radius) has run yet.

**Its positive control:** the save is made in the inn's room, not where a new game or a fresh console starts, so the
saved map and room differ from the values the load session holds at `LoadSaveSlot`'s entry; the comparison would fail
if the load restored nothing.

**What is forced:** the two transitions' writes, listed in the report. Everything after them is the game's own path.

**Emulator-dependent:** the save list's name test reads a stack byte `osPfsFileState` never writes (SAVE.md): 0x00 in
ares, so the save is listed there; real hardware is not checked.

**What it does not show:** an overwrite, a deletion, a full or damaged pak (SAVE.md's other checks), the other inns,
or a save made later in the game. A new game's state is close to a fresh console's: a field that already held the
saved value before the load (the report names them) shows only that the load kept it, not that it wrote it; the pak's
note shows those fields were saved. The report holds which fields matched, never their values."""
import json
import math
import os
import struct
import time

import scenario
from session import Session

NAME = 'save_load'
CLASS = 'forced'
CLAIMS = ['docs/SAVE.md, "Original and modified builds": a save of the original loads with every saved field restored '
          '(the fields of tools/save_format.json, saved_from against restored_into)',
          'docs/SAVE.md, "How the game uses it": the inn\'s Yes, the new row\'s save, prompt 23; the title\'s Continue '
          'and the load',
          'docs/SAVE.md and docs/PORTING.md: the note\'s parts carry the RAM after their variables',
          'docs/SAVE.md: the name test\'s 17th byte, which nothing writes, is 0x00 in ares (emulator-dependent)',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through a save and a load',
          'docs/AUDIO.md, the hazard table: at most 31 audio DMA buffers in use at once and at most 32 transfers in '
          'one audio frame, in this run (the peaks recorded; scenario.py)']

INN = (15, 5)           # an inn's room: gRespawnLocationTbl's first row (src/actors/player_tables.c), DrawSaveList's first place
LIMIT = 600             # seconds of emulated time, each session
STICK = 80              # a push well past the 20 every menu tests
SIDES = (0.0, math.pi, math.pi / 2, -math.pi / 2)   # in front of the innkeeper first, then behind, then the sides


class Prefixed:
    """The report, with a prefix on each check and record: the load session's own run of the shared checks."""
    def __init__(self, rep, prefix):
        self.rep, self.prefix = rep, prefix

    def check(self, what, ok, detail):
        self.rep.check(self.prefix + what, ok, detail)

    def record(self, what, value):
        self.rep.record(self.prefix + what, value)

    def detail(self, line):
        self.rep.detail(line)


def save_fields(b):
    """(name, kind, a, n, offset): from tools/save_format.json, the variable each field is saved from and restored
    into, and the field's offset in the note. kind 'bytes' compares the variable's first n bytes (n the field's size;
    the build's symbol must hold at least that many: only storyFlags is shorter than its variable, gStoryFlags[0] of
    four); 'bit' (cleared) compares one bit of gGameState, n being the bit."""
    fmt = json.load(open(os.path.join(b.root, 'tools', 'save_format.json'), encoding='utf-8'))
    out, partial = [], []
    for part in ('record', 'data'):
        for f in fmt[part]:
            src, dst = f['saved_from'], f['restored_into']
            if src != dst:
                raise RuntimeError('save_format.json: %s is saved from %s and restored into %s' % (f['name'], src, dst))
            if '&' in src:
                var, bit = (x.strip() for x in src.split('&'))
                out.append((f['name'], 'bit', b.addr(var), b.define(bit), f['offset']))
                continue
            size = b.elf.sym(src)['size']
            if size < f['bytes']:
                raise RuntimeError('save_format.json: %s has %d bytes, its variable %s %d' % (
                    f['name'], f['bytes'], src, size))
            if size > f['bytes']:
                partial.append('%s: the first %d of %s\'s %d bytes' % (f['name'], f['bytes'], src, size))
            out.append((f['name'], 'bytes', b.addr(src), f['bytes'], f['offset']))
    return fmt['note'], out, partial


def read_fields(r, fields):
    got = {}
    for name, kind, a, n, _ in fields:
        got[name] = (r.u32(a) & n) != 0 if kind == 'bit' else r.read(a, n)
    return got


PAGE = 0x100              # a Controller Pak's page; one bank of 128 pages (32 KiB)
INODES, DIRECTORY = 1, 3  # libultra's file system: the page table at page 1, the note table at pages 3 and 4
PFS_EOF = 1               # the page table's mark for a note's last page


def pak_notes(saves, note):
    """The notes of the Controller Pak's image ares wrote that carry the game's codes and name, each with its bytes.
    The note table: 16 entries of 32 bytes (game code, company code, the first page as bank and page, ..., the
    extension at 12, the name at 16); the page table: an entry of two bytes (bank, page) per page, naming the note's
    next page, PFS_EOF after its last."""
    paks = [os.path.join(d, f) for d, _, fs in os.walk(saves) for f in fs if f.endswith('.pak')]
    if len(paks) != 1:
        return None, '%d pak images in %s' % (len(paks), saves)
    data = open(paks[0], 'rb').read()
    name = bytes.fromhex(note['name_bytes'])
    found = []
    for i in range(16):
        e = data[DIRECTORY * PAGE + i * 32:DIRECTORY * PAGE + (i + 1) * 32]
        game, company = struct.unpack('>IH', e[:6])
        if game == note['game_code'] and company == note['company_code'] and e[16:32] == name:
            body, page = b'', e[7]
            for _ in range(128):
                body += data[page * PAGE:(page + 1) * PAGE]
                page = data[INODES * PAGE + page * 2 + 1]
                if page == PFS_EOF:
                    break
            found.append((i, body))
    return found, '%s (%d bytes)' % (os.path.basename(paks[0]), len(data))


def call_site(b, func, callee):
    """The instruction after `func`'s only call of `callee` and its delay slot."""
    fn = b.elf.sym(func)
    code = b.elf.bytes_at(fn['value'], fn['size'], section=fn['section'])
    jal = (3 << 26) | ((b.addr(callee) >> 2) & 0x3FFFFFF)
    hits = [i for i in range(0, len(code), 4) if struct.unpack_from('>I', code, i)[0] == jal]
    if len(hits) != 1:
        raise RuntimeError('%s calls %s %d times in the build, not once' % (func, callee, len(hits)))
    return fn['value'] + hits[0] + 8


class Saves:
    """The save pages' state, read in one batch."""
    def __init__(self, sc):
        b = sc.b
        self.sc = sc
        self.names = ['gSaveMenuState', 'gSavePrompt', 'gSavePromptChoice', 'gSaveInputDelay', 'gSaveSlotCursor',
                      'gMenuState']
        self.addrs = [b.addr(n) for n in self.names]
        self.sizes = [2, 1, 1, 1, 1, 2]
        self.slots = b.addr('gSaveSlots')
        D = b.define
        self.STEP, self.OPEN, self.SHOWN = D('SAVE_MENU_STEP'), D('SAVE_MENU_OPEN'), D('SAVE_MENU_CHOICE_SHOWN')
        self.LOADED = D('SAVE_MENU_LOADED')
        self.LIST, self.PROMPT = D('SAVE_STEP_LIST'), D('SAVE_STEP_PROMPT')
        self.CONTINUE = D('SAVE_PROMPT_CONTINUE')
        self.MODE_MASK = D('SAVE_MODE_MASK')

    def read(self):
        got = self.sc.r.batch(['m%x,%x' % (a, n) for a, n in zip(self.addrs, self.sizes)])
        v = {}
        for name, n, g in zip(self.names, self.sizes, got):
            raw = bytes.fromhex(g.decode())
            v[name] = struct.unpack('>' + {1: 'b' if name in ('gSaveInputDelay', 'gSaveSlotCursor') else 'B',
                                           2: 'H'}[n], raw)[0]
        cur = max(v['gSaveSlotCursor'], 0)
        v['row'] = struct.unpack('>b', self.sc.r.read(self.slots + cur * 2, 1))[0]
        v['step'] = v['gSaveMenuState'] & self.STEP
        return v


def run(s, b, rep):
    note, fields, partial = save_fields(b)
    rep.record('the fields (tools/save_format.json)', '%d; shorter than their variable: %s' % (
        len(fields), '; '.join(partial) or 'none'))
    D = b.define
    INN_TALK, WIDE = D('NPC_TALK_INN'), D('NPC_WIDE_TALK')
    CHOICE, SAVE_MENU = D('MESSAGE_CHOICE'), D('GAME_STATE_SAVE_MENU')
    npc_l, rec_l, tr_l = b.layout('Npc'), b.layout('NpcRecord'), b.layout('ActorTransform')
    msg_l = b.layout('Message')
    o_tr, o_rec = npc_l.member('transform').offset, npc_l.member('record').offset
    o_pos, o_yrot, o_flags = tr_l.member('pos').offset, tr_l.member('yrot').offset, tr_l.member('stateFlags').offset
    o_talk = rec_l.member('talkType').offset
    o_choice = msg_l.member('choice').offset
    npcs, npc_count, talk_target = b.addr('gNpcs'), b.addr('gNpcCount'), b.addr('gTalkTarget')
    play_time = b.addr('gPlayTime')
    saved, restored, st = {}, {}, {}

    # ---- the first session: the save
    sc = scenario.Scenario(s, b, rep)
    sv = Saves(sc)
    sc.write_canaries()

    def on_save(stop):
        if not saved:
            saved.update(read_fields(sc.r, fields))
            st['save_at'] = sc.now()
        return False
    sc.breaks[b.addr('SaveToPak')] = on_save
    writes = []
    PFS_WRITE = b.define('PFS_WRITE', sdk=('PR/os.h',))

    def on_file(stop):
        g = sc.r.regs()
        if g['a2'] == PFS_WRITE:
            n, p = struct.unpack('>II', sc.r.read(g['sp'] + 0x10, 8))
            writes.append((g['a3'], n, p, sc.r.read(p, n)))
        return False
    sc.breaks[b.addr('osPfsReadWriteFile')] = on_file

    def to_inn(sc, t):
        if 'asked' not in st:
            if sc.settled() and sc.forced.can_warp():
                st['asked'] = t
                sc.at_poll(lambda: sc.forced.warp(INN[0], INN[1], 0), 'the warp to the inn (map %d, submap %d)' % INN)
            else:
                sc.read_windows(t)
            return False
        return sc.pending is None and sc.place() == INN and sc.settled()
    to_inn.why = 'the inn\'s room entered (map %d, submap %d)' % INN

    def find_innkeeper(sc, t):
        n = sc.r.u32(npc_count)
        for i in range(n):
            base = npcs + i * npc_l.size
            rec = sc.r.u32(base + o_rec)
            if struct.unpack('>H', sc.r.read(rec + o_talk, 2))[0] == INN_TALK:
                x, y, z = struct.unpack('>fff', sc.r.read(base + o_tr + o_pos, 12))
                yaw = struct.unpack('>f', sc.r.read(base + o_tr + o_yrot, 4))[0]
                wide = struct.unpack('>H', sc.r.read(base + o_tr + o_flags, 2))[0] & WIDE != 0
                st.update(inn=i, x=x, z=z, yaw=yaw, wide=wide, side=0)
                return True
        raise RuntimeError('no NPC with NPC_TALK_INN among the %d of map %d submap %d' % ((n,) + INN))
    find_innkeeper.why = 'the innkeeper found (NPC_TALK_INN)'

    def approach(sc, t):
        """Put Brian in front of the innkeeper by the Wings' transition, side by side until the game picks it."""
        if 'placed' not in st:
            if st['side'] >= len(SIDES):
                raise RuntimeError('on none of the innkeeper\'s four sides did the game pick it as gTalkTarget')
            if sc.settled() and sc.forced.can_warp():
                d = 20.0 if st['wide'] else 11.0
                a = st['yaw'] + SIDES[st['side']]
                bx, bz = st['x'] + d * math.sin(a), st['z'] + d * math.cos(a)
                face = math.atan2(st['x'] - bx, st['z'] - bz)
                st['placed'] = t
                why = 'the Wings\' transition to %.1f units on the innkeeper\'s side %d, facing it' % (d, st['side'])
                sc.at_poll(lambda: sc.forced.wings(INN[0], INN[1], bx, bz, face), why)
            return False
        if sc.pending is not None or not sc.settled():
            st['placed'] = max(st['placed'], t)
            return False
        if sc.r.u32(talk_target) == st['inn'] + 1:
            return True
        if t - st['placed'] > 60:
            st['side'] += 1
            del st['placed']
        return False
    approach.why = 'Brian in front of the innkeeper, picked as gTalkTarget'

    def minute(sc, t):
        sc.read_windows(t)
        return struct.unpack('>H', sc.r.read(play_time, 2))[0] >= 1
    minute.why = 'Brian stands until gPlayTime counts its first minute'

    def talk(sc, t):
        if 'talked' not in st:
            st['talked'] = t
            sc.press(sc.A, 'A to talk to the innkeeper')
            return False
        if sc.mode == sc.MODE['menu']:
            return True                                  # the rest is over and the save pages are open
        wins, state = sc.windows()
        for i, w in enumerate(wins):
            if w & CHOICE and w & sc.F['FRONT'] and w & sc.F['OPEN'] and not w & sc.F['CLOSING']:
                ch = struct.unpack('>b', sc.r.read(sc.win + i * sc.win_size + o_choice, 1))[0]
                if ch == 0:
                    sc.press(sc.A, 'A on Yes in the inn\'s choice box')
                else:
                    sc.press(0, 'the stick up to Yes (the hand on %d)' % ch, y=STICK)
                return False
        if not state & SAVE_MENU:
            sc.read_windows(t)
        return False
    talk.why = 'the innkeeper\'s Yes: the rest, then the save pages'

    def save(sc, t):
        v = sv.read()
        if sc.mode == sc.MODE['gameplay']:
            return bool(saved) and sc.settled()
        if sc.mode != sc.MODE['menu'] or not v['gSaveMenuState'] & sv.OPEN:
            return False
        if v['gMenuState'] & sv.MODE_MASK != D('SAVE_MODE_SAVE'):
            raise RuntimeError('the save pages opened in mode 0x%X, not SAVE_MODE_SAVE' % v['gMenuState'])
        if v['step'] == sv.LIST and not saved:
            if v['row'] != -2:
                raise RuntimeError('the list\'s cursor is on row %d, not a new row (-2)' % v['row'])
            sc.press(sc.A, 'A on the list\'s new row')
        elif v['step'] == sv.PROMPT:
            if v['gSavePrompt'] != sv.CONTINUE:
                raise RuntimeError('the save pages show prompt %d, not %d (continue)' % (v['gSavePrompt'], sv.CONTINUE))
            if v['gSaveMenuState'] & sv.SHOWN:
                if v['gSavePromptChoice'] == 0:
                    sc.press(0, 'the stick down to No at prompt 23', y=-STICK)
                else:
                    sc.press(sc.A, 'A on No at prompt 23 (close)')
        return False
    save.why = 'saved on a new row, the pages closed'

    def written(sc, t):
        """ares writes the pak's image by itself, every 30 seconds of the host's time: Brian stays until it has."""
        sc.read_windows(t)
        st.setdefault('closed', time.time())
        return (s.pak_written() or 0) > st['closed']
    written.why = 'Brian stays in the inn until ares has written the pak\'s image'

    sc.run([scenario.new_game, to_inn, find_innkeeper, approach, minute, talk, save, written], LIMIT)
    sc.finish()
    sc.details()
    if 'inn' in st:
        rep.record('the innkeeper', 'gNpcs[%d] at (%.1f, %.1f), %s; picked from side %d' % (
            st['inn'], st['x'], st['z'], 'NPC_WIDE_TALK' if st['wide'] else '15 units', st['side']))
    rep.check('the save made (SaveToPak reached, the saved variables read)', bool(saved),
              'at retrace %d' % st['save_at'] if saved else 'SaveToPak never ran')
    s.close()
    found, what = pak_notes(s.saves(), note)
    rep.check('the save in the Controller Pak\'s image ares wrote (a note with the game\'s codes and name)',
              bool(found) and len(found) == 1, '%s: note %s, %s bytes' % (what, found[0][0], len(found[0][1]))
              if found else '%s: no such note' % what)
    if not saved or not found:
        return
    body = found[0][1]
    off = []
    for name, kind, a, n, o in fields:
        if kind == 'bit':
            same = (struct.unpack('>H', body[o:o + 2])[0] != 0) == saved[name]
        else:
            same = body[o:o + n] == saved[name]
        if not same:
            off.append(name)
    rep.check('each field in the note at save_format.json\'s offset, as saved (SAVE.md, "For a port")', not off,
              'all %d as the variables held them at SaveToPak' % len(fields) if not off else
              '%d differ: %s' % (len(off), ', '.join(off)))

    parts = [p for p in json.load(open(os.path.join(b.root, 'tools', 'save_format.json'), encoding='utf-8'))['parts']
             if p.get('type_bytes') and p['type_bytes'] < p['bytes']]
    wrong = ['0x%X' % o for o, n, p, data in writes if body[o:o + n] != data]
    tails = []
    for part in parts:
        o, n = part['offset'], part['bytes']
        hit = next((w for w in writes if w[0] <= o and o + n <= w[0] + w[1]), None)
        if hit:
            at = hit[2] + o - hit[0] + part['type_bytes']
            tail = hit[3][o - hit[0] + part['type_bytes']:o - hit[0] + n]
            tails.append('%s: %d bytes past its %s, from %s%s' % (part['part'], len(tail), part['type'], b.label(at),
                                                                 '' if any(tail) else ', all zero here'))
    rep.check('the note\'s parts carry the RAM after their variables (SAVE.md, PORTING.md)', bool(writes) and not wrong and
              len(tails) == len(parts), '%d writes, %d bytes, each in the note as the RAM held it; %s' % (
                  len(writes), sum(w[1] for w in writes), '; '.join(tails)) if not wrong else 'differ at %s' % ', '.join(wrong))

    # ---- the second session: the load
    s2 = Session(s.build, s.ares, s.rom, os.path.join(s.out, 'load'), s.port, s.interpreter, s.show, s.extra)
    try:
        s2.start(saves_from=s.saves())
        rep2 = Prefixed(rep, 'the load session: ')
        sc2 = scenario.Scenario(s2, b, rep2)
        sv2 = Saves(sc2)
        sc2.write_canaries()
        before = {}

        def on_load(stop):
            if not before:
                before.update(read_fields(sc2.r, fields))
            return False
        sc2.breaks[b.addr('LoadSaveSlot')] = on_load

        def on_restored(stop):
            if not restored:
                restored.update(read_fields(sc2.r, fields))
                st['load_at'] = sc2.now()
            return False
        sc2.breaks[call_site(b, 'LoadSaveSlot', 'ReadSaveRecord')] = on_restored
        unwritten, name_at = [], b.addr('gSaveNoteName')

        def on_compare(stop):
            g = sc2.r.regs()
            if g['a0'] == name_at:
                unwritten.append(sc2.r.read(g['a1'] + g['a2'], 1)[0])
            return False
        sc2.breaks[b.addr('CompareBytes')] = on_compare

        def continue_game(sc, t):
            if sc.mode == sc.MODE['splash']:
                sc.press(sc.START, 'Start in MODE_SPLASH')
            elif sc.mode == sc.MODE['title']:
                ms, ch = sc.r.u32(b.addr('gTitleMenuState')), sc.r.read(b.addr('gTitleChoice'), 1)[0]
                choice = ch & D('TITLE_CHOICE_MASK')
                if ms == 0:
                    sc.press(sc.START, 'Start at PUSH START (gTitleMenuState 0)')
                elif ms == 2 and choice == D('TITLE_CHOICE_NEW_GAME'):
                    sc.press(0, 'the stick right, from New Game', x=STICK)
                elif ms == 2 and choice == D('TITLE_CHOICE_CONTINUE'):
                    sc.press(sc.START, 'Start on Continue (gTitleChoice 0x%02X)' % ch)
                elif ms == 2 and choice != 0:
                    raise RuntimeError('the title menu is on choice 0x%02X' % ch)
            elif sc.mode == sc.MODE['menu']:
                return True
            return False
        continue_game.why = 'the title\'s Continue'

        def load(sc, t):
            v = sv2.read()
            if sc.mode == sc.MODE['gameplay']:
                return bool(restored) and sc.settled()
            if sc.mode != sc.MODE['menu'] or not v['gSaveMenuState'] & sv2.OPEN:
                return False
            if v['gMenuState'] & sv2.MODE_MASK != D('SAVE_MODE_LOAD'):
                raise RuntimeError('the save pages opened in mode 0x%X, not SAVE_MODE_LOAD' % v['gMenuState'])
            if v['step'] == sv2.PROMPT:
                raise RuntimeError('the load pages show prompt %d, not the list' % v['gSavePrompt'])
            if v['step'] == sv2.LIST and not restored:
                if v['row'] < 0:
                    raise RuntimeError('the list\'s cursor is on row %d, not a save' % v['row'])
                sc.press(sc.A, 'A on the save\'s row')
            st['menu_state'] = v['gSaveMenuState']
            return False
        load.why = 'the save loaded, play entered'

        sc2.run([continue_game, load, sc2.wait(1, 'a second in play after the load')], LIMIT)
        sc2.finish()
        rep.record('the load session\'s place', 'map %d submap %d' % sc2.place())
        rep.check('the name test\'s 17th byte, which nothing writes, is 0x00 (SAVE.md; emulator-dependent)',
                  bool(unwritten) and set(unwritten) == {0}, '%d comparisons: %s' % (
                      len(unwritten), ', '.join('0x%02X' % x for x in sorted(set(unwritten))) or 'none'))
    finally:
        s2.close()

    rep.check('the load reached (the instruction after LoadSaveSlot\'s ReadSaveRecord)', bool(restored),
              'at retrace %d of the load session' % st['load_at'] if restored else 'never reached')
    if not restored:
        return
    moved = [n for n, _, _, _, _ in fields if before[n] != restored[n]]
    rep.check('the positive control: the load changed the variables (read at LoadSaveSlot\'s entry, then after '
              'ReadSaveRecord), the saved map and room among them',
              'map' in moved and 'room' in moved and saved['map'] != before['map'],
              '%d of %d fields differ from the fresh console\'s values before the load: %s' % (
                  len(moved), len(fields), ', '.join(moved)))
    bad = [n for n, _, _, _, _ in fields if saved[n] != restored[n]]
    rep.check('every saved field restored (SAVE.md; tools/save_format.json\'s %d fields)' % len(fields), not bad,
              'all %d equal; %d of them already held the saved value before the load, so for those this shows only '
              'that the load kept it: %s' % (len(fields), len(fields) - len(moved),
                                               ', '.join(n for n, _, _, _, _ in fields if n not in moved))
              if not bad else '%d differ: %s' % (len(bad), ', '.join(bad)))
    sv_map = struct.unpack('>i', saved['map'])[0], struct.unpack('>i', saved['room'])[0]
    rep.check('the save made in the inn\'s room', sv_map == INN, 'map %d submap %d' % sv_map)
