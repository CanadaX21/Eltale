#!/usr/bin/env python3
"""asset_files.py: the files that ./configure writes into assets/, each with the identity that stays its own (docs/CATALOGUE.md,
"Identity"). What there is, and where it stands, eltail.jp.yaml says, piece by piece; which identity a piece has,
tools/asset_ids.tsv says, by the piece's first byte in the original ROM and its kind. So a file may get another name or
another folder, or its piece another segment, and it is still the same file to everything that goes by its identity:
your kept changes (tools/asset_patches.py) and the index (tools/asset_index.py).

    .venv/bin/python3 tools/asset_files.py write    the list for this tree, assets/.files.tsv (./configure runs it)
    .venv/bin/python3 tools/asset_files.py check    every file has one identity, and every identity its file
    .venv/bin/python3 tools/asset_files.py mint     an identity for each file without one (appends to tools/asset_ids.tsv)

The other tools read the list with read(), which needs the standard library alone; the commands read the configuration with
PyYAML, which the build's .venv holds."""
import bisect
import collections
import hashlib
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CONFIG, REGISTRY, LIST, BASEROM = 'eltail.jp.yaml', 'tools/asset_ids.tsv', 'assets/.files.tsv', 'baserom.jp.z64'
RECORDS = 'assets/.records.tsv'
COLUMNS = ('id', 'path', 'kind', 'segment', 'rom', 'size')
File = collections.namedtuple('File', COLUMNS)

# a piece's type in the configuration -> (its file's ending, its kind). An image of a colour table is a palette, the others
# are textures. The kinds are few on purpose: an identity's kind never changes, the way a piece is written may.
IMAGES = {'rgba16', 'rgba32', 'ci4', 'ci8', 'ci4tex', 'ci8tex', 'i4', 'i8', 'ia4', 'ia8', 'ia16'}
TYPES = {'gfx': ('.gfx.inc.c', 'display-list'), 'vtx': ('.vtx.inc.c', 'vertices'), 'bin': ('.bin', 'raw'),
         'dialogue': ('.dialogue.txt', 'text'), 'npcnames': ('.npcnames.txt', 'text'),
         'seqbank': ('.seqbank.s', 'table'), 'samplebank': ('.samplebank.s', 'table')}
for _t in ('anim', 'records', 'maprecords', 'spellrecords', 'npcrecords', 'gfxrecords', 'textrecords', 'audiobank'):
    TYPES[_t] = ('.%s.inc.c' % _t, 'records')
# the pictures that a records unit holds (`images`, tools/splat_ext/anim.py): kind -> (the file's ending, bits per texel)
PNG_KINDS = {'ci4': ('.ci4.png', 4), 'ci8': ('.ci8.png', 8), 'tlut': ('.tlut.rgba16.png', 16), 'i8': ('.i8.png', 8),
             'rgba16': ('.rgba16.png', 16)}
KINDS = ('texture', 'palette', 'display-list', 'vertices', 'records', 'text', 'table', 'sound', 'song', 'raw')


def read(root='.'):
    """the list that the last ./configure wrote, as File rows; none where there is none"""
    p = os.path.join(root, LIST)
    if not os.path.isfile(p):
        return []
    with open(p, encoding='utf-8') as f:
        rows = [l.rstrip('\n').split('\t') for l in f if not l.startswith('#')]
    return [File(r[0] or None, r[1], r[2], r[3], int(r[4], 16), int(r[5], 16)) for r in rows]


def read_records(root='.'):
    """{record name: its first byte in the original ROM}, as the last ./configure wrote it down"""
    p = os.path.join(root, RECORDS)
    if not os.path.isfile(p):
        return {}
    with open(p, encoding='utf-8') as f:
        return {l.rstrip('\n').split('\t')[1]: int(l.split('\t')[0], 16) for l in f if not l.startswith('#')}


