#!/usr/bin/env python3
"""test_cmf.py: tools/cmf.py on cases the game's 44 songs do not hold, each checked by what the game's
player would play, not only by a round trip. `play` walks one track as alCSeqNextEvent does (the byte reader's
patterns and FE FE, the loop end's six bytes read directly, its count and current count in the song's buffer, the jump
from the loop end's end) and lists the notes it meets, up to a limit for a loop that plays forever.
    python3 tools/test_cmf.py          (exit status 1 on a failure)"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cmf  # noqa: E402

failures = []


def check(name, cond, detail=''):
    print('%s %s%s' % ('ok  ' if cond else 'FAIL', name, (': ' + detail) if detail else ''))
    if not cond:
        failures.append(name)


def play(data, track, limit=64):
    """the keys of the notes the player meets in one track, in order"""
    buf = bytearray(data)
    off = struct.unpack_from('>16I', buf, 0)[track]
    r = cmf.TrackReader(buf, off)
    keys, rs = [], 0
    r.vlq()
    while len(keys) < limit:
        b = r.byte()
        if b == 0xFF:
            typ = r.byte()
            rs = 0
            if typ == 0x2F:
                break
            if typ == 0x51:
                r.byte(), r.byte(), r.byte()
            elif typ == 0x2E:
                r.byte(), r.byte()
            elif typ == 0x2D:
                p = r.pos
                count, cur = buf[p], buf[p + 1]
                if cur == 0:
                    buf[p + 1] = count
                    r.pos = p + 6
                else:
                    if cur != 0xFF:
                        buf[p + 1] = cur - 1
                    r.pos = p + 6 - struct.unpack_from('>I', buf, p + 2)[0]
        else:
            if b & 0x80:
                rs, d1 = b, r.byte()
            else:
                d1 = b
            if rs & 0xF0 not in (0xC0, 0xD0):
                r.byte()
                if rs & 0xF0 == 0x90:
                    r.vlq()
                    keys.append(d1)
        r.vlq()
    return keys


def song(events, division=480):
    return {'division': division, 'tracks': {0: events}}


def note(t, key, dur=100, vel=100):
    return (t, 'note', 0x90, key, vel, dur)


def via_midi(s):
    notes = []
    return cmf.from_midi(cmf.to_midi(s), notes), notes


# 1. bytes 0xFE where the byte reader reads them: a delta, a duration, a tempo
s = song([(0, 'tempo', 0x07FEFE), note(16128, 60, 16128), (32256, 'end')])
data = cmf.encode(s)
check('0xFE in a delta, a duration and a tempo is written FE FE', data.count(b'\xfe\xfe') >= 4,
      '%d FE FE pairs' % data.count(b'\xfe\xfe'))
check('... and decodes back', cmf.same(cmf.decode(data), s) is None)

# 2. a loop that plays three times (count byte 2): through standard MIDI, and as the player plays it
s = song([note(0, 50), (100, 'loopstart', 0), note(100, 60), note(200, 61), (300, 'loopend', 0, 2), note(300, 70),
          (400, 'end')])
b, notes = via_midi(s)
check('count byte 2 through standard MIDI', cmf.same(b, s) is None)
mid = cmf.to_midi(s)
check('... is written as controller 104 value 3 (plays)', bytes([0xB0, 104, 3]) in mid)
check('... and the player plays the loop three times', play(cmf.encode(s), 0) == [50] + [60, 61] * 3 + [70],
      str(play(cmf.encode(s), 0)))

# 3. counts past 127 plays: controller 105
s = song([(0, 'loopstart', 0), note(0, 60), (100, 'loopend', 0, 199), (100, 'end')])
check('200 plays: controller 105 value 72', bytes([0xB0, 105, 72]) in cmf.to_midi(s))
check('... back to count byte 199', cmf.same(via_midi(s)[0], s) is None)
check('... and the player plays it 200 times', len(play(cmf.encode(s), 0, limit=1000)) == 200)

# 4. nested loops: the inner twice per outer pass, the outer three times
s = song([(0, 'loopstart', 0), note(0, 40), (100, 'loopstart', 1), note(100, 60), (200, 'loopend', 1, 1),
          note(200, 41), (300, 'loopend', 0, 2), (300, 'end')])
check('nested loops through standard MIDI', cmf.same(via_midi(s)[0], s) is None)
check('... and as the player plays them', play(cmf.encode(s), 0) == [40, 60, 60, 41] * 3,
      str(play(cmf.encode(s), 0)))

# 5. a loop end's six raw bytes holding 0xFE (a distance whose low byte is 0xFE): written raw, followed by the player
for k in range(100, 300):
    filler = [(t * 10, 'ch', 0xB0, 7, 100) for t in range(1, k)]
    s = song([(0, 'loopstart', 0)] + [note(0, 60)] + filler + [(k * 10, 'loopend', 0, 1), (k * 10, 'end')])
    data = cmf.encode(s)
    dist = struct.unpack_from('>I', data, data.index(b'\xff\x2d') + 4)[0]
    if dist & 0xFF == 0xFE:
        break
check('a loop distance holding 0xFE (0x%X) written raw and followed' % dist,
      dist & 0xFF == 0xFE and b'\xfe\xfe' not in data[data.index(b'\xff\x2d') + 2:data.index(b'\xff\x2d') + 8] and
      play(data, 0) == [60, 60], str(play(data, 0)))

# 6. what the encoder refuses
for name, ev in (('an empty loop', [note(0, 60), (100, 'loopstart', 0), (100, 'loopend', 0, 0xFF), (100, 'end')]),
                 ('a loop of no length around an event', [(0, 'loopstart', 0), (0, 'ch', 0xB0, 7, 100),
                                                          (0, 'loopend', 0, 0xFF), (100, 'end')]),
                 ('a loop end with no start', [note(0, 60), (100, 'loopend', 0, 0xFF), (100, 'end')])):
    try:
        cmf.encode(song(ev))
        check('refuses %s' % name, False)
    except cmf.CmfError as ex:
        check('refuses %s' % name, True, str(ex))
try:
    cmf.encode(song([note(t, 60) for t in range(0, 9000)] + [(9000, 'end')]))
    check('refuses a song over 0x8000 bytes', False)
except cmf.CmfError as ex:
    check('refuses a song over 0x8000 bytes', True, str(ex))
try:
    cmf.to_midi(song([note(0, 60, vel=0), (100, 'end')]))
    check('to_midi refuses a note of velocity 0', False)
except cmf.CmfError as ex:
    check('to_midi refuses a note of velocity 0', True, str(ex))

# 7. what editors write: a type 0 file with a GM reset, a chunk of another kind, running status on after a meta event,
#    note-offs as note-on velocity 0, the tempo in the track
trk = (b'\x00\xf0\x05\x7e\x7f\x09\x01\xf7' + b'\x00\xff\x51\x03\x07\xa1\x20' + b'\x00\x90\x3c\x64' +
       b'\x00\xff\x03\x01A' + b'\x60\x3c\x00' + b'\x00\xff\x2f\x00')
smf = (b'MThd' + struct.pack('>IHHH', 6, 0, 1, 96) + b'XFIH' + struct.pack('>I', 2) + b'\x00\x00' +
       b'MTrk' + struct.pack('>I', len(trk)) + trk)
notes = []
s = cmf.from_midi(smf, notes)
check('an editor\'s file: the note, its length and the tempo read',
      s['tracks'][0] == [(0, 'tempo', 500000), (0, 'note', 0x90, 0x3C, 0x64, 96), (96, 'end')], str(s['tracks']))
check('... the GM reset, the other chunk and the track name reported',
      any('system exclusive' in n for n in notes) and any("'XFIH' chunk" in n for n in notes) and
      any('meta event 03' in n for n in notes), '; '.join(notes))

# 8. a loop number past 127 (the player drops it) written as a valid data byte
s = song([(0, 'loopstart', 200), note(0, 60), (100, 'loopend', 0, 0xFF), (100, 'end')])
mid = cmf.to_midi(s)
check('a loop number of 200 written as a data byte under 128', bytes([0xB0, 102, 0]) in mid)

print('RESULT: %s' % ('OK' if not failures else 'FAILED (%d)' % len(failures)))
sys.exit(1 if failures else 0)
