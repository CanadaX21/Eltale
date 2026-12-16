"""battle.py: the observation kit's steps for a random battle, played with the controller: an encounter started by
walking, and spells cast on Brian's turns (docs/BATTLE.md). The steps read the game's state and give input only; a
probe gets to a place with encounters on its own (a forced warp, say).

**An encounter by walking.** `RollRandomEncounter` adds Brian's steps; every 50 units it raises `gEncounterChance`
by 50 and rolls `getRandomNumber(2000) < gEncounterChance`. A roll asks for a battle, which starts only if a fight
spot of the submap (`gSubmapEncounterSet`'s circles) lies 50 to 90 units from Brian and one of its zones
(`gSubmapEncounterZones`) holds him; a roll that finds neither leaves the chance as high as it was. So `encounter()`
picks, from those two tables in RAM, a point inside a zone with a fight spot about 70 units off, steers Brian there,
and then walks him round a small circle about it until a battle starts. The steering is the stick, worked out at each
poll the way `BrianFieldMovement` reads it: the stick, negated, is rotated by `gCamera.target_yaw` and Brian heads
for `Atan2(x, y)` of the result, so the stick for a heading follows from the camera's yaw. Nothing is written.

At the battle's start (`SetupBrianForBattle`, which `RollRandomEncounter` calls once it has set the centre) the step
reads Brian's place, the fight spot (`gBattleCenterX`, `gBattleCenterZ`) and the zones, for BATTLE.md's two
conditions, and has the instruments a probe turned on keep the battle's own figures from there (their `mark`).

**Spells on Brian's turns.** On his turn (`gBattleState` active, neither an enemy's turn nor the intro nor won,
`gTurnDelay` 0, Brian not busy), a C button starts a spell's input with its element (up fire, left earth, down water,
right wind) unless the spell is short of MP or spirits, which `BrianSpellInput` refuses (the count of presses,
`gPlayerState.spellPresses`, stays 0). The game reads the spell input only while Brian can act (`CanBrianAct`, which
also waits for every spell in the air to end), so a press can go unread: a breakpoint at `BrianSpellInput`'s entry
notes each call that finds a C button in `gButtonsPressed`, and only a press the game read and left uncounted is a
refusal; an unread one is pressed again. A then casts: `BrianStartCast` pays the MP and the spell spawns 17 frames later
(`SpawnSpell`). `cast()` presses each element in turn, one spell a turn, and counts the casts at `BrianStartCast`'s
entry and the spawns at `SpawnSpell`'s (Brian's, by the caster argument, and the enemies'): only a cast the game took
counts, never a press.

**Spells by number.** `cast_list()` casts given spells (element << 8 | index, `gSpellDefs`'s order) with their own
presses, read from `SpellDef.path` in RAM, and walks into another battle when one ends first.

**Spell input carried into a battle.** `carry_input()` opens the spell input (one C press) while Brian coasts into an
encounter roll. `RollRandomEncounter` adds his last step and rolls at each 50 units, at the top of a frame, before
`UpdateBrian` reads the buttons; after a C press he coasts (Walk's 0.82 a frame). The step reads `gEncounterWalkDistance`
and `gBrianStepDistance` at each poll and presses C on the last poll from which the coasting still reaches the roll. A
roll that starts no battle leaves the input open: B closes it, and he walks on. A roll can also come with no press
before it, and start a battle with the input closed. That is not the battle the step waits for, and nothing after it
would be what the probe asks about, so the step raises `InputClosed`: the probe starts over from power-on. `late` has
Brian stand that many frames before he walks. From power-on the same presses can bring the same random numbers, so a
run started over has to begin differently, or it can end the same way.

**The turns.** `log_turns()` notes each cast, spawn, hit on Brian (`DamageBrian`) and end of a turn (`EndBattleTurn`, with
whose it was), each with `gBattleState` and Brian's state at that moment, in the order the game runs them.

The steps record what they saw; the probe that uses them judges it."""
import math
import struct

ELEMENTS = (('U_CBUTTONS', 'fire'), ('L_CBUTTONS', 'earth'), ('D_CBUTTONS', 'water'), ('R_CBUTTONS', 'wind'))
WALK = 60                 # the stick's push: BrianState_Walk's speed is |stick| * 0.025, so 1.5 units a frame
SPOT = (50.0, 90.0)       # a fight spot's distance from Brian (IsInEncounterCircle: 2500 to 8100 squared)
AIM = 70.0                # the point chosen: a spot this far off, the middle of SPOT
ORBIT = 10.0              # the circle walked about the point, well inside SPOT's margin
GRID = 8.0                # the step of the search for the point inside a zone
EDGE = 16.0               # the point stays this far inside the zone's edges


