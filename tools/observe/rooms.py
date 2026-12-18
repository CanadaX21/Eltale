"""rooms.py: the maps' doors, entrances and NPC records for the observation kit's probes, read from the build's ELF with
the project's own types: `gMapTable`'s headers (`sMapData`), each map in its own section, its `Submap`s with their
`MapDoor`s and `MapEntrance`s, and its `NpcRecord`s in the order `SpawnNPCs` gives them slots of `gNpcs`. From those it
works out where a door sets Brian down and how far an NPC can stand from its record's place."""
import math
import struct

STEP, TURN_BACK = 0.4, 50.0        # UpdateNPCs: a walking NPC's step, and how far off it turns for its own place
FROM_DOOR = {1: (-115.61, 15.746), 0: (-132.831, -120.681)}        # SpawnBrian, a DOOR_THROUGH door: by its DOOR_PULL


class Rooms:
    """The maps' doors, entrances and NPC records, from the build's ELF (each map in its own section)."""

    def __init__(self, b):
        self.b, D = b, b.define
        self.L = dict((n, b.layout(n)) for n in ('sMapData', 'Submap', 'MapDoor', 'MapEntrance', 'sMapList', 'NpcRecord',
                                                 'ModelTransform', 'AnimEntry'))
        self.L['MapModelData'] = b.layout(b.var_type('gMapModelData').rstrip('* '))
        table = b.addr('gMapTable')
        main = next(s['name'] for s in b.elf.section_at(table) if s['type'] == 1)
        self.maps = []
        for m in range(D('MAP_COUNT')):
            sec = '.map_%02d' % m
            at = table + m * self.L['sMapData'].size
            h = self.rec('sMapData', at, main)
            h['submapCount'] = b.elf.bytes_at(at + self.L['sMapData'].member('unk40').offset + 3, 1, section=main)[0]
            npcs = []
            if h['npcList']:
                L = self.L['sMapList']
                raw = b.elf.bytes_at(h['npcList'], L.size, section=sec)
                n, p = struct.unpack_from('>H', raw, L.member('count').offset)[0], struct.unpack_from(
                    '>I', raw, L.member('list').offset)[0]
                npcs = [self.rec('NpcRecord', p + i * self.L['NpcRecord'].size, sec) for i in range(n)]
            self.maps.append((h, sec, npcs))
        self.encounters, self.standing = D('SUBMAP_ENCOUNTERS'), D('DOOR_ARRIVE_STANDING')
        self.wanders, self.needs = D('NPC_KIND_WANDERS'), D('DOOR_NEEDS_ITEM')

    def rec(self, name, addr, sec):
        L = self.L[name]
        raw = self.b.elf.bytes_at(addr, L.size, section=sec)
        d = self.b.decode(L, raw)
        if name == 'MapDoor':
            d['dest'] = struct.unpack_from('>HHH', raw, L.member('dest').offset)
        return d

    def submap(self, m, s):
        h, sec, _ = self.maps[m]
        return self.rec('Submap', h['submaps'] + s * self.L['Submap'].size, sec)

    def npcs(self, m, s):
        """The NPCs SpawnNPCs puts in gNpcs for a submap, in slot order: none where encounters are."""
        return [] if self.submap(m, s)['flags'] & self.encounters else [
            n for n in self.maps[m][2] if n['submap'] == s]

    def wander(self, m, s, npc):
        """How far from its record's place an NPC of a submap can stand: 0 unless it wanders (only NPC_KIND_WANDERS does,
        UpdateNPCs); else its longest walk, two rounds of its walking animation, begun where it would still not turn
        back. Walls can only make it less."""
        if npc['kind'] != self.wanders:
            return 0.0
        L = self.L['AnimEntry']
        raw = self.b.elf.bytes_at(npc['anims'] + L.size, L.size, section='.npc_blob_%d' % self.submap(m, s)['area'])
        return TURN_BACK + 2 * STEP * struct.unpack_from('>H', raw, L.member('frames').offset)[0]

    def arrival(self, door, scale):
        """Where `door` sets Brian (of model scale `scale`) down in the room behind it, before his first step
        (SpawnBrian): at the entrance, or for a DOOR_THROUGH door at its model, less the offset his animation walks."""
        m, s, e = door['dest']
        sm, (h, sec, _) = self.submap(m, s), self.maps[m]
        at = self.rec('MapEntrance', sm['entrances'] + e * self.L['MapEntrance'].size, sec)
        if (door['flags'] >> 8) & 7 != 2:
            return at['x'], at['z']
        M, T = self.L['MapModelData'], self.L['ModelTransform']
        raw = self.b.elf.bytes_at(h['modelSets'] + sm['modelSet'] * M.size + M.member('transforms').offset, 4, section=sec)
        t = self.rec('ModelTransform', struct.unpack('>I', raw)[0] + at['doorModel'] * T.size, sec)
        (x, y), a = FROM_DOOR[door['flags'] & 1], -t['angle'] * 0.017453292519943295
        return (t['x'] - (y * math.sin(a) - x * math.cos(a)) * scale, t['z'] + (y * math.cos(a) + x * math.sin(a)) * scale)

    def doors(self):
        """Every door of every submap: (map, submap, door number, the door)."""
        out = []
        for m, (h, sec, _) in enumerate(self.maps):
            for s in range(h['submapCount']):
                sm = self.submap(m, s)
                out += [(m, s, i, self.rec('MapDoor', sm['doors'] + i * self.L['MapDoor'].size, sec))
                        for i in range(sm['doorCount'])]
        return out
