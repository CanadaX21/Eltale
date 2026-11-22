#!/usr/bin/env python3
"""cmf.py: a song in libultra's compressed MIDI (the music's format) to and from a standard MIDI file.

    python3 tools/cmf.py decode SONG.cmf SONG.mid
    python3 tools/cmf.py encode SONG.mid SONG.cmf
    python3 tools/cmf.py check SONG.cmf...          (each song: decode, standard MIDI, encode, decode; same events?)

The format is the N64 programming manual's 19.4, as the game's own player reads it (alCSeqNextEvent and the byte
reader before it, in the SDK code at 0x8003BC30):
  - A header of 16 track offsets (0: no track) and the division, big-endian, then the tracks. Each track holds one
    channel's events, each after its delta time (a variable-length number).
  - A note-on carries its duration (a variable-length number) and there are no note-offs. Program change and channel
    pressure take one data byte, the other channel messages two. Running status holds, but not across a meta event or
    a loop mark.
  - Meta events: tempo FF 51 tt tt tt; end of track FF 2F; loop start FF 2E nn FF (nn the loop number, which the
    player reads and drops); loop end FF 2D cc cc dddddddd. The loop end's six bytes are read directly, not through
    the byte reader. cc is the count
    (the file holds it twice: the count and the current count). At a loop end the player exits when the current count
    is 0, restoring it; otherwise it decrements it (unless it is 0xFF) and goes back dddddddd bytes from the end of the
    loop end to the start of the event after the loop start. So a count byte c plays the loop c + 1 times, and 0xFF
    plays it forever.
  - Pattern compression: FE hh ll nn repeats nn bytes from hhll bytes before the FE; FE FE is a literal FE. Every byte
    the byte reader reads may be one; the loop end's six may not.

Standard MIDI (type 1, the song's division): one track for each of the song's tracks, opening with a channel prefix
(FF 20) that names its channel, its events at their times, a note as a note-on and a note-off (velocity 0x40) its
duration later; tempo as the tempo meta event. Loops are the controllers the SDK's midicomp reads (the manual's 20.5):
102 starts loop n (its value), 103 ends loop n, and 104 (counts 0-127) or 105 (counts 128-255, value + 128) set the
count: in the manual's words it "specifies the number of times the looped section should play", 0, the default,
loops forever, and once set it holds for the loops after it until changed. So a count of n is written as the byte
n - 1 and 0 as 0xFF. A decoded loop end is written as its count's controller and then 103.

The encoder writes no pattern compression (larger songs than the originals): it refuses a song over 0x8000 bytes,
the game's music buffer (InitMusicPlayer). It refuses what the player cannot play: a system message other than
system exclusive, a loop end with no start, a loop with no event inside it or one that takes no time (the manual
asks for an event between a loop's start and end; a forever loop of no length would never let time pass), a note
with no end. It reports what it leaves out: system exclusive (an editor's GM or GS reset, say), meta events other
than tempo (names, texts, time and key signatures), chunks other than tracks, note-off velocities, a note-off with
no note. It reads running status on after a meta or system exclusive event, as some editors write it. The original
songs stay as they are: this is for edited and new songs, not for the original build.
"""
import struct
import sys

LIMIT = 0x8000          # the music slots' buffer (InitMusicPlayer)


class CmfError(Exception):
    pass


