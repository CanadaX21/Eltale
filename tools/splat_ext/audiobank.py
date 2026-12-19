"""audiobank.py: splat's `audiobank` segment type, a sound bank file (.ctl) as typed records.

libultra's bank format (PR/libaudio.h; the N64 programming manual's chapter 19): an ALBankFile, its ALBanks, their
ALInstruments, the instruments' ALSounds, and the envelopes, keymaps, wavetables, ADPCM codebooks and loops the sounds
point at. The file stores offsets from its start where the types hold pointers (alBnkfNew turns them into pointers when
the game has loaded it); the segment is linked at address 0, so a pointer written as a record's name is that offset.
Every record is one variable, in the file's order, of the record's type wrapped by BANK_RECORD (src/audio/audiobank.h):
the SDK's instrument compiler (ic) put every record on an 8-byte boundary with zero fill, which the wrapper's
alignment reproduces. A wavetable's sample is named: its base is the sample's label in the bank's sample
table and its length the label's _len symbol (tools/splat_ext/samplebank.py writes the table, linked at address 0 too,
so a label is the sample's offset in it, and the assembler counts each sample's bytes): a sample that changes size moves
the ones after it, and every wavetable follows.

yaml: [start, audiobank, name, prefix, what, tbl, sample prefix]: the C names begin with prefix (gMusicCtl: gMusicCtlInst09,
gMusicCtlInst09Sound3, gMusicCtlEnv03, ...); what is said in the file's comment; tbl is the sample table's segment; the
samples' labels begin with the sample prefix (gMusicSample: gMusicSample00, ...), numbered in the table's order
(samples(), which samplebank.py uses too). Written as assets/<dir>/<name>.audiobank.inc.c, which configure.py compiles as
a C unit; authored changes are kept as the anim type's are (tools/asset_patches.py save <file>).
It stops on anything it cannot represent: a record that is not 8-aligned, overlapping records, bytes between records
that are not zero fill, a codebook not followed by its 8 zero bytes, bytes after the last record but IDO's pad to 16,
a record type it does not know, a raw-sample (type 1) wavetable (the sample tables hold VADPCM samples only; this
game's banks have none), a sample two wavetables play with different lengths, codebooks or loops.
"""
import hashlib
import importlib.util
import struct
from pathlib import Path

from util import options


