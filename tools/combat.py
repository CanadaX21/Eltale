#!/usr/bin/env python3
"""combat.py: the game's spells, monsters and bosses as this build holds them, for docs/SPELLS.md, docs/MONSTERS.md and any tool that
wants them: every setting by its name, who casts and who meets what, and what the settings do together: how each spell travels, from
where it can touch, and from where each enemy chooses each of its moves.

    python3 tools/combat.py json [OUT]              everything as JSON (default build/eltail.jp.combat.json)
    python3 tools/combat.py docs                    write the tables of docs/SPELLS.md and docs/MONSTERS.md
    python3 tools/combat.py check                   the pages' tables are right for this build; the rule for the edge of an enemy's ring has
                                                    the walk seen in the game and no walk it cannot make; the rules for enemies pressed
                                                    together, and for one that a wall holds on its walk, have them where they stood in the
                                                    game (exit 1 if not)
    python3 tools/combat.py flight SPELL [CASTER] [DISTANCE...]
                                                    step a spell's flight: SPELL is element.index (0.0), CASTER a monster (set.number),
                                                    a boss (boss.number) or brian (the default)

It needs the build and its catalogue, as tools/world.py does, and shares that tool's readers, room numbers and names
(tools/world_names.tsv). The pages' tables describe the original ROM, so `docs` runs only on the original build. Python's standard
library only.

**Stored and worked out.** A record's values are read from the build through the project's own types. What they do together is worked
out by the rules of the code, restated here with the function that has each (src/battle/spells.c unless named). If one of them is changed in
the source, change it here:
- how a spell starts, moves and touches (`Flight`: SpawnSpell, the SpellOrigin_ functions, the SpellMove_ and the SpellTouch_ ones,
  UpdateSpells), step by step in the same arithmetic (single precision where the C's is);
- a spell's power for a level (`power`: CalcSpellPower);
- from where an enemy chooses a move, and its whole turn when it has to walk first (`Combat.starting_places`, `choices`, `begins`, `walk`: EnemyIdle,
  PickEnemyAIOption, SelectEnemyAction, MoveEnemy, PushEnemyOut, src/actors/npc_enemy.c), off a room's walls where it is given them (`wall_poll`);
- how its animations carry it, in the wind-up and for as long as its shots leave or its swing can hit (`act`, `path`, `roots`: EnemyCastAttack,
  EnemyMeleeAttack, UpdateBossEffectScript; `Animation`: AdvanceAnimation, ApplyRootMotion, src/actors/model.c, and SampleSpline);
- where the same move takes the enemy in a fight on the map, past what stands about it and off the room's walls, sum for sum as the game has it
  (`path_in_fight`: CommitEnemyAIOption, GetRootMotionOffset, MoveEnemy, PushEnemyOut; `atan2`: Atan2, src/system/math.c; `sinf`, `cosf`: the SDK's;
  `off_walls`: PushOutOfWalls, src/world/collision.c);
- where a random fight puts its enemies, seen from Brian, how often, and which way they face (`read_fights`, `from_him`, `headings`:
  RollRandomEncounter, IsInEncounterCircle, CreateEncounter, src/battle/encounter.c);
- the sizes of a battle's actors (DrawEnemies: a flying enemy's height; InitBrian, SpawnEnemy, SpawnBoss).

**What the distances are, and are not.** They are the distances between the two actors' centres at which a spell, cast straight at a
target that stands still on level ground, touches it; for an enemy's move, the distance at which the enemy begins it. Touching is not yet a
hit: the spell then rolls its accuracy (docs/BATTLE.md). A target that walks, a slope, or another enemy in the way changes the outcome. The
tables leave those out. (`walk` and `path_in_fight` can be told what stands in the way, the room's walls included, and `Actor.raised` how high the
two stand: the observation kit's probes do so, to compare them with the game.)"""
import collections
import itertools
import json
import math
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import world                                    # noqa: E402
from world import ELEMENTS, ORIGINAL_SHA1, rid  # noqa: E402

JSON_OUT = os.path.join('build', 'eltail.jp.combat.json')
PAGES = ('docs/SPELLS.md', 'docs/MONSTERS.md')
STEP = 0.5                      # the distances tried, in units; a limit between two of them is then closed in on
TIE = 0.02                      # where a walk ends as near as this to the limit of a range, the rounding of the game's own sums decides
SHORT = 0.1                     # a move whose range is longer than its reach by less than this is not said to fall short
FARTHEST = 200                  # and the farthest for Brian's spells: two places in a random battle's circle are no farther apart
REFERENCE = (1, 0)              # the enemy Brian's spells are measured against: set 1, number 0, a middling one
SCHOOLS = ELEMENTS + ('boss',)
BODY_ON_GROUND, BODY_FLYING, BODY_LAST_BOSS = 0, 1, 2
_pack, _unpack = struct.Struct('>f').pack, struct.Struct('>f').unpack


def F(x):
    """x in single precision"""
    return _unpack(_pack(x))[0]


# the doubles of the SDK's sinf and cosf, as the ROM has them: the sine's series, one over pi, and pi in two parts
S3, S5, S7, S9, PER_PI, PI_HIGH, PI_LOW = struct.unpack('>7d', bytes.fromhex(
    'bfc55554bc83656d 3f8110ed3804c2a0 bf29f6ffeea56814 3ec5dbdf0e314bfe 3fd45f306dc9c883 400921fb50000000 3e6110b4611a6263'))


def _sine(x):
    q = x * x
    return F(x * q * (((S9 * q + S7) * q + S5) * q + S3) + x)


def sinf(x):
    """the SDK's sinf, to the last bit, for an angle within a turn"""
    if abs(x) < 1.5:
        return _sine(x) if abs(x) >= 2.0 ** -12 else x
    n = int(x * PER_PI + math.copysign(0.5, x))
    return _sine(x - n * PI_HIGH - n * PI_LOW) * (-1.0 if n & 1 else 1.0)


def cosf(x):
    """the SDK's cosf, likewise"""
    n = int(abs(x) * PER_PI + 0.5 + 0.5)
    return _sine(abs(x) - (n - 0.5) * PI_HIGH - (n - 0.5) * PI_LOW) * (-1.0 if n & 1 else 1.0)


def atan2(x, z):
    """Atan2 (src/system/math.c): the direction of x, z in radians from +z, its arc tangent worked out as a continued fraction of twelve steps"""
    if z == 0.0:
        return F(math.pi / 2 if x >= 0.0 else -math.pi / 2)
    t, a = F(x / z), 0.0
    v = F(1.0 / t) if abs(t) > 1.0 else t
    for k in range(12, 0, -1):
        a = F(F(F(k * k * v) * v) / F(2 * k + 1 + a))
    a = F(v / F(1.0 + a))
    if abs(t) > 1.0:
        a = F(math.copysign(math.pi / 2, t) - a)
    return a if z > 0.0 else F(a - math.pi) if x <= 0.0 else F(a + math.pi)


def off_walls(walls, x, z, r):
    """PushOutOfWalls (src/world/collision.c): where the walls, each given as its two ends, put a mover of radius r that comes to x, z. One after another, each that is nearer than r
    puts it a tenth of a unit farther off than that: from its line, or past an end from the end. (Past the second end it is moved away from the first, as the original's code has it)"""
    for (ax, az), (bx, bz) in walls:
        x0, x1, z0, z1 = min(ax, bx), max(ax, bx), min(az, bz), max(az, bz)
        if x < F(x0 - r) or F(x1 + r) < x or z < F(z0 - r) or F(z1 + r) < z:
            continue
        if ax == bx:
            off, cx, cz = abs(F(x - ax)), ax, z
        elif az == bz:
            off, cx, cz = abs(F(z - az)), x, az
        else:                                                                               # the line a * x + z + c = 0, and the one across it through the mover
            a = F(-F(bz - az) / F(bx - ax))
            c, b = F(F(-a * ax) - az), F(-1.0 / a)
            d, n = F(F(-b * x) - z), F(a - b)
            off = F(abs(F(F(F(a * x) + z) + c)) / F(math.sqrt(F(F(a * a) + 1.0))))
            cx, cz = F(F(d - c) / n), F(F(F(b * c) - F(a * d)) / n)
        if not off < r:
            continue
        if cx < x0 or x1 < cx or cz < z0 or z1 < cz:
            ends = [F(math.sqrt(F(F(F(px - x) * F(px - x)) + F(F(pz - z) * F(pz - z))))) for px, pz in ((ax, az), (bx, bz))]
            off, cx, cz = next((v for v in ends if v < r), None), ax, az
        dx, dz = F(cx - x), F(cz - z)
        if off and (dx or dz):
            f = F((r + 0.1 - off) / F(math.sqrt(F(F(dx * dx) + F(dz * dz)))))
            x, z = F(x - F(dx * f)), F(z - F(dz * f))
    return x, z


def lost(x, z, ring):
    """How far over the edge of its ring, `ring` units about x, z, an enemy can be and MoveEnemy not see it: the most its sums can lose, worked out from them.
    They are single precision, in the map's own places. ((ring * d) / dist - x) + c is rounded to a unit in the last place of x, so the enemy is put on the
    edge to within half a unit in each coordinate. The next frame asks for that place and that step again: the step is wrong by the new place's half
    and the last one's, which makes one and a half. Where the ring crosses a power of two the unit doubles on it, the two sums are rounded as
    well, and it is two and a quarter. The small numbers' roundings, nine in a row, add 2^-20 of the ring at the most"""
    def one(v):
        near, far = (math.frexp(max(0.0, abs(v) + side))[1] for side in (-ring, ring))
        return (1.5 if near == far else 2.25) * 2.0 ** (far - 24)
    return math.hypot(one(x), one(z)) + ring * 2.0 ** -20


EDGE = lost(2209, 8683, 35)     # for the tables, which are for no one place: the most at any fight of the original (map 26, a far corner of its zones)


# -- a spell's flight --------------------------------------------------------------------------------------------------------
class Actor:
    """What the spells' code reads of an actor: its place, its size and, for a flying enemy, its height. The ground is at 0; only Mammon
    stands lower, by 30 (ENEMY_FLAG_SUNK)."""
    busy = False                            # ACTOR_BUSY, for a target followed from frame to frame

    def __init__(self, x, z, radius, height, scale, kind=BODY_ON_GROUND, enemy=True):
        self.x, self.y, self.z = F(x), -30.0 if kind == BODY_LAST_BOSS else 0.0, F(z)
        self.radius, self.height, self.scale, self.kind, self.enemy = radius, height, scale, kind, enemy
        self.r, self.h = F(radius * scale), F(height * scale)
        self.fly = self.h if kind == BODY_FLYING else 0.0                        # DrawEnemies: flyY, over level ground
        self.middle = self.fly if kind == BODY_FLYING else self.y + self.h * 0.5  # a double in the C, rounded where it is used

    def at(self, x, z):
        return Actor(x, z, self.radius, self.height, self.scale, self.kind, self.enemy)

    def raised(self, by, brian=0.0):
        """the same on ground `by` higher than the level the flight is reckoned from. A flying enemy hovers its height above its own ground or above
        Brian's, whichever is the higher (DrawEnemies); `brian` is how high his is, when the enemy is the caster"""
        self.y, self.middle = self.y + by, self.middle + by
        if self.kind == BODY_FLYING:
            self.fly = self.middle = F(self.h + max(by, brian))
        return self


class Shot:
    __slots__ = ('x', 'y', 'z', 'vx', 'vy', 'vz', 'life', 'delay', 'landed', 'target')