# ---------------------------------------------------------------------------------------- compressed MIDI: decoding --
class TrackReader:
    """the byte reader: expands FE hh ll nn patterns and FE FE, as the player does"""
    def __init__(self, data, pos):
        self.data, self.pos, self.bptr, self.blen = data, pos, 0, 0

    def byte(self):
        d = self.data
        if self.blen:
            b = d[self.bptr]
            self.bptr += 1
            self.blen -= 1
            return b
        b = d[self.pos]
        self.pos += 1
        if b == 0xFE:
            n = d[self.pos]
            self.pos += 1
            if n == 0xFE:
                return 0xFE
            lo, ln = d[self.pos], d[self.pos + 1]
            self.pos += 2
            self.bptr = self.pos - ((n << 8) | lo) - 4
            self.blen = ln
            if self.bptr < 0 or ln == 0:
                raise CmfError('a pattern at 0x%X reaches outside the song' % (self.pos - 4))
            b = d[self.bptr]
            self.bptr += 1
            self.blen -= 1
        return b

    def vlq(self):
        v = 0
        while True:
            b = self.byte()
            v = (v << 7) | (b & 0x7F)
            if not b & 0x80:
                return v


def decode(data, notes=None):
    """{'division': n, 'tracks': {index: [event, ...]}}. An event is a tuple, its time first:
    (t, 'note', status, key, velocity, duration), (t, 'ch', status, data...), (t, 'tempo', microseconds per quarter),
    (t, 'loopstart', number), (t, 'loopend', the loop start it goes back to (0 the track's first), count byte),
    (t, 'end',). The player reads a loop start's number and drops it: a loop end goes back to a place, so two starts
    may share a number. A loop end that goes back to no loop start but follows a loop that plays forever (so the
    player never reaches it) is left out, with a line in notes; any other stops the decoding."""
    notes = notes if notes is not None else []
    if len(data) < 0x44:
        raise CmfError('shorter than its header')
    offs = struct.unpack_from('>16I', data, 0)
    division = struct.unpack_from('>I', data, 0x40)[0]
    tracks = {}
    for i, off in enumerate(offs):
        if not off:
            continue
        if not 0x44 <= off < len(data):
            raise CmfError('track %d at 0x%X lies outside the song' % (i, off))
        r = TrackReader(data, off)
        ev, t, rs = [], 0, 0
        starts = {}          # the position after each loop start mark -> its number
        ends = []            # (index in ev, target position)
        t += r.vlq()
        while True:
            b = r.byte()
            if b == 0xFF:
                typ = r.byte()
                rs = 0
                if typ == 0x51:
                    ev.append((t, 'tempo', (r.byte() << 16) | (r.byte() << 8) | r.byte()))
                elif typ == 0x2F:
                    ev.append((t, 'end'))
                    break
                elif typ == 0x2E:
                    if r.blen:
                        raise CmfError('track %d: a loop start inside a pattern' % i)
                    n = r.byte()
                    if r.byte() != 0xFF:
                        raise CmfError('track %d: a loop start not closed by FF' % i)
                    starts[r.pos] = len(starts)
                    ev.append((t, 'loopstart', n))
                elif typ == 0x2D:
                    if r.blen:
                        raise CmfError('track %d: a loop end inside a pattern' % i)
                    p = r.pos
                    count, cur = data[p], data[p + 1]
                    diff = struct.unpack_from('>I', data, p + 2)[0]
                    if cur != count:
                        raise CmfError('track %d: a loop end whose current count is not its count' % i)
                    r.pos = p + 6
                    ends.append((len(ev), r.pos - diff))
                    ev.append((t, 'loopend', None, count))
                else:
                    raise CmfError('track %d: meta event %02X, which the player does not read' % (i, typ))
            else:
                if b & 0x80:
                    status, d1 = b, r.byte()
                    rs = status
                else:
                    if not rs:
                        raise CmfError('track %d: running status with no status' % i)
                    status, d1 = rs, b
                kind = status & 0xF0
                if kind == 0xF0:
                    raise CmfError('track %d: system message %02X' % (i, status))
                if kind in (0xC0, 0xD0):
                    ev.append((t, 'ch', status, d1))
                else:
                    d2 = r.byte()
                    if kind == 0x90:
                        ev.append((t, 'note', status, d1, d2, r.vlq()))
                    else:
                        ev.append((t, 'ch', status, d1, d2))
            t += r.vlq()
        drop = set()
        for k, target in ends:
            tt, _, _, count = ev[k]
            if target in starts:
                ev[k] = (tt, 'loopend', starts[target], count)
            elif any(e[1] == 'loopend' and e[3] == 0xFF for e in ev[:k] if e[2] is not None):
                drop.add(k)
                notes.append('track %d: left out an unreachable loop end at tick %d (after a loop that plays forever) '
                             'that goes back to no loop start' % (i, tt))
            else:
                raise CmfError('track %d: a loop end that goes back to no loop start' % i)
        tracks[i] = [e for k, e in enumerate(ev) if k not in drop]
    return {'division': division, 'tracks': tracks}


