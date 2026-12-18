"""fight.py: the observation kit's arranged fights: a random battle against one enemy of a wanted kind, the two set a wanted distance
apart, and what a spell then does, read where the game's own functions do it.

A probe that asks how a spell travels, or what an enemy does from a given distance, needs the same fight many times with one thing changed.
Walking into such fights would take hours, so this module arranges them, and lists every write (`forced.py`):

**The room.** `enter()` makes the Return spell's transition to a room with level ground, and at `LoadMonsterSet`'s entry writes the wanted
monster set's number into the room's header (`gSubmapHeader->area`), so that one level room can hold any set's monsters. The header is the
room's copy in RAM; the next load of the room reads it from the ROM again.

**The battle.** `start()` writes the room's enemy packs in RAM (each a single enemy) and raises `gEncounterChance`, then walks until the game
starts a battle by its own rules (`battle.py`). So the game itself places one enemy and sets the battle up.

**The enemy's kind.** `become()` gives that enemy another record of the loaded set: the fields `SpawnEnemy` sets, with the values it would give
them. It is done on Brian's turn, while the enemy stands idle.

**The distance.** `apart()` puts the two on a line through the battle's centre, each half the distance from it, facing each other, or on a line the
probe gives (`lines`), for a boss whose room is not level all round. Each case ends by asking whether the last poll under each of them found a
floor: off it an actor keeps his height, and Mammon sinks (docs/BATTLE.md, "What differs in a boss battle"), so the case would show nothing. In
Brian's own turn it moves the turn's circle along (`gTurnCenterX`, `gTurnCenterZ`): `MoveBrian` pulls him back inside that circle in every frame.

**A boss.** `before_boss()` makes the Wings' transition to a point in front of him, inside the circle that starts his scene. From there the scene
and the battle begin by themselves. `leave()` ends any battle with the Escape spell's bit, and `beat()` brings an enemy down with the staff, its HP
written to 1 first.

**What is read,** at the functions' own entries: a move begun (`CommitEnemyAIOption`: where the two stand, and where the enemy's animation has its
root, from which the move's first step is counted), the enemy's place in each frame from then on, each shot started (`SpawnSpell`: both actors' places
and the caster's heading), each frame of the spells (`UpdateSpells`, armed only while a move or a spell is followed: the spells' places and the two
actors', since a hit sets its victim moving), each touch (`SetSpellHitMask`, called once when a spell touches a target, before its accuracy is rolled),
the damage or the dodge, each status given (the `ApplyStatus_` functions) and a battle won (`RollItemDrop`). Frames are counted in calls of
`UpdateSpells` from the first shot's start, which is frame 0: the count `tools/combat.py` uses.

**What it cannot show:** how often play brings such a distance about. A fight here is arranged, its moves are the game's."""
import math
import os
import struct

F32, U16, S16, U32 = '>f', '>H', '>h', '>I'
IDLE = 0                        # ENEMY_ACTION_IDLE
SLOTS, QUEUES = 16, 4
BEFORE = 4.0                    # units inside the circle that starts a boss's scene
LONGEST = 160                   # frames of a move that are followed: more than any takes to its last shot or the end of its swing
TURN, STILL = 60, 300           # seconds of the game's time that may pass with nothing new: in a battle (the longest turn seen took 13), and outside