class Flight:
    """The spells' rules with this build's own tables. The caster faces +z, where rotateCoordinatesByAngle turns (x, y) to (-x, y)."""

    def __init__(self, offsets, launch, homing, speeds):
        self.offsets, self.launch, self.homing, self.speeds = offsets, launch, homing, speeds

    @staticmethod
    def origin(d, s, c, target, rnd):
        """the SpellOrigin_ functions, by originType"""
        k, R = d['originType'], d['radius']
        above = lambda: F(F(c.fly + c.r) + R) if c.kind == BODY_FLYING else F(c.y + 2.0 * c.height * c.scale + R)
        feet = lambda a: F(a.fly - a.r) if a.kind == BODY_FLYING else a.y
        s.x, s.z = c.x, c.z
        if k == 0:
            s.y = feet(c)
        elif k == 1:
            s.y = F(c.middle)
        elif k == 2:
            s.y = above()
        elif k in (3, 4):
            s.z, s.y = F(c.z + F(c.r + R)), F(c.middle) if k == 3 else above()
        elif k == 5:
            s.z, s.y = F(c.z + F(-c.r + R)), above()
        elif k == 6:
            s.x, s.z, s.y = target.x, target.z, F(target.y + F(100.0 * target.scale)) if target.kind == BODY_LAST_BOSS else feet(target)
        elif k == 7:
            n, a = rnd                              # getRandomNumber(20), getRandomNumber(16)
            a = F(a * math.pi / 8 - math.pi)
            s.x, s.z, s.y = F(c.x + F((n + 20.0) * math.sin(a))), F(c.z + F((n + 20.0) * math.cos(a))), above()
        elif k == 8:
            far = F(math.hypot(target.x - c.x, target.z - c.z)) if c.enemy else F(c.radius * 10.0 * c.scale)
            s.x, s.z, s.y = F(c.x - F(far * 1.5)), F(c.z + far), feet(c)
        elif k == 9:
            s.z, s.y = F(c.z + F(380.0 * c.scale)), F(c.y + F(380.0 * c.scale))
        else:
            raise ValueError('originType %d: none of SpellOrigin_' % k)

    def spawn(self, d, k, caster, target, boosted=False, rnd=(0, 0)):
        """SpawnSpell: shot k of spell d"""
        s = Shot()
        s.life, s.delay, s.landed, s.target = d['lifetime'], d['delay'], False, caster if d['target_type'] == 2 else target
        s.vx = s.vy = s.vz = 0.0
        if d['projectile_type'] == 0:
            o, r = self.offsets[(d['launchDirection'] + k) & 7], self.launch[d['launchSpeed']]
            s.vx, s.vy, s.vz = -F(o[0] * r), 0.0 if d['gravity'] & 2 else F(o[1] * r), F(o[2] * r)
            if boosted:
                s.life += s.life >> 1
        self.origin(d, s, caster, s.target, rnd)
        if d['groundMode'] == 2:
            s.y = 0.0
        return s

    def move(self, d, s, sqrt=math.sqrt):
        """gSpellMovementHandlers: one frame"""
        if s.landed:
            return
        t = s.target
        if d['projectile_type'] == 0:
            dx, dy, dz = F(t.x - s.x), F(t.middle - s.y), F(t.z - s.z)
            dist, k = F(sqrt(F(F(F(dx * dx) + F(dy * dy)) + F(dz * dz)))), self.homing[d['homing']]
            if dist:                                # (0 / 0 in the C, were a spell ever exactly on its target)
                dx, dy, dz = F(F(k * dx) / dist), F(F(k * dy) / dist), F(F(k * dz) / dist)
            vx, vy, vz = s.vx, s.vy, s.vz
            n = F(sqrt(F(F(F(vx * vx) + F(vy * vy)) + F(vz * vz))))
            if n:
                dx, dy, dz = F(dx + F(vx / n)), F(dy + F(vy / n)), F(dz + F(vz / n))
            dist, v = F(sqrt(F(F(F(dx * dx) + F(dy * dy)) + F(dz * dz)))), self.speeds[d['speed']]
            s.vx, s.vy, s.vz = F(vx * 0.9 + F(F(v * dx) / dist)), F(vy * 0.9 + F(F(v * dy) / dist)), F(vz * 0.9 + F(F(v * dz) / dist))
            if d['gravity'] & 1:
                s.vy = F(s.vy - 0.3)
            s.x, s.y, s.z = F(s.x + s.vx), F(s.y + s.vy), F(s.z + s.vz)
        else:
            if d['gravity'] & 1:
                s.vy = F(s.vy - 0.3)
            s.y = F(s.y + s.vy)
        if d['groundMode'] == 1 and s.y < 0.0:
            s.landed, s.life, s.vx, s.vy, s.vz = True, 8, 0.0, 0.0, 0.0
            if d['projectile_type']:
                s.y = 0.0                           # SpellMove_Stays puts it on the ground; SpellMove_Flies leaves it where it fell to
        elif d['groundMode'] == 2 and d['projectile_type'] == 0:
            s.y = 0.0
        if d['projectile_type'] and d['target_type'] == 0 and not t.busy:
            s.x, s.z = t.x, t.z                     # it stays over a target that is not busy

    @staticmethod
    def gap(d, s, a, sqrt=math.sqrt):
        """SpellTouch_Near's test: how far the shot is from touching a (the height between them counts half)"""
        dx, dz = F(a.x - s.x), F(a.z - s.z)
        dy = 0.0 if a.kind == BODY_LAST_BOSS else F((a.middle - s.y) * 0.5)
        return F(sqrt(F(F(F(dx * dx) + F(dy * dy)) + F(dz * dz)))) - F(d['radius'] + a.r)

    def fly(self, d, k, caster, target, boosted=False, rnd=(0, 0), path=None, moves=None):
        """shot k followed to its end: the frame it touches the target in, counted from its own start (0 the frame it starts in), or None;
        the last frame it lives; the smallest gap; with `path`, its places. `moves(f)`, for a target that does not stand still, is the
        target as it is in frame f"""
        s, f, best = self.spawn(d, k, caster, target, boosted, rnd), 0, None
        while s.life:
            if moves:
                s.target = moves(f)
            if s.delay:
                s.delay -= 1
            else:
                s.life -= 1
                self.move(d, s)
                if path is not None:
                    path.append((f, s.x, s.y, s.z))
                if d['touchMode'] == 1:
                    return f, f, 0.0
                if d['touchMode'] == 0 or s.landed:
                    g = self.gap(d, s, s.target)
                    best = g if best is None or g < best else best
                    if g < 0 or g == 0 and not s.target.enemy:
                        return f, f, g
            f += 1
        return None, f - 1, best


def shots(d, boosted=False):
    """the frames a cast's shots start in, the first in frame 0 (SpawnSpell's queue, which UpdateSpells counts before it moves the spells)"""
    n = (d['shots'] - 1 if d['shots'] >= 2 else 0) * (2 if boosted else 1)
    return [0] + [d['shot_gap'] + i * (d['shot_gap'] + 1) for i in range(n)]


def power(stored, level):
    """CalcSpellPower: a spell's power at a level (an enemy's attack, or what Brian's spirits give)"""
    p = F(stored * 0.02)
    step = F(p * 0.2)
    for _ in range(level):
        p, step = F(p + step), F(step * 1.03)
    return int(p)


class Animation:
    """A model's animations, for the way their root carries the model (ApplyRootMotion, SampleSpline)."""

    def __init__(self, C, table, section):
        self.C, self.table, self.sec, self.parts = C, table, section, {}

    def length(self, i):
        return self.C.rec('AnimEntry', self.table + i * self.C.L['AnimEntry'].size, self.sec)['frames']

    def root(self, i):
        """the keys of animation i's root part, the first without a parent: (its length, [(frame, (x, y, z), tension, continuity, bias,
        linear)])"""
        if i not in self.parts:
            C, e = self.C, self.C.rec('AnimEntry', self.table + i * self.C.L['AnimEntry'].size, self.sec)
            parts = (C.rec('ModelPart', e['parts'] + k * C.L['ModelPart'].size, self.sec) for k in range(e['count']))
            p = next(p for p in parts if not p['parent'])
            keys = [C.rec('ModelKeyFrame', p['keys'] + k * C.L['ModelKeyFrame'].size, self.sec) for k in range(p['keyCount'])]
            self.parts[i] = p['frames'], [(k['frame'], (k['x'], k['y'], k['z']), k['tension'], k['continuity'], k['bias'], k['linear'])
                                          for k in keys]
        return self.parts[i]

    def at(self, i, frame, R=float):
        """(x, y, z) of animation i's root at a frame. `R`: how each sum is rounded. Not at all for the tables; `F` gives the game's own bits"""
        n, keys = self.root(i)
        if len(keys) == 1:
            return keys[0][1]
        f = frame % n if n else 0
        j = next(j for j in range(1, len(keys)) if keys[j][0] >= f)
        p, q = keys[j - 1], keys[j]
        span, t = q[0] - p[0], R((f - p[0]) / (q[0] - p[0]))
        if q[5]:
            return tuple(R(a + R(t * R(b - a))) for a, b in zip(p[1], q[1]))
        a, b = R((1 - p[2]) * (1 + p[3]) * (1 + p[4])), R((1 - p[2]) * (1 - p[3]) * (1 - p[4]))
        c, d = R((1 - q[2]) * (1 - q[3]) * (1 + q[4])), R((1 - q[2]) * (1 + q[3]) * (1 - q[4]))
        t2 = R(t * t)
        t3 = R(t * t2)
        h2, h4 = R(t2 * 3.0 - t3 - t3), R(t3 - t2)                                          # HermiteBasis
        h1, h3, out = R(1.0 - h2), R(R(h4 - t2) + t), []
        for x in range(3):
            delta = R(q[1][x] - p[1][x])
            i_ = R(R(a + b) * 0.5 * delta) if p[0] == 0 else R(R(R(R(p[1][x] - keys[j - 2][1][x]) * a) + R(b * delta)) * R(span / (q[0] - keys[j - 2][0])))
            o_ = R(R(c + d) * 0.5 * delta) if q[0] == n else R(R(R(R(keys[j + 1][1][x] - q[1][x]) * d) + R(c * delta)) * R(span / (keys[j + 1][0] - p[0])))
            out.append(R(R(R(R(p[1][x] * h1) + R(q[1][x] * h2)) + R(i_ * h3)) + R(o_ * h4)))
        return tuple(out)

    def stride(self, i):
        """how far one whole play of animation i carries the model forward, before its scale"""
        keys = self.root(i)[1]
        return keys[-1][1][2] - keys[0][1][2]


