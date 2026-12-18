"""reach.py: the observation kit's comparison of an enemy's move and a spell's flight, as the game ran them (`fight.py`), with what tools/combat.py
works out for the same places. Shared by `enemy_reach`, `boss_reach`, `first_turns`, `first_field` and `brian_spells`.

**Two things are compared, apart.** Where the enemy is in each frame of its move, from the place, the distance and the animation's root it began
with (`strayed`). That is what the tool predicts: where nothing stands about the two, by the path its tables rest on, and in an ordinary fight past
what stood about the enemy and off the room's walls (`carried`). And each shot's flight from where the enemy really was as it left
(`flights`), so that a fault in one does not hide in the other. The tool's own verdict (`Combat.chance`) then puts the two halves together, as its
tables do: does this move, begun from there, touch him?"""
import collections
import math

import fight

NEAR = 0.6                  # units a walk's end may be off one of the tool's: it tries the standing animation's places 0.3 apart
CLOSE = 0.05                # units an enemy may be, in any frame of its move, from where the tool has it
EDGE = 1.5                  # units a distance may be off by, where only the rule for picking a move is asked
BESIDE = 0.4                # how near to a limit the cases are tried, on each side of it
FAR = 175.0                 # the farthest apart an arranged case sets the two
LIMIT = 0.02                # units a limit of the tool's tables may be off


def tool(b):
    """tools/combat.py's data for this build, everything worked out"""
    import combat
    import world                        # (the build's reader has put tools/ on the path)
    C = combat.Combat(world.World(b.root))
    C.judge_spells()
    C.judge_moves()
    return C


def beside(parts, middles=False):
    """where to try something whose outcome changes with the distance, given as [(from, to, ...)], one outcome each: near both ends of each part, which is on
    both sides of each limit; in the middle of one too short for that, and of a long one as well where there is more than one, or `middles` asks for it"""
    out = []
    for a, b, *_ in parts:
        out += [(a + b) / 2] if b - a < 3 * BESIDE else [a + BESIDE, b - BESIDE] + ([(a + b) / 2] if b - a > 30 and (middles or len(parts) > 1) else [])
    return out


def distances(m):
    """where to begin a move: beside every limit between the distances it is picked from at once and reaches him from, always or at times, and those it does
    not, and near both ends of them all"""
    if not m['at_once']:
        return []
    return [sum(m['at_once']) / 2] if m['outcome'] in ('self', 'sure') else beside(m['once'])


def standing(C, who, frame):
    """an enemy's standing animation at a frame, as Fight.stand_at takes it: (the frame, where it has the root, aside and forward)"""
    e = C.enemies[who]
    x, _, z = e['anims'].at(0, frame % e['anims'].length(0))
    return frame % e['anims'].length(0), x * e['stored']['modelScale'], z * e['stored']['modelScale']