# ---------------------------------------------------------------------------------------- compressed MIDI: encoding --
def _vlq(v):
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append(0x80 | (v & 0x7F))
        v >>= 7
    return bytes(reversed(out))


def encode(song):
    """the song (decode's form) as compressed MIDI with no pattern compression"""
    tracks = song['tracks']
    body = bytearray()
    offs = [0] * 16
    for i in sorted(tracks):
        if not 0 <= i < 16:
            raise CmfError('track %d: the format has 16' % i)
        offs[i] = 0x44 + len(body)
        out = bytearray()

        def put(bs):                       # bytes the byte reader reads: FE written twice
            for b in bs:
                out.append(b)
                if b == 0xFE:
                    out.append(0xFE)
        # each loop start, by its order in the track: (the position after it, its time, the events before it)
        starts, t, rs, played = [], 0, 0, 0
        ev = tracks[i]
        if not ev or ev[-1][1] != 'end' or any(e[1] == 'end' for e in ev[:-1]):
            raise CmfError('track %d: not one end, last' % i)
        for e in ev:
            if e[0] < t:
                raise CmfError('track %d: events out of time order' % i)
            put(_vlq(e[0] - t))
            t = e[0]
            k = e[1]
            if k in ('note', 'ch', 'tempo'):
                played += 1
            if k in ('note', 'ch'):
                status, rest = e[2], e[3:]
                if status != rs:
                    put([status])
                rs = status
                if k == 'note':
                    put([rest[0], rest[1]])
                    put(_vlq(rest[2]))
                else:
                    put(rest)
            elif k == 'tempo':
                put([0xFF, 0x51, (e[2] >> 16) & 0xFF, (e[2] >> 8) & 0xFF, e[2] & 0xFF])
                rs = 0
            elif k == 'loopstart':
                put([0xFF, 0x2E, e[2], 0xFF])
                starts.append((len(out), t, played))
                rs = 0
            elif k == 'loopend':
                if not 0 <= e[2] < len(starts):
                    raise CmfError('track %d: a loop ends before it starts' % i)
                at, t0, played0 = starts[e[2]]
                if played == played0 or t == t0:
                    raise CmfError('track %d: the loop ending at tick %d holds no event or takes no time' % (i, t))
                put([0xFF, 0x2D])
                end = len(out) + 6
                out += bytes([e[3], e[3]]) + struct.pack('>I', end - at)   # read directly: no escape
                rs = 0
            elif k == 'end':
                put([0xFF, 0x2F])
        body += out
    data = struct.pack('>16I', *offs) + struct.pack('>I', song['division']) + bytes(body)
    if len(data) > LIMIT:
        raise CmfError('%d bytes: longer than the music slots\' 0x8000-byte buffer' % len(data))
    return data


# --------------------------------------------------------------------------------------------- standard MIDI files --
def _count_controllers(count_byte):
    """a loop end's count byte as the controllers midicomp reads: 104 (plays 0-127) or 105 (plays - 128)"""
    plays = 0 if count_byte == 0xFF else count_byte + 1
    return (104, plays) if plays < 128 else (105, plays - 128)


