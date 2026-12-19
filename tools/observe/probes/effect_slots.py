"""effect_slots: who uses the 32 slots of the effect pool during spells: a spell that goes on writing its place into a
slot another effect has since taken, and the pool filled. Class: forced (the way to the field; Brian's spirits and MP).

**The mechanism** (docs/EFFECTS.md, "Projectiles"; `src/battle/spells.c`, `src/graphics/effects.c`). A spell's main visual is an
effect object in one of the pool's 32 slots. `StartSpellVisual` keeps a pointer to it (`SpellSlot.fx`), and `UpdateSpells`
writes the spell's place and speed through that pointer every frame while the spell lives. The slot frees itself when its
animation has played (`DrawProjectiles` counts `ProjSlot.timer` down), and `AllocProjectileSlot` gives the first free
slot to the next effect. Nothing tells the spell. So when a visual is shorter than its spell, the writes go on into a
free slot, and into another effect's once one has taken it: that effect is carried along at the spell's place.
Five of the original's spells are in that position for some frames (docs/EFFECTS.md lists them).

**The pool filled.** `AllocProjectileSlot` searches the first 31 slots and takes the 32nd when it finds none free,
whatever the 32nd holds. Fire Ball Lv3 with all four elements at 50 has 5 shots, each leaving a trail piece every frame.

**What it does.** A new game; the Return spell's transition to a field, with Brian's spirits set to 49 each, enough for
every spell and short of the boost at 50, and his MP to 99; battles walked into, and the five spells cast on his turns
with their own C presses (`battle.py`, `cast_list`). Then his spirits set to 50 each, with the flags the game sets with
them, and one of the five cast again, boosted, and Fire Ball Lv3.

**How it sees a slot change hands.** It stops at each call of `AllocProjectileSlot` and works out, from the pool in RAM,
the slot the call is about to take, by the function's own rule. It names the caller from `SpawnEffectObject`'s saved
return address. If a live spell's `fx` points at that slot (other than the spell whose main visual this call makes,
which is about to point there), the slot changes hands under that spell. From there it stops once a frame, at
`DrawProjectiles`, and compares the two places until the spell ends, the effect's own animation runs out, or the slot is
given to yet another effect, which is then followed in its turn.

**What it checks:**
- an effect placed in such a slot is at the spell's place on every later frame the spell lives (the claim), and how far
  that took it from where it was made is recorded;
- the pool's search rule, its positive control: at the next stop, the slot it worked out holds the new effect's place
  (for the effects that stay where they are made: a main visual moves with its spell, and a carried effect with its
  carrier).

**What it does not show:** the same for enemies' spells beyond those these battles bring, or for the status visuals and
boss scripts, which keep pointers into the pool too."""
import math
import struct

import battle
import scenario

NAME = 'effect_slots'
CLASS = 'forced'
CLAIMS = ['docs/EFFECTS.md, "Projectiles": a spell that outlives its main visual writes its place into the slot\'s '
          'next effect, which is carried along with it',
          'docs/EFFECTS.md, "Projectiles": with the first 31 slots busy the 32nd is taken again (recorded: how '
          'often, and the most slots busy)',
          'docs/MEMORY.md, "Unused RAM": the three ranges and the heap\'s top unused, and the heap\'s cursor unmoved, '
          'through the battles']

FIELD = (2, 0)                                 # as battle_spells: a field with random encounters
POWER = (49, 99)                               # each element's spirits, and MP: every spell, none boosted
SPELLS = [0x30A, 0x200, 0x106, 0x201, 0x204, 0x30A]                # the five that outlive their visual
BOOSTED = [0x30A, 0x005]                       # with the boost: one of them, and Fire Ball Lv3
LIMIT = 1800                                   # seconds of emulated time