class Fight:
    def __init__(self, sc, bt):
        self.sc, self.bt, b = sc, bt, sc.b
        self.b, self.r, self.D = b, sc.r, b.define
        self.L = {n: b.layout(n) for n in (
            'EnemyAction', 'MonsterBaseData', 'MonsterSet', 'EncounterPack', 'EnemySpawnData', 'EncounterSet', 'EncounterZone',
            'EncounterZoneList', 'Submap', 'SpellSlot', 'SpellQueue', 'SpellDef', 'EnemyAIOption', 'PlayerState', 'BossPlacement')}
        self.enemy, self.slots, self.queues = b.addr('gEnemies'), b.addr('gSpellSlots'), b.addr('gSpellQueues')
        M = b.layout('MonsterBattleData')
        self.S, self.whole = M.member('statsBuf').type, None
        self.stats = bt.brian - M.member('transform').offset + M.member('statsBuf').offset          # Brian's figures in battle
        self.area, self.kind, self.at = None, None, None
        self.log, self.k, self.follow, self.started = None, -1, False, False
        self.base, self.cases = None, 0
        self.last, self.since, sc.guard = None, 0, self.guard
        self.lines, self.arranged = (), False
        sc.breaks[b.addr('LoadMonsterSet')] = self._on_set
        sc.breaks[b.addr('SetSpellHitMask')] = self._on_touch
        self._spawned = sc.breaks[b.addr('SpawnSpell')]                     # battle.py's own count, kept
        sc.breaks[b.addr('SpawnSpell')] = self._on_spawn
        sc.breaks[b.addr('DamageBrian')] = lambda s: self._note('brian hurt', self.r.regs()['a0'] & 0xFFFF)
        sc.breaks[b.addr('StartBrianDodge')] = lambda s: self._note('brian dodges', None)
        sc.breaks[b.addr('DamageEnemy')] = self._on_damage
        sc.breaks[b.addr('ShowEnemyMiss')] = lambda s: self._note('enemy missed', None)
        sc.breaks[b.addr('RollItemDrop')] = lambda s: self._note('the battle won', None)
        n = self.D('STATUS_SLOT_COUNT')
        for i, handler in enumerate(struct.unpack('>%dI' % n, b.elf.bytes_at(b.addr('gApplyStatusHandlers'), 4 * n))):     # the ApplyStatus_ functions, by slot
            sc.breaks[handler] = lambda s, i=i: self._on_status(i)
        sc.breaks[b.addr('FlagTurnEnemy')] = self._on_turn
        sc.breaks[b.addr('CommitEnemyAIOption')] = self._on_move
        self.at_turn = None                                                 # what to do as the enemy's next turn begins
        self.clear = None                                                   # since which retrace `quiet` has found nothing, and how many spells had left by then
        self.frames = b.addr('UpdateSpells')
        sc.asleep[self.frames] = self._on_frame

    # ---- fields
    def off(self, typ, path):
        """the offset of a nested member, 'battleData.transform.modelID'"""
        agg, o = self.L[typ], 0
        for name in path.split('.'):
            m = agg.member(name)
            o, agg = o + m.offset, m.type
        return o

    def get(self, path, fmt):
        return struct.unpack(fmt, self.r.read(self.enemy + self.off('EnemyAction', path), struct.calcsize(fmt)))[0]

    def put(self, path, fmt, v):
        self.sc.forced.write('gEnemies[0].%s = %s' % (path, '%g' % v if fmt == F32 else v), self.enemy + self.off('EnemyAction', path),
                             struct.pack(fmt, v))

    def brian(self, what, fmt, v):
        yaw = self.bt.brian + self.b.layout('ActorTransform').member('yrot').offset
        o = {'x': self.bt.pos, 'z': self.bt.pos + 8, 'yaw': yaw}.get(what) or self.bt.stats + getattr(self.bt, what)
        self.sc.forced.write('Brian\'s %s = %g' % (what, v), o, struct.pack(fmt, v))

    def place(self, who):
        """an actor's x, z and heading"""
        if who == 'brian':
            at = self.bt.brian
        else:
            at = self.enemy + self.off('EnemyAction', 'battleData.transform')
        T = self.b.layout('ActorTransform')
        x, y, z = struct.unpack('>3f', self.r.read(at + T.member('pos').offset, 12))
        return x, z, struct.unpack('>f', self.r.read(at + T.member('yrot').offset, 4))[0], y

    # ---- the set-up
    def _on_set(self, stop):
        if self.area is not None:
            m = self.L['Submap'].member('area')
            at = self.r.u32(self.b.addr('gSubmapHeader')) + m.offset
            size = m.type.size
            self.sc.forced.write('gSubmapHeader->area = %d' % self.area, at, self.area.to_bytes(size, 'big'))
        return False

    def enter(self, place, area):
        """A step: the room entered with the monsters of set `area`."""
        go = self.bt.field(place)

        def step(sc, t):
            self.area = area
            if go(sc, t):
                self.area = None
                return True
            return False
        step.why = 'map %d, submap %d entered with monster set %d' % (place + (area,))
        return step

    def start(self, middle=None):
        """A step: a battle against one enemy, walked into; with `middle`, the battle's circle then moved there (`gBattleCenterX`,
        `gBattleCenterZ`)."""
        st = dict(done=False, n=len(self.bt.starts))

        def step(sc, t):
            if not st['done']:
                if sc.pending is not None or not sc.settled():
                    return False
                st['done'], st['n'] = True, len(self.bt.starts)
                self.one_enemy()
                self.rest()
                self.sc.forced.write('gEncounterChance = 2000', self.bt.chance, struct.pack('>H', 2000))
                self.bt.point = None
                self.walk = self.bt.encounter(st['n'])
            if not self.walk(sc, t):
                return False
            if not self.bt.my_turn():
                return False
            if middle:
                for a, n, v in zip(self.bt.center, 'XZ', middle):
                    self.sc.forced.write('gBattleCenter%s = %g' % (n, v), a, struct.pack('>f', v))
            self.begun()
            return True
        step.why = 'a battle against one enemy begun'
        return step

    def before_boss(self, i):
        """A step: boss i's battle: Brian set down in front of him, his scene read with A, the battle begun by itself; done on Brian's first turn."""
        b, bt, L, y = self.b, self.bt, self.L['BossPlacement'], self.b.elf.sym('gBossTalkRadii')
        far = struct.unpack('>8f', b.elf.bytes_at(y['value'], 32, section=y['section']))[i] - BEFORE
        boss, st = self.D('BATTLE_BOSS'), dict(asked=None)

        def step(sc, t):
            state = bt.u16(bt.state)
            if st['asked'] is None:
                if sc.pending is None and sc.settled() and sc.forced.can_warp() and not state & bt.ACTIVE:
                    st['asked'] = t
                    p = b.decode(L, self.r.read(b.addr('gBossPlacements') + i * L.size, L.size))
                    yaw = p['yrot']
                    at = p['x'] + far * math.sin(yaw), p['z'] + far * math.cos(yaw), math.remainder(yaw + math.pi, 2 * math.pi)
                    sc.at_poll(lambda: sc.forced.wings(p['bossMap'], p['bossSubmap'], *at), 'set down before boss %d' % i)
                else:
                    sc.read_windows(t)
                return False
            if state & bt.ACTIVE and state & boss and bt.my_turn():
                self.begun()
                return True
            if t > st['asked'] + 90 * 60:
                raise RuntimeError('no battle with boss %d after 90 seconds' % i)
            sc.read_windows(t)
            return False
        step.why = 'the battle with boss %d begun' % i
        return step

    def escape(self):
        bt, bit = self.bt, self.D('BATTLE_ESCAPED')
        self.sc.forced.write('gBattleState |= BATTLE_ESCAPED', bt.state, struct.pack('>H', bt.u16(bt.state) | bit))

    def leave(self):
        """A step: the battle left on Brian's turn, by the Escape spell's bit."""
        def step(sc, t):
            if self.bt.u16(self.bt.state) & self.bt.ACTIVE:
                if sc.pending is None and self.ready():
                    self.escape()
                    sc.press(sc.A, 'A: the turn passed, to end the battle')
                return False
            return sc.settled()
        step.why = 'the battle left'
        return step

    def beat(self, far, quiet=2):
        """A step: the enemy brought down: its HP written to 1 and the staff swung at it from `far` units, as often as it takes; then what follows the
        battle read with A, and a spirit that it brought given with a C button, to the first element that has room (the window takes none for one at
        50, and while it waits A does nothing, in the next battle too), until the field has been quiet for `quiet` seconds."""
        st = dict(since=None)

        def step(sc, t):
            if sc.pending is not None:
                return False
            if self.bt.u16(self.bt.state) & self.bt.ACTIVE:
                if self.ready():
                    self.put('currHP', U16, 1)
                    self.apart(far)
                    self.rest()
                    self.quick()
                    sc.press(sc.A, 'A: a swing at the enemy, its HP 1')
                return False
            if self.r.u32(self.bt.game_bits) & self.D('GAME_STATE_SPIRIT_WINDOW'):
                k = next((i for i, n in enumerate(self.bt.vitals()['spirits']) if n < 50), 0)
                sc.press(self.bt.buttons[k][0], 'C: the spirit earned, to %s' % self.bt.buttons[k][1])
                st['since'] = None
                return False
            if not sc.settled():
                sc.read_windows(t)
                st['since'] = None
                return False
            st['since'] = st['since'] or t
            return t > st['since'] + quiet * 60
        step.why = 'the enemy beaten'
        return step

    def begun(self):
        """what a battle just begun leaves for the cases: where its circle is, and Brian's own figures, which a status changes"""
        self.at = tuple(struct.unpack('>f', self.r.read(a, 4))[0] for a in self.bt.center)
        self.whole = self.r.read(self.stats, self.S.size)

    def one_enemy(self):
        """every pack the room's zones name, in RAM: one kind of enemy, one of it"""
        r, L = self.r, self.L
        zl = self.b.decode(L['EncounterZoneList'], r.read(r.u32(self.bt.zones_p), L['EncounterZoneList'].size))
        es = self.b.decode(L['EncounterSet'], r.read(r.u32(self.bt.set_p), L['EncounterSet'].size))
        raw, packs = r.read(zl['zones'], zl['count'] * L['EncounterZone'].size), set()
        for i in range(zl['count']):
            n, *p = struct.unpack_from('>8H', raw, i * L['EncounterZone'].size + 8)
            packs |= set(p[:n])
        for j in sorted(packs):
            at = es['pack_list'] + j * L['EncounterPack'].size
            p = self.b.decode(L['EncounterPack'], r.read(at, L['EncounterPack'].size))
            kinds = at + L['EncounterPack'].member('num_enemy_types').offset
            self.sc.forced.write('pack %d: one kind' % j, kinds, struct.pack('>H', 1))
            self.sc.forced.write('pack %d: one of number 0' % j, p['spawn_data'], struct.pack('>3i', 0, 1, 0))

    def record(self, i):
        """base record i of the set the game has loaded"""
        S, M = self.L['MonsterSet'], self.L['MonsterBaseData']
        at = self.b.decode(S, self.r.read(self.r.u32(self.b.addr('gCurrentMonsterSet')), S.size))['baseStats'] + i * M.size
        return at, self.b.decode(M, self.r.read(at, M.size))

    def become(self, i, hp=None):
        """the enemy given record i of its set: SpawnEnemy's fields"""
        at, d = self.record(i)
        hp = d['maxHP'] if hp is None else hp
        t, s = 'battleData.transform.', 'battleData.statsBuf.'
        for path, fmt, v in (
                (t + 'modelID', S16, d['monsterID']), (t + 'animID', S16, 0), (t + 'animFrame', U16, 0), (t + 'totalAnimFrames', U16, 0),
                (t + 'afterAnim', S16, 0), (t + 'animFramerate', U16, 1), (t + 'afterFramerate', U16, 1), (t + 'scale', F32, d['modelScale']),
                (t + 'collisionScale', F32, d['radius']), (t + 'base.monster', U32, at), ('monBaseData', U32, at), ('currHP', U16, hp),
                ('currMP', U16, d['maxHP']), ('actionID', U16, IDLE), ('flags', U16, 0), ('movementBoundSize', F32, d['agi'] * 0.2857 + 17.0),
                ('pushX', F32, 0.0), ('pushZ', F32, 0.0), (t + 'stateFlags', U16, 0), (s + 'statusFlags', U16, 0), (s + 'atk', U16, d['atk']),
                (s + 'atkScale', U16, 0x10), (s + 'agi', U16, d['agi']), (s + 'def', U16, d['def']), (s + 'moveScale', F32, 1.0)):
            self.put(path, fmt, v)
        self.kind, self.base = i, d

    def apart(self, far):
        """the two `far` units apart, facing each other: on a line through the battle's centre (along z), or on the first of `lines` that is long
        enough: (for distances up to, the enemy's place from the centre, x and z, and the direction from it to Brian in degrees, 0 along +z).
        In Brian's own turn the turn's circle goes with him"""
        (cx, cz), t = self.at, 'battleData.transform.'
        line = next((v[1:] for v in self.lines if far <= v[0]), None) if self.lines else (0.0, -far / 2, 0.0)
        if line is None:
            raise ValueError('no line of this room is %.1f units long' % far)
        dx, dz, deg = line
        yaw = math.remainder(math.radians(deg), 2 * math.pi)
        ex, ez = cx + dx, cz + dz
        bx, bz = ex + far * math.sin(yaw), ez + far * math.cos(yaw)
        self.put(t + 'pos.x', F32, ex)
        self.put(t + 'pos.z', F32, ez)
        self.put(t + 'yrot', F32, yaw)
        self.brian('x', F32, bx)
        self.brian('z', F32, bz)
        self.brian('yaw', F32, math.remainder(yaw + math.pi, 2 * math.pi))
        if not self.bt.u16(self.bt.state) & self.bt.ENEMY:
            for n, v in (('X', bx), ('Z', bz)):
                self.sc.forced.write('gTurnCenter%s = %g' % (n, v), self.b.addr('gTurnCenter' + n), struct.pack(F32, v))
        self.arranged = True

    def stand_at(self, frame, x, z):
        """the enemy's standing animation put at a frame, as its turn begins, with its root where that frame has it, so that nothing jumps. A move's first step
        counts from there (ApplyRootMotion), and an enemy just given its record would begin every turn in the same frame"""
        t = 'battleData.transform.'
        if self.get(t + 'animID', S16) != 0:
            raise RuntimeError('the enemy does not stand as its turn begins (%s)' % self.standing())
        self.put(t + 'animFrame', U16, frame)
        self.put(t + 'rootX', F32, x)
        self.put(t + 'rootZ', F32, z)

    def floored(self):
        """both set down on a floor? The flags of the last poll under each say so"""
        o = self.b.layout('ActorTransform').member('floorFlags').offset
        for who, at in (('the enemy', self.enemy + self.off('EnemyAction', 'battleData.transform')), ('Brian', self.bt.brian)):
            if self.bt.u16(at + o) & self.D('POLL_NO_FLOOR'):
                raise RuntimeError('no floor under %s, where the probe set the two down (%s)' % (who, self.standing()))

    def rest(self, hp=500, mp=99):
        """Brian whole again: HP, MP, no status, and the figures a status changes as they were when the battle began"""
        for k, v in (('max_hp', hp), ('hp', hp), ('max_mp', mp), ('mp', mp)):
            self.brian(k, U16, v)
        self.sc.forced.write('Brian\'s statusFlags = 0', self.stats + self.S.member('statusFlags').offset, struct.pack('>H', 0))
        for n, size in (('atk', 2), ('atkScale', 2), ('agi', 2), ('def', 2), ('moveScale', 4)) if self.whole else ():
            o = self.S.member(n).offset
            self.sc.forced.write('Brian\'s %s as it was' % n, self.stats + o, self.whole[o:o + size])

    def lose_turn(self):
        """the enemy made to lose its next turn, as STATUS_IMMOBILE makes it (EnemyIdle), for as long as the probe needs"""
        at, o = self.enemy + self.off('EnemyAction', 'battleData.statsBuf.statusFlags'), self.S.member('statusTimers').offset
        slot = self.D('STATUS_IMMOBILE').bit_length() - 1
        self.sc.forced.write('the enemy immobile', at, struct.pack('>H', self.bt.u16(at) | self.D('STATUS_IMMOBILE')))
        self.sc.forced.write('for 9 turns', self.enemy + self.off('EnemyAction', 'battleData.statsBuf') + o + 2 * slot, struct.pack('>H', 9))

    def brian_status(self):
        return self.bt.u16(self.stats + self.S.member('statusFlags').offset)

    def quick(self):
        """Brian's agility raised, so that his rolls to hit nearly always do"""
        self.sc.forced.write('Brian\'s agility = 1000, for this battle', self.stats + self.S.member('agi').offset, struct.pack('>H', 1000))

    # ---- what happens
    def watch(self, **about):
        """a new record of what follows"""
        self.log = dict(about, events=[], moves=[], shots=[], touches=[], path=[], actors=[], act=None)
        self.k = -1
        return self.log

    def _on_turn(self, stop):
        do, self.at_turn = self.at_turn, None
        if do:
            do()
        return False

    def _on_move(self, stop):
        """CommitEnemyAIOption: the number of the move begun, and how far off Brian is"""
        if self.log is not None:
            g = self.r.regs()
            (ex, ez, *_), (bx, bz, *_) = self.place('enemy'), self.place('brian')
            M = self.L['MonsterBaseData']
            d = self.b.decode(M, self.r.read(self.get('monBaseData', U32), M.size))
            self.log['moves'].append(((g['a2'] - d['aiOptions']) // self.L['EnemyAIOption'].size, math.hypot(bx - ex, bz - ez)))
            if self.log['act'] is None:
                self.log['act'] = dict(at=(ex, ez), brian=(bx, bz), root=self.root(), places=[])
                self._arm(True)                                             # (the next UpdateSpells is this same frame's)
        return False

    def root(self):
        """where the enemy's animation had its root when it was last read, aside and forward (ApplyRootMotion: rootX, rootZ)"""
        return tuple(self.get('battleData.transform.' + n, F32) for n in ('rootX', 'rootZ'))

    def _note(self, what, v):
        if self.log is not None:
            self.log['events'].append((max(self.k, 0), what, v))
        return False

    def _on_damage(self, stop):
        g = self.r.regs()
        return self._note('enemy hurt', (g['a1'] & 0xFFFF, g['a3'] & 0xFFFF))

    def _on_status(self, slot):
        """the ApplyStatus_ functions: a status that took: its slot, its level and who has it"""
        g = self.r.regs()
        return self._note('status', (slot, g['a0'] & 0xFF, 'brian' if g['a1'] == self.bt.brian else 'enemy'))

    def _on_spawn(self, stop):
        g = self.r.regs()
        if self.log is not None:
            mine = g['a0'] == self.bt.brian
            who, other = ('brian', 'enemy') if mine else ('enemy', 'brian')
            if not self.log['shots']:
                self.k, self.started = 0, False                             # (an enemy's move has armed it already)
                self._arm(True)
            self.log['shots'].append(dict(by=who, spell=g['a1'] & 0xFFFF, shot=g['a2'], flags=g['a3'] & 0xFFFF, frame=self.k,
                                          caster=self.place(who), target=self.place(other)))
        return self._spawned(stop)

    def _arm(self, on):
        if on and not self.follow:
            self.r.break_at(self.frames)
        elif not on and self.follow:
            self.r.unbreak(self.frames)
        self.follow = on

    def _many(self, *spans):
        """several stretches of memory, (address, length) each, in one exchange with the emulator"""
        cmds = [(i, 'm%x,%x' % (a + o, min(n - o, 0x400))) for i, (a, n) in enumerate(spans) for o in range(0, n, 0x400)]
        out = [b''] * len(spans)
        for (i, _), got in zip(cmds, self.r.batch([c for _, c in cmds])):
            out[i] += bytes.fromhex(got.decode())
        return out

    def _on_frame(self, stop):
        """UpdateSpells' entry: one more frame of the spells begins. FieldLoop has moved the actors already, so they stand where this frame's
        spells will find them"""
        if self.log is None:
            return False
        act = self.log['act']
        if act and len(act['places']) < LONGEST:
            act['places'].append(self.place('enemy')[:2])                   # the first is the frame the move is begun in
        if not self.log['shots']:
            return False
        if self.started:
            self.k += 1
        self.started = True
        S, T = self.L['SpellSlot'], self.b.layout('ActorTransform')
        raw, *two = self._many((self.slots, SLOTS * S.size), (self.enemy + self.off('EnemyAction', 'battleData.transform'), T.size),
                               (self.bt.brian, T.size))
        p, q = T.member('pos').offset, T.member('stateFlags').offset
        self.log['actors'].append((self.k, *((struct.unpack_from('>f', v, p)[0], struct.unpack_from('>f', v, p + 8)[0],
                                              bool(struct.unpack_from('>H', v, q)[0] & self.bt.BUSY)) for v in two)))
        live = {}
        for i in range(SLOTS):
            s = self.b.decode(S, raw, i * S.size)
            if s['lifetime']:
                live[i] = (s['x'], s['y'], s['z'], s['delay'], s['flags'])
        self.log['path'].append((self.k, live))
        return False

    def _on_touch(self, stop):
        g = self.r.regs()
        if self.log is not None:
            self.log['touches'].append((self.k, g['a0'], 'brian' if g['a1'] == self.bt.brian else 'enemy'))
        return False

    def quiet(self):
        """no spell in the air and none waiting to start, at this look and at one two frames or more ago. One look is not enough: a step is taken at any
        moment of the game's frame, and UpdateSpells counts a spell's last frame off before it moves the spell and tests whether it touches"""
        for L, at, n, field in (('SpellSlot', self.slots, SLOTS, 'lifetime'), ('SpellQueue', self.queues, QUEUES, 'shots_left')):
            L = self.L[L]
            raw, o = self.r.read(at, n * L.size), L.member(field).offset
            if any(struct.unpack_from('>H', raw, i * L.size + o)[0] for i in range(n)):
                return False
        t, spawned = self.sc.now(), sum(self.bt.spawns.values())
        if self.clear is None or self.clear[1] != spawned:              # (a spell has left since the last look that found nothing)
            self.clear = t, spawned
        return t - self.clear[0] >= 4

    def ready(self):
        """Brian's turn, with nothing left of what went before"""
        return self.bt.my_turn() and self.quiet() and self.idle()

    def idle(self):
        return self.get('actionID', U16) == IDLE and not self.get('battleData.transform.stateFlags', U16) & self.bt.BUSY

    def standing(self):
        """what the battle is doing, in a line: for the report of one that does not go on"""
        bt, (ex, ez, *_), (bx, bz, *_) = self.bt, self.place('enemy'), self.place('brian')
        return ('%s; gGameState 0x%X, gBattleState 0x%04X, %s turn; Brian\'s state %d; a press waiting: %s; the enemy: model %d, action %d, stateFlags 0x%04X, statusFlags 0x%04X, HP %d, at '
                '(%.1f, %.1f); Brian at (%.1f, %.1f); spells in the air: %s' % (
                    self.sc.where(), self.r.u32(bt.game_bits), bt.u16(bt.state), 'Brian\'s' if bt.my_turn() else 'the enemy\'s or nobody\'s',
                    bt.u16(bt.brian_state), self.sc.pending[2] if self.sc.pending else 'none',
                    self.get('battleData.transform.modelID', S16), self.get('actionID', U16), self.get('battleData.transform.stateFlags', U16),
                    self.get('battleData.statsBuf.statusFlags', U16), self.get('currHP', U16), ex, ez, bx, bz, 'no' if self.quiet() else 'yes'))

    def guard(self, t):
        """A run that stands still is a fault to report, not to wait for. At every decision: has anything come of it lately: a step of the plan
        done, another place or mode, a battle begun or over, a turn passed on, a cast, a case over?"""
        sc, bt = self.sc, self.bt
        state = bt.u16(bt.state)
        now = (len(sc.plan), sc.mode, sc.place(), state & (bt.ACTIVE | bt.ENEMY | bt.INTRO), len(bt.starts), len(bt.casts), self.cases)
        if now != self.last:
            self.last, self.since = now, t
        elif t - self.since > 60 * (TURN if state & bt.ACTIVE else STILL):
            raise RuntimeError('nothing new in %d seconds, in step %r%s (%s)' % (
                (t - self.since) // 60, getattr(sc.plan[0], 'why', '?') if sc.plan else 'none',
                ', case %s' % self.log.get('case') if self.log else '', self.standing()))

    def stop_watching(self):
        """The record of the case just over. With OBSERVE_PROGRESS in the environment a line says how far a long probe has got."""
        self._arm(False)
        log, self.log = self.log, None
        self.cases += 1
        if self.arranged:
            self.floored()
        if os.environ.get('OBSERVE_PROGRESS'):
            c = log.get('case') or {}
            print('  .. case %d over at retrace %d: %s' % (self.cases, self.sc.now(), ', '.join(
                '%s %s' % (k, '%.1f' % v if isinstance(v, float) else v) for k, v in c.items() if k in ('who', 'move', 'spell', 'far', 'tries'))),
                flush=True)
        return log


def enemy_turns(f, todo, done, ready=None, apart=70.0, tries=5):
    """A step: each case of `todo` (a dict with `i`, the record the enemy is given, or None to keep its own; `far`; `move`, the move wanted; `stand`, where its standing
    animation is to be, as `stand_at` takes it) made an enemy's turn: on his own turn Brian is made whole and passes with A; as the enemy's begins the two are set `far` apart;
    what follows is watched until it is Brian's turn again with nothing left in the air. The records go to `done`. When the enemy picks another of its moves (it can roll
    for one), the case is kept as it came out and tried again, up to `tries` times."""
    st, sc, bt = dict(case=None, phase='arrange', t0=0), f.sc, f.bt

    def begin():
        f.apart(st['case']['far'])
        if st['case'].get('stand'):
            f.stand_at(*st['case']['stand'])
        f.watch(case=st['case'])
        st['phase'] = 'watch'

    def step(sc, t):
        if sc.pending is not None:
            return False
        if not bt.u16(bt.state) & bt.ACTIVE:
            raise RuntimeError('the battle ended with %d cases left' % (len(todo) + (st['case'] is not None)))
        if st['phase'] == 'arrange':
            if not f.ready():
                return False
            if st['case'] is None:
                if not todo:
                    return True
                st['case'] = dict(todo.pop(0), tries=0)
            c = st['case']
            c['tries'] += 1
            if c['i'] is not None:
                f.become(c['i'])
            f.apart(apart)
            f.rest()
            f.at_turn = begin
            st.update(phase='passing', t0=t)
            sc.press(sc.A, 'A: the turn passed (%s, move %d, %.1f units)' % (c['who'], c['move'], c['far']))
        elif st['phase'] == 'passing':
            if bt.my_turn() and t - st['t0'] > 60:
                sc.press(sc.A, 'A again: the turn was not passed')
                st['t0'] = t
        elif f.ready():
            log, c = f.stop_watching(), st['case']
            (ex, ez, *_), (bx, bz, *_) = f.place('enemy'), f.place('brian')
            log['end'] = math.hypot(bx - ex, bz - ez)
            done.append(log)
            if not (log['moves'] and c['move'] >= 0 and log['moves'][0][0] != c['move'] and c['tries'] < tries):
                st['case'] = None
            st['phase'] = 'arrange'
        return False
    step.why = '%d enemies\' turns' % len(todo)
    return step


def powered(f, bt, place, area, spirits, mp):
    """`Fight.enter`, with Brian's spirits and MP written before the room loads (SpawnBrian reads the spirits for what 50 of an element
    gives)"""
    plain = bt.field

    def field(p, power=None):
        return plain(p, (spirits, mp))
    bt.field = field
    try:
        return f.enter(place, area)
    finally:
        bt.field = plain


def turned(place, x, z):
    """(x, z) as the caster sees it: the offset from its place, turned so that it faces +z, as tools/combat.py's flights are"""
    px, pz, yaw = place[:3]
    dx, dz = x - px, z - pz
    return dx * math.cos(yaw) - dz * math.sin(yaw), dx * math.sin(yaw) + dz * math.cos(yaw)