def _anim():
    path = Path(__file__).resolve().parent / "anim.py"
    spec = importlib.util.spec_from_file_location("eltale_splat_ext_anim_audiobank", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anim = _anim()

# the sound-effect bank's sounds the game names (src/audio/sound_ids.h), for the comments
SFX_NAMES = {0x00: 'SFX_CURSOR', 0x01: 'SFX_DECIDE', 0x02: 'SFX_CANCEL', 0x03: 'SFX_TYPING', 0x04: 'SFX_SPIRIT_GAIN',
             0x08: 'SFX_DOOR_OPEN', 0x09: 'SFX_DOOR_CLOSE', 0x0A: 'SFX_ENEMY_KNOCKED_OUT', 0x0B: 'SFX_HEAL',
             0x13: 'SFX_SPELL_UNDO', 0x17: 'SFX_SWISH', 0x18: 'SFX_HIT', 0x19: 'SFX_MAP_SOURCE_0',
             0x1B: 'SFX_MAP_SOURCE_1', 0x1E: 'SFX_MAP_SOURCE_2', 0x20: 'SFX_MAP_SOURCE_3', 0x21: 'SFX_FOOTSTEP',
             0x35: 'SFX_STAT_GROWTH', 0x3B: 'SFX_ITEM_GET'}


def u32(b, o): return struct.unpack_from('>I', b, o)[0]
def s32(b, o): return struct.unpack_from('>i', b, o)[0]
def u16(b, o): return struct.unpack_from('>H', b, o)[0]
def s16(b, o): return struct.unpack_from('>h', b, o)[0]


def a8(n):
    return (n + 7) & ~7


def walk(c):
    """every record of a bank file (its bytes c), by offset: (kind, size, info); and the number of banks"""
    if c[:2] != b'B1':
        raise ValueError("no B1 revision at the file's start")
    recs = {}        # offset -> (kind, size, info)

    def add(off, kind, size, **info):
        if off % 8:
            raise ValueError(f"{kind} at 0x{off:X} is not on an 8-byte boundary")
        if off in recs:
            if recs[off][0] != kind:
                raise ValueError(f"0x{off:X} read as {recs[off][0]} and {kind}")
            return False
        recs[off] = (kind, size, info)
        return True

    nb = s16(c, 2)
    add(0, 'file', 4 + 4 * nb, banks=[u32(c, 4 + 4 * b) for b in range(nb)])
    for bi, bo in enumerate(recs[0][2]['banks']):
        ni = s16(c, bo)
        perc = u32(c, bo + 8)
        insts = [u32(c, bo + 0xC + 4 * i) for i in range(ni)]
        add(bo, 'bank', 0xC + 4 * ni, index=bi, insts=insts, perc=perc)
        for ii, io in enumerate(insts + ([perc] if perc else [])):
            if not io:
                continue
            ns = s16(c, io + 0xE)
            sounds = [u32(c, io + 0x10 + 4 * k) for k in range(ns)]
            add(io, 'inst', 0x10 + 4 * ns, bank=bi, index=ii if ii < ni else 'perc', sounds=sounds)
            for k, so in enumerate(sounds):
                add(so, 'sound', 0x10, inst=ii if ii < ni else 'perc', slot=k)
                env, km, wt = u32(c, so), u32(c, so + 4), u32(c, so + 8)
                add(env, 'env', 0x10)
                add(km, 'keymap', 6)
                typ = c[wt + 8]
                if typ not in (0, 1):
                    raise ValueError(f"wavetable 0x{wt:X}: type {typ}")
                add(wt, 'wave', 0x14)
                loop, book = u32(c, wt + 0xC), u32(c, wt + 0x10)
                if loop:
                    add(loop, 'loop' if typ == 0 else 'rawloop', 0x2C if typ == 0 else 0xC)
                if typ == 0:
                    if not book:
                        raise ValueError(f"ADPCM wavetable 0x{wt:X} without a book")
                    order, npred = s32(c, book), s32(c, book + 4)
                    add(book, 'book', 8 + 16 * order * npred + 8, order=order, npred=npred)

    # the layout: every byte is a record's, a record's own pad to 8, or IDO's pad of the unit to 16
    pos = 0
    for off in sorted(recs):
        kind, size, info = recs[off]
        if off < pos:
            raise ValueError(f"{kind} at 0x{off:X} overlaps the record before it")
        if any(c[pos:off]):
            raise ValueError(f"non-zero bytes between records at 0x{pos:X}-0x{off:X}")
        if off - pos >= 8:
            raise ValueError(f"a gap of {off - pos} bytes at 0x{pos:X} (more than a record's pad to 8)")
        if kind == 'book' and any(c[off + size - 8:off + size]):
            raise ValueError(f"the codebook at 0x{off:X} is not followed by its 8 zero bytes")
        pos = off + size
    if any(c[pos:]) or len(c) - a8(pos) >= 16 or len(c) % 16:
        raise ValueError(f"bytes after the last record at 0x{pos:X}: not IDO's pad to 16 ({len(c)} bytes)")
    return recs, nb


def _sfx_bank(recs):
    """the sound-effect bank: one bank of one instrument (its sounds are the game's sound numbers)"""
    insts = [r for r in recs.values() if r[0] == 'inst']
    return len(insts) == 1


def names_of(c, recs, nb, P):
    """each record's C name (prefix P), and the names of the records that point at each record"""
    names = {}
    order = sorted(recs)
    counters = {}
    for off in order:
        kind, size, info = recs[off]
        if kind == 'file':
            names[off] = f"{P}BankFile"
        elif kind == 'bank':
            names[off] = f"{P}Bank" if nb == 1 else f"{P}Bank{info['index']}"
        elif kind == 'inst':
            names[off] = f"{P}Percussion" if info['index'] == 'perc' else f"{P}Inst{info['index']:02d}"
        elif kind == 'sound':
            names[off] = (f"{P}Sound{info['slot']:02d}" if _sfx_bank(recs) else
                          f"{P}Inst{info['inst'] if info['inst'] == 'perc' else '%02d' % info['inst']}Sound{info['slot']}")
        else:
            n = counters.get(kind, 0)
            counters[kind] = n + 1
            label = {'env': 'Env', 'keymap': 'KeyMap', 'wave': 'Wave', 'loop': 'Loop', 'rawloop': 'RawLoop',
                     'book': 'Book'}[kind]
            names[off] = f"{P}{label}{n:02d}"
    users = {}
    for off in order:
        kind, size, info = recs[off]
        if kind == 'sound':
            for f in (0, 4, 8):
                users.setdefault(u32(c, off + f), []).append(names[off])
        if kind == 'wave':
            for f in (0xC, 0x10):
                t = u32(c, off + f)
                if t:
                    users.setdefault(t, []).append(names[off])
    return names, users


def samples(c, recs):
    """the bank's samples in its sample table's order (by offset), each a dict: index, base, len, the offsets of the
    wavetables that play it, its codebook (order, npredictors, coefficients) and its loop (start, end, count, state)
    or None. A sample's index in this list is its identity: its label is the sample prefix and the index (gMusicSample05),
    which this type and samplebank.py both write. Every wavetable of one sample must agree on its length, codebook and
    loop: a sample has one encoding."""
    by_base = {}
    for off in sorted(recs):
        if recs[off][0] != 'wave':
            continue
        base, ln, typ = u32(c, off), s32(c, off + 4), c[off + 8]
        if typ != 0:
            raise ValueError(f"wavetable 0x{off:X}: a raw (type {typ}) sample, which the sample table does not hold")
        loop, book = u32(c, off + 0xC), u32(c, off + 0x10)
        s = by_base.setdefault(base, dict(base=base, len=ln, waves=[], book_off=book, loop_off=loop))
        if (s['len'], s['book_off'], s['loop_off']) != (ln, book, loop):
            raise ValueError(f"the sample at 0x{base:X} is played with two lengths, codebooks or loops "
                             f"(wavetables 0x{s['waves'][0]:X} and 0x{off:X})")
        s['waves'].append(off)
    out = []
    for i, base in enumerate(sorted(by_base)):
        s = by_base[base]
        bo = s['book_off']
        order, npred = s32(c, bo), s32(c, bo + 4)
        book = (order, npred, [s16(c, bo + 8 + 2 * k) for k in range(8 * order * npred)])
        loop = None
        if s['loop_off']:
            lo = s['loop_off']
            loop = dict(start=u32(c, lo), end=u32(c, lo + 4), count=u32(c, lo + 8),
                        state=[s16(c, lo + 12 + 2 * k) for k in range(16)])
        out.append(dict(index=i, base=base, len=s['len'], waves=s['waves'], book=book, loop=loop))
    return out


def sample_rate(c, recs):
    """the bank's sampleRate (ALBank), as the ROM holds it: 22,050 for the music bank, 44,100 for the sound effects'.
    The game's sound player reads no bank's rate: an effect's sample plays at the audio library's output rate times
    the sound's pitch (docs/AUDIO.md). The extracted WAVs are written at tools/vadpcm.py's PLAYBACK_RATE."""
    rates = {s32(c, off + 4) for off, (kind, size, info) in recs.items() if kind == 'bank'}
    if len(rates) != 1:
        raise ValueError(f"the file's banks have {len(rates)} sample rates")
    return rates.pop()


class N64SegAudiobank(anim.N64SegAnim):
    SUFFIX = "audiobank"
    WHAT = "a sound bank file (.ctl)"
    WRITER = "tools/splat_ext/audiobank.py"

    def cache(self):
        files = [self.patch_path(), Path(__file__).resolve(), options.opts.base_path / "src" / "audio" / "audiobank.h"]
        digest = hashlib.sha1()
        for p in files:
            digest.update(str(p).encode() + (p.read_bytes() if p.is_file() else b"<none>"))
        return (self.yaml, self.rom_end, digest.hexdigest())

    def render(self, rom_bytes: bytes) -> str:
        args = [a for a in (self.args or []) if isinstance(a, str)]
        if len(args) < 4:
            raise ValueError("yaml: [start, audiobank, name, prefix, what, tbl, sample prefix]")
        P, what, tbl, SP = args[0], args[1], args[2], args[3]
        c = bytes(rom_bytes[self.rom_start:self.rom_end])
        recs, nb = walk(c)
        names, users = names_of(c, recs, nb, P)
        order = sorted(recs)
        label = {s['base']: f"{SP}{s['index']:02d}" for s in samples(c, recs)}

        # types: one typedef per shape
        typedefs = {}

        def tname(kind, info, off):
            if kind == 'file':
                key = ('BankFileRec%d' % nb, 'BANK_RECORD(AL_BANK_FILE(%d))' % nb)
            elif kind == 'bank':
                n = len(info['insts'])
                key = ('BankRec%d' % n, 'BANK_RECORD(AL_BANK(%d))' % n)
            elif kind == 'inst':
                n = len(info['sounds'])
                key = ('InstrumentRec%d' % n, 'BANK_RECORD(AL_INSTRUMENT(%d))' % n)
            elif kind == 'book':
                key = ('BookRec%dx%d' % (info['order'], info['npred']),
                       'BANK_RECORD(AL_ADPCM_BOOK(%d, %d))' % (info['order'], info['npred']))
            else:
                t = {'sound': 'ALSound', 'env': 'ALEnvelope', 'keymap': 'ALKeyMap', 'wave': 'ALWaveTable',
                     'loop': 'ALADPCMloop', 'rawloop': 'ALRawLoop'}[kind]
                key = (t.replace('AL', 'Bank', 1) + 'Rec' if t != 'ALADPCMloop' else 'BankLoopRec',
                       'BANK_RECORD(%s)' % t)
            typedefs[key[0]] = key[1]
            return key[0]

        types = {off: tname(*recs[off][::2], off) for off in order}

        def ptr(t, off):
            return 'NULL' if off == 0 else f"({t}*)&{names[off]}"

        lines = []
        lines += [
            f"/* {self.name}: {what}, the bank file (.ctl) at ROM 0x{self.rom_start:X}-0x{self.rom_end:X} of the original,",
            f"   as typed records ({self.WRITER} writes this file from the ROM). The format, the address-0 link and the",
            f"   8-byte records: src/audio/audiobank.h. {len(recs)} records in the file's order; a wavetable's sample is its",
            f"   label in {tbl} ({SP}NN, linked at address 0: its offset there) and the label's _len symbol (its length).",
            f"   To keep a change: python3 tools/asset_patches.py save <this file> (./configure rewrites it from the ROM). */",
            '#include "audio/audiobank.h"', '']
        for tn, decl in typedefs.items():
            lines.append(f"typedef {decl} {tn};")
        lines.append('')
        for off in order:
            lines.append(f"extern {types[off]} {names[off]};")
        lines.append('')
        lines.append(f"/* the samples ({tbl}, tools/splat_ext/samplebank.py): each label's address is the sample's offset "
                     f"in the table, its _len symbol's its length */")
        for base in sorted(label):
            lines.append(f"extern u8 {label[base]}[];")
            lines.append(f"extern u8 {label[base]}_len[];")
        lines.append('')
        for off in order:
            kind, size, info = recs[off]
            n, t = names[off], types[off]
            used = sorted(set(users.get(off, [])))
            if kind == 'file':
                body = '{ BANK_REVISION_B1, %d, { %s } }' % (nb, ', '.join(ptr('ALBank', b) for b in info['banks']))
                lines.append(f"{t} {n} = {{ {body} }};")
            elif kind == 'bank':
                lines.append(f"/* instCount, flags (0: offsets), pad, sampleRate, percussion, instArray */")
                insts = ',\n      '.join(ptr('ALInstrument', i) for i in info['insts'])
                lines.append(f"{t} {n} = {{ {{ {len(info['insts'])}, {c[off + 2]}, {c[off + 3]}, {s32(c, off + 4)}, "
                             f"{ptr('ALInstrument', info['perc'])}, {{\n      {insts} }} }} }};")
            elif kind == 'inst':
                b = c[off:off + 12]
                sounds = ', '.join(ptr('ALSound', s) for s in info['sounds'])
                lines.append(f"/* volume, pan, priority, flags; trem type, rate, depth, delay; vib type, rate, depth, "
                             f"delay; bendRange, soundCount, soundArray */")
                lines.append(f"{t} {n} = {{ {{ {b[0]}, {b[1]}, {b[2]}, {b[3]}, {b[4]}, {b[5]}, {b[6]}, {b[7]}, {b[8]}, "
                             f"{b[9]}, {b[10]}, {b[11]}, {s16(c, off + 12)}, {len(info['sounds'])}, {{ {sounds} }} }} }};")
            elif kind == 'sound':
                note = ''
                if _sfx_bank(recs):
                    note = f" /* sound 0x{info['slot']:02X}{': ' + SFX_NAMES[info['slot']] if info['slot'] in SFX_NAMES else ''} */"
                lines.append(f"{t} {n} = {{ {{ {ptr('ALEnvelope', u32(c, off))}, {ptr('ALKeyMap', u32(c, off + 4))}, "
                             f"{ptr('ALWaveTable', u32(c, off + 8))}, {c[off + 12]}, {c[off + 13]}, {c[off + 14]} }} }};"
                             f"{note}")
            elif kind == 'env':
                lines.append(f"{t} {n} = {{ {{ {s32(c, off)}, {s32(c, off + 4)}, {s32(c, off + 8)}, {c[off + 12]}, "
                             f"{c[off + 13]} }} }};   /* attack, decay, release (microseconds); attack, decay volume; "
                             f"{', '.join(used)} */")
            elif kind == 'keymap':
                k = c[off:off + 6]
                lines.append(f"{t} {n} = {{ {{ {k[0]}, {k[1]}, {k[2]}, {k[3]}, {k[4]}, {struct.unpack('b', k[5:6])[0]} }} }};"
                             f"   /* velocity {k[0]}-{k[1]}, keys {k[2]}-{k[3]}, keyBase {k[4]}, detune; {', '.join(used)} */")
            elif kind == 'wave':
                base, ln, typ, fl = u32(c, off), s32(c, off + 4), c[off + 8], c[off + 9]
                loop, book = u32(c, off + 0xC), u32(c, off + 0x10)
                lab = label[base]
                lines.append(f"{t} {n} = {{ {{ (u8*){lab}, (s32){lab}_len, {'AL_ADPCM_WAVE' if typ == 0 else 'AL_RAW16_WAVE'}, "
                             f"{fl}, {{ {{ {ptr('ALADPCMloop', loop)}, {ptr('ALADPCMBook', book) if typ == 0 else 'NULL'} }} }} }} }};"
                             f"   /* {lab}: at 0x{base:X} in the original's .tbl, {ln} bytes; {', '.join(used)} */")
            elif kind == 'loop':
                st = ', '.join(str(s16(c, off + 12 + 2 * i)) for i in range(16))
                cnt = u32(c, off + 8)
                lines.append(f"{t} {n} = {{ {{ {u32(c, off)}, {u32(c, off + 4)}, {'0x%X' % cnt if cnt >= 0x80000000 else cnt}, "
                             f"{{ {st} }} }} }};   /* start, end, count (0xFFFFFFFF: forever), state; {', '.join(used)} */")
            elif kind == 'rawloop':
                cnt = u32(c, off + 8)
                lines.append(f"{t} {n} = {{ {{ {u32(c, off)}, {u32(c, off + 4)}, {'0x%X' % cnt if cnt >= 0x80000000 else cnt} }} }};")
            elif kind == 'book':
                o, p = info['order'], info['npred']
                coef = [s16(c, off + 8 + 2 * i) for i in range(8 * o * p)]
                rows = ',\n      '.join(', '.join(str(v) for v in coef[i:i + 8]) for i in range(0, len(coef), 8))
                lines.append(f"/* order {o}, {p} predictors of 8 coefficients; {', '.join(used)} */")
                lines.append(f"{t} {n} = {{ {{ {o}, {p}, {{\n      {rows} }}, {{ 0, 0, 0, 0 }} }} }};")
        return "\n".join(lines) + "\n"