class Pool:
    def __init__(self, sc, bt):
        self.sc, self.bt, b = sc, bt, sc.b
        P, S = b.layout('ProjSlot'), b.layout('SpellSlot')
        self.p_size, self.s_size = P.size, S.size
        self.o = dict((n, P.member(n).offset) for n in ('timer', 'x', 'flags'))
        self.so = dict((n, S.member(n).offset) for n in (
            'lifetime', 'x', 'fx', 'school', 'index', 'caster', 'flags'))
        self.boost = b.define('SPELLSLOT_BOOSTED')
        self.slots, self.spells = b.addr('gProjSlots'), b.addr('gSpellSlots')
        self.n, self.m = b.elf.sym('gProjSlots')['size'] // P.size, b.elf.sym('gSpellSlots')['size'] // S.size
        self.alloc, self.draw = b.addr('AllocProjectileSlot'), b.addr('DrawProjectiles')
        self.ra_at = self._saved_ra(b, 'SpawnEffectObject')
        self.names = [(b.elf.sym(f)['value'], b.elf.sym(f)['size'], f) for f in (
            'StartSpellVisual', 'SpawnSpellTrail', 'StartSpellHitVisual', 'StartSpellLandVisual', 'UpdateStatusVisuals')]
        self.allocs, self.full, self.busiest, self.by = 0, 0, (0, 0), {}
        self.spawning, self.cases, self.open, self.expect, self.rule = None, [], [], None, []
        sc.breaks[self.alloc] = self.on_alloc
        sc.asleep[self.draw] = self.on_draw
        spawn = b.addr('SpawnSpell')
        first = sc.breaks[spawn]

        def on_spawn(stop):
            data = self.sc.r.read(self.spells, self.m * self.s_size)
            live = [struct.unpack_from('>H', data, i * self.s_size + self.so['lifetime'])[0] for i in range(self.m)]
            self.spawning = next((i for i in range(self.m - 1) if not live[i]), self.m - 1)
            return first(stop)
        sc.breaks[spawn] = on_spawn

    @staticmethod
    def _saved_ra(b, func):
        """Where `func` keeps its return address: the offset of `sw ra, X(sp)` in its code."""
        fn = b.elf.sym(func)
        code = b.elf.bytes_at(fn['value'], fn['size'], section=fn['section'])
        hits = [w & 0xFFFF for i in range(0, len(code), 4) for w in [struct.unpack_from('>I', code, i)[0]]
                if w >> 16 == 0xAFBF]
        if len(hits) != 1:
            raise RuntimeError('%s saves its return address %d times in the build, not once' % (func, len(hits)))
        return hits[0]

    def read(self, extra=()):
        total = self.n * self.p_size
        cmds = ['m%x,%x' % (self.slots + o, min(0x400, total - o)) for o in range(0, total, 0x400)]
        k = len(cmds)
        got = self.sc.r.batch(cmds + ['m%x,%x' % (self.spells, self.m * self.s_size), 'm%x,4' % self.sc.vi] + list(extra))
        return (b''.join(bytes.fromhex(x.decode()) for x in got[:k]), bytes.fromhex(got[k].decode()), int(got[k + 1], 16),
                [bytes.fromhex(x.decode()) for x in got[k + 2:]])

    def xyz(self, data, i, size, off):
        return struct.unpack_from('>fff', data, i * size + off)

    def check_rule(self, pool, spells):
        """The slot worked out at the last call holds that call's place, unless a live spell points at it."""
        if self.expect is not None:
            i, want = self.expect
            at, addr = self.xyz(pool, i, self.p_size, self.o['x']), self.slots + i * self.p_size
            moved = any(struct.unpack_from('>I', spells, j * self.s_size + self.so['fx'])[0] == addr and struct.unpack_from(
                '>H', spells, j * self.s_size + self.so['lifetime'])[0] for j in range(self.m))
            if not moved:
                self.rule.append((max(abs(a - w) for a, w in zip(at, want)) < 0.01, i))
            self.expect = None

    def on_alloc(self, stop):
        r = self.sc.r
        g = r.regs()
        pool, spells, t, (ra, args) = self.read(['m%x,4' % (g['sp'] + self.ra_at), 'm%x,10' % (g['sp'] + 0x10)])
        self.check_rule(pool, spells)
        caller = struct.unpack('>I', ra)[0]
        who = next((f for a, n, f in self.names if a <= caller < a + n), self.sc.b.label(caller).split('+')[0])
        timers = [struct.unpack_from('>H', pool, i * self.p_size + self.o['timer'])[0] for i in range(self.n)]
        k = next((i for i in range(self.n - 1) if not timers[i]), self.n - 1)
        busy = sum(1 for x in timers if x)
        self.allocs += 1
        self.by[who] = self.by.get(who, 0) + 1
        self.full += bool(timers[k])
        if busy > self.busiest[0]:
            self.busiest = (busy, t)
        place = struct.unpack('>4xfff', args)
        for c in [c for c in self.open if c['slot'] == k]:       # what was followed there is gone: its slot is given again
            c['end'] = 'its own animation ran out' if not timers[k] else 'its slot was taken'
            self.open.remove(c)
        addr, hit = self.slots + k * self.p_size, []
        for i in range(self.m):
            life = struct.unpack_from('>H', spells, i * self.s_size + self.so['lifetime'])[0]
            fx = struct.unpack_from('>I', spells, i * self.s_size + self.so['fx'])[0]
            if life and fx == addr and not (who == 'StartSpellVisual' and i == self.spawning):
                sid = (struct.unpack_from('>H', spells, i * self.s_size + self.so['school'])[0] << 8 |
                       struct.unpack_from('>H', spells, i * self.s_size + self.so['index'])[0])
                caster = self.bt.who(struct.unpack_from('>I', spells, i * self.s_size + self.so['caster'])[0])
                boosted = struct.unpack_from('>H', spells, i * self.s_size + self.so['flags'])[0] & self.boost
                case = dict(t=t, spell=sid, boosted=bool(boosted), caster=caster, slot=k,
                            by=who, at=place, spell_slot=i, life=life, frames=0,
                            same=0, far=0.0, busy=bool(timers[k]), end='the run ended')
                self.cases.append(case)
                self.open.append(case)
                hit.append(case)
        # a main visual moves with its spell, and an effect whose slot changed hands is carried: not the rule's test
        self.expect = None if hit or who == 'StartSpellVisual' else (k, place)
        if hit and self.draw not in r.bps:
            r.break_at(self.draw)
        return False

    def on_draw(self, stop):
        pool, spells, t, _ = self.read()
        for c in list(self.open):
            i, k = c['spell_slot'], c['slot']
            life = struct.unpack_from('>H', spells, i * self.s_size + self.so['lifetime'])[0]
            fx = struct.unpack_from('>I', spells, i * self.s_size + self.so['fx'])[0]
            timer = struct.unpack_from('>H', pool, k * self.p_size + self.o['timer'])[0]
            at, mine = self.xyz(pool, k, self.p_size, self.o['x']), self.xyz(spells, i, self.s_size, self.so['x'])
            if fx != self.slots + k * self.p_size or not timer or (c['frames'] and c['over']):
                c['end'] = 'the spell ended' if c.get('over') else 'its own animation ran out' if not timer else \
                    'the spell took another effect'
                self.open.remove(c)
                continue
            c['frames'] += 1
            c['same'] += max(abs(a - m) for a, m in zip(at, mine)) < 0.01
            c['far'] = max(c['far'], math.dist(at, c['at']))
            c['over'] = life == 0                          # the spell's last write was this frame's
        if not self.open:
            self.sc.r.unbreak(self.draw)
        return False


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    bt = battle.Battle(sc)
    pool = Pool(sc, bt)
    sc.write_canaries()
    st = {}

    def boost(sc, t):
        """Spirits 50 each and the flags SpiritGainWindow sets as each, and then all four, reach 50."""
        if 'asked' not in st and sc.pending is None and not b.define('GAME_STATE_SPELL_INPUT') & s.r.u32(sc.gs):
            st['asked'], bits = True, b.define('PLAYER_ALL_AT_50') | sum(0x1000 << e for e in range(4))
            flags = bt.ps + b.layout('PlayerState').member('flags').offset

            def go():
                sc.forced.write('gBrianStats.spirits = 50 each', bt.stats + bt.spirits, bytes([50] * 4))
                sc.forced.write('gPlayerState.flags: each element at 50, and all', flags,
                                struct.pack('>I', s.r.u32(flags) | bits))
            sc.at_poll(go, 'the boost')
            return False
        return 'asked' in st and sc.pending is None
    boost.why = 'the spirits at 50'
    sc.run([scenario.new_game, bt.field(FIELD, power=POWER), bt.cast_list(SPELLS), boost, bt.cast_list(BOOSTED),
            sc.wait(4, 'after the last cast')], LIMIT)
    out = bt.outcome()
    sc.finish()
    sc.details()
    bt.report_start(rep)
    bt.report_casts(rep, out)
    rep.record('the battles walked into', '%d' % len(bt.starts))
    rep.record('the pool', '%d effects made (%s); at most %d of %d slots busy when one was made (retrace %d); the 32nd '
               'taken while busy %d times' % (pool.allocs, ', '.join('%s %d' % kv for kv in sorted(pool.by.items())),
                                              pool.busiest[0], pool.n, pool.busiest[1], pool.full))
    wrong = [i for ok, i in pool.rule if not ok]
    rep.check('the slot each call takes is the one worked out: the positive control (AllocProjectileSlot)',
              bool(pool.rule) and not wrong, '%d calls compared%s' % (len(pool.rule), '; wrong for slots %s' % wrong[:6]
                                                                       if wrong else ', every one right'))
    for c in pool.cases:
        rep.record('a slot changed hands under a live spell', 'retrace %d: slot %d, %s\'s 0x%03X%s (%d frames of life '
                   'left), taken by %s%s; followed %d frames, until %s, at the spell\'s place in %d, at most %.1f units '
                   'from where it was made' % (c['t'], c['slot'], c['caster'], c['spell'], ', boosted' if c['boosted'] else '',
                                               c['life'], c['by'], ' (the 32nd, while busy)' if c['busy'] else '',
                                               c['frames'], c['end'], c['same'], c['far']))
    seen = [c for c in pool.cases if c['frames']]
    rep.check('an effect in such a slot is carried at the spell\'s place (EFFECTS.md)', bool(seen) and all(
        c['same'] == c['frames'] for c in seen), '%d effects followed, each at the spell\'s place on every frame the '
              'spell lived' % len(seen) if seen else 'no slot changed hands under a live spell in this run')