def to_midi(song):
    """type 1, one track a song track; at one time the note-offs come first, then the song's events in its order"""
    chunks = []
    for i in sorted(song['tracks']):
        ev = song['tracks'][i]
        chans = {e[2] & 0xF for e in ev if e[1] in ('note', 'ch')}
        ch = chans.pop() if len(chans) == 1 else i & 0xF
        # each loop start its own controller value: its number, or the lowest free one where an earlier start of the
        # track has it or it is past a data byte's 127 (the player drops the number; a loop end names its start by
        # this value)
        mnum, used = [], set()
        for e in ev:
            if e[1] == 'loopstart':
                v = e[2] if e[2] not in used and e[2] < 128 else min(set(range(128)) - used)
                used.add(v)
                mnum.append(v)
        timed = []                         # (time, rank, sequence, bytes)
        for n, e in enumerate(ev):
            t, k = e[0], e[1]
            if k == 'note' and not e[4]:
                raise CmfError('track %d: a note of velocity 0 at tick %d, which standard MIDI reads as a note-off'
                               % (i, t))
            if k == 'note':
                timed.append((t, 1, n, bytes([e[2], e[3], e[4]])))
                # a note-off goes before the events of its time (a note of the same key may start then), but a note
                # of no duration ends right after its own note-on
                off = (t + e[5], 0, n) if e[5] else (t, 1, n + 0.5)
                timed.append(off + (bytes([0x80 | (e[2] & 0xF), e[3], 0x40]),))
            elif k == 'ch':
                timed.append((t, 1, n, bytes(e[2:])))
            elif k == 'tempo':
                timed.append((t, 1, n, bytes([0xFF, 0x51, 3]) + struct.pack('>I', e[2])[1:]))
            elif k == 'loopstart':
                timed.append((t, 1, n, bytes([0xB0 | ch, 102, mnum[sum(1 for x in ev[:n] if x[1] == 'loopstart')]])))
            elif k == 'loopend':
                cc, v = _count_controllers(e[3])
                timed.append((t, 1, n, bytes([0xB0 | ch, cc, v, 0x00, 0xB0 | ch, 103, mnum[e[2]]])))
            elif k == 'end':
                timed.append((t, 2, n, None))
        timed.sort(key=lambda x: (x[0], x[1], x[2]))
        # the channel prefix meta event: the track's meta events (its tempo events) belong to this channel, also in a
        # track with no channel events (a song track of tempo events only)
        timed.insert(0, (0, -1, -1, bytes([0xFF, 0x20, 1, ch])))
        out, now = bytearray(), 0
        end_t = max(x[0] for x in timed)
        for t, rank, n, bs in timed:
            if bs is None:
                continue
            out += _vlq(t - now)
            now = t
            out += bs
        out += _vlq(end_t - now) + bytes([0xFF, 0x2F, 0])
        chunks.append(b'MTrk' + struct.pack('>I', len(out)) + bytes(out))
    return b'MThd' + struct.pack('>IHHH', 6, 1, len(chunks), song['division']) + b''.join(chunks)