# -- the build's records -------------------------------------------------------------------------------------------------------
class Combat:
    def __init__(self, W):
        self.W, self.b, self.root = W, W.b, W.root
        self.L = {n: self.b.layout(n) for n in (
            'SpellDef', 'MonsterBaseData', 'EnemyAIOption', 'MonsterSet', 'BrianData1', 'AnimEntry', 'ModelPart', 'ModelKeyFrame',
            'EncounterZoneList', 'EncounterSet', 'EncounterZone', 'EncounterPack', 'EnemySpawnData', 'EncounterCircle', 'BossFxEntry')}
        self.D = {n: self.b.define(n) for n in ('AI_ACTION_SPELL', 'MONSTER_AI_RANDOM', 'SPELL_IN_BATTLE', 'SPELL_IN_FIELD', 'SPELL_PIERCES')}
        self.table = {}                                                                 # from where the enemies' shots touch (`lands`)
        self.read_spells()
        self.read_enemies()
        self.read_moves()
        self.read_fights()
        for who, e in self.enemies.items():
            self.starting_places(who, e)
        self.read_casters()

    def rec(self, typ, addr, sec=None):
        L = self.L[typ]
        return self.b.decode(L, self.b.elf.bytes_at(addr, L.size, section=sec))

    def recs(self, typ, addr, n, sec=None):
        return [self.rec(typ, addr + i * self.L[typ].size, sec) for i in range(n)]

    def floats(self, name, n, sec=None):
        return struct.unpack('>%df' % n, self.b.elf.bytes_at(self.b.addr(name, sec), 4 * n, section=sec))

    def read_spells(self):
        """gSpellDefs' five tables: the four elements' spells, then the bosses'"""
        b, sec, L = self.b, '.spell_bank', self.L['SpellDef']
        groups = struct.unpack('>5I', b.elf.bytes_at(b.addr('gSpellDefs', sec), 20, section=sec))
        names = struct.unpack('>4I', b.elf.bytes_at(b.addr('gSpellNames', sec), 16, section=sec))
        self.spells = collections.OrderedDict()
        for g, at in enumerate(groups):
            for i in range(b.elf.sym('gSpellDefGroup%d' % g)['size'] // L.size):
                raw = b.elf.bytes_at(at + i * L.size, L.size, section=sec)
                d = b.decode(L, raw)
                for m, n in (('path', 3), ('effects', b.define('STATUS_SLOT_COUNT')), ('unk3E', 6)):
                    d[m] = list(raw[L.member(m).offset:L.member(m).offset + n])
                name = None
                if g < 4:
                    name = self.W.hud_string(struct.unpack('>I', b.elf.bytes_at(names[g] + 4 * i, 4, section=sec))[0], sec)
                self.spells[(g, i)] = dict(school=g, index=i, name=name, stored=d, by=[], items=[])
        self.costs = struct.unpack('>3H', b.elf.bytes_at(b.addr('gSpellMpCosts', sec), 6, section=sec))
        off = self.floats('gSpellLaunchDirections', 24, sec)
        self.flight = Flight([off[i:i + 3] for i in range(0, 24, 3)], self.floats('gSpellLaunchSpeeds', 5), self.floats('gSpellHomingStrength', 5),
                             self.floats('gSpellSpeeds', 5))
        self.brian = self.rec('BrianData1', b.addr('gNewGameStats'))

    def read_enemies(self):
        """the monsters of the six sets that a fight can bring (world.py), and the eight bosses: their base records"""
        self.enemies, self.radii = collections.OrderedDict(), self.floats('gBossBattleRadii', 8)
        sets = self.recs('MonsterSet', self.b.addr('gMonsterSets'), self.W.count('gMonsterSets'))
        for (s, i), v in sorted(self.W.monsters.items()):
            sec, st = '.monsters_%d' % s, sets[s]
            base = self.rec('MonsterBaseData', st['baseStats'] + i * self.L['MonsterBaseData'].size, sec)
            anims = struct.unpack('>I', self.b.elf.bytes_at(st['anims'] + 4 * base['monsterID'], 4, section=sec))[0]
            self.enemies['%d.%d' % (s, i)] = dict(boss=False, name=v['name'], stored=base, moves=[], rooms=v['rooms'], sec=sec,
                                                  anims=Animation(self, anims, sec))
        tables = struct.unpack('>8I', self.b.elf.bytes_at(self.b.addr('gBossAnimTables'), 32))
        # (the bosses' files share their addresses: a table's section is the one that has an animation table's symbol there)
        sections = {(y['name'], y['value']): y['section'] for y in self.b.elf.symbols if y['section'].startswith('.boss_')}
        for i, base in enumerate(self.recs('MonsterBaseData', self.b.addr('gBossBaseData'), 8)):
            x, table = self.W.bosses[i], tables[base['monsterID']]
            sec = next(v for (n, at), v in sections.items() if at == table and n.endswith('Anims'))
            self.enemies['boss.%d' % i] = dict(boss=True, boss_id=i, name=x['name'], stored=base, moves=[], rooms=[[x['map'], x['room']]],
                                               sec=None, anims=Animation(self, table, sec))

    def actor(self, who, x=0.0, z=0.0):
        s = self.brian if who == 'brian' else self.enemies[who]['stored']
        return Actor(x, z, s['radius'], s['height'], s['modelScale'], BODY_ON_GROUND if who == 'brian' else s['monsterType'], who != 'brian')

    def read_moves(self):
        """every enemy's moves: from where each is chosen and what it does from there"""
        near_brian = self.actor('brian').r
        for who, e in self.enemies.items():
            s, a, k = e['stored'], e['anims'], e['stored']['modelScale']
            r = self.actor(who).r
            e['contact'] = r + near_brian                                                   # PushEnemyOut keeps them this far apart
            e['bound'] = math.sqrt(s['agi']) * 3.846 + 17.838 if e['boss'] else s['agi'] * 0.2857 + 17.0  # SpawnBoss, SpawnEnemy
            e['cycle'] = 0.4 * a.length(1) if e['boss'] else a.stride(1) * k                              # one walk cycle (SelectEnemyAction)
            for o in self.recs('EnemyAIOption', s['aiOptions'], s['aiOptionCount'], e['sec']):
                spell = o['action_tag'] & self.D['AI_ACTION_SPELL']
                m = dict(stored=o, spell=((o['action_tag'] >> 8) & 0xF, o['action_tag'] & 0xFF) if spell else None, windup=max(o['cast_delay'], 1),
                         within=o['max_range'] * k + near_brian)
                if spell:
                    self.spells[m['spell']]['by'].append(who)
                e['moves'].append(m)
            e['places'], e['sides'], e['met'] = set(), [], collections.Counter()            # where the fights put it: read_fights
            self.stride(e)

    def stride(self, e):
        """The steps of four walk cycles (SelectEnemyAction, MoveEnemy): `steps`, (aside, forward) in each frame, the walking animation's root taken
        ten animation frames at a time (ApplyRootMotion, AdvanceAnimation), a boss's a plain 0.4 forward. The first step is counted from where the
        standing animation had the root, and where in that animation an enemy is when its turn begins is chance: `stands` has the places that
        differ, the first its own first frame."""
        a, k, n = e['anims'], e['stored']['modelScale'], e['anims'].length(1)
        if e['boss']:
            e['steps'], e['stands'], e['per_cycle'] = [(0.0, 0.4)] * (4 * n), [(0.0, 0.0)], n
        else:
            e['per_cycle'], lx, lz = n // 10, *(a.root(1)[1][-1][1][i] * k for i in (0, 2))
            f, x, z, e['steps'] = 0, 0.0, 0.0, []
            for _ in range(4 * e['per_cycle']):
                f, loop = (f + 10) % n, f + 10 >= n                                 # (a root that has gone round goes on from its last key)
                p = a.at(1, f)
                e['steps'].append((p[0] * k + (lx if loop else 0.0) - x, p[2] * k + (lz if loop else 0.0) - z))
                x, z = p[0] * k, p[2] * k
            m, e['stands'] = a.length(0), []
            for f in range(0, m, max(1, m // 24)):
                v = a.at(0, f)[0] * k, a.at(0, f)[2] * k
                if all(math.dist(v, w) > 0.3 for w in e['stands']):
                    e['stands'].append(v)
        e['aside'] = max(abs(v[0]) for v in e['steps'] + e['stands']) > 0.02
        e['back'] = min(v[1] for v in e['steps']) < -0.02                                   # its walk goes back for a part of each cycle
        e['ends'] = {}

    def headings(self, e, far):
        """which way an enemy `far` units from Brian may face as its turn begins, in radians from the way to him. CreateEncounter gives every enemy
        of a pack one heading, from the fight's middle to Brian, and EnemyIdle turns none, so on its first turn one at the pack's side faces
        past him: 0.0, and the farthest to each side that a fight brings at that distance. Once an enemy has acted it faces him
        (CommitEnemyAIOption), for as long as he stands still"""
        off = [math.asin(-x / far) for x, lo, hi in e['sides'] if lo - 0.5 <= far <= hi + 0.5]
        if not off:
            return (0.0,)
        return (0.0, max(off), min(off)) if e['aside'] else (0.0, max(map(abs, off)))

    lost = staticmethod(lost)

    def walk(self, e, far, stand, yaw=0.0, others=(), fine=False, paths=None, edge=EDGE, poll=None):
        """The ways an enemy's walk toward a Brian who stands still `far` units off can go, each as [(how far from him it is, has it met the edge of its
        ring)] as each of its walk cycles ends, up to the fourth or to the first that ends after it has met the edge: there its walk is over
        (SelectEnemyAction). Frame by frame: it turns to him by a twentieth of the angle (TurnActorToward) and takes the animation's step; but where the
        speed of its last step would carry it over the edge of its ring, it is put on the edge instead; and it is kept off Brian (PushEnemyOut).
        **On the edge** it is asked again in every frame whether it is over it. One that came at a slant keeps the part of its speed that goes along the
        edge, is over it every time, and so slides along it until the cycle ends. One that came head on stands on it, so the last bit of a sum decides,
        by the places alone: it is held there until that says no, and then goes on with its animation, which can take it a step past the edge, and for
        some goes back. So it is for one that only creeps along the edge: a step of v along it is over by v * v / bound, and the sums can lose up to `edge`
        (`lost`, for the place of the fight). So there is a way for each number of frames it can be held; `fine` has them all, the tables a choice of them. Seen in the game:
        held to the end, not at all, and for a while.
        `yaw`: which way it faces at first, from the way to him. `others`: what else PushEnemyOut keeps it off, each (x, z, the two radii together) with
        Brian at 0, 0 and the enemy at 0, -far: the other enemies in the order they are drawn, then the props; a frame deals with the first it runs into.
        The others sway as they wait, so it may also be a function that gives them for frame 1 and on. `poll`: where the room's walls then put it
        (`wall_poll`). They have the last word in a frame, so an enemy that comes up against another one beside a wall cannot go round it on that side:
        it creeps along between the two. `paths`: a list that gets, for each way, its places, the frame in which it met the edge (0: never) and the
        last one it was held for."""
        steps, per, bound, contact, sin, cos, ways = e['steps'], e['per_cycle'], e['bound'], e['contact'], math.sin, math.cos, []
        turns, moves_back, NEVER = e['aside'] or yaw, e['back'], len(steps) + 1
        todo = [(0, 0.0, -far, 0.0, 0.0, yaw, 0, 0, [], [])]        # from frame, at x, z, its speed, its heading, the edge met in frame, held up to frame
        while todo:
            i0, x, z, vx, vz, yaw, first, until, out, path = todo.pop()
            fx, fz = sin(yaw), cos(yaw)
            for i in range(i0 + 1, NEVER):
                mx, mz = steps[i - 1]
                if i == 1:
                    mx, mz = mx - stand[0], mz - stand[1]
                was = yaw
                if turns:
                    yaw += (math.atan2(-x, -z) - yaw) * 0.05
                    fx, fz = sin(yaw), cos(yaw)
                ux, uz = x + vx, z + vz + far
                t = math.sqrt(ux * ux + uz * uz)
                over = t - bound                                                # (as near to 0 as `edge`, the rounding of the game's sums decides)
                if over > edge and not until:
                    first, until, left = i, NEVER, per - (i - 1) % per              # this way: held to the end; and a way for each other number of frames
                    for h in range(left) if fine else sorted({0, 1, 2, 3, left - 2, left - 1, *(range(0, left, max(1, per // 16)) if moves_back else ())}):
                        if 0 <= h < left:
                            todo.append((i - 1, x, z, vx, vz, was, i, i + h, list(out), list(path)))
                if over > edge or over > -edge and i <= until:
                    vx, vz = bound * ux / t - x, bound * uz / t - far - z
                else:
                    vx, vz = fx * mz + fz * mx, fz * mz - fx * mx
                d = math.hypot(x + vx, z + vz)
                if d < contact and d:
                    vx, vz = (x + vx) * contact / d - x, (z + vz) * contact / d - z
                elif others:
                    for ox, oz, r in others(i) if callable(others) else others:
                        dx, dz = x + vx - ox, z + vz - oz
                        d = math.hypot(dx, dz)
                        if 0.0 < d < r:
                            vx, vz = ox + dx * r / d - x, oz + dz * r / d - z
                            break
                x, z = x + vx, z + vz
                if poll:
                    x, z = poll(x, z)
                if paths is not None:
                    path.append((x, z))
                if i % per == 0:
                    out.append((math.hypot(x, z), bool(until)))
                    if until:
                        break
            ways.append(out)
            if paths is not None:
                paths.append((path, first, until))
        return ways

    def wall_poll(self, e, at, brian, walls):
        """What a room's walls do to this enemy on a walk, as `walk` takes it (`poll`): a function from a place of the walk (Brian at 0, 0, the enemy at 0, -far as it
        began) to where `off_walls` puts it, in the same axes. `at` and `brian`: where the two stood on the map as the walk began; `walls`: the room's (`World.walls`). Those
        farther off than the battle's circle is wide are left out. None for an enemy that no wall holds: MoveEnemy polls them for BODY_ON_GROUND alone"""
        if e['stored']['monsterType'] != BODY_ON_GROUND:
            return None
        (ex, ez), (dx, dz), r = at, (brian[0] - at[0], brian[1] - at[1]), F(e['stored']['radius'] * e['stored']['modelScale'])
        far, out = math.hypot(dx, dz), FARTHEST + r
        sin, cos, near = dx / far, dz / far, []
        for (ax, az), (bx, bz) in walls:
            x0, x1, z0, z1 = min(ax, bx), max(ax, bx), min(az, bz), max(az, bz)
            if x0 - out < ex < x1 + out and z0 - out < ez < z1 + out:
                near.append((F(x0 - r), F(x1 + r), F(z0 - r), F(z1 + r), ((ax, az), (bx, bz))))

        def poll(x, z):
            mx, mz = F(ex + x * cos + (z + far) * sin), F(ez - x * sin + (z + far) * cos)
            if not any(x0 <= mx <= x1 and z0 <= mz <= z1 for x0, x1, z0, z1, _ in near):
                return x, z
            px, pz = off_walls([w for *_, w in near], mx, mz, r)
            return (x, z) if (px, pz) == (mx, mz) else ((px - ex) * cos - (pz - ez) * sin, (px - ex) * sin + (pz - ez) * cos - far)
        return poll

    def walks(self, e, far, turned=None, others=(), edge=EDGE, poll=None):
        """every way of `walk` for each of the enemy's `stands` and each way it may face: `headings`, worked out at every quarter of a unit and moved to
        the distance asked for, but where it faces past him, at every tenth: an enemy that comes to the edge of its ring at a slant slides along it,
        and where it ends then changes by units with a small change of where it began; or those of `turned`, past `others` and off the walls (`poll`), in full"""
        if turned is not None:
            return self.walks_from(e, far, turned, others, True, edge, poll)
        out = []
        for parts, past in ((4, False), (10, True)):
            key = round(far * parts), parts
            if key not in e['ends']:
                at = key[0] / parts
                e['ends'][key] = self.walks_from(e, at, [yaw for yaw in self.headings(e, at) if bool(yaw) == past])
            out += [[(at + far - key[0] / parts, met) for at, met in w] for w in e['ends'][key]]
        return out

    def walks_from(self, e, far, turned, others=(), fine=False, edge=EDGE, poll=None):
        out = []
        for yaw in turned:
            if yaw or others or fine or e['aside'] or far < e['contact'] + e['bound'] + 5.0:
                out += [w for v in e['stands'] for w in self.walk(e, far, v, yaw, others, fine, None, edge, poll)]
            else:                                                                           # straight on and out of his reach: the same from anywhere
                if 'straight' not in e['ends']:
                    e['ends']['straight'] = [w for v in e['stands'] for w in self.walk(e, 1000.0, v)]
                out += [[(at + far - 1000.0, met) for at, met in w] for w in e['ends']['straight']]
        return [w for i, w in enumerate(out) if w not in out[:i]] if len(out) < 40 else out

    def starting_places(self, who, e):
        """From how far each move can begin, as intervals between the two centres: what follows from PickEnemyAIOption and SelectEnemyAction
        (docs/MONSTERS.md, "How an enemy picks its move").
        `at_once`: picked by the turn's first look at Brian: within the move's own range and beyond the next shorter one's.
        `walked`: begun after a walk toward him (`begins`, tried from every distance), in one of two ways. With the move picked already, the enemy
        looks again as each walk cycle ends, so it stops up to one cycle inside the range; after the fourth, or at the edge of its ring, it
        begins the move in any case, so a slow walker can still be beyond it. With nothing picked, because he was beyond every range by more
        than the turn's walk, it picks again after each cycle and begins what it gets, be it in range or not: from up to a turn's walk
        beyond the range."""
        order = sorted(e['moves'], key=lambda m: m['stored']['max_range'])
        arena = 2 * self.radii[e['boss_id']] if e['boss'] else 200.0                # two places in the battle's circle are no farther apart
        if e['boss']:
            # A boss begins in the middle of his circle. One with a move for every distance from there to the edge never walks, and a hit leaves
            # him where he was; so unless one of his own effect scripts pushes him, he stays, and Brian is never farther off than the edge.
            e['pushed'] = {i: p for i, p in ((i, sum(z for _, z in self.script(m['stored']['action_tag'] & 0xFF).values())) for i, m in enumerate(e['moves'])) if p}
            e['stays'] = order[-1]['within'] >= arena / 2 and not e['pushed']
            arena = arena / 2 if e['stays'] else arena
        chance = e['stored']['aiFlags'] & self.D['MONSTER_AI_RANDOM']
        for i, m in enumerate(order):
            far, near = min(m['within'], arena), e['contact'] if i == 0 or chance else max(order[i - 1]['within'], e['contact'])
            m['at_once'] = (near, far) if near < far else None
        begun = [set() for _ in e['moves']]
        for i in range(int((arena - e['contact']) / 0.1) + 1):
            for k, at, how in self.begins(who, e['contact'] + i * 0.1):
                if how == 'walk':
                    begun[k].add(round(at, 2))
        for m, v in zip(e['moves'], begun):
            m['walked'], m['ends'] = [], sorted(v)
            for at in sorted(v):
                if m['walked'] and at - m['walked'][-1][1] <= 1.0:
                    m['walked'][-1] = (m['walked'][-1][0], at)
                else:
                    m['walked'].append((at, at))

    @staticmethod
    def begun_from(m):
        """every distance a move can begin at: `at_once` and `walked` together"""
        return join(([m['at_once']] if m['at_once'] else []) + m['walked'])

    def choices(self, who, far):
        """PickEnemyAIOption at that distance: [(the move's number, 'at once' or 'walk')], more than one where it rolls for it"""
        e = self.enemies[who]
        order, out, number = sorted(e['moves'], key=lambda m: m['stored']['max_range']), [], lambda m: e['moves'].index(m)
        for i, m in enumerate(order):
            if far < m['within']:
                out = [(number(m), 'at once')]
                break
            if far < m['within'] + e['bound']:
                if i == len(order) - 1:
                    out = [(number(m), 'walk')]
                    break
                if far < order[i + 1]['within']:
                    out = [(number(m), 'walk'), (number(order[i + 1]), 'at once')]
                    break
        if e['stored']['aiFlags'] & self.D['MONSTER_AI_RANDOM']:
            out = [(i, out[0][1] if out else 'at once') for i in range(len(order))]
        return out

    def begins(self, who, far, turned=None, others=(), none=False, edge=EDGE, poll=None):
        """What an enemy that starts its turn `far` units from a Brian who stands still can begin, and from where: [(the move's number, the
        distance, 'at once' or 'walk')], more than one where a roll, the moment its walk begins or the way it faces (`headings`, or those of
        `turned`) decides; empty when its turn ends without a move. EnemyIdle and SelectEnemyAction, walk cycle by walk cycle. `others`, `edge` and
        `poll`: as `walk` has them, with `turned`. With `none`, a walk that ends the turn without a move is in the list too, as (None, the distance, 'walk')"""
        e, out = self.enemies[who], []
        for k, how in self.choices(who, far) or [(None, 'walk')]:
            if how != 'walk':
                out.append((k, far, how))
                continue
            for ends in self.walks(e, far, turned, others, edge, poll):
                for i, (at, met) in enumerate(ends):
                    last = met or i == 3                                            # the edge of its ring, or four cycles
                    if k is None:
                        near, beyond = self.choices(who, at - TIE), self.choices(who, at + TIE)
                        got, sure = [j for j, _ in near + beyond], bool(near and beyond)
                    else:
                        got, sure = [k] if at < e['moves'][k]['within'] + TIE or last else [], at < e['moves'][k]['within'] - TIE
                    for j in got or ([None] if none and last else []):
                        if (j, at, how) not in out:
                            out.append((j, at, how))
                    if sure or last:
                        break
        return out

    def read_fights(self):
        """What each room's random fights bring: its zones, its spots, and the packs its zones name (CreateEncounter). For each enemy, `places`: where the packs
        have it, from the fight's middle with Brian straight ahead; `met`: how often a fight puts it so far from him, {its distance from him: weight}, with
        Brian at every point of the zones alike (RollRandomEncounter: one of the first six spots 50 to 90 units off, and the first zone that holds him)"""
        self.fights = collections.OrderedDict()
        for (m, s), r in self.W.rooms.items():
            if not r['monsters']:
                continue
            h, sec, _ = self.W.R.maps[m]
            zl = self.rec('EncounterZoneList', h['encounters'] + s * self.L['EncounterZoneList'].size, sec)
            es, size = self.rec('EncounterSet', h['encounterSets'] + s * self.L['EncounterSet'].size, sec), self.L['EncounterZone'].size
            spots = [(c['x'], c['z']) for c in self.recs('EncounterCircle', es['circles'], es['circle_count'], sec)]
            zones, packs = [], collections.OrderedDict()
            for i in range(zl['count']):
                x, z, w, d, n, *p = struct.unpack_from('>4h8H', self.b.elf.bytes_at(zl['zones'] + i * size, size, section=sec))
                if any(world.zone_meets_spot(x, z, w, d, cx, cz) for cx, cz in spots):
                    zones.append(dict(box=[x, z, w, d], packs=p[:n]))
            first, apart_by_zone = struct.unpack('>I', self.b.elf.bytes_at(es['position_lists'], 4, section=sec))[0], self.from_him(spots, zones)
            for j in sorted({j for z in zones for j in z['packs']}):
                p = self.rec('EncounterPack', es['pack_list'] + j * self.L['EncounterPack'].size, sec)
                packs[j] = [['%d.%d' % (r['area'], e['enemy_type']), e['base_count'], e['base_count'] + e['count_variance']]
                            for e in self.recs('EnemySpawnData', p['spawn_data'], p['num_enemy_types'], sec)]
                at = [struct.unpack('>3f', self.b.elf.bytes_at(first + 12 * (p['position_index'] + n), 12, section=sec))
                      for n in range(sum(x[2] for x in packs[j]))]
                apart, counts = collections.Counter(), list(itertools.product(*(range(a, b + 1) for _, a, b in packs[j])))
                for zone, v in zip(zones, apart_by_zone):                           # (a zone's list can name a pack twice)
                    for far, n in v.items():
                        apart[far] += n * zone['packs'].count(j) / len(zone['packs'])
                for c in counts:                                                    # each number of each kind as likely as the next
                    free = iter(at)                                                 # the kinds take the pack's places one after another
                    for (who, *_), n in zip(packs[j], c):
                        for x, z, _ in itertools.islice(free, n):
                            self.enemies[who]['places'].add((x, z))
                            for far, often in apart.items():
                                self.enemies[who]['met'][math.hypot(x, far - z)] += often / len(counts)
            self.fights[(m, s)] = dict(set=r['area'], zones=zones, spots=len(spots), packs=packs)
        for e in self.enemies.values():                                             # (to the side, how far from Brian at the least and at the most)
            e['sides'] = [(x, math.hypot(x, 50 - z), math.hypot(x, 90 - z)) for x, z in sorted(e['places']) if x]

    @staticmethod
    def from_him(spots, zones, step=4):
        """for each zone, how far from Brian the middle of a fight can be as he stands at its points: {units: how often}. The points are `step` units apart, each
        row shifted against the last so that they do not line up with the spots"""
        near, out, place = collections.defaultdict(list), [collections.Counter() for _ in zones], lambda i, j: ((i + j * 0.618034 % 1.0) * step, j * step)
        for cx, cz in spots:
            for j in range(math.ceil((cz - 90) / step), int((cz + 90) // step) + 1):
                for i in range(int((cx - 90) // step) - 1, int((cx + 90) // step) + 1):
                    x, z = place(i, j)
                    if 2500 <= (cx - x) ** 2 + (cz - z) ** 2 <= 8100 and len(near[i, j]) < 6:
                        near[i, j].append(round(4 * math.hypot(cx - x, cz - z)) / 4)
        for at, v in near.items():
            px, pz = place(*at)
            k = next((k for k, (x, z, w, d) in enumerate(z['box'] for z in zones) if x <= px <= x + w and z <= pz <= z + d), None)
            if k is not None:
                for far in v:
                    out[k][far] += 1 / len(v)
        return out

    def read_casters(self):
        """the items that cast each spell"""
        for it in self.W.items:
            if it['effect'] and 'spell' in it['effect']:
                self.spells[tuple(it['effect']['spell'])]['items'].append(it['id'])

    # -- what the settings do together -----------------------------------------------------------------------------------------
    def delivery(self, s):
        """how a spell gets to its target, from its record's kinds: one word for each combination the records use (docs/SPELLS.md)"""
        d = s['stored']
        if d['target_type'] == 2:
            return 'self'
        if d['touchMode'] == 1:
            return 'strikes all' if d['flags'] & self.D['SPELL_PIERCES'] and d['lifetime'] > 1 and s['school'] < 4 else 'strikes'
        if d['projectile_type'] == 0:
            return ('flies', 'lobbed', 'rolls')[d['groundMode']]
        return 'clings' if d['projectile_type'] == 2 else 'rains' if d['groundMode'] == 1 else 'stands'

    def script(self, n):
        """when boss effect script n pushes the boss, and how hard: {frame after the one his move is begun in: (aside, forward)}, forward towards
        Brian (UpdateBossEffectScript: one entry a frame, once its time has come; an entry with flag 8 is a push)"""
        at, out, i = struct.unpack('>I', self.b.elf.bytes_at(self.b.addr('gBossEffectScripts') + 4 * n, 4))[0] if n < 20 else 0, {}, 0
        while at:
            x = self.rec('BossFxEntry', at)
            i = max(i, x['frame'])
            if x['flags'] & 8:
                out[i] = -x['x'], x['z']
            at, i = 0 if x['flags'] & 1 else at + self.L['BossFxEntry'].size, i + 1
        return out

    def act(self, e, m, R=float):
        """How a move carries the enemy that makes it: (its step (aside, forward) in each frame after the one it is begun in, or None where the game does not
        move it (MoveEnemy), up to the last in which a shot leaves or the swing can hit; which of them is the first to be counted from where the root stood as the move began, or None;
        in which of them the move is over, infinite if it is not by then). `R`: how each sum is rounded (`Animation.at`).
        EnemyCastAttack and EnemyMeleeAttack run frame by frame, and with them the animation (SetAnimation, AdvanceAnimation) and its root
        (ApplyRootMotion): the root carries the enemy in the wind-up if move_flags has 0x2, after it if it has 0x2 or 0x8, and always once the move
        is over and the enemy stands again (EnemyIdle). **The animation can be over before the move is.** The next one then runs, the standing one
        as a rule, and carries the enemy on. A boss is also pushed by his effect script."""
        if R in m.setdefault('acts', {}):
            return m['acts'][R]
        o, a, k, spell = m['stored'], e['anims'], e['stored']['modelScale'], m['spell'] is not None
        pushes = self.script(o['action_tag'] & 0xFF) if e['boss'] else {}
        wind, after = o['move_flags'] & 2, o['move_flags'] & 0xA
        anim, then, frame, looped, changed, root, push = o['anim'], max(o['next_anim'], 0), 0, False, False, (0.0, 0.0), pushes.get(0, (0.0, 0.0))
        steps, first, over, phase, timer = [], None, math.inf, 0, m['windup']
        for i in range(m['windup'] + (shots(self.spells[m['spell']]['stored'])[-1] if spell else o['hold'])):
            frame += 1                                                                      # AdvanceAnimation, as the frame before was drawn
            looped = changed = False
            if frame >= a.length(anim):
                looped, changed = anim == then, anim != then
                anim, frame = then, frame - a.length(anim) if looped else 0
            if (wind, after, after, True)[phase]:                                           # MoveEnemy by GetRootMotionOffset's step
                at, whole = a.at(anim, frame, R), a.root(anim)[1][-1][1] if looped else (0.0, 0.0, 0.0)
                x, z = R(at[0] * k), R(at[2] * k)
                step = (0.0, 0.0) if changed else (R(R(R(at[0] + whole[0]) * k) - root[0]), R(R(R(at[2] + whole[2]) * k) - root[1]))
                first, root = (i if not changed else -1) if first is None else first, (x, z)
                steps.append((step[0] + push[0], step[1] + push[1]))
                push = push[0] * 0.9, push[1] * 0.9
            else:
                steps.append(None)
            timer -= 1
            if timer == 0 and phase == 0:
                phase, timer = (1, o['hold']) if not spell else (2, o['hold'] or 15) if o['next_anim'] != -1 else (1, a.length(o['anim']) - o['cast_delay'])
                timer = timer if timer > 0 else 15
            elif timer == 0 and phase == 2:
                phase, timer = 1, a.length(o['recover_anim'])
                anim, then, frame, looped, changed = o['recover_anim'], 0, 0, False, True
            elif timer == 0 and phase == 1:
                phase, push, over = 3, (0.0, 0.0) if spell else push, i + 1
            push = pushes.get(i + 1, push)
        m['acts'][R] = steps, first if first != -1 else None, over
        return m['acts'][R]

    def path(self, e, m, far, root=(0.0, 0.0)):
        """Where the enemy is in each frame of its move, begun at 0, 0 and facing a Brian who stands at 0, `far`: [(x, z)], the first for the frame after it
        is begun in. `root`: where the animation before it had the root as the move began (`roots`). As it moves it is kept off Brian (PushEnemyOut); the
        tables leave out whatever else could stand in its way, which `path_in_fight` has"""
        (steps, first, _), x, z, out = self.act(e, m), 0.0, 0.0, []
        for i, step in enumerate(steps):
            if step is None:
                out.append((x, z))
                continue
            dx, dz = (step[0] - root[0], step[1] - root[1]) if i == first else step
            x, z = x + dx, z + dz
            near = math.hypot(x, far - z)
            if 0.0 < near < e['contact']:
                x, z = x * e['contact'] / near, far - (far - z) * e['contact'] / near
            out.append((x, z))
        return out

    def path_in_fight(self, e, m, at, brian, root, others=(), walls=()):
        """The same for a move in a fight, on the map: begun at `at`, facing a Brian who stands at `brian`, with the root at `root`. `others`: what else PushEnemyOut keeps the
        enemy off, each (x, z, its radius): the other enemies in the order they are drawn, then the props; or a function that gives them for frame 1 and on. `walls`: the
        room's, each as its two ends (`World.walls`); they hold an enemy on the ground until its move is over (MoveEnemy, PollWorldCollision). The battle's own circle is left out:
        it is 100 units about the fight's middle, and an enemy's place in its pack, its ring and its move come to 86 together at the most.
        **Every sum is the game's own,** in single precision and in its order, since which of two enemies pushes a third can hang on the last bit. A frame deals with the first body
        the enemy touches, and puts it at the two radii from that one, the limit itself. If it then takes no step, the rounding of the same sums decides in the next frame whether it
        still touches it, and while it does the other is not asked: between two that both reach it, it stays where the first has put it, or goes to where the second does. So the
        tool starts from where the move began and needs nothing of where the enemy went. A boss's push is the exception: its sums are not followed to the last bit"""
        (steps, first, over), (x, z), out = self.act(e, m, F), at, []
        yaw, mine, him = atan2(F(brian[0] - x), F(brian[1] - z)), F(e['stored']['radius'] * e['stored']['modelScale']), (*brian, self.actor('brian').r)
        sin, cos = sinf(yaw), cosf(yaw)
        for i, step in enumerate(steps):
            if step is None:
                out.append((x, z))
                continue
            mx, mz = (F(step[0] - root[0]), F(step[1] - root[1])) if i == first else step
            dx, dz = F(F(mz * sin) + F(mx * cos)), F(F(mz * cos) - F(mx * sin))             # rotateCoordinatesByAngle
            px, pz = F(dx + x), F(dz + z)
            for ox, oz, r in (him, *(others(i + 1) if callable(others) else others)):
                ux, uz, r = F(px - ox), F(pz - oz), F(mine + F(r))
                if abs(ux) < r and abs(uz) < r:
                    d = F(math.sqrt(F(F(ux * ux) + F(uz * uz))))
                    if 0.0 < d < r:
                        f = F(r / d)
                        dx, dz = F(F(ox + F(ux * f)) - x), F(F(oz + F(uz * f)) - z)
                        break
            x, z = F(x + dx), F(z + dz)
            if i < over and e['stored']['monsterType'] == BODY_ON_GROUND:
                x, z = off_walls(walls, x, z, mine)
            out.append((x, z))
        return out

    def roots(self, e, how):
        """The places the root can be at as a move begins, which is what its first step is counted from (ApplyRootMotion). Begun at once (`how` 'at once'),
        a move follows the standing animation, wherever that is at the moment: the places it goes through, a tenth of a unit apart forward and half a
        unit aside, and the farthest to each side. After a walk ('walk') it follows the walking animation at the end of a cycle, one place; a boss's
        walk does not move by its animation, so for him it is the standing animation's still."""
        if 'roots' not in e:
            a, k = e['anims'], e['stored']['modelScale']
            every, per = [(a.at(0, f)[0] * k, a.at(0, f)[2] * k) for f in range(a.length(0))], a.length(1) // 10 * 10
            stands = [every[0]] + [pick(every, key=lambda v: v[j]) for j in (0, 1) for pick in (min, max)]
            for v in every:
                if all(abs(v[0] - w[0]) > 0.5 or abs(v[1] - w[1]) > 0.1 for w in stands):
                    stands.append(v)
            ends = [(a.at(1, per * i % a.length(1))[0] * k, a.at(1, per * i % a.length(1))[2] * k) for i in range(1, 5)]
            unique = lambda v: [w for i, w in enumerate(v) if all(math.dist(w, u) > 0.01 for u in v[:i])]
            e['roots'] = {'at once': unique(stands), 'walk': unique(stands if e['boss'] else ends)}
        return e['roots'][how]

    def lands(self, who, m, k, aside, ahead):
        """Does shot k of an enemy's spell touch a Brian who stands still `ahead` units in front of it and `aside` units to the side of the line it
        faces along? From a table filled as it is asked: one flight every STEP, and where two neighbours differ, the limit between them to a
        hundredth of a unit"""
        d = self.spells[m['spell']]['stored']
        cells, limits = self.table.setdefault((who, m['spell'], k, round(aside, 2)), ({}, {}))
        me = self.actor(who, round(aside, 2), 0.0)
        touches = lambda x: self.flight.fly(d, k, me, self.actor('brian', 0.0, x))[0] is not None
        i = math.floor(ahead / STEP)
        for j in (i, i + 1):
            if j not in cells:
                cells[j] = touches(j * STEP)
        if cells[i] == cells[i + 1]:
            return cells[i]
        if i not in limits:
            a, b = i * STEP, (i + 1) * STEP
            while b - a > 0.01:
                c = (a + b) / 2
                a, b = (c, b) if touches(c) == cells[i] else (a, c)
            limits[i] = (a + b) / 2
        return cells[i] if ahead < limits[i] else cells[i + 1]

    def rock(self, who, m):
        """how near to him a shot that starts at a random place (originType 7) must come down to touch a Brian who stands still: it falls straight down"""
        d, me, a, b = self.spells[m['spell']]['stored'], self.actor(who), 0.0, 60.0
        while b - a > 0.001:
            c = (a + b) / 2
            a, b = (c, b) if self.flight.fly(d, 0, me, self.actor('brian', 0.0, 20.0 + c), rnd=(0, 8))[0] is not None else (a, c)
        return a

    def chance(self, who, m, far, root=(0.0, 0.0)):
        """A move begun with a Brian who stands still `far` units off and the root at `root`: the chance that it touches him. 1 or 0, but for a spell whose
        shots start at random places (SpellOrigin 7: one of 16 directions, 20 to 39 units off), each shot from where the enemy is as it leaves"""
        e, o = self.enemies[who], m['stored']
        at, begin = self.path(e, m, far, root), m['windup']
        if m['spell'] is None:
            edge, near = o['hit_range'] * e['stored']['modelScale'], self.actor('brian').r
            return float(any(math.hypot(x, far - z) - near < edge for x, z in at[begin:]))
        d, none = self.spells[m['spell']]['stored'], 1.0
        for k, f in enumerate(shots(d)):
            x, z = at[begin + f - 1]
            if d['originType'] != 7:
                if self.lands(who, m, k, x, far - z):
                    return 1.0
                continue
            if 'rock' not in m:
                m['rock'] = self.rock(who, m)
            spots = [(n + 20.0, a * math.pi / 8 - math.pi) for n in range(20) for a in range(16)]
            none *= 1.0 - sum(math.hypot(x + r * math.sin(a), z + r * math.cos(a) - far) < m['rock'] for r, a in spots) / len(spots)
        return 1.0 - none if none < 1.0 else 0.0

    def one(self, d, k, caster, target, f0, boosted=False):
        """shot k of a cast, which starts in frame f0 of it: (the frame of the cast it touches in, or None; its smallest gap). Of a spell that starts at
        random places, (the first frame it can touch in, the share of the places from which it does)"""
        if d['originType'] == 7:
            places = [self.flight.fly(d, k, caster, target, boosted, (n, a))[0] for n in range(20) for a in range(16)]
            hit = [f for f in places if f is not None]
            return (f0 + min(hit) if hit else None), len(hit) / len(places)
        f, _, gap = self.flight.fly(d, k, caster, target, boosted)
        return None if f is None else f0 + f, gap

    def stretches(self, who, m, how, where):
        """A move begun in one way ('at once' or 'walk') from every distance of `where` (intervals), with the root at each of the places it can then be
        at (`roots`): [(from, to, 2 if it touches a Brian who stands still whatever the moment, 1 if at some moments only or by chance, 0 if it
        cannot)], each limit to a fiftieth of a unit. A stretch narrower than a quarter of a unit is not looked for"""
        e = self.enemies[who]

        def state(far):
            v = [self.chance(who, m, far, r) for r in self.roots(e, how)]
            return 2 if min(v) == 1.0 else 1 if max(v) > 0.0 else 0
        return [v for lo, hi in where for v in stretches(state, lo, hi, STEP / 2, 0.02)]

    def judge_moves(self):
        """Each move tried from every distance it can begin at (`starting_places`), with a Brian who stands still.
        `once`, `after`: the `stretches` of the distances it is picked from at once, and of those a walk can leave the enemy at.
        `touches`: from where it can touch him; `at_times`: those of them from where it does at some moments only, for where the standing animation then
        has the enemy, or by chance, for shots that fall at random places.
        `outcome`: of the distances it is picked from at once, it reaches him from all whatever the moment ('reaches'), from all but not always
        ('at times'), from some ('part') or from none ('never'); 'sure' for a spell without a test of distance, 'self' for one on the enemy.
        `after_walk`: the same for where a walk leaves it. `share`: how much of the distances it is picked from at once it can touch from; `short`: how many units of them
        it cannot. `misses_by`: how far from touching its nearest shot stays at the most, over the distances it is picked from at once and cannot touch from.
        `class`: 'any distance' (the move makes no test of distance), 'mismatch' (within its own range it can be picked from where it cannot
        reach him), 'conditional' (it depends on where a walk leaves the enemy, on the moment, or on chance), 'reaches' (from wherever it
        can begin)."""
        said = lambda v: None if not v else ('never' if not any(v) else 'part') if 0 in v else 'at times' if 1 in v else 'reaches'
        for who, e in self.enemies.items():
            for m in e['moves']:
                d = m['spell'] and self.spells[m['spell']]['stored']
                m.update(touches=None, at_times=None, share=None, short=None, misses_by=None, after_walk=None, once=[], after=[])
                if d and (d['target_type'] == 2 or d['touchMode'] == 1):
                    m['outcome'], m['class'] = 'self' if d['target_type'] == 2 else 'sure', 'any distance'
                    continue
                m['once'] = self.stretches(who, m, 'at once', [m['at_once']] if m['at_once'] else [])
                m['after'] = self.stretches(who, m, 'walk', m['walked'])
                every = m['once'] + m['after']
                m['touches'] = tenths(join([v[:2] for v in every if v[2]]))
                m['at_times'] = tenths(join([v[:2] for v in every if v[2] == 1] + [
                    (max(a, c), min(b, f)) for a, b, i in m['once'] for c, f, j in m['after'] if bool(i) != bool(j) and max(a, c) < min(b, f)]))
                long = sum(b - a for a, b, _ in m['once'])
                m['short'] = sum(b - a for a, b, i in m['once'] if not i)
                m['share'] = 1.0 - m['short'] / long if m['at_once'] else None
                m['outcome'] = said([i for a, b, i in m['once'] if b - a > SHORT or not a < b])
                m['after_walk'] = said([i for a, b, i in m['after'] if any(a - 0.02 <= x <= b + 0.02 for x in m['ends']) and (b - a > SHORT or not a < b)])
                missed = [x for a, b, i in m['once'] if not i for x in [a + 0.01, b - 0.01] + [j / 2 for j in range(math.ceil(a * 2), int(b * 2) + 1)]]
                if missed and m['short'] > SHORT and d and d['originType'] != 7:
                    by = []
                    for far in missed:
                        at = self.path(e, m, far, self.roots(e, 'at once')[0])
                        by.append(min(self.one(d, k, self.actor(who, *at[m['windup'] + f - 1]), self.actor('brian', 0.0, far), f)[1] for k, f in enumerate(shots(d))))
                    m['misses_by'] = max(by)
                m['class'] = ('mismatch' if m['outcome'] in ('part', 'never') else 'reaches' if m['outcome'] in (None, 'reaches') and
                              m['after_walk'] in (None, 'reaches') else 'conditional')

    def judge_turns(self):
        """Each monster's whole turn, for every distance it can start at with Brian standing still (`begins`). `misses`: the distances from which
        nothing it can begin can touch him; `idle`: those from which it ends its turn without a move; `starts`: how far from him a fight puts it
        (CreateEncounter: Brian 50 to 90 units from the fight's middle, the enemies at the pack's offsets from it, turned toward him);
        `itself`: the part of `misses` where all it can begin are spells on itself; `first`: in what share of its first turns it starts in `misses` or
        `idle`, each distance counted as often as fights bring it (`met`)."""
        for who, e in self.enemies.items():
            def touches(far):
                b = [(e['moves'][k], at, how) for k, at, how in self.begins(who, far)]
                if any(m['outcome'] == 'sure' or any(lo - 0.02 <= at <= hi + 0.02 for lo, hi, i in m['once' if how == 'at once' else 'after'] if i) for m, at, how in b):
                    return 'him'
                return None if not b else 'itself' if all(m['outcome'] == 'self' for m, _, _ in b) else 'nobody'
            row = stretches(touches, e['contact'], FARTHEST, STEP, 0.1)
            e['misses'], e['itself'], e['idle'] = ([(round(lo, 1), round(hi, 1)) for lo, hi in join([v[:2] for v in row if v[2] in which]) if hi - lo >= 1.0]
                                                   for which in (('itself', 'nobody'), ('itself',), (None,)))
            far = [math.hypot(x, d - z) for x, z in sorted(e['places']) for d in range(50, 91)]
            e['starts'] = [round(min(far), 1), round(max(far), 1)] if far else None
            e['first'] = round(sum(n for v, n in e['met'].items() if any(lo <= v < hi for lo, hi in e['misses'] + e['idle'])) / sum(e['met'].values()), 4) if far else None

    def judge_spells(self):
        """Brian's spells, each cast at the reference enemy standing still: the distances from which it touches, the frames it takes"""
        self.reference_kind, ref = REFERENCE, '%d.%d' % REFERENCE
        target = self.actor(ref)
        self.reference = dict(id=ref, radius=target.r, height=target.h)
        me = self.actor('brian')
        for s in self.spells.values():
            d, s['delivery'] = s['stored'], self.delivery(s)
            if s['school'] == 4 or d['target_type'] == 2 or d['touchMode'] == 1:
                continue
            for key, boosted in (('reach', False), ('reach_boosted', True)):
                first = {}

                def touches(far):
                    hit = [x for x, _ in (self.one(d, k, me, target.at(0.0, far), f0, boosted) for k, f0 in enumerate(shots(d, boosted))
                                          if k == 0 or d['originType'] != 7) if x is not None]
                    first[far] = min(hit, default=None)
                    return bool(hit)
                s[key] = tenths([v[:2] for v in stretches(touches, me.r + target.r, FARTHEST, STEP, 0.02) if v[2]])
                if not boosted:
                    s['frames'] = [x for x in first.values() if x is not None]

    def never_touched(self):
        """{a spell of Brian's: the enemies it touches from no distance}: their height above the ground, or their shape, keeps it off them"""
        out, me = collections.OrderedDict(), self.actor('brian')
        for k, s in self.spells.items():
            d = s['stored']
            if 'reach' not in s or d['originType'] == 7:
                continue
            for who in self.enemies:
                t = self.actor(who)
                if not any(self.flight.fly(d, n, me, t.at(0.0, me.r + t.r + i * 1.5))[0] is not None
                           for i in range(1, int((FARTHEST - me.r - t.r) / 1.5)) for n in range(len(shots(d)))):
                    out.setdefault(k, []).append(who)
        return out

    # -- words ------------------------------------------------------------------------------------------------------------------
    def spell_name(self, k, both=True):
        """a spell as the pages name it: its own Japanese name and the English one; a bosses' spell, which has none, by our label"""
        i = '%d.%d' % k
        ja, en = self.spells[k]['name'], self.W.english('spell', i)
        if ja is None:
            return '[%s]' % (self.W.name('spell', i, 'editorial') or '?')
        return '%s / %s' % (ja, en or '?') if both else en or ja

    def enemy_name(self, who, both=True):
        kind, i = ('boss', who[5:]) if who.startswith('boss.') else ('monster', who)
        en = self.W.english(kind, i)
        return '%s / %s' % (self.enemies[who]['name'], en or '?') if both else en or self.enemies[who]['name']

    def effect_words(self, s):
        """what a touch that takes effect does (gSpellEffectHandlers, gApplyStatusHandlers)"""
        d = s['stored']
        out = [EFFECTS[d['spell_type']]] if EFFECTS[d['spell_type']] else []
        out += [STATUSES[i][v] for i, v in enumerate(d['effects']) if v]
        return ', '.join(out) or 'nothing'

    def travel_words(self, s):
        d, w = s['stored'], s['delivery']
        if w in ('self', 'strikes', 'strikes all', 'clings', 'rains', 'stands'):
            return w
        turn = ('straight', 'turning slightly', 'turning', 'turning hard', 'turning hard')[d['homing']] if w == 'flies' else ''
        return '%s%s%s' % (w, ', ' + turn if turn else '', ', touches only once landed' if d['touchMode'] == 2 else '')

    @staticmethod
    def from_words(touches, at_times, random=False):
        """from where a move can touch him, and from which of those distances only at times"""
        return span_words(touches) + (', by chance' if random else ', only at times from %s' % span_words(at_times) if at_times else '')

    def move_words(self, who, m):
        return 'a melee hit' if m['spell'] is None else self.spell_name(m['spell'], False)

    def tables(self):
        """{name: lines} of every table the pages show"""
        T = collections.OrderedDict()
        self.spell_tables(T)
        self.enemy_tables(T)
        return T

    def spell_tables(self, T):
        W, arrow = self.W, '↑←↓→'               # SPELL_DIR_: C up, left, down, right
        # Brian's spells
        for g in range(4):
            t = head('Spell', 'Name', 'Buttons', 'Spirits', 'MP', 'Used in', 'What it does', 'Power', 'Hit rate', 'How it gets there')
            for (school, i), s in self.spells.items():
                if school != g:
                    continue
                d = s['stored']
                use = [w for w, k in (('battle', 'SPELL_IN_BATTLE'), ('field', 'SPELL_IN_FIELD')) if d['flags'] & self.D[k]]
                strong = '%d%%' % d['power'] if d['spell_type'] == 1 else ''
                if d['spell_type'] in (0, 9):
                    strong = '%d (%d, %d)' % (d['power'], power(d['power'], d['minSpirits']), power(d['power'], 50))
                t.append(row('%d.%d' % (g, i), self.spell_name((g, i)), ''.join(arrow[x] for x in d['path'][:d['presses']]), d['minSpirits'],
                             self.costs[d['presses'] - 1], ', '.join(use), self.effect_words(s), strong, '%d%%' % d['hit_rate'], self.travel_words(s)))
            T[ELEMENTS[g]] = t
        # the bosses' spells
        t = head('Spell', 'Label', 'Cast by', 'What it does', 'Power', 'Hit rate', 'How it gets there', 'Shots', 'Lives')
        for (g, i), s in self.spells.items():
            if g == 4:
                d, by = s['stored'], s['by'][0]
                t.append(row('4.%d' % i, self.spell_name((g, i)), ', '.join(self.enemy_name(x, False) for x in s['by']), self.effect_words(s),
                             '%d (%d)' % (d['power'], power(d['power'], self.enemies[by]['stored']['atk'])), '%d%%' % d['hit_rate'], self.travel_words(s), d['shots'],
                             d['lifetime']))
        T['bosses spells'] = t
        # the flights of Brian's spells
        t = head('Spell', 'Name', 'Shots', 'Waits', 'Lives', 'Touches from', 'With all elements at 50', 'After frames')
        for k, s in self.spells.items():
            if 'reach' in s:
                d = s['stored']
                t.append(row('%d.%d' % k, self.spell_name(k, False), d['shots'], d['delay'], d['lifetime'], span_words(s['reach'], FARTHEST),
                             span_words(s['reach_boosted'], FARTHEST),
                             '%d to %d' % (min(s['frames']), max(s['frames'])) if s['frames'] else ''))
        T['flights'] = t
        t = head('Spell', 'Name', 'Enemies it touches from no distance')
        for k, v in self.never_touched().items():
            t.append(row('%d.%d' % k, self.spell_name(k, False), ', '.join(self.enemy_name(w, False) for w in v)))
        T['out of reach'] = t
        # who casts what
        t = head('Spell', 'Name', 'Enemies that cast it', 'Items')
        for k, s in self.spells.items():
            if k[0] < 4 and (s['by'] or s['items']):
                by = ', '.join(self.enemy_name(x, False) + (' (%d moves)' % n if n > 1 else '') for x, n in collections.Counter(s['by']).items())
                t.append(row('%d.%d' % k, self.spell_name(k, False), by, ', '.join('%d, %s' % (i, W.item_name(i)) for i in s['items'])))
        T['casters'] = t
        # the items that cast a spell
        t = head('Item', 'Name', 'Casts', 'What it does', 'How it gets there', 'Against a boss')
        for it in W.items:
            if it['effect'] and 'spell' in it['effect']:
                k = tuple(it['effect']['spell'])
                s = self.spells[k]
                t.append(row(it['id'], '%s / %s' % (it['name'], W.item_name(it['id'])), '%d.%d, %s' % (*k, self.spell_name(k, False)),
                             self.effect_words(s), self.travel_words(s), 'not usable' if it['not_boss'] else 'usable'))
        T['items'] = t
        T['spell settings'] = self.settings_table('SpellDef', [s['stored'] for s in self.spells.values()])

    def enemy_tables(self, T):
        W = self.W
        # the monsters, set by set, and their moves
        for n in range(6):
            mine = [(k, e) for k, e in self.enemies.items() if k.startswith('%d.' % n)]
            T['monsters %d' % n], T['moves %d' % n] = self.enemy_table(mine), self.move_table(mine)
        bosses = [(k, e) for k, e in self.enemies.items() if e['boss']]
        T['bosses'], T['moves bosses'] = self.enemy_table(bosses), self.move_table(bosses)
        # the rooms' fights
        t = head('Room', 'Where', 'Set', 'What a fight there can bring')
        for k, f in self.fights.items():
            packs = collections.OrderedDict()
            for j, p in f['packs'].items():
                packs[' and '.join('%s %s' % (a if a == b else '%d to %d' % (a, b), self.enemy_name(w, False)) for w, a, b in p)] = True
            t.append(row(rid(*k), W.where(*k), f['set'], '; '.join(packs)))
        T['fights'] = t
        # how far the enemies' choices and their moves agree
        every = [(who, m) for who, e in self.enemies.items() for m in e['moves']]
        n = collections.Counter(m['class'] for _, m in every)
        t = head('Class', 'Moves', 'What it means')
        t += [row('reaches', n['reaches'], 'from every distance it can begin at, it touches a Brian who stands still'),
              row('depends on where or when it begins', n['conditional'], 'it can touch him from wherever it is picked at once, but a walk can leave the '
                  'enemy where it cannot, or the moment decides, or its shots fall at random places'),
              row('its range and its reach differ', n['mismatch'],
                  'within its own range, it can be picked from a distance at which it cannot touch him'),
              row('distance does not matter', n['any distance'], '%d spells that touch from any distance, and %d on the enemy itself' % tuple(
                  sum(m['outcome'] == o for _, m in every) for o in ('sure', 'self')))]
        T['outcomes'] = t
        t = head('Enemy', 'Move', 'Picked at once from', 'Can touch him from', 'That is', 'Cannot from, units in all', 'There it passes him by, at the most')
        for who, m in every:
            if m['class'] == 'mismatch':
                lo, hi = m['at_once']
                random = m['spell'] and self.spells[m['spell']]['stored']['originType'] == 7
                can, times = (tenths([(max(a, lo), min(b, hi)) for a, b in join([v[:2] for v in m['once'] if v[2] in which])]) for which in ((1, 2), (1,)))
                t.append(row(self.enemy_name(who, False), self.move_words(who, m), '%s to %s' % (num(lo), num(hi)), self.from_words(can, times, random),
                             '%d%%' % round(100 * m['share']), num(m['short']), '' if m['misses_by'] is None else 'under 0.1' if m['misses_by'] < 0.05 else num(m['misses_by'])))
        T['short of him'] = t
        t = head('Enemy', 'A fight puts it at', 'Nothing it begins can touch him from', 'Of that, all it can begin is a spell on itself from',
                 'It ends its turn without a move from', 'Share of its first turns')
        for who, e in sorted(self.enemies.items(), key=lambda x: -(x[1]['first'] or 0)):
            if e['first']:
                t.append(row('%s, %s' % (who, self.enemy_name(who, False)), '%s to %s' % tuple(map(num, e['starts'])),
                             *(span_words(v) if v else '' for v in (e['misses'], e['itself'])), 'beyond %s' % num(e['idle'][0][0]) if e['idle'] else '',
                             '%d%%' % round(100 * e['first']) if e['first'] >= 0.005 else 'under 1%'))
        T['first turns'] = t
        T['monster settings'] = self.settings_table('MonsterBaseData', [e['stored'] for e in self.enemies.values()])
        T['move settings'] = self.settings_table('EnemyAIOption', [m['stored'] for _, m in every])

    def settings_table(self, typ, records):
        """every field of a record type, with the values it takes"""
        t = head('Field', 'Different values', 'Which, and in how many records')
        for name in (m.name for m in self.L[typ].members if m.name in records[0] and m.name != 'aiOptions'):
            v = [r[name] for r in records]
            if isinstance(v[0], list):
                t.append(row('`%s`' % name, len({str(x) for x in v}), 'all 0 in %d, not in %d' % (sum(not any(x) for x in v), sum(map(any, v)))))
            else:
                n = collections.Counter(v)
                each = ', '.join('%g: %d' % x for x in sorted(n.items())) if len(n) <= 12 else '%g to %g' % (min(v), max(v))
                t.append(row('`%s`' % name, len(n), each))
        return t

    def enemy_table(self, mine):
        W, t = self.W, head('Number', 'Name', 'HP', 'Attack', 'Agility', 'Defence', 'Element', 'Radius, height', 'Experience', 'Drops', 'Walks',
                            'Rooms')
        for k, e in mine:
            s, a = e['stored'], self.actor(k)
            size = '%s, %s%s' % (num(a.r), num(a.h), ' (flies)' if s['monsterType'] == BODY_FLYING else '')
            drops = W.item_name(s['itemDrop']) if s['itemDrop'] < len(W.items) else 'nothing'
            t.append(row(k[5:] if e['boss'] else k, self.enemy_name(k) + self.W.others(*(('boss', k[5:]) if e['boss'] else ('monster', k)), sources=('quest64',)), s['maxHP'], s['atk'], s['agi'], s['def'],
                         (ELEMENTS + ('none',))[s['element']], size, s['expValue'], drops, num(min(e['bound'], 4 * e['cycle'])),
                         ', '.join(rid(*x) for x in e['rooms'])))
        return t

    def move_table(self, mine):
        t = head('Enemy', 'Move', 'Picked at once from', 'Begun after a walk from', 'Wind-up', 'Power', 'Touches a Brian who stands still from')
        two = lambda v: span_words(v) if v else ''
        for k, e in mine:
            for m in e['moves']:
                d, atk = m['spell'] and self.spells[m['spell']]['stored'], e['stored']['atk']
                strong = atk if d is None else power(d['power'], atk) if d['spell_type'] in (0, 9) else (
                    'heals %d%%' % d['power'] if d['spell_type'] == 1 else '')
                random = d and d['originType'] == 7
                where = {'self': 'on itself', 'sure': 'any distance'}.get(m['outcome']) or (
                    'all of them' if m['class'] == 'reaches' else self.from_words(m['touches'], m['at_times'], random))
                t.append(row(self.enemy_name(k, False), self.move_words(k, m), two([m['at_once']] if m['at_once'] else []), two(m['walked']),
                             m['windup'], strong, where))
        return t

    def to_json(self):
        sha = self.b.build_rom_sha1()
        src = lambda kind, i: {k: [dict(text=t, evidence=e) for t, e in v] for k, v in self.W.names.get((kind, i), {}).items()}
        cut = lambda v, n=2: None if v is None else [cut(x, n) for x in v] if isinstance(v, (list, tuple)) else round(v, n)
        Dict = collections.OrderedDict

        def spell(k, s):
            worked_out = {x: s[x] for x in ('reach', 'reach_boosted', 'frames') if x in s}
            return Dict(id='%d.%d' % k, name=s['name'], names=src('spell', '%d.%d' % k), school=SCHOOLS[k[0]], stored=s['stored'],
                        does=self.effect_words(s), delivery=s['delivery'], cast_by=s['by'], items=s['items'], **worked_out)

        def move(m):
            return Dict(spell='%d.%d' % m['spell'] if m['spell'] else None, stored=m['stored'], windup=m['windup'], **{'class': m['class']},
                        at_once=cut(m['at_once']), walked=cut(m['walked']), outcome=m['outcome'], touches=m['touches'], at_times=m['at_times'],
                        share=cut(m['share'], 3), short=cut(m['short']), after_walk=m['after_walk'], misses_by=cut(m['misses_by']))

        def enemy(k, e):
            a = self.actor(k)
            return Dict(id=k, name=e['name'], names=src('boss' if e['boss'] else 'monster', k.replace('boss.', '')), boss=e['boss'],
                        stored=e['stored'], shape=dict(radius=round(a.r, 3), height=round(a.h, 3), flies=a.kind == BODY_FLYING),
                        contact=cut(e['contact']), turn_limit=cut(e['bound']), walk_cycle=cut(e['cycle']), rooms=[rid(*x) for x in e['rooms']],
                        first_turn=dict(starts=e['starts'], misses=e['misses'], itself=e['itself'], idle=e['idle'], share=e['first']),
                        moves=[move(m) for m in e['moves']])

        return Dict(
            schema=1, rom_sha1=sha, original=sha == ORIGINAL_SHA1,
            distances='between the centres of the two, on level ground, the target standing still',
            reference=self.reference, mp_costs=list(self.costs),
            spells=[spell(k, s) for k, s in self.spells.items()], enemies=[enemy(k, e) for k, e in self.enemies.items()],
            fights=[Dict(room=rid(*k), set=f['set'], zones=f['zones'], spots=f['spots'],
                         packs=[dict(pack=j, brings=p) for j, p in f['packs'].items()]) for k, f in self.fights.items()])


EFFECTS = ('damage', 'heals', 'takes MP', 'ends the fight', 'the Return warp', None, 'the Exit warp', 'removes the enemy', 'clears every status',
           'damage, then clears every status')                                      # gSpellEffectHandlers, by spell_type
STATUSES = (                                                                        # gApplyStatusHandlers, by slot and level
    {1: 'half size'}, {1: 'drains'}, {1: 'attack x1.5', 2: 'attack x2'}, {1: 'immobile', 2: 'immobile'},
    {1: 'movement halved', 2: 'movement doubled'}, {1: 'agility x2', 2: 'agility x4', 3: 'agility halved'}, {1: 'silence'},
    {1: 'shows its card in full'}, {1: 'spell barrier'}, {1: 'damage becomes MP'},
    {1: 'defence halved', 2: 'defence x0.75', 3: 'defence x1.5', 4: 'defence x2'}, {1: 'nothing'})


def row(*cells):
    return '| ' + ' | '.join(str(x) for x in cells) + ' |'


def head(*cells):
    return [row(*cells), '|' + '---|' * len(cells)]


def num(x):
    """a distance as the pages print it: to a tenth"""
    return ('%.1f' % x).rstrip('0').rstrip('.')


def span_words(v, tried=None):
    """intervals as the pages print them; one that reaches the end of what was tried (a distance) goes on beyond it"""
    end = lambda b: num(b) if tried is None or b < tried - 2 * STEP else 'beyond %d' % tried
    return ', '.join(num(a) if num(a) == num(b) else '%s to %s' % (num(a), end(b)) for a, b in v) if v else 'nowhere'


def join(v):
    """intervals, those that meet made one"""
    out = []
    for a, b in sorted(v):
        if out and a <= out[-1][1] + 0.05:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def tenths(v):
    """intervals with their ends to a tenth, without those shorter than that (a single distance stays)"""
    return [(round(a, 1), round(b, 1)) for a, b in v if round(a, 1) < round(b, 1) or a == b]


def stretches(f, lo, hi, step, to):
    """[(from, to, f there)] for a function of the distance that takes few values: f at every `step` from lo to hi, and where two neighbours differ, the limit
    between them to within `to`. A stretch narrower than `step` is not looked for"""
    row = [(x, f(x)) for x in [lo] + [i * step for i in range(int(lo / step) + 1, math.ceil(hi / step))] + [hi]]
    out = [[lo, lo, row[0][1]]]
    for (x, was), (y, now) in zip(row, row[1:]):
        if now != was:
            a, b = x, y
            while b - a > to:
                c = (a + b) / 2
                a, b = (c, b) if f(c) == was else (a, c)
            out[-1][1] = (a + b) / 2
            out.append([(a + b) / 2, y, now])
        out[-1][1] = y
    return [tuple(v) for v in out]


# a walk the original game made (map 2 room 0; seen with tools/observe's first_field): a Hell Hound that its neighbour had pushed aside crept back along the edge of its
# ring from frame 9, was let go for one frame, the 18th, and was put back. Its place as its turn began and in each frame, which way it faced at first, its neighbour's
# place and Brian's
SEEN = dict(who='0.1', heading=-3.128, neighbour=(370.923, -1693.304), brian=(348.651, -1758.396), places=(
    (349.737, -1679.188), (349.704, -1681.574), (349.671, -1683.980), (349.638, -1686.386), (349.561, -1688.763), (349.198, -1691.073), (349.084, -1693.356),
    (349.055, -1695.559), (349.029, -1697.598), (349.045, -1698.461), (349.090, -1698.463), (349.135, -1698.464), (349.180, -1698.466), (349.225, -1698.467),
    (349.271, -1698.468), (349.316, -1698.469), (349.361, -1698.470), (349.406, -1698.471), (349.395, -1699.444), (349.416, -1698.471)))


def check_edge(C):
    """Is `walk` right about the edge of a ring? It must have the walk SEEN. And of walks like it, made with the enemy let go in the 18th frame whatever the sums say, it
    must have those that `lost` allows at that place, and none that creep faster: there the game holds the enemy every time"""
    e, (x0, z0), (bx, bz) = C.enemies[SEEN['who']], SEEN['places'][0], SEEN['brian']
    way, r = math.atan2(bx - x0, bz - z0), C.actor(SEEN['who']).r
    far, edge = math.hypot(bx - x0, bz - z0), lost(x0, z0, e['bound'])

    def seen(x, z):                                                                     # as `walk` has places: Brian at 0, 0, the enemy at 0, -far as it began
        return (x - x0) * math.cos(way) - (z - z0) * math.sin(way), (x - x0) * math.sin(way) + (z - z0) * math.cos(way) - far

    def ways(yaw, others, edge):
        paths = []
        C.walk(e, far, e['stands'][0], yaw, others, True, paths, edge)
        return paths

    def off(places, paths):
        return min(max(math.dist(p, q) for p, q in zip(places, path)) for path, _, _ in paths)
    aside = math.remainder(SEEN['heading'] - way, 2 * math.pi)
    near = off([seen(*p) for p in SEEN['places'][1:]], ways(aside, [(*seen(*SEEN['neighbour']), 2 * r)], edge))
    ok, said = near < 0.01, {True: [], False: []}
    for yaw in (0.1, 0.2, 0.3, 0.45):
        path = next(path for path, first, until in ways(yaw, (), 1.0) if first and until == 17)
        creep = math.dist(path[16], path[15])
        may, had = creep ** 2 / e['bound'] < edge, off(path, ways(yaw, (), edge)) < 0.01
        ok &= may == had
        said[had].append('%.3f' % creep)
    ok &= bool(said[True] and said[False])
    print('the edge of a ring: the walk seen in the game is %.3f units off one of the tool\'s; let go from a creep of %s units a frame, the tool has it; of %s, which the game would hold, it has not: %s' % (
        near, ' and '.join(said[True]) or 'none', ' and '.join(said[False]) or 'none', 'OK' if ok else 'WRONG'))
    return ok


# three Ghosts of a fight of the original game (map 28 room 0), pressed together so that each touches both the others. Each cast its Weakness from here in its turn, and in every
# frame until the spell left it stood at the same place to the last bit (seen with tools/observe's instruments; the pack was made three of them)
HEAP = dict(who='4.1', move=1, brian=(-3887.6396484375, -538.5877075195312), places=(
    (-3839.189453125, -495.0149841308594), (-3848.8359375, -485.6566467285156), (-3838.206787109375, -481.6109619140625)))


def check_heap(C):
    """Is `path_in_fight` right about an enemy that touches two others? It must have each Ghost of HEAP stay where it stood. And that must hang on the order the others are asked in, as
    it does in PushEnemyOut: asked the other way round, at least one of the three must be pushed elsewhere"""
    e, r, stays, turned = C.enemies[HEAP['who']], C.actor(HEAP['who']).r, 0.0, 0.0
    for i, at in enumerate(HEAP['places']):
        others = [(*p, r) for p in HEAP['places'][:i] + HEAP['places'][i + 1:]]
        off = [max(math.dist(p, at) for p in C.path_in_fight(e, e['moves'][HEAP['move']], at, HEAP['brian'], (0.0, 0.0), v)) for v in (others, others[::-1])]
        stays, turned = max(stays, off[0]), max(turned, off[1])
    ok = stays == 0.0 and turned > 1.0
    print('enemies pressed together: three Ghosts that stood still in the game are %s by the tool; with the others asked the other way round, one goes %.2f units: %s' % (
        'where they stood, to the last bit,' if stays == 0.0 else 'up to %.5f units off' % stays, turned, 'OK' if ok else 'WRONG'))
    return ok


# a walk of the original game (seen with tools/observe's first_turns): a Nightmare that came up against a Magma Fish beside a wall. It could not go round, crept along the wall through
# the four cycles of its walk and pushed the fish before it. Which way it faced at first, Brian's place, and the places of the two as its turn began and after each 16 frames: the last is
# the 96th, as the Nightmare began its move, with the fish where it was a frame earlier
HELD = dict(who='3.2', other='3.10', room=(29, 0), heading=-3.05, brian=(-432.920, -91.738), every=16, places=(
    ((-441.765, -14.472), (-436.533, -36.588)), ((-442.067, -16.927), (-436.279, -37.550)), ((-442.184, -17.864), (-436.039, -38.383)), ((-442.313, -18.898), (-435.748, -39.287)),
    ((-442.542, -19.944), (-435.468, -40.163)), ((-442.577, -21.008), (-435.127, -41.091)), ((-442.749, -22.382), (-434.711, -42.145))))


def check_wall(C):
    """Is `walk` right about a wall? Told where the other enemy stood (between the places of HELD it is drawn straight) and given the room's walls, it must have the Nightmare where it was. Without the
    walls it must not: there it has it go round the fish and on"""
    e, places, n = C.enemies[HELD['who']], HELD['places'], HELD['every']
    (x0, z0), (bx, bz), r = places[0][0], HELD['brian'], C.actor(HELD['who']).r + C.actor(HELD['other']).r
    way, far = math.atan2(bx - x0, bz - z0), math.hypot(bx - x0, bz - z0)

    def seen(x, z):                                                                     # as `walk` has places: Brian at 0, 0, the enemy at 0, -far as it began
        return (x - x0) * math.cos(way) - (z - z0) * math.sin(way), (x - x0) * math.sin(way) + (z - z0) * math.cos(way) - far

    def others(i):
        k, t = divmod(min(i - 1, n * (len(places) - 1) - 1), n)
        (ax, az), (cx, cz) = places[k][1], places[k + 1][1]
        return [(*seen(ax + (cx - ax) * t / n, az + (cz - az) * t / n), r)]

    def off(poll):
        """(how far the walk ever is from the places seen, how far at its end), by the nearest of the tool's ways"""
        paths = []
        C.walk(e, far, e['stands'][0], math.remainder(HELD['heading'] - way, 2 * math.pi), others, True, paths, lost(x0, z0, e['bound']), poll)
        return min((max(gaps), gaps[-1]) for gaps in ([math.dist(path[n * k - 1], seen(*places[k][0])) for k in range(1, len(places)) if n * k <= len(path)] for path, _, _ in paths))
    (held, _), (_, free) = off(C.wall_poll(e, (x0, z0), (bx, bz), C.W.walls(*HELD['room']))), off(None)
    ok = held < 0.2 and free > 20.0
    print('a walk beside a wall: a Nightmare that a wall kept from going round a Magma Fish is never more than %.2f units from where it was seen; without the walls the tool has it end %.1f units from there: %s' % (
        held, free, 'OK' if ok else 'WRONG'))
    return ok


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd not in ('json', 'docs', 'check', 'flight') or cmd == 'flight' and len(sys.argv) < 3:
        raise SystemExit(__doc__)
    C = Combat(world.World())
    if cmd == 'flight':
        return show_flight(C, *sys.argv[2:])
    C.judge_spells()
    C.judge_moves()
    C.judge_turns()
    if cmd == 'json':
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, JSON_OUT)
        with open(out, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(C.to_json(), fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        n = collections.Counter(m['outcome'] for e in C.enemies.values() for m in e['moves'])
        print('%s: %d spells, %d monsters, %d bosses, %d moves (%s), %d rooms with fights' % (
            os.path.relpath(out, ROOT), len(C.spells), sum(not e['boss'] for e in C.enemies.values()), sum(e['boss'] for e in C.enemies.values()),
            sum(n.values()), ', '.join('%s %d' % x for x in n.items()), len(C.fights)))
        return 0
    original = C.b.build_rom_sha1() == ORIGINAL_SHA1
    if not original:
        if cmd == 'docs':
            raise SystemExit('this build is not the original ROM: the pages describe the original, so their tables are left as they are')
        print('not the original ROM: the pages were not compared\nRESULT: OK')
        return 0
    if cmd == 'check' and not all([check_edge(C), check_heap(C), check_wall(C)]):
        print('RESULT: FAILED')
        return 1
    return world.report_pages(C, cmd == 'docs', PAGES, 'combat.py')


def show_flight(C, spell, who='brian', *distances):
    """one spell's flight at given distances, shot by shot"""
    k = tuple(int(x) for x in spell.split('.'))
    d = C.spells[k]['stored']
    other = '%d.%d' % REFERENCE if who == 'brian' else 'brian'
    me, target = C.actor(who), C.actor(other)
    print('%s, cast by %s at %s: %s' % (C.spell_name(k), who, other, C.delivery(C.spells[k])))
    for far in [float(x) for x in distances] or [me.r + target.r, 30.0, 60.0, 90.0]:
        for n, f0 in enumerate(shots(d)):
            path = []
            f, last, gap = C.flight.fly(d, n, me, target.at(0.0, far), path=path)
            end = ('touches in frame %d' % (f0 + f) if f is not None else 'ends in frame %d without a test' % (f0 + last) if gap is None else
                   'ends in frame %d, never nearer than %.1f to touching' % (f0 + last, gap))
            places = ' '.join('%d:(%.0f, %.0f, %.0f)' % (f0 + g, x, y, z) for g, x, y, z in path[::max(1, len(path) // 6)])
            print('  %5.1f units, shot %d from frame %d: %s; %s' % (far, n + 1, f0, end, places))
    return 0


if __name__ == '__main__':
    sys.exit(main())