def label(path):
    """the name that splat's linker script gives the start of an image's or a binary piece's bytes, without its ending"""
    n = re.sub(r'\W', '_', path)
    return '_' + n if n[:1].isdigit() else n


def walk(top):
    """os.walk over a folder of assets/ without its hidden folders (assets/.original/ holds the untouched copies)"""
    for d, dirs, files in os.walk(top):
        dirs[:] = sorted(x for x in dirs if not x.startswith('.'))
        yield d, dirs, files


def walk_listed(top, root='.'):
    """walk(top) with the files that this configuration writes, and no others: after an update, an earlier version's files may
    still stand at their old paths, and the build must not take them for its own"""
    have = {'assets/' + f.path for f in read(root)}
    if not have or os.path.relpath(top, root).split(os.sep)[0] != 'assets':
        yield from walk(top)                            # no list yet, or no folder of assets/
        return
    for d, dirs, files in walk(top):
        yield d, dirs, [n for n in files if os.path.relpath(os.path.join(d, n), root).replace(os.sep, '/') in have]


# -- the configuration ------------------------------------------------------------------------------------------------
_read_config = {}


def segments(config):
    """the segments of the configuration as PyYAML reads them, read once"""
    key = (os.path.abspath(config), os.stat(config).st_mtime_ns)
    if key not in _read_config:
        try:
            import yaml
        except ImportError:
            raise SystemExit('PyYAML is missing: run this with .venv/bin/python3, the Python that tools/setup.sh made')
        with open(config, encoding='utf-8') as f:
            _read_config[key] = yaml.load(f, Loader=getattr(yaml, 'CSafeLoader', yaml.SafeLoader))['segments']
    return _read_config[key]


def pieces(config):
    """[(segment, first byte, end, type, name with its folder, the row's options)] of the pieces that become files"""
    segs = segments(config)
    tops = [s if isinstance(s, dict) else dict(name=None, start=s[0]) for s in segs]
    out = []
    for i, t in enumerate(tops):
        end = tops[i + 1]['start'] if i + 1 < len(tops) else None
        if t.get('type') == 'bin':
            out.append((str(t['name']), t['start'], end, 'bin', '/'.join(x for x in (t.get('dir'), str(t['name'])) if x), {}))
        rows = []
        for s in t.get('subsegments') or []:
            d = s if isinstance(s, dict) else dict(zip(('start', 'type', 'name'), s), args=list(s[3:]))
            if isinstance(d.get('start'), int):
                rows.append(d)
        rows.sort(key=lambda d: d['start'])
        for j, d in enumerate(rows):
            typ = str(d.get('type'))
            if typ not in TYPES and typ not in IMAGES:
                continue
            e = next((x['start'] for x in rows[j + 1:] if x['start'] > d['start']), end)
            name = str(d['name']) if d.get('name') is not None else '%X' % d['start']
            out.append((str(t['name']), d['start'], e, typ, '/'.join(str(x) for x in (t.get('dir'), d.get('dir'), name) if x), d))
    return out


def record_places(root, config):
    """{(record name, segment): first byte in the original ROM} of what symbol_addrs.txt names: the address it gives, in a
    segment that it says holds the name or, where it says none, in each segment whose own range has the address"""
    segs = segments(config)
    at = {}
    for a, b in zip(segs, segs[1:]):
        if isinstance(a, dict) and isinstance(a.get('vram'), int):
            at[str(a['name'])] = (a['start'], a['vram'], (b['start'] if isinstance(b, dict) else b[0]) - a['start'])
    out, other = {}, {}         # a name that another segment declares too, to use it (defined:True), is its own segment's
    with open(os.path.join(root, 'symbol_addrs.txt'), encoding='utf-8') as f:
        for m in re.finditer(r'^[ \t]*(\w+)[ \t]*=[ \t]*(0x[0-9A-Fa-f]+)[ \t]*;(.*)$', f.read(), re.M):
            v = int(m.group(2), 16)
            for s in re.findall(r'\bsegment:(\w+)', m.group(3)) or at:
                if s in at and 0 <= v - at[s][1] < at[s][2]:
                    (other if 'defined:True' in m.group(3) else out).setdefault((m.group(1), s), at[s][0] + v - at[s][1])
    own = {n for n, _ in out}
    out.update((k, v) for k, v in other.items() if k[0] not in own)
    return out