def from_midi(data, notes=None):
    """a standard MIDI file (type 0 or 1, ticks per quarter) as a song: channel n's events go to track n, a MIDI track's
    tempo events to the track of its channel prefix, else of its one channel, else of the song's lowest channel; the
    loop controllers become loop marks. notes: a list that gets a line for each kind of thing left out."""
    notes = notes if notes is not None else []
    if data[:4] != b'MThd':
        raise CmfError('not a standard MIDI file')
    hlen, fmt, ntrk, division = struct.unpack_from('>IHHH', data, 4)
    if fmt not in (0, 1) or division & 0x8000:
        raise CmfError('format %d, division 0x%X: only types 0 and 1 in ticks per quarter' % (fmt, division))
    pos, raw, left_out = 8 + hlen, [], {}
    while len(raw) < ntrk:                 # chunks of another kind are skipped, as the format asks
        if pos + 8 > len(data):
            raise CmfError('%d track chunks, the header says %d' % (len(raw), ntrk))
        kind, ln = data[pos:pos + 4], struct.unpack_from('>I', data, pos + 4)[0]
        if kind == b'MTrk':
            raw.append(data[pos + 8:pos + 8 + ln])
        else:
            left_out['a %r chunk' % kind.decode('latin-1')] = left_out.get('a %r chunk' % kind.decode('latin-1'), 0) + 1
        pos += 8 + ln
    parsed, prefixes, channels = [], [], set()
    for tn, tr in enumerate(raw):
        p, t, rs, evs, prefix = 0, 0, 0, [], None

        def vlq():
            nonlocal p
            v = 0
            while True:
                b = tr[p]
                p += 1
                v = (v << 7) | (b & 0x7F)
                if not b & 0x80:
                    return v
        while p < len(tr):
            t += vlq()
            b = tr[p]
            if b == 0xFF:
                typ, p = tr[p + 1], p + 2
                ln = vlq()
                body, p = tr[p:p + ln], p + ln
                if typ == 0x51:
                    evs.append((t, 'tempo', (body[0] << 16) | (body[1] << 8) | body[2]))
                elif typ == 0x20 and ln == 1 and prefix is None:
                    prefix = body[0] & 0xF                 # the channel prefix: this track's meta events' channel
                elif typ == 0x2F:
                    evs.append((t, 'eot'))
                    break
                else:
                    left_out['meta event %02X' % typ] = left_out.get('meta event %02X' % typ, 0) + 1
                # running status read on after it: the format cancels it here, but some editors carry it on
            elif b in (0xF0, 0xF7):
                p += 1
                ln = vlq()
                p += ln
                left_out['system exclusive'] = left_out.get('system exclusive', 0) + 1
            elif b > 0xF0:
                raise CmfError('MIDI track %d: system message %02X, which the player cannot play' % (tn, b))
            else:
                if b & 0x80:
                    status, p = b, p + 1
                    rs = status
                else:
                    if not rs:
                        raise CmfError('MIDI track %d: running status with no status' % tn)
                    status = rs
                kind = status & 0xF0
                n = 1 if kind in (0xC0, 0xD0) else 2
                d, p = tr[p:p + n], p + n
                evs.append((t, 'msg', status) + tuple(d))
                channels.add(status & 0xF)
        parsed.append(evs)
        prefixes.append(prefix)
    if not channels:
        raise CmfError('no channel events')
    tracks = {}
    for tn, evs in enumerate(parsed):
        own = {e[2] & 0xF for e in evs if e[1] == 'msg'}
        meta_ch = prefixes[tn] if prefixes[tn] is not None else own.pop() if len(own) == 1 else min(channels)
        for seq, e in enumerate(evs):
            ch = e[2] & 0xF if e[1] == 'msg' else meta_ch
            tracks.setdefault(ch, []).append((e[0], tn, seq) + e[1:])
    song = {}
    for ch, evs in sorted(tracks.items()):
        evs.sort(key=lambda x: (x[0], x[1], x[2]))
        out, open_notes, count, started, end_t = [], {}, 0, {}, 0     # started: loop number -> its start's order
        for e in evs:
            t, k = e[0], e[3]
            end_t = max(end_t, t)
            if k == 'eot':
                continue
            if k == 'tempo':
                out.append([t, 'tempo', e[4]])
                continue
            status, d = e[4], e[5:]
            kind = status & 0xF0
            if kind == 0x90 and d[1]:
                ev = [t, 'note', status, d[0], d[1], None]
                open_notes.setdefault((status & 0xF, d[0]), []).append(ev)
                out.append(ev)
            elif kind == 0x80 or (kind == 0x90 and not d[1]):
                q = open_notes.get((status & 0xF, d[0]))
                if not q:
                    left_out['a note-off with no note'] = left_out.get('a note-off with no note', 0) + 1
                    continue
                ev = q.pop(0)
                ev[5] = t - ev[0]
                if kind == 0x80 and d[1] != 0x40:
                    left_out['note-off velocities'] = left_out.get('note-off velocities', 0) + 1
            elif kind == 0xB0 and d[0] == 102:
                out.append([t, 'loopstart', d[1]])
                started[d[1]] = sum(1 for x in out if x[1] == 'loopstart') - 1   # a later start of a number wins
            elif kind == 0xB0 and d[0] in (104, 105):
                count = d[1] + (128 if d[0] == 105 else 0)
            elif kind == 0xB0 and d[0] == 103:
                if d[1] not in started:
                    raise CmfError('channel %d: loop %d ends before it starts' % (ch, d[1]))
                out.append([t, 'loopend', started[d[1]], 0xFF if count == 0 else count - 1])
            else:
                out.append([t, 'ch', status] + list(d))
        if any(ev[5] is None for q in open_notes.values() for ev in q):
            raise CmfError('channel %d: a note with no end' % ch)
        out.append([end_t, 'end'])
        song[ch] = [tuple(x) for x in out]
    notes += ['left out: %s x%d' % (k, v) for k, v in sorted(left_out.items())]
    return {'division': division, 'tracks': song}