def moments(C, who, m, far):
    """for a distance from which a move touches at some moments only: a frame of the standing animation from which it does, and one from which it does not, each from the
    middle of the longest run of such frames (the turn begins a frame or two after the one that is set)"""
    n = C.enemies[who]['anims'].length(0)
    does, out = [C.chance(who, m, far, standing(C, who, f)[1:]) > 0.0 for f in range(n)], []
    for want in (True, False):
        runs = [(next(k for k in range(1, n + 1) if does[(f + k) % n] != want or k == n), f) for f in range(n) if does[f] == want and does[f - 1] != want]
        out += [(f + long // 2) % n for long, f in [max(runs)]] if runs else []
    return out


def ends_from(C, who, far, frame, k):
    """where an enemy that walks from `far`, facing Brian, with its standing animation at a frame, can begin move k"""
    e = C.enemies[who]
    kept, e['stands'] = e['stands'], [standing(C, who, frame)[1:]]
    try:
        return [x for j, x, how in C.begins(who, far, (0.0,)) if how == 'walk' and j == k]
    finally:
        e['stands'] = kept


def walks(C, who):
    """where to set an enemy so that it has to walk: [(how far off, the move wanted, or -1 for any, the standing animation's frame, or None for any)]. Beyond its longest range by six
    tenths of the turn's walk (it picks that move, and walks), and by half a walk cycle more than the whole of it (it can pick nothing, walks, and picks again). And for each limit between
    where a walk can leave it to reach him and where it does not reach him, a start from which its walk ends on the one side, as near as there is, and one for the other"""
    e = C.enemies[who]
    longest, n = max(m['within'] for m in e['moves']), e['anims'].length(0)
    frames = range(0, n, max(1, n // 12)) if len(e['stands']) > 1 else (0,)
    out = [(far, -1, None) for far in (longest + 0.6 * e['bound'], longest + e['bound'] + e['cycle'] / 2) if e['cycle'] > 1 and far < FAR]
    for k, m in enumerate(e['moves']):
        for (_, at, was), (to, _, now) in zip(m['after'], m['after'][1:]):
            if at == to and bool(was) != bool(now):
                for side in (-1, 1):
                    found = []
                    for i in range(int(e['contact'] * 4) + 1, int(FAR * 4)):
                        good = [side * (x - at) for j, x, how in C.begins(who, i / 4) if how == 'walk' and j == k and BESIDE / 2 <= side * (x - at) <= 2.0]
                        found += [(min(good), i / 4)] if good else []
                    best = None
                    for _, far in sorted(found)[:12]:
                        for f in frames:
                            ends = [side * (x - at) for g in (f, f + 2) for x in ends_from(C, who, far, g, k)]       # (the turn begins a frame or two later)
                            if ends and min(ends) >= BESIDE / 2 and max(ends) <= 2.0 and (best is None or max(ends) < best[0]):
                                best = max(ends), far, f
                    if best:
                        out.append((best[1], k, best[2]))
    return out


def slide(C, who, far, at=None):
    """how far an enemy that walks from `far`, facing Brian, slides along the edge of its ring before it begins a move there: the longest of the tool's ways, or of those that end at `at`"""
    e, best = C.enemies[who], 0.0
    begun = [x for _, x, how in C.begins(who, far) if how == 'walk']
    for stand in e['stands']:
        paths = []
        for ends, (way, first, _) in zip(C.walk(e, far, stand, 0.0, (), False, paths), paths):
            end = ends[-1][0]
            if first and any(abs(end - x) < 0.02 for x in (begun if at is None else [])) or first and at is not None and abs(end - at) <= NEAR:
                ring = [math.hypot(x, z + far) - e['bound'] for x, z in way]
                best = max(best, sum(math.dist(way[i - 1], way[i]) for i in range(first, len(way)) if abs(ring[i]) < 1e-3 and abs(ring[i - 1]) < 1e-3))
    return best


def slides(C, who):
    """for an enemy whose walk sways: the start from which it slides the farthest along the edge of its ring and then begins a move, if that is far: [(how far off, -1, None)]"""
    e = C.enemies[who]
    if not e['aside'] or e['boss']:
        return []
    far = max(range(int(e['contact'] + e['bound']), int(FAR)), key=lambda x: slide(C, who, float(x)))
    return [(float(far), -1, None)] if slide(C, who, float(far)) > 5.0 else []


def cases(C, who):
    """what to try of an enemy: [dict(move, far, stand, slide)]: each of its moves from `distances`, then its `walks` and `slides`. Each turn begins with the standing animation at another
    frame; from where a move touches at some moments only, once at a moment when it does and once when it does not"""
    e, out = C.enemies[who], []
    add = lambda k, far, frame=None, slide=False: out.append(dict(move=k, far=far, stand=standing(C, who, 7 + 13 * len(out) if frame is None else frame), slide=slide))
    for k, m in enumerate(e['moves']):
        random = m['spell'] and C.spells[m['spell']]['stored']['originType'] == 7
        for far in distances(m):
            times = not random and any(i == 1 and a <= far <= b for a, b, i in m['once'])
            for frame in moments(C, who, m, far) if times else (None,):
                add(k, far, frame)
    for far, k, frame in walks(C, who):
        add(k, far, frame)
    for far, k, frame in slides(C, who):
        add(k, far, frame, True)
    return out


def table_says(m, walked, at):
    """(what the tool's tables have for a move begun from `at`: 2 it touches, 1 at times, 0 it cannot; how far `at` is from the nearest of their stretches, 0.0 in one).
    The limits are given to a fiftieth of a unit, so on one of them, and only there, it is 1"""
    parts = m['after' if walked else 'once']
    a, b, i = min(parts, key=lambda v: max(v[0] - at, at - v[1], 0.0))
    return 1 if len({v[2] for v in parts if v[0] - LIMIT <= at <= v[1] + LIMIT}) > 1 else i, max(a - at, at - b, 0.0)


def root_stands(C, who, how, root):
    """is the animation's root, as a move begins, where the tool says it can be (Combat.roots)?"""
    return any(abs(root[0] - x) <= 0.5 + CLOSE and abs(root[1] - z) <= 0.1 + CLOSE for x, z in C.roots(C.enemies[who], how))


def carried(C, who, m, act, others=None, walls=()):
    """where the tool has the enemy in each frame of its move, from what it began with (`act`, fight.py): its place, Brian's, and where its animation had the root; seen from
    where it began, Brian straight ahead. With nothing about the two, as the tables have it (Combat.path). Or, given `others`, what stood about it, and the room's `walls`,
    sum for sum as the game has it (Combat.path_in_fight): where the enemy itself went is never asked, so it can be compared"""
    (ex, ez), (bx, bz), e = act['at'], act['brian'], C.enemies[who]
    if others is None:
        return C.path(e, m, math.hypot(bx - ex, bz - ez), act['root'])
    return [fight.turned((ex, ez, math.atan2(bx - ex, bz - ez)), *p) for p in C.path_in_fight(e, m, act['at'], act['brian'], act['root'], others, walls)]


def strayed(C, who, m, act, others=None, walls=()):
    """(how far the enemy ever was, in the frames of its move, from where the tool has it (`carried`), 0.0 for the same to the last bit, and in which frame; whether every frame was seen)"""
    (ex, ez), (bx, bz) = act['at'], act['brian']
    start, way = (ex, ez, math.atan2(bx - ex, bz - ez)), carried(C, who, m, act, others, walls)
    gaps = [(math.dist(fight.turned(start, *p), w), i + 1) for i, (p, w) in enumerate(zip(act['places'][1:], way))]
    return max(gaps, default=(0.0, 0)), len(gaps) == len(way) > 0


def allowed(C, who, far, k, at):
    """may an enemy whose turn begins `far` units from Brian begin move k from `at`? At once, from where it stands; or after a walk, from where a
    walk can end (an enemy with a stride of nothing, such as the Flamed Mane, has then hardly moved)"""
    choices = C.choices(who, far)
    walked = any(a - EDGE <= at <= b + EDGE for a, b in C.enemies[who]['moves'][k]['walked'])
    if far - at > EDGE:
        return walked
    return (k, 'at once') in choices or walked and (not choices or (k, 'walk') in choices)


def off_by(C, who, far, k, at, yaw=0.0, others=(), **there):
    """how far from where the rules have it begin (Combat.begins) move k was begun, or None if they do not have it begin from that start; `yaw`: which
    way the enemy then faced, from the way to Brian (an arranged fight has it face him); `others`: what stood about it, `edge`: what the sums lose there, `poll`: what the room's walls
    do (Combat.walk)"""
    return min((abs(at - x) for j, x, _ in C.begins(who, far, (yaw,), others, **there) if j == k), default=None)


def sway(C, who):
    """how far an enemy that only stands can be carried from where it was put: its standing animation moves its root (EnemyIdle), and a few
    monsters drift by units as they hover (the Temptress 14.5 from side to side)"""
    e = C.enemies[who]
    at = [e['anims'].at(0, f) for f in range(e['anims'].length(0))]
    return math.hypot(*(max(p[i] for p in at) - min(p[i] for p in at) for i in (0, 2))) * e['stored']['modelScale']


def reckoned(C, who, m, act, others, ups, walls=()):
    """how many touches the tool has for a move from its own places, those the move carries the enemy to from what it began with (`carried`), with `others` about it or
    nothing (None), and Brian `ups[k]` units higher as shot k leaves; None for a spell on itself and for one whose shots fall at random"""
    far, W, way = math.dist(act['at'], act['brian']), m['windup'], carried(C, who, m, act, others, walls)
    if m['spell'] is None:
        near = m['stored']['hit_range'] * C.enemies[who]['stored']['modelScale'] + C.actor('brian').r
        return int(any(math.hypot(x, far - z) < near for x, z in way[W:]))
    import combat
    d = C.spells[m['spell']]['stored']
    if m['outcome'] == 'self' or d['originType'] == 7:
        return None
    return sum(C.flight.fly(d, k, C.actor(who, *way[W + f - 1]).raised(0.0, up), C.actor('brian', 0.0, far).raised(up))[0] is not None
               for (k, f), up in zip(enumerate(combat.shots(d)), ups))


def some(v, n=6):
    """the first few of a list of findings, and how many more there are"""
    return '; '.join(v[:n]) + ('; and %d more' % (len(v) - n) if len(v) > n else '')


def followed(C, log, x, other, up):
    """where shot x's target is in each frame of its flight, as the caster sees it, from what the game had (`log['actors']`), on ground `up` higher
    than the caster's. A hit sets its victim moving (EnemyKnockback plays the hit's animation, root and all), so the later shots of a cast meet
    it somewhere else than where it stood as they left"""
    there = {g: v[other == 'brian'] for g, *v in log['actors']}
    last = [C.actor(other, *fight.turned(x['caster'], *x['target'][:2])).raised(up)]

    def at(f):
        p = there.get(x['frame'] + f)
        if p:
            last[0] = C.actor(other, *fight.turned(x['caster'], *p[:2])).raised(up)
            last[0].busy = p[2]
        return last[0]
    return at


def rocks(log, shots):
    """where each shot of a spell that starts at random places (SpellOrigin 7) really started, as Flight.origin takes it: {shot's number: (units off less 20, direction in sixteenths
    of a turn from behind the caster)}, and whether all are places the game's two rolls can give: 20 to 39 units off, in one of 16 directions of the world.
    A spell's place is seen as a frame's spells begin, so the first shot is seen in its own frame and the others, which start inside UpdateSpells, in the next"""
    live, out, fair = dict(log['path']), {}, True
    for x in shots:
        g = x['frame'] + (x['shot'] > 0)
        new = [v for i, v in live.get(g, {}).items() if i not in live.get(g - 1, {})]
        if len(new) != 1:
            return out, False
        (cx, cz, yaw, *_), (px, _, pz, *_) = x['caster'], new[0]
        off, way = math.hypot(px - cx, pz - cz) - 20.0, math.atan2(px - cx, pz - cz)
        fair &= abs(off - round(off)) < CLOSE and 0 <= round(off) < 20 and abs(way * 8 / math.pi - round(way * 8 / math.pi)) < 0.02
        out[x['shot']] = off, (math.remainder(way - yaw, 2 * math.pi) + math.pi) * 8 / math.pi
    return out, fair


def flights(C, log, caster, other, d):
    """(the frames the model has the shots touch in; those the game did; how far the first shot's path was ever from the model's, and in which
    frame; how far apart in height the two stood; how far apart they were as the first shot left) for the shots `log` holds of `caster`. The model is given the caster's
    place as each shot left, the target's in every frame, and how much higher the one stood than the other; for shots that start at random places, where each did"""
    want, off, level, left = [], (0.0, 0), 0.0, None
    by = 'brian' if caster == 'brian' else 'enemy'
    shots = [x for x in log['shots'] if x['by'] == by]
    own = d['target_type'] == 2
    starts, fair = rocks(log, shots) if d['originType'] == 7 else ({}, True)
    if not fair:
        want.append('a shot that starts where none can')
    for x in shots:
        side, ahead = fight.turned(x['caster'], *x['target'][:2])
        me, him = C.actor(caster), C.actor(other, side, ahead)
        left = math.hypot(side, ahead) if left is None else left
        up = (x['target'][3] - him.y) - (x['caster'][3] - me.y)                           # of the ground: Mammon's own height is 30 below it
        me, him, level = me.raised(0.0, up), him.raised(up), max(level, abs(up))
        path = []
        touch = C.flight.fly(d, x['shot'], me, me if own else him, bool(x['flags'] & 0x10), starts.get(x['shot'], (0, 0)), path=path,
                             moves=None if own else followed(C, log, x, other, up))[0]
        if touch is not None:
            want.append(x['frame'] + touch)
        if x is shots[0] and not own:
            for fr, px, py, pz in path[:-1]:
                live = next((v for g, v in log['path'] if g == fr + 1), {})
                if live:
                    seen = [fight.turned(x['caster'], v[0], v[2]) + (v[1] - x['caster'][3] + me.y,) for v in live.values()]
                    off = max(off, (min(math.dist(v, (px, pz, py)) for v in seen), fr))
    got = [g for g, _, who in log['touches'] if who == (by if own else 'enemy' if by == 'brian' else 'brian')]
    return sorted(want, key=str), sorted(got, key=str), off, level, left


def what_else(log):
    def say(w, v):
        return w if v is None else 'status %d at level %d on %s' % (v[0], v[1], 'Brian' if v[2] == 'brian' else 'the enemy') if w == 'status' else (
            '%s %s' % (w, v))
    return ', '.join(say(w, v) for _, w, v in log['events'] if w != 'enemy hurt' or v[0]) or 'nothing else'


def judge_enemies(C, done, rep, whole):
    """each enemy's turn in `done` against the tool: the move it picked, where its move carried it, and what reached Brian. `whole`: the enemies the probe was to cover"""
    wrong_move, wrong_touch, seen, far_off, level, none, walks, gaps = [], [], collections.Counter(), (0.0, 'any'), 0.0, 0, 0, []
    off_way, off_root, off_table, strays, beside_limit, hit_at_times = [], [], [], [(0.0, 'any')], collections.Counter(), 0
    for log in done:
        c = log['case']
        e, name, choices = C.enemies[c['who']], C.enemy_name(c['who'], False), C.choices(c['who'], c['far'])
        if not log['moves']:
            none += 1
            rep.detail('%-6s %-18s no move begun from %.1f' % (c['who'], name, c['far']))
            if any(how == 'at once' for _, how in choices):
                wrong_move.append('%s from %.1f: none, not %s' % (name, c['far'], choices))
            continue
        k, at = log['moves'][0]
        m, walked = e['moves'][k], c['far'] - at > EDGE or (k, 'at once') not in choices
        if walked:
            walks += 1
            gaps.append((off_by(C, c['who'], c['far'], k, at), '%s from %.1f to %.1f' % (name, c['far'], at)))
        if not allowed(C, c['who'], c['far'], k, at):
            wrong_move.append('%s, %.1f off: move %d begun from %.1f%s' % (name, c['far'], k, at, ' after a walk' if walked else ''))
        what, how = C.move_words(c['who'], m), 'walk' if walked else 'at once'
        this = '%s %s from %.1f' % (name, what, at)
        seen[(c['who'], k)] += 1
        (gap, frame), whole_way = strayed(C, c['who'], m, log['act'])
        strays.append((gap, '%s, frame %d' % (this, frame)))
        if gap > CLOSE or not whole_way:
            off_way.append('%s: %s' % (this, '%.2f units off in frame %d' % (gap, frame) if whole_way else 'not followed to its end'))
        if not root_stands(C, c['who'], how, log['act']['root']):
            off_root.append('%s: at %.2f aside, %.2f on' % (this, *log['act']['root']))
        touched = any(w in ('brian hurt', 'brian dodges') for _, w, _ in log['events']) if m['spell'] is None else bool(log['touches'])
        if m['outcome'] not in ('self', 'sure'):
            chance, (i, out) = C.chance(c['who'], m, at, log['act']['root']), table_says(m, walked, at)
            game = 'had it touch' if touched else 'had it miss'
            if chance in (0.0, 1.0) and bool(chance) != touched:
                off_table.append('%s: the tool %s, the game %s' % (this, 'has it touch' if chance else 'has it miss', game))
            if out > NEAR:
                off_table.append('%s: %.1f units outside the distances the table has for it' % (this, out))
            elif i != 1 and bool(i) != touched:
                off_table.append('%s: the table %s, the game %s' % (this, 'has it touch from there' if i else 'has nothing touch from there', game))
            beside_limit[i] += 1
            hit_at_times += i == 1 and touched
        if m['spell'] is None:
            want = bool(C.chance(c['who'], m, at, log['act']['root']))
            rep.detail('%-6s %-18s %-22s begun from %5.1f: the model %s, the game: %s; its way within %.3f' % (
                c['who'], name, what, at, 'reaches' if want else 'does not reach', what_else(log), gap))
            continue
        d = C.spells[m['spell']]['stored']
        want, got, off, dy, left = flights(C, log, c['who'], 'brian', d)
        far_off, level = max(far_off, (off[0], '%s %s, frame %d' % (name, what, off[1]))), max(level, dy)
        rep.detail('%-6s %-18s %-22s begun from %5.1f, the spell from %s: touches in frames %s, by the model %s; %s; the path within %.2f; its way within %.3f%s' % (
            c['who'], name, what, at, 'none' if left is None else '%5.1f' % left, got, want, what_else(log), off[0], gap,
            '' if want == got else '  <-- DIFFERS'))
        if want != got:
            wrong_touch.append('%s: the model %s, the game %s' % (this, want, got))
    rep.check('each move is one the rules allow from where it is begun (PickEnemyAIOption, SelectEnemyAction)', bool(done) and not wrong_move,
              some(wrong_move) or '%d turns: %d moves picked at once, %d begun after a walk, %d turns without a move' % (
                  len(done), len(done) - none - walks, walks, none))
    rep.check('as a move begins, its animation\'s root stands where the tool has it stand (ApplyRootMotion)', bool(seen) and not off_root,
              some(off_root) or '%d moves' % sum(seen.values()))
    rep.check('each enemy is where the tool has it in every frame of its move (EnemyCastAttack, EnemyMeleeAttack)', bool(seen) and not off_way,
              some(off_way) or '%d moves, never more than %.3f units off (%s)' % (sum(seen.values()), *max(strays)))
    rep.check('each shot touches Brian in the model\'s frame, or not at all where the model says so', bool(seen) and not wrong_touch,
              some(wrong_touch) or '%d casts and swings' % sum(seen.values()))
    rep.check('each move touches him or not as the tool\'s tables have it for where it was begun', bool(beside_limit) and not off_table,
              some(off_table) or '%d moves that depend on distance: %d from where they always touch, %d from where they do at times (%d did), %d from where they cannot' % (
                  sum(beside_limit.values()), beside_limit[2], beside_limit[1], hit_at_times, beside_limit[0]))
    every = [(w, k) for w in whole for k in range(len(C.enemies[w]['moves']))]
    unseen = ['%s %s' % (C.enemy_name(w, False), C.move_words(w, C.enemies[w]['moves'][k])) for w, k in every if (w, k) not in seen]
    rep.check('every move of these enemies was seen', not unseen, 'not seen: %s' % ', '.join(unseen) if unseen else '%d moves' % len(every))
    cannot = [(log, C.enemies[log['case']['who']]['moves'][log['moves'][0][0]]) for log in done if log['moves']]
    cannot = [(log, m) for log, m in cannot if m['spell'] and not log['touches'] and C.spells[m['spell']]['stored']['target_type'] != 2]
    rep.record('casts that never touched him', '%d: %s' % (len(cannot), '; '.join('%s %s from %.0f' % (
        C.enemy_name(log['case']['who'], False), C.move_words('', m), log['moves'][0][1]) for log, m in cannot)))
    after = collections.defaultdict(list)
    for log in done:
        e = C.enemies[log['case']['who']]
        if log['moves'] and e['boss'] and 'end' in log:
            k, at = log['moves'][0]
            after[C.enemy_name(log['case']['who'], False) + ' ' + C.move_words('', e['moves'][k])].append(log['end'] - at)
    if after:
        rep.record('how far each move left him from where he began it (away from Brian)', '; '.join(
            '%s %.1f' % (k, v[0]) if max(v) - min(v) < 0.1 else '%s %.1f to %.1f' % (k, min(v), max(v)) for k, v in after.items()))
    known, lost = sorted((g, w) for g, w in gaps if g is not None), [w for g, w in gaps if g is None]
    astray = ['%s: %.2f units off' % (w, g) for g, w in known if g > NEAR] + ['%s: no such end' % w for w in lost]
    rep.check('each walk ends where the tool has one end (SelectEnemyAction, MoveEnemy)', bool(gaps) and not astray, some(astray) or '%d walks' % len(gaps))
    along = [(slide(C, log['case']['who'], log['case']['far'], log['moves'][0][1]), '%s from %.0f to %.1f' % (
        C.enemy_name(log['case']['who'], False), log['case']['far'], log['moves'][0][1])) for log in done if log['moves'] and log['case'].get('slide') and log['case']['far'] - log['moves'][0][1] > EDGE]
    if along:
        rep.record('walks set to slide along the edge of the ring, and how far the tool has them slide', '; '.join('%s: %.0f units' % (w, v) for v, w in sorted(along, reverse=True)))
    if known:
        rep.record('the walks\' ends against the model\'s', '%d walks; the middling one %.2f units off, the farthest %.2f (%s)' % (
            len(gaps), known[len(known) // 2][0], *known[-1]))
    rep.record('walks to where the model has no end', '; '.join(lost) or 'none')
    rep.record('the first shots\' paths against the model\'s', 'never more than %.2f units off (%s)' % far_off)
    rep.record('the ground', 'the two never more than %.2f units apart in height' % level)