def samples(bank):
    """[(first byte in the sample table, length)] of a sound bank's samples, in the table's order: what its wavetables name
    (ALBankFile, ALBank, ALInstrument, ALSound, ALWaveTable; tools/splat_ext/audiobank.py reads and checks the whole bank)"""
    half, word = (lambda o: int.from_bytes(bank[o:o + 2], 'big')), (lambda o: int.from_bytes(bank[o:o + 4], 'big'))
    out = set()
    for b in (word(4 + 4 * i) for i in range(half(2))):
        for inst in [word(b + 0xC + 4 * i) for i in range(half(b))] + [word(b + 8)]:
            for sound in (word(inst + 0x10 + 4 * k) for k in range(half(inst + 0xE))) if inst else ():
                wave = word(sound + 8)
                out.add((word(wave), word(wave + 4)))
    return sorted(out)


def sound_places(root='.'):
    """{label: first byte in the original ROM} of the songs (gSongNN) and of the sound effects (gSfxCtlSoundNN, the sounds of
    their bank's one instrument), which the original's own tables place"""
    with open(os.path.join(root, BASEROM), 'rb') as f:
        rom = f.read()
    word, out = (lambda o: int.from_bytes(rom[o:o + 4], 'big')), {}
    for seg, start, end, typ, name, d in pieces(os.path.join(root, CONFIG)):
        if typ == 'seqbank':
            out.update(('gSong%02d' % i, start + word(start + 4 + 8 * i)) for i in range(word(start) & 0xFFFF))
        if typ == 'audiobank' and d['args'][0] == 'gSfxCtl':
            inst = start + word(start + word(start + 4) + 0xC)      # ALBankFile's first bank, its first instrument
            out.update(('gSfxCtlSound%02d' % i, start + word(inst + 0x10 + 4 * i)) for i in range(word(inst + 0xC) & 0xFFFF))
    return out


