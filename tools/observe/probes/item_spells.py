"""item_spells: the six items that cast a spell, used in a battle: the spell each casts, that it cannot miss, and when the menu refuses it.
Class: forced (the fights are arranged: `fight.py`; the inventory is written).

**What it does.** In a room of level ground Brian walks into a battle against one enemy, 60 units off. On his turn the inventory is written to
hold one item alone; R opens the menu and A uses it. Each item is used four times (the Replica Doll, which ends the fight, once). Then, with the battle
marked as a boss's (`BATTLE_BOSS` in `gBattleState`, for the menu's test alone), the menu is asked for each once more.

**What it checks:**
- the item casts the spell its record names (`SpawnSpell`), with `SPELLSLOT_SURE`;
- the spell touches its target, with no miss or dodge in any of the uses, and its status takes every time: a cast of the same spell by Brian
  rolls for both;
- the item is gone from the inventory after its use;
- in a boss battle the menu refuses the three items whose record says so, and uses the other three.

**What it does not show:** a boss battle itself (only its bit is set, and cleared again), several enemies, or the same items in the field, where
none of them can be used."""
import struct

import battle
import fight
import reach
import scenario

NAME = 'item_spells'
CLASS = 'forced'
CLAIMS = ['docs/SPELLS.md, "Items that cast a spell": each item\'s spell, sure to hit and to take, and where it can be used',
          'docs/BATTLE.md, "Items": ITEM_TYPE_SPELL casts with SPELLSLOT_SURE, so it hits and its statuses take with no rolls']