class InputClosed(Exception):
    """`carry_input`: the battle that began is not the one it waits for, because the spell input was closed."""


class Battle:
    def __init__(self, sc):
        self.sc, b = sc, sc.b
        D = b.define
        ps, mb, tr = b.layout('PlayerState'), b.layout('MonsterBattleData'), b.layout('ActorTransform')
        bd = b.layout('BrianData1')
        self.ps = b.addr('gPlayerState')
        self.brian = self.ps + ps.member('brian').offset + mb.member('transform').offset
        self.pos, self.flags = self.brian + tr.member('pos').offset, self.brian + tr.member('stateFlags').offset
        self.presses = self.ps + ps.member('spellPresses').offset
        self.spell_id = self.ps + ps.member('spellId').offset
        self.stats = b.addr('gBrianStats')
        self.hp, self.mp = bd.member('currHP').offset, bd.member('currMP').offset
        self.max_hp, self.max_mp = bd.member('maxHP').offset, bd.member('maxMP').offset
        self.spirits = bd.member('spirits').offset
        self.yaw = b.addr('gCamera') + b.layout(b.var_type('gCamera')).member('target_yaw').offset
        self.state, self.delay = b.addr('gBattleState'), b.addr('gTurnDelay')
        self.center = (b.addr('gBattleCenterX'), b.addr('gBattleCenterZ'))
        self.chance = b.addr('gEncounterChance')
        self.zones_p, self.set_p = b.addr('gSubmapEncounterZones'), b.addr('gSubmapEncounterSet')
        self.room_flags, self.ROLLS = b.addr('gSubmapFlags'), D('SUBMAP_ENCOUNTERS')
        self.zl, self.zone_l = b.layout('EncounterZoneList'), b.layout('EncounterZone')
        self.es, self.circle_l = b.layout('EncounterSet'), b.layout('EncounterCircle')
        self.ACTIVE, self.ENEMY, self.INTRO = D('BATTLE_ACTIVE'), D('BATTLE_ENEMY_TURN'), D('BATTLE_INTRO')
        self.WON, self.NO_ENC = D('BATTLE_WON'), D('BATTLE_NO_ENCOUNTERS')
        self.BUSY, self.SPELL_INPUT = D('ACTOR_BUSY'), D('GAME_STATE_SPELL_INPUT')
        self.buttons = [(sc.pad.button(n), e) for n, e in ELEMENTS]
        self.cmask = sum(bt for bt, _ in self.buttons)
        self.pressed = b.addr('gButtonsPressed')
        self.c_read = []              # (retrace, the C buttons) at each BrianSpellInput call that found one
        self.start, self.casts, self.spawns, self.refused = None, [], {'Brian': 0, 'enemies': 0}, []
        self.starts, self.log, self.logging = [], [], False
        self.brian_state = self.ps + ps.member('state').offset
        self.game_bits = b.addr('gGameState')
        self.walked, self.step_now = b.addr('gEncounterWalkDistance'), b.addr('gBrianStepDistance')
        self.defs, self.def_l = b.addr('gSpellDefs'), b.layout('SpellDef')
        self.enemies, self.enemy_l = b.addr('gEnemies'), b.layout('EnemyAction')
        self.state_names = {D('BRIAN_STATE_' + n): n for n in (
            'STAND', 'WALK', 'RUN', 'WAIT', 'SLIDE', 'HIT', 'DEFEATED', 'CAST', 'STAFF', 'STAFF_COMBO', 'USE_ITEM',
            'VICTORY')}
        self.point, self.walk = None, None
        sc.breaks[b.addr('SetupBrianForBattle')] = self._on_start
        sc.breaks[b.addr('BrianStartCast')] = self._on_cast
        sc.breaks[b.addr('SpawnSpell')] = self._on_spawn
        sc.breaks[b.addr('BrianSpellInput')] = self._on_input

    # ---- reads
    def brian_xz(self):
        x, _, z = struct.unpack('>fff', self.sc.r.read(self.pos, 12))
        return x, z

    def u16(self, a):
        return struct.unpack('>H', self.sc.r.read(a, 2))[0]

    def rolls(self):
        """Has the room random battles? Only in such a room does InitEncounters set gSubmapEncounterZones and gSubmapEncounterSet. In any
        other they still point where the last room's lists were, and that memory has been used again: no list is there."""
        return bool(self.u16(self.room_flags) & self.ROLLS)

    def zones(self):
        r = self.sc.r
        p = r.u32(self.zones_p) if self.rolls() else 0
        if not p:
            return []
        zp, n = struct.unpack('>Ii', r.read(p, 8))
        raw = r.read(zp, n * self.zone_l.size) if n > 0 else b''
        return [struct.unpack('>hhhh', raw[i * self.zone_l.size:i * self.zone_l.size + 8]) for i in range(n)]

    def circles(self):
        r = self.sc.r
        p = r.u32(self.set_p) if self.rolls() else 0
        if not p:
            return []
        es = r.read(p, self.es.size)
        cp, n = struct.unpack('>Ii', es[self.es.member('circles').offset:self.es.member('circles').offset + 8])
        raw = r.read(cp, n * self.circle_l.size) if n > 0 else b''
        return [struct.unpack('>hh', raw[i * 4:i * 4 + 4]) for i in range(n)]

    def vitals(self):
        raw = self.sc.r.read(self.stats, 0x38)
        g = lambda o: struct.unpack('>H', raw[o:o + 2])[0]
        return dict(hp=g(self.hp), max_hp=g(self.max_hp), mp=g(self.mp), max_mp=g(self.max_mp),
                    spirits=list(raw[self.spirits:self.spirits + 4]))

    def order(self):
        """The enemies in turn order (gTurnOrder, gTurnCount), the fastest first."""
        n = self.u16(self.sc.b.addr('gTurnCount'))
        return [self.u16(self.sc.b.addr('gTurnOrder') + 2 * i) for i in range(min(n, 6))]

    def glance(self):
        """The battle at this moment, in one batch of reads (a probe that looks at every frame would otherwise wait for a
        round trip per value): the retrace, gBattleState, gTurnDelay, gGameState, Brian's state, his flags, HP and MP."""
        at = (('t', self.sc.vi, 4), ('battle', self.state, 2), ('delay', self.delay, 2), ('game', self.game_bits, 4),
              ('state', self.brian_state, 2), ('flags', self.flags, 2), ('hp', self.stats + self.hp, 2),
              ('mp', self.stats + self.mp, 2))
        got = self.sc.r.batch(['m%x,%x' % (a, n) for _, a, n in at])
        g = dict((k, int(v, 16)) for (k, _, _), v in zip(at, got))
        g['busy'], g['input'] = bool(g['flags'] & self.BUSY), bool(g['game'] & self.SPELL_INPUT)
        g['mine'] = bool(g['battle'] & self.ACTIVE) and not g['battle'] & (self.ENEMY | self.INTRO | self.WON) and not (
            g['delay'] or g['busy'])
        return g

    # ---- breakpoints
    def _on_start(self, stop):
        bx, bz = self.brian_xz()
        cx, cz = (struct.unpack('>f', self.sc.r.read(a, 4))[0] for a in self.center)
        self.starts.append(dict(t=self.sc.now(), brian=(bx, bz), center=(cx, cz), zones=self.zones(),
                                vitals=self.vitals(), where=self.sc.where(), state=self.u16(self.state), order=self.order(),
                                input=bool(self.sc.r.u32(self.game_bits) & self.SPELL_INPUT)))
        self.note('the battle starts')
        if self.start is None:
            self.start = self.starts[0]
            for inst in (self.sc.audio, self.sc.frames, self.sc.events):
                if inst is not None:
                    inst.mark('the battle (from SetupBrianForBattle)')
        return False

    def note(self, what):
        """One line of the turns' log: when, what, gBattleState and Brian's state before it."""
        if self.logging:
            s = self.u16(self.brian_state)
            self.log.append(dict(t=self.sc.now(), what=what, battle=self.u16(self.state),
                                 brian=self.state_names.get(s, 'state %d' % s)))

    def who(self, actor):
        if actor == self.brian:
            return 'Brian'
        i, rem = divmod(actor - self.enemies - self.enemy_l.member('battleData').offset, self.enemy_l.size)
        return 'enemy %d' % i if rem == 0 and 0 <= i < 6 else '0x%08X' % actor

    def _on_turn_end(self, stop):
        self.note('%s\'s turn ends (EndBattleTurn)' % self.who(self.sc.r.regs()['a0']))
        return False

    def _on_hit(self, stop):
        g = self.sc.r.regs()
        self.note('a hit on Brian, %d, from %s (DamageBrian)' % (g['a0'] & 0xFFFF, self.who(g['a2'])))
        return False

    def _on_dodge(self, stop):
        self.note('a miss: Brian dodges (StartBrianDodge)')
        return False

    def _on_flag(self, stop):
        r, order = self.sc.r, self.sc.b.addr('gTurnOrder')
        k = self.u16(order + 2 * self.u16(self.sc.b.addr('gTurnIndex')))
        self.note('enemy %d\'s turn begins (FlagTurnEnemy)' % k)
        return False

    def _on_choice(self, stop):
        g = self.sc.r.regs()
        i, rem = divmod(g['a0'] - self.enemies, self.enemy_l.size)
        self.note('enemy %d %s (CommitEnemyAIOption)' % (i, 'starts the action it chose') if rem == 0 else
                  'CommitEnemyAIOption for 0x%08X' % g['a0'])
        return False

    def log_turns(self):
        """Note every cast, spawn, hit, dodge, and the beginning and end of each turn from now on (called before the
        run). An enemy's action goes on by itself once it has started, whoever's turn it is (`UpdateEnemies`)."""
        self.logging, b = True, self.sc.b
        self.sc.breaks[b.addr('FlagTurnEnemy')] = self._on_flag
        self.sc.breaks[b.addr('CommitEnemyAIOption')] = self._on_choice
        self.sc.breaks[b.addr('EndBattleTurn')] = self._on_turn_end
        self.sc.breaks[b.addr('DamageBrian')] = self._on_hit
        self.sc.breaks[b.addr('StartBrianDodge')] = self._on_dodge

    def _on_cast(self, stop):
        r = self.sc.r
        self.note('Brian casts 0x%04X (BrianStartCast)' % self.u16(self.spell_id))
        self.casts.append(dict(t=self.sc.now(), spell=self.u16(self.spell_id), presses=self.u16(self.presses),
                               mp=self.vitals()['mp']))
        return False

    def _on_input(self, stop):
        c = self.u16(self.pressed) & self.cmask
        if c:
            self.c_read.append((self.sc.now(), c))
        return False

    def _on_spawn(self, stop):
        g = self.sc.r.regs()
        self.spawns['Brian' if g['a0'] == self.brian else 'enemies'] += 1
        self.note('%s\'s spell 0x%04X spawns, shot %d (SpawnSpell)' % (self.who(g['a0']), g['a1'] & 0xFFFF, g['a2'] + 1))
        return False

    # ---- the steps
    def field(self, place, power=None):
        """The Return spell's transition to `place` (map, submap) at entrance 0, then Brian standing there. `power`,
        (spirits of each element, MP), is written with it: the next placing of Brian reads the spirits for the flags
        of an element at 50 (SpawnBrian)."""
        st = {}

        def step(sc, t):
            if 'asked' not in st:
                if sc.settled() and sc.forced.can_warp():
                    st['asked'] = t

                    def go():
                        if power:
                            sc.forced.write('gBrianStats.spirits = %d each' % power[0], self.stats + self.spirits,
                                            bytes([power[0]] * 4))
                            for o, n in ((self.mp, 'currMP'), (self.max_mp, 'maxMP')):
                                sc.forced.write('gBrianStats.%s = %d' % (n, power[1]), self.stats + o,
                                                struct.pack('>H', power[1]))
                        sc.forced.warp(place[0], place[1], 0)
                    sc.at_poll(go, 'the warp to map %d, submap %d' % place)
                else:
                    sc.read_windows(t)
                return False
            return sc.pending is None and sc.place() == place and sc.settled()
        step.why = 'the field entered (map %d, submap %d)' % place
        return step

    def pick_point(self):
        """A point inside a zone, at least EDGE from its edges, with a fight spot AIM +- ORBIT off; the nearest to
        Brian. None if the submap has none."""
        bx, bz = self.brian_xz()
        circles, best = self.circles(), None
        for x, z, w, d in self.zones():
            px = x + EDGE
            while px <= x + w - EDGE:
                pz = z + EDGE
                while pz <= z + d - EDGE:
                    if any(abs(math.hypot(cx - px, cz - pz) - AIM) <= ORBIT for cx, cz in circles):
                        dist = math.hypot(px - bx, pz - bz)
                        if best is None or dist < best[0]:
                            best = (dist, px, pz)
                    pz += GRID
                px += GRID
        return None if best is None else (best[1], best[2])

    def stick_toward(self, tx, tz, push=WALK):
        """The stick, pushed `push` far, that heads Brian for (tx, tz): BrianFieldMovement's rotation by
        gCamera.target_yaw undone."""
        bx, bz = self.brian_xz()
        a = struct.unpack('>f', self.sc.r.read(self.yaw, 4))[0]
        wx, wz = tx - bx, tz - bz
        n = math.hypot(wx, wz)
        if n < 1e-3:
            return 0, 0
        wx, wz = wx / n, wz / n
        c, s = math.cos(a), math.sin(a)
        sx, sy = c * wx - s * wz, -s * wx - c * wz
        return int(round(sx * push)), int(round(sy * push))

    def steer(self):
        """At each poll: to the point, then round it (aiming a little ahead on the circle of radius ORBIT)."""
        px, pz = self.point
        bx, bz = self.brian_xz()
        if math.hypot(bx - px, bz - pz) > ORBIT * 1.5:
            return self.stick_toward(px, pz)
        ang = math.atan2(bx - px, bz - pz) + 0.9
        return self.stick_toward(px + ORBIT * math.sin(ang), pz + ORBIT * math.cos(ang))

    def encounter(self, after=0):
        """A battle walked into; with `after`, one more than that many."""
        def step(sc, t):
            st = self.u16(self.state)
            if st & self.ACTIVE:
                sc.release()
                return len(self.starts) > after
            if self.point is None:
                if not sc.settled():
                    sc.read_windows(t)
                    return False
                if st & self.NO_ENC:
                    raise RuntimeError('BATTLE_NO_ENCOUNTERS is set: no random battle can start')
                self.point = self.pick_point()
                if self.point is None:
                    raise RuntimeError('no point in %s lies in a zone with a fight spot %.0f units off' % (
                        sc.where(), AIM))
                self.walk = dict(t=t, chance=self.u16(self.chance), zones=len(self.zones()),
                                 circles=len(self.circles()), point=self.point, from_=self.brian_xz())
                sc.hold_stick(self.steer, 'walking to (%.0f, %.0f) and round it, for an encounter' % self.point)
            return False
        step.why = 'a random encounter, walking'
        return step

    def my_turn(self):
        st, delay = self.u16(self.state), self.u16(self.delay)
        busy = self.u16(self.flags) & self.BUSY
        return (st & self.ACTIVE and not st & (self.ENEMY | self.INTRO | self.WON) and delay == 0 and not busy)

    def cast(self, n):
        """Up to n spells, the elements in turn; ends when n are cast, the battle is over, or no element is left."""
        s = dict(k=0, phase='idle', t0=0)

        def step(sc, t):
            st = self.u16(self.state)
            if len(self.casts) >= n or not st & self.ACTIVE:
                return True
            if s['k'] >= len(self.buttons):
                if len(self.refused) >= len(self.buttons):
                    return True               # every element refused
                s['k'] = 0
            if sc.pending is not None:
                return False
            button, element = self.buttons[s['k']]
            if s['phase'] == 'idle':
                if self.my_turn() and not sc.r.u32(sc.gs) & self.SPELL_INPUT:
                    if element in self.refused:
                        s['k'] += 1
                        return False
                    s.update(phase='c', t0=t, casts=len(self.casts), read=len(self.c_read))
                    sc.press(button, 'C for %s, on Brian\'s turn' % element)
            elif s['phase'] == 'c':
                seen = any(c & button for _, c in self.c_read[s['read']:])
                if self.u16(self.presses) >= 1:
                    s.update(phase='a', t0=t)
                    sc.press(sc.A, 'A: cast the %s spell' % element)
                elif seen:
                    self.refused.append(element)          # read by BrianSpellInput and not counted: refused
                    s.update(k=s['k'] + 1, phase='idle')
                elif t - s['t0'] > 20:
                    s['phase'] = 'idle'                   # unread (Brian could not act): pressed again
            elif s['phase'] == 'a':
                if len(self.casts) > s['casts']:
                    s.update(phase='idle', k=s['k'] + 1)
                elif t - s['t0'] > 30:
                    if sc.r.u32(sc.gs) & self.SPELL_INPUT:
                        sc.press(sc.pad.button('B_BUTTON'), 'B: the %s spell not cast here' % element)
                        self.refused.append(element)
                        s.update(k=s['k'] + 1)
                    s['phase'] = 'idle'
            return False
        step.why = 'up to %d spells cast on Brian\'s turns' % n
        return step

    def spell_path(self, spell):
        """The directions of `spell` (element << 8 | index), from its SpellDef in RAM: the C button of each press."""
        r, L = self.sc.r, self.def_l
        d = r.read(r.u32(self.defs + (spell >> 8) * 4) + (spell & 0xFF) * L.size, L.size)
        n = struct.unpack_from('>H', d, L.member('presses').offset)[0]
        o = L.member('path').offset
        return [self.buttons[k][0] for k in d[o:o + n]]           # SPELL_DIR_ and the elements share the buttons' order

    def cast_list(self, spells):
        """Each of `spells` cast once on Brian's turns, with its own presses. When a battle ends with spells left, the
        step walks into another. A spell refused (a press BrianSpellInput read and left uncounted) is noted and left."""
        s = dict(i=0, phase='idle', t0=0, path=[], walk=None, base=0)

        def drop(t, why):
            self.refused.append('0x%03X (%s)' % (spells[s['i']], why))
            s.update(i=s['i'] + 1, phase='close', t0=t)

        def step(sc, t):
            if s['i'] >= len(spells):
                return True
            if sc.pending is not None:
                return False
            st = self.u16(self.state)
            if not st & self.ACTIVE:
                if s['walk'] is None:
                    if not sc.settled():
                        sc.read_windows(t)
                        return False
                    self.point, s['phase'] = None, 'idle'
                    s['walk'] = self.encounter(len(self.starts))
                if s['walk'](sc, t):
                    s['walk'] = None
                return False
            s['walk'] = None
            if sc.hold is not None:
                sc.release()
            presses, spell = self.u16(self.presses), spells[s['i']]
            if s['phase'] == 'close':
                if sc.r.u32(sc.gs) & self.SPELL_INPUT:
                    sc.press(sc.pad.button('B_BUTTON'), 'B: the input closed')
                else:
                    s['phase'] = 'idle'
            elif s['phase'] == 'idle':
                if self.my_turn() and not sc.r.u32(sc.gs) & self.SPELL_INPUT:
                    s.update(phase='press', path=self.spell_path(spell), t0=t, read=len(self.c_read), k=0)
                    sc.press(s['path'][0], 'C 1 of %d for 0x%03X, on Brian\'s turn' % (len(s['path']), spell))
            elif s['phase'] == 'press':
                k = s['k']
                if presses == k + 1:
                    if k + 1 < len(s['path']):
                        s.update(k=k + 1, t0=t, read=len(self.c_read))
                        sc.press(s['path'][k + 1], 'C %d of %d for 0x%03X' % (k + 2, len(s['path']), spell))
                    else:
                        s.update(phase='a', t0=t, base=len(self.casts))
                        sc.press(sc.A, 'A: cast 0x%03X' % spell)
                elif any(c & s['path'][k] for _, c in self.c_read[s['read']:]):
                    drop(t, 'press %d refused' % (k + 1))
                elif t - s['t0'] > 20:
                    s.update(phase='close' if k else 'idle')      # unread: from the first press again
            elif s['phase'] == 'a':
                if len(self.casts) > s['base']:
                    if self.casts[-1]['spell'] != spell:
                        raise RuntimeError('cast 0x%04X, not 0x%03X' % (self.casts[-1]['spell'], spell))
                    s.update(i=s['i'] + 1, phase='idle')
                elif t - s['t0'] > 30:
                    drop(t, 'A did not cast it here')
            return False
        step.why = 'the spells %s cast on Brian\'s turns' % ', '.join('0x%03X' % x for x in spells)
        return step

    def carry_input(self, late=0):
        """A battle started with the spell input open: one C press (fire) while Brian coasts into an encounter roll.
        Ends once a battle starts that way, and raises `InputClosed` when one starts with the input closed;
        `self.tries` counts the presses. Brian stands `late` frames first."""
        s = dict(phase='walk', t0=0, stood=None)
        self.tries, button, close = 0, self.buttons[0][0], self.sc.pad.button('B_BUTTON')

        def steer():
            r = self.sc.r
            if s['phase'] == 'walk' and self.sc.pending is None:
                got = r.batch(['m%x,4' % self.walked, 'm%x,4' % self.step_now])
                w, v = (struct.unpack('>f', bytes.fromhex(x.decode()))[0] for x in got)
                # this poll's frame and the next add a whole step each; from the one after, he coasts
                if v > 1.0 and w + 2 * v < 50.0 <= w + 3.4 * v:
                    s.update(phase='open', t0=self.sc.now())
                    self.tries += 1
                    self.sc.press(button, 'C (fire), coasting into the encounter roll (%.1f of 50 units)' % w)
            return self.steer()

        def step(sc, t):
            if len(self.starts):
                sc.release()
                if not self.starts[0]['input']:
                    raise InputClosed('the battle at retrace %d began with the spell input closed, after %d C presses' % (
                        self.starts[0]['t'], self.tries))
                return True
            if self.point is None:
                if not sc.settled():
                    sc.read_windows(t)
                    return False
                s['stood'] = t if s['stood'] is None else s['stood']
                if t < s['stood'] + 2 * late:                  # two retraces a frame
                    return False
                self.point = self.pick_point()
                if self.point is None:
                    raise RuntimeError('no point in %s lies in a zone with a fight spot %.0f units off' % (
                        sc.where(), AIM))
                sc.hold_stick(steer, 'walking round (%.0f, %.0f), pressing C before an encounter roll' % self.point)
            elif s['phase'] == 'open' and sc.pending is None and t - s['t0'] > 30:
                if sc.r.u32(sc.gs) & self.SPELL_INPUT:
                    sc.press(close, 'B: no battle came, the input closed')
                else:
                    s['phase'] = 'walk'
            return False
        step.why = 'a battle started with the spell input open'
        return step

    def report_start(self, rep):
        start = self.start
        rep.check('a random battle started (SetupBrianForBattle)', start is not None,
                  'at retrace %d (%s)' % (start['t'], start['where']) if start else 'none in the run')
        if start:
            (bx, bz), (cx, cz) = start['brian'], start['center']
            d = math.hypot(bx - cx, bz - cz)
            rep.check('the fight spot 50 to 90 units from Brian (BATTLE.md; IsInEncounterCircle)',
                      SPOT[0] <= d <= SPOT[1], '%.1f units' % d)
            inside = [i for i, (x, z, wd, dp) in enumerate(start['zones']) if x <= bx <= x + wd and z <= bz <= z + dp]
            rep.check('Brian inside one of the submap\'s zones (BATTLE.md; FindEncounterZone)', bool(inside),
                      'zone %s of %d' % (inside, len(start['zones'])) if inside else 'none of %d' % len(start['zones']))
            v = start['vitals']
            rep.record('Brian at the battle\'s start', 'HP %d of %d, MP %d of %d, spirits (fire, earth, water, wind) %s' % (
                v['hp'], v['max_hp'], v['mp'], v['max_mp'], v['spirits']))

    def report_casts(self, rep, out):
        rep.record('the casts (BrianStartCast)', '%d: %s' % (len(self.casts), '; '.join(
            'retrace %d spell 0x%04X, %d press(es), MP %d before' % (c['t'], c['spell'], c['presses'], c['mp'])
            for c in self.casts)) if self.casts else 'none')
        rep.record('refused (a C press BrianSpellInput read and left uncounted)', ', '.join(self.refused) or 'none')
        rep.check('spells cast (BrianStartCast), each of them spawned: the positive control (SpawnSpell)',
                  bool(self.casts) and self.spawns['Brian'] >= len(self.casts),
                  '%d casts; SpawnSpell %d times for Brian, %d for the enemies' % (
                      len(self.casts), self.spawns['Brian'], self.spawns['enemies']))
        rep.record('the battle at the end', 'gBattleState 0x%04X (%s); Brian HP %d of %d, MP %d; %s' % (
            out['state'], 'won' if out['won'] else 'on' if out['active'] else 'over', out['vitals']['hp'],
            out['vitals']['max_hp'], out['vitals']['mp'], out['where']))

    def outcome(self):
        st = self.u16(self.state)
        v = self.vitals()
        return dict(state=st, active=bool(st & self.ACTIVE), won=bool(st & self.WON), vitals=v, where=self.sc.where())