# ------------------------------------------------------------------------------------------------------- the checks --
def same(a, b):
    """the two songs' events per track, in order (the first difference, or None). A loop start's number is not
    compared (the player reads it and drops it); which start each loop end goes back to is."""
    norm = lambda ev: [e[:2] if e[1] == 'loopstart' else e for e in ev]
    if a['division'] != b['division']:
        return 'division %d / %d' % (a['division'], b['division'])
    if sorted(a['tracks']) != sorted(b['tracks']):
        return 'tracks %s / %s' % (sorted(a['tracks']), sorted(b['tracks']))
    for i in a['tracks']:
        x, y = norm(a['tracks'][i]), norm(b['tracks'][i])
        for n, (e1, e2) in enumerate(zip(x, y)):
            if e1 != e2:
                return 'track %d event %d: %r / %r' % (i, n, e1, e2)
        if len(x) != len(y):
            return 'track %d: %d / %d events' % (i, len(x), len(y))
    return None


def main(argv):
    if len(argv) < 2 or argv[0] not in ('decode', 'encode', 'check'):
        sys.exit(__doc__)
    try:
        if argv[0] == 'decode':
            notes = []
            song = decode(open(argv[1], 'rb').read(), notes)
            open(argv[2], 'wb').write(to_midi(song))
            for n in notes:
                print(n)
        elif argv[0] == 'encode':
            notes = []
            data = encode(from_midi(open(argv[1], 'rb').read(), notes))
            open(argv[2], 'wb').write(data)
            for n in notes:
                print(n)
            print('%s: %d bytes (the music buffer holds %d)' % (argv[2], len(data), LIMIT))
        else:
            bad = 0
            for path in argv[1:]:
                orig = open(path, 'rb').read()
                notes = []
                a = decode(orig, notes)
                b = from_midi(to_midi(a), notes)
                data = encode(b)
                c = decode(data)
                diff = same(a, b) or same(a, c)
                n = sum(len(v) for v in a['tracks'].values())
                print('%s %s: %d tracks, %d events; %d bytes, encoded %d%s%s' % (
                    'FAIL' if diff else 'OK  ', path, len(a['tracks']), n, len(orig), len(data),
                    ('; ' + diff) if diff else '', ('; ' + '; '.join(notes)) if notes else ''))
                bad += bool(diff)
            print('RESULT: %s (%d songs, %d with a difference)' % ('OK' if not bad else 'FAILED', len(argv) - 1, bad))
            return 1 if bad else 0
    except CmfError as ex:
        sys.exit('cmf.py: %s' % ex)
    except (IndexError, struct.error):
        sys.exit('cmf.py: the file ends early or is not well formed')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