ROOM, AREA = (34, 2), 1
USES = 4
MIDDLE = (-120.0, 195.0)    # the fight spot farthest from the room's walls
LIMIT = 1800                # seconds of emulated time


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep, audio=False, events=False)
    bt, r, D = battle.Battle(sc), s.r, b.define
    f, C, done = fight.Fight(sc, bt), reach.tool(b), []
    items = {it['id']: it for it in C.W.items if it['effect'] and 'spell' in it['effect']}
    bag, slots = b.addr('gInventory'), b.elf.sym('gInventory')['size']
    R, MENU = sc.pad.button('R_TRIG'), D('GAME_STATE_ITEM_MENU')
    ends = [i for i, it in items.items() if C.spells[tuple(it['effect']['spell'])]['stored']['spell_type'] == 3]
    todo = [dict(item=i, boss=False) for i in items if i not in ends for _ in range(USES)]
    todo += [dict(item=i, boss=True) for i in items if i not in ends] + [dict(item=i, boss=on) for i in ends for on in (True, False)]
    st = dict(case=None, phase='arrange', t0=0)

    def boss(on):
        v, bit = bt.u16(bt.state), D('BATTLE_BOSS')
        sc.forced.write('gBattleState %s BATTLE_BOSS' % ('with' if on else 'without'), bt.state, struct.pack('>H', v | bit if on else v & ~bit))

    def finish(c, used):
        log = f.stop_watching()
        log.update(used=used, left=r.read(bag, 1)[0], enemy=f.get('battleData.statsBuf.statusFlags', '>H') & ~D('STATUS_IMMOBILE'),
                   mine=f.brian_status(), state=bt.u16(bt.state), immobile=c.get('took'))
        done.append(log)
        st.update(case=None, phase='arrange')

    def step(sc, t):
        if sc.pending is not None:
            return False
        c = st['case']
        if not bt.u16(bt.state) & bt.ACTIVE:
            if c is None or not log_left(c):
                raise RuntimeError('the battle ended with %d uses left' % len(todo))
            finish(c, True)
            return True
        if st['phase'] == 'arrange':
            if not f.ready():
                return False
            if not todo:
                return True
            c = st['case'] = todo.pop(0)
            f.become(0, hp=20000)
            f.apart(60.0)
            f.rest()
            sc.forced.write('gInventory: item %d alone' % c['item'], bag, bytes([c['item']]) + b'\xff' * (slots - 1))
            if c['boss']:
                boss(True)
            f.watch(case=c)
            f.at_turn = f.lose_turn
            st.update(phase='open', t0=t)
            sc.press(R, 'R: the item menu (item %d%s)' % (c['item'], ', as against a boss' if c['boss'] else ''))
        elif st['phase'] == 'open':
            if r.u32(bt.game_bits) & MENU:
                if t - st['t0'] > 20:                          # the menu drawn
                    st.update(phase='use', t0=t)
                    sc.press(sc.A, 'A: use it')
            elif t - st['t0'] > 40:
                raise RuntimeError('R opened no menu')
        elif st['phase'] == 'use':
            if not r.u32(bt.game_bits) & MENU:
                if c['boss']:
                    boss(False)
                st['phase'] = 'wait'
            elif t - st['t0'] > 60:                            # the menu is still open: refused
                if c['boss']:
                    boss(False)
                f.at_turn = None
                st.update(phase='close', t0=t)
                sc.press(sc.pad.button('B_BUTTON'), 'B: the menu closed')
        elif st['phase'] == 'close':
            if not r.u32(bt.game_bits) & MENU:
                finish(c, False)
        elif st['phase'] == 'wait':
            c['took'] = f.get('battleData.statsBuf.statusFlags', '>H')  # read until the enemy's turn, where the probe makes it immobile itself
            if bt.u16(bt.state) & bt.ENEMY or not f.at_turn:
                st['phase'] = 'back'
        elif f.ready() and not f.at_turn:
            finish(c, True)
        return False
    step.why = 'the items used'

    def log_left(c):
        return C.spells[tuple(items[c['item']]['effect']['spell'])]['stored']['spell_type'] == 3

    sc.run([scenario.new_game, f.enter(ROOM, AREA), f.start(MIDDLE), step], LIMIT)
    rep.check('the plan done', sc.stop_reason == 'the plan done', sc.stop_reason or 'stopped')
    rep.record('the run', 'ended at retrace %d; %d uses; %d forced writes' % (sc.t_end, len(done), len(sc.forced.writes)))
    wrong, missed, kept, menu = [], [], [], []
    for log in done:
        c, it = log['case'], items[log['case']['item']]
        k = tuple(it['effect']['spell'])
        d, name = C.spells[k]['stored'], C.W.item_name(c['item'])
        rep.detail('%2d %-15s %-18s %s: %s; touches in frames %s; %s; the enemy\'s statuses 0x%03X, Brian\'s 0x%03X; gBattleState 0x%04X' % (
            c['item'], name, C.spell_name(k, False), 'as against a boss' if c['boss'] else 'in a battle      ',
            'used' if log['used'] else 'refused', [g for g, *_ in log['touches']], reach.what_else(log), (log['immobile'] or 0) | log['enemy'],
            log['mine'], log['state']))
        if c['boss'] and log['used'] == bool(it['not_boss']):
            menu.append('%s %s' % (name, 'used' if log['used'] else 'refused'))
        if not c['boss'] and not log['used']:
            menu.append('%s refused in a battle' % name)
        if not log['used']:
            continue
        x = log['shots'][0] if log['shots'] else None
        if x is None or x['spell'] & 0xFFF != k[0] << 8 | k[1] or not x['flags'] & D('SPELLSLOT_SURE'):
            wrong.append(name)
        if log['left'] == c['item']:
            kept.append(name)
        want = sum(1 << i for i, v in enumerate(d['effects']) if v)
        have = log['mine'] if d['target_type'] == 2 else log['immobile'] or 0
        ok = bool(log['touches']) and not any(w in ('enemy missed', 'brian dodges') for _, w, _ in log['events']) and (
            have & want == want if want else bool(log['state'] & D('BATTLE_ESCAPED')))
        if not ok and not c['boss']:
            missed.append('%s (0x%03X, not 0x%03X)' % (name, have, want))
    rep.check('each item casts the spell its record names, marked SPELLSLOT_SURE', bool(done) and not wrong,
              ', '.join(wrong) or '%d items' % len(items))
    rep.check('every use touched and took, with no miss', not missed,
              '; '.join(missed[:6]) or '%d uses' % sum(1 for x in done if x['used'] and not x['case']['boss']))
    rep.check('a used item leaves the inventory', not kept, ', '.join(kept) or 'every one')
    rep.check('in a boss battle the menu refuses the items marked ITEM_NOT_BOSS and no other', not menu,
              '; '.join(menu) or 'refused: %s' % ', '.join(C.W.item_name(i) for i, it in items.items() if it['not_boss']))