def definitions(root='.'):
    """every file of the configuration, as File rows without an identity; a sound's and a song's number is its place in its
    table, so those come from the original ROM"""
    config = os.path.join(root, CONFIG)
    names, rom, out = record_places(root, config), None, []
    for seg, start, end, typ, name, d in pieces(config):
        size = (end or 0) - start
        if typ in IMAGES:
            palette = '.tlut.' in name
            w, h = (int(x) for x in d['args'][:2])
            bits = 16 if palette else int(re.search(r'\d+', typ).group(0))
            out.append(File(None, name + '.png', 'palette' if palette else 'texture', seg, start, (w * h * bits + 7) // 8))
            continue
        out.append(File(None, name + TYPES[typ][0], TYPES[typ][1], seg, start, size))
        if typ == 'textrecords':
            out.append(File(None, name + '.strings.txt', 'text', seg, start, size))
        for row in d.get('images') or []:
            ending, bits = PNG_KINDS[row[1]]
            at = names.get((str(row[0]), seg))
            if at is None:
                raise SystemExit('asset_files: %s: symbol_addrs.txt gives %s no address in %s' % (name, row[0], seg))
            out.append(File(None, '/'.join([os.path.dirname(name), str(row[2]) + ending]).lstrip('/'),
                            'palette' if row[1] == 'tlut' else 'texture', seg, at, int(row[3]) * int(row[4]) * bits // 8))
        if typ in ('seqbank', 'samplebank'):
            if rom is None:
                with open(os.path.join(root, BASEROM), 'rb') as f:
                    rom = f.read()
            here = os.path.dirname(name)
            word = lambda o: int.from_bytes(rom[o:o + 4], 'big')
            if typ == 'seqbank':                        # ALSeqFile: "S1", how many, then (offset, length) for each
                for i in range(int.from_bytes(rom[start + 2:start + 4], 'big')):
                    out.append(File(None, '%s/songs/song_%02d.cmf' % (here, i), 'song', seg, start + word(start + 4 + 8 * i),
                                    word(start + 8 + 8 * i)))
            else:                                       # the bank's wavetables name their samples (base, length)
                for i, (base, length) in enumerate(samples(rom[int(d['args'][1]):int(d['args'][2])])):
                    out.append(File(None, '%s/samples/%s/sample_%02d.wav' % (here, d['args'][5], i), 'sound', seg, start + base, length))
    return out


# -- the identities ------------------------------------------------------------------------------------------------------
def registry(root='.'):
    """{(first byte, kind): identity} of the registry's active rows, and every row"""
    rows = []
    with open(os.path.join(root, REGISTRY), encoding='utf-8') as f:
        for l in f:
            if l.startswith('asset-'):
                rows.append(l.rstrip('\n').split('\t'))
    return {(int(r[3], 16), r[1]): r[0] for r in rows if r[2] == 'active'}, rows


def files(root='.'):
    """every file of the configuration with its identity (None where it has none yet), in the original ROM's order"""
    ids, _ = registry(root)
    return sorted((f._replace(id=ids.get((f.rom, f.kind))) for f in definitions(root)), key=lambda f: (f.rom, f.path))


def registry_faults(root='.'):
    """what is wrong with the registry by itself: a row out of its order, rows gone from its end, two active rows for one thing,
    a row whose bytes are not the original ROM's"""
    ids, rows = registry(root)
    with open(os.path.join(root, REGISTRY), encoding='utf-8') as f:
        m = re.search(r'^# highest identity given: asset-(\d{5})$', f.read(), re.M)
    out = ['row %d is %s: the rows run from asset-00001 in order, and none is taken out, moved or renumbered' % (i + 1, r[0])
           for i, r in enumerate(rows) if r[0] != 'asset-%05d' % (i + 1)][:1]
    if not m or int(m.group(1)) != len(rows):
        out.append('the highest identity given is %s, and there are %d rows: rows were taken out' % (m.group(1) if m else 'not stated', len(rows)))
    if len(ids) != sum(r[2] == 'active' for r in rows):
        out.append('two active rows have one first byte and kind')
    rom = b''
    if os.path.isfile(os.path.join(root, BASEROM)):
        with open(os.path.join(root, BASEROM), 'rb') as f:
            rom = f.read()
    out += ['%s: the original ROM has other bytes at %s, %s long, than the row says' % (r[0], r[3], r[4])
            for r in rows if rom and hashlib.sha1(rom[int(r[3], 16):int(r[3], 16) + int(r[4], 16)]).hexdigest() != r[5]]
    return ['%s: %s' % (REGISTRY, x) for x in out]


def faults(rows, root='.'):
    """what is wrong with the list: a file without an identity, two with one, two in one place, an identity with no file, a row
    that does not have its file's length; and with the registry by itself"""
    out, seen, at = registry_faults(root), {}, {}
    row = {r[0]: r for r in registry(root)[1]}
    for f in rows:
        if f.id is None:
            out.append('%s has no identity (run `.venv/bin/python3 tools/asset_files.py mint`)' % f.path)
        elif f.id in seen:
            out.append('%s: %s and %s have one identity' % (f.id, seen[f.id], f.path))
        elif int(row[f.id][4], 16) != f.size:
            out.append('%s: its row says %s bytes, and %s has 0x%X now (a piece made two, or two made one). Set the row to size '
                       '0x%X and sha1 %s, and add to its note "was %s, %s bytes"' % (
                           f.id, row[f.id][4], f.path, f.size, f.size, _sha1_at(f, root), row[f.id][3], row[f.id][4]))
        seen[f.id] = f.path
        if f.path.lower() in at:
            out.append('two pieces would be written to %s' % f.path)
        at[f.path.lower()] = f
    pictures = sorted((f.rom, f.rom + f.size, f.path) for f in rows if f.kind in ('texture', 'palette'))
    for r in row.values():
        if r[2] == 'active' and r[0] not in seen:
            # a texture or a palette without a file of its own is one that the catalogue finds inside a piece of another kind,
            # and only the catalogue can tell whether it is still there; inside a picture's file there is none
            k = bisect.bisect_right(pictures, (int(r[3], 16), float('inf'))) - 1
            inside = k >= 0 and int(r[3], 16) < pictures[k][1]
            if r[1] not in ('texture', 'palette') or inside:
                out.append('%s (%s at %s): no file has it%s' % (r[0], r[1], r[3], '; %s has its bytes' % pictures[k][2] if inside else ''))
    return out


def _sha1_at(f, root):
    with open(os.path.join(root, BASEROM), 'rb') as h:
        h.seek(f.rom)
        return hashlib.sha1(h.read(f.size)).hexdigest()


def write(root='.'):
    rows = files(root)
    os.makedirs(os.path.join(root, 'assets'), exist_ok=True)
    with open(os.path.join(root, LIST), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# written by tools/asset_files.py from eltail.jp.yaml and tools/asset_ids.tsv: every file of assets/, with the '
                'identity that stays its own\n# ' + '\t'.join(COLUMNS) + '\n')
        f.writelines('%s\t%s\t%s\t%s\t0x%X\t0x%X\n' % (r.id or '', *r[1:]) for r in rows)
    places = collections.defaultdict(set)
    for (n, _), at in record_places(root, os.path.join(root, CONFIG)).items():
        places[n].add(at)
    with open(os.path.join(root, RECORDS), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# written by tools/asset_files.py from symbol_addrs.txt: the first byte in the original ROM of every record '
                'that has one place there\n')
        f.writelines('0x%X\t%s\n' % (at, n) for at, n in sorted((min(v), n) for n, v in places.items() if len(v) == 1))
    return rows


def mint(root='.'):
    """an identity for each file without one, after the highest ever given; no row that is there is touched"""
    p, bad = os.path.join(root, REGISTRY), registry_faults(root)
    if bad:                                             # a row that is gone could be given again, to another file
        raise SystemExit('asset_files: no identity given: ' + '; '.join(bad[:3]))
    with open(p, encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'^# highest identity given: asset-(\d+)$', text, re.M)
    last, batch = int(m.group(1)), max(int(r[6]) for r in registry(root)[1]) + 1
    with open(os.path.join(root, BASEROM), 'rb') as f:
        rom = f.read()
    new = []
    for f in files(root):
        if f.id is None:
            last += 1
            new.append('asset-%05d\t%s\tactive\t0x%X\t0x%X\t%s\t%d\t\n' % (
                last, f.kind, f.rom, f.size, hashlib.sha1(rom[f.rom:f.rom + f.size]).hexdigest(), batch))
    text = text[:m.start()] + '# highest identity given: asset-%05d' % last + text[m.end():]
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.rstrip('\n') + '\n' + ''.join(new))
    return len(new), last


def main(argv):
    if argv not in (['write'], ['check'], ['mint']):
        print(__doc__)
        return 2
    os.chdir(ROOT)
    if argv == ['mint']:
        n, last = mint()
        print('asset_files: %d identities given; the highest is asset-%05d' % (n, last))
        return 0
    rows = write() if argv == ['write'] else files()
    bad = faults(rows)
    for b in bad[:20]:
        print('Error: asset_files: ' + b, file=sys.stderr)
    if bad:
        print('Error: asset_files: %d fault(s)' % len(bad), file=sys.stderr)
        return 1
    print('asset_files: %d files, each with its identity' % len(rows))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
