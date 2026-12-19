"""forced.py: the observation kit's forced states. Each is a write the game's own code makes at that moment, and each
write is recorded for the report.

A probe that needs a place the controller would take minutes to reach puts the game there the way the game itself
does, and writes nothing else. A probe that uses one is of class `forced`, and its report lists every write.

`warp(map, submap, entrance)` makes the Return spell's writes (`SpellEffect_Return`) with another destination:
- `gPendingWarp`'s map, submap and entrance;
- `gArrivalFlags = WARP_ARRIVAL` (Brian is set down standing);
- `gPlayerState.animCue = 0`;
- `GAME_STATE_MAP_CHANGE` in `gGameState`;
- `gModeCountdown = 0x1E`, the spell's own count.
`FieldLoop` then counts down, fades the screen out, sets `MODE_NONE` and the next field start loads the place, as after
the spell. The spell's other write, a point of Brian's MP experience, is a reward rather than part of the transition,
and is left out.

`wings(map, submap, x, z, yaw)` makes the Wings' writes (`UseWings`, src/interface/hud_items.c) with another destination: the only
transition that sets Brian down at a point of the place rather than at an entrance:
- `gPendingWarp`'s map and submap, and its entrance -1 (the next field start keeps the spawn point below);
- `gBrianSpawnX`, `gBrianSpawnZ` and `gBrianSpawnYaw`, where Brian is set down and the way he faces;
- `gArrivalFlags = WARP_ARRIVAL`, `gPlayerState.animCue = 0`, `gTransitionStyle = TRANSITION_WHITE`;
- `GAME_STATE_MAP_CHANGE` in `gGameState`, and `gModeCountdown = 0x16`, the item's own count.
The item's ring of light and its sound are effects of the use, not of the transition, and are left out, as is the
item itself (a probe that uses this holds no Wings).

The spell, and the item, are used only while Brian can act: in `MODE_GAMEPLAY`, with no menu, message, spell input or
change of place under way. `warp` and `wings` refuse at any other moment."""
import struct

RETURN_COUNTDOWN = 0x1E   # SpellEffect_Return's gModeCountdown (src/battle/spells.c)
WINGS_COUNTDOWN = 0x16    # UseWings' gModeCountdown (src/interface/hud_items.c)


class Forced:
    def __init__(self, session):
        self.s, b = session, session.build
        self.writes = []        # (retrace, what, address, old, new) for the report
        self.vi = b.addr('__osViIntrCount')
        self.mode = b.addr('gGameMode')
        self.gs = b.addr('gGameState')
        self.pw = b.addr('gPendingWarp')
        self.pw_layout = b.layout('PendingWarp')
        self.arrival = b.addr('gArrivalFlags')
        self.countdown = b.addr('gModeCountdown')
        self.anim_cue = b.addr('gPlayerState') + b.layout('PlayerState').member('animCue').offset
        self.spawn = [b.addr(n) for n in ('gBrianSpawnX', 'gBrianSpawnZ', 'gBrianSpawnYaw')]
        self.transition = b.addr('gTransitionStyle')
        D = b.define
        self.MODE_GAMEPLAY, self.WARP_ARRIVAL = D('MODE_GAMEPLAY'), D('WARP_ARRIVAL')
        self.MAP_CHANGE = D('GAME_STATE_MAP_CHANGE')
        self.TRANSITION_WHITE = D('TRANSITION_WHITE')
        self.BUSY = (D('GAME_STATE_ITEM_MENU') | D('GAME_STATE_MESSAGE') | D('GAME_STATE_SPELL_INPUT')
                     | self.MAP_CHANGE)

    def write(self, what, addr, data):
        r = self.s.r
        old = r.read(addr, len(data))
        r.write(addr, data)
        self.writes.append((r.u32(self.vi), what, addr, old.hex(), data.hex()))

    def can_warp(self):
        r = self.s.r
        return struct.unpack('>H', r.read(self.mode, 2))[0] == self.MODE_GAMEPLAY and not r.u32(self.gs) & self.BUSY

    def warp(self, m, sub, entrance=0):
        if not self.can_warp():
            raise RuntimeError('warp refused: Brian cannot cast now (gGameMode or gGameState)')
        o = {x.name: x.offset for x in self.pw_layout.members}
        self.write('gPendingWarp.map', self.pw + o['map'], struct.pack('>i', m))
        self.write('gPendingWarp.submap', self.pw + o['submap'], struct.pack('>i', sub))
        self.write('gPendingWarp.entrance', self.pw + o['entrance'], struct.pack('>i', entrance))
        self.write('gArrivalFlags = WARP_ARRIVAL', self.arrival, struct.pack('>i', self.WARP_ARRIVAL))
        self.write('gPlayerState.animCue = 0', self.anim_cue, struct.pack('>H', 0))
        self.write('gGameState |= GAME_STATE_MAP_CHANGE', self.gs,
                   struct.pack('>I', self.s.r.u32(self.gs) | self.MAP_CHANGE))
        self.write('gModeCountdown = 0x1E', self.countdown, struct.pack('>i', RETURN_COUNTDOWN))

    def wings(self, m, sub, x, z, yaw):
        if not self.can_warp():
            raise RuntimeError('wings refused: Brian cannot use an item now (gGameMode or gGameState)')
        o = {f.name: f.offset for f in self.pw_layout.members}
        self.write('gPendingWarp.map', self.pw + o['map'], struct.pack('>i', m))
        self.write('gPendingWarp.submap', self.pw + o['submap'], struct.pack('>i', sub))
        self.write('gPendingWarp.entrance = -1', self.pw + o['entrance'], struct.pack('>i', -1))
        for n, a, v in zip(('gBrianSpawnX', 'gBrianSpawnZ', 'gBrianSpawnYaw'), self.spawn, (x, z, yaw)):
            self.write(n, a, struct.pack('>f', v))
        self.write('gArrivalFlags = WARP_ARRIVAL', self.arrival, struct.pack('>i', self.WARP_ARRIVAL))
        self.write('gPlayerState.animCue = 0', self.anim_cue, struct.pack('>H', 0))
        self.write('gTransitionStyle = TRANSITION_WHITE', self.transition,
                   struct.pack('>H', self.TRANSITION_WHITE))          # u16 (src/system/main.h)
        self.write('gGameState |= GAME_STATE_MAP_CHANGE', self.gs,
                   struct.pack('>I', self.s.r.u32(self.gs) | self.MAP_CHANGE))
        self.write('gModeCountdown = 0x16', self.countdown, struct.pack('>i', WINGS_COUNTDOWN))

    def report(self, rep):
        rep.record('forced writes', '%d: ' % len(self.writes) + '; '.join(
            'retrace %d %s (0x%08X: %s -> %s)' % w for w in self.writes[:60]) if self.writes else 'none')
