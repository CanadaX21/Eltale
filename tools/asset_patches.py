"""asset_patches.py: your changes to generated asset files, kept apart and put back after every extraction.

Extraction (./configure, which runs splat) writes assets/ from the ROM every time, so an edit made there would not
last. Your change is kept apart from the generated file, under asset_patches/ at the same path, and put back
after each extraction:

    assets/actors/bosses/guilty/dl_00.gfx.inc.c     ->  asset_patches/actors/bosses/guilty/dl_00.gfx.inc.c.patch
    assets/actors/bosses/guilty/tex_00.rgba16.png   ->  asset_patches/actors/bosses/guilty/tex_00.rgba16.png (the whole
                                                        edited image) and tex_00.rgba16.png.base (the image it replaces)
    assets/audio/samples/sfx/sample_05.wav          ->  asset_patches/audio/samples/sfx/sample_05.wav (the whole edited
                                                        sound) and sample_05.wav.base (the sound it replaces)

A change is made against the generated file's untouched copy, which stands at the same path under assets/.original/.

What a kept change belongs to is its file's identity (asset-NNNNN, tools/asset_files.py), which its first line names. The
path is for you to read. A later version of this repository may give the file another name or another folder, or its data
another place in the ROM's blocks: the change still finds it. A change kept with Snapshot 27 or an earlier one names no identity; it
finds its file by the path the file had then (tools/asset_former_paths.tsv). `migrate` writes it in the present form.

Text (the generated C: records, display lists, vertex runs; the texts) is kept as a unified diff of its untouched text. A
patch applies exactly or not at all. Its first line, written by `save`, names the file's identity, the SHA-1 of the text
it was made against and its number of hunks:
  - every hunk has context (a hunk of added lines alone, which nothing could place, is refused), every line ends with
    its newline (a cut line is a cut patch), and the hunk count must match (a patch cut between hunks);
  - made against this very text: each hunk must match exactly at the line it names;
  - made against another text (the generator or its definitions have changed since): each hunk's context must occur
    exactly once after the previous hunk, wherever that is, and the step reports that it applied it by context;
  - that place must lie in the record that the change was made in. A hunk names the record it stands in, and the patch the
    first byte that each record it speaks of has in the original ROM. So a record that only looks the same is not taken for
    it, and the record is found under another name, in another file, or among others in another order; there the hunk's
    lines that belong to the record must occur exactly once;
  - otherwise ./configure stops and names the patch, and leaves it as it is. Make the change again in the current
    file, and keep that with `save` (docs/ASSETS.md, "When a kept change no longer fits").

An image is kept whole (an edited PNG; its size may change too, with the display list that loads it). Its .base file
names its identity and the image it replaces by a SHA-1 of the extracted image's content (size, format, palette and
pixel rows, so not of the PNG's compressed bytes, which another PNG writer could change). After an extraction the kept
image is put back only when the freshly extracted image is that one; otherwise ./configure stops and names it (the ROM,
the definitions or the extraction changed what it replaces: look at the new image and save the edit again). No delta: the
kept image is your whole image. Two images with the same content compare equal whatever wrote them.

A sound (a sample table's WAV file, tools/splat_ext/samplebank.py) is kept whole as an image is: its
.base file names the sound it replaces by a SHA-1 of its content (channels, sample width, rate and the sample values,
not the file's other header bytes). A sound of another length needs the codebook and loop of the wavetables that play
it to suit it (docs/AUDIO.md); the build's encoding checks the loop.

assets/.asset_state.tsv records, for each generated file, its SHA-1 and its untouched copy's as the last ./configure
left them, the kept change that is in it, and its identity. So `save` does not replace a kept change that the file never
held (one that came with a `git pull`, say), and a file that a later version puts at another one's path is not taken for
that one. ./configure runs, in order:
  guard      before the split: a file as the last ./configure left it is no edit (kept changes added or removed since
             are simply applied or not by this extraction). A file that changed since must have the same content as
             its untouched copy with its kept change (as `save` and `restore` leave it), or it holds an edit not kept
             yet, which the split would overwrite: ./configure stops and names it (keep it with `save FILE` or `save
             --all`, or drop it with `restore FILE`). A file that is its untouched copy while it has a kept change (a
             revert by hand, or the split run outside ./configure) stops it too: `restore` puts the change back, a
             named `save` removes it (`save --all` leaves it). When its untouched copy changed too, or is gone, what the
             file holds cannot be told, and ./configure stops as well. It also stops when the last ./configure was cut
             off during its split (assets/.split_running is still there): see `resync`; `save` and `restore` refuse
             then. And it stops on an edit not kept in a file that an earlier version left at another path: see
             `migrate`. Passing, it writes the marker with the SHA-1 of each generated file.
  (splat)    the split. When it fails, ./configure runs `resync` at once: the files that changed since the marker was
             written are the split's output (nothing else runs meanwhile).
  extracted  after it: every generated text, image and sound gets its untouched copy and its kept change, and the state
             file is written. A kept change that does not apply, whose file the split no longer writes, or a file
             under asset_patches/ that is no kept change, stops ./configure; a file whose kept change does not apply is
             removed with its build objects, so that `ninja` run alone stops instead of building it without the change.
So a change survives re-extraction, and a clean clone with the original ROM and the asset_patches/ folder rebuilds the
same ROM. The folder holds your own changes: the project ships none (the original build uses no patch).

    python3 tools/asset_patches.py save FILE...     keep each FILE's change (no change: the kept one is removed)
    python3 tools/asset_patches.py save --all       keep the change of every generated file whose edit is not kept
    python3 tools/asset_patches.py restore FILE...  drop an edit not kept: FILE becomes its untouched copy with its kept
                                                    change, as the next extraction would write it
    python3 tools/asset_patches.py check            apply every kept change to the untouched copies in memory and report
    python3 tools/asset_patches.py list             the kept changes and the generated files they change
    python3 tools/asset_patches.py migrate          after an update of this repository: take edits not kept out of files
                                                    that an earlier version left at another path and clear those files
                                                    away, or (once ./configure has run) write each kept change in the
                                                    present form, at its file's present path. It says what it would do;
                                                    with --write it does it. Your earlier kept changes stay, whole, in
                                                    asset_patches.before/
    python3 tools/asset_patches.py resync           after a split that stopped: take each generated file that changed
                                                    since the guard wrote the marker as the split's output (its new
                                                    untouched copy), record the state, remove the marker. ./configure
                                                    runs it when its split fails; run it by hand only after a
                                                    ./configure cut off during its split, and only if no generated file
                                                    was edited since
    python3 tools/asset_patches.py guard [--begin-split] | extracted   ./configure's steps (above)

Run from the project's root. Python 3 standard library only.
"""
import collections
import difflib
import hashlib
import os
import re
import shutil
import struct
import sys
import zlib

import asset_files

ASSETS, PATCHES = 'assets', 'asset_patches'
ORIGINALS = '.original'         # under assets/: the untouched copies, each at its file's path
FORMER = 'tools/asset_former_paths.tsv'     # the paths of the files that changes kept before identities name
BEFORE = 'asset_patches.before'             # where `migrate` leaves the changes as they were kept
# the generated text this step keeps untouched copies of and puts kept changes back into
TEXT_KINDS = ('.gfx.inc.c', '.vtx.inc.c', '.anim.inc.c', '.records.inc.c', '.maprecords.inc.c', '.spellrecords.inc.c',
              '.npcrecords.inc.c', '.gfxrecords.inc.c', '.textrecords.inc.c', '.audiobank.inc.c', '.seqbank.s',
              '.samplebank.s', '.dialogue.txt', '.npcnames.txt', '.strings.txt')
IMAGE_KIND = '.png'
SOUND_KIND = '.wav'             # the sample tables' samples (tools/splat_ext/samplebank.py), kept whole as images are
WHOLE_KINDS = (IMAGE_KIND, SOUND_KIND)
BASE = '.base'
STATE = '.asset_state.tsv'      # under assets/: each generated file's SHA-1 and its untouched copy's, as last left
MARKER = '.split_running'       # under assets/: written before the split, removed by `extracted` or `resync`
MOVING = '.migrating'           # under assets/: while `migrate --write` writes asset_patches/ anew, the name of its copy
BUILD = 'build'
_ID = r'(?:(asset-\d{5}), )?'
_HEADER = re.compile(r'# asset_patches: ' + _ID + r'made against ([0-9a-f]{40}), (\d+) hunks?$')
_RECORD = re.compile(r'# record (\w+) (0x[0-9A-F]+)$')
_HUNK = re.compile(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: (\w+))?')
_BASE = re.compile(r'# asset_patches: ' + _ID + r'replaces the extracted (?:image|sound) ([0-9a-f]{40})\b')
# the line that begins a record of generated text, with its name: C (TYPE NAME[...] = ), a text's @NAME, an assembler label
_BEGINS = {'.inc.c': re.compile(r'(?:(?:static|const)\s+)*[A-Za-z_]\w*[ \t*]+(\w+)\s*(?:\[[^\]]*\]\s*)*='),
           '.txt': re.compile(r'@(\w+)'), '.s': re.compile(r'(\w+):')}


class PatchError(Exception):
    pass


def text_sha1(text):
    return hashlib.sha1(text.encode('utf-8')).hexdigest()


def _rel(asset_file, root='.'):
    rel = os.path.relpath(os.path.join(root, asset_file), os.path.join(root, ASSETS)).replace(os.sep, '/')
    if rel.startswith('../'):
        raise PatchError('%s is not under %s/' % (asset_file, ASSETS))
    return rel


def _under(root, *parts):
    return os.path.normpath(os.path.join(root, *parts))


def original(asset_file, root='.'):
    """a generated file's untouched copy: assets/.original/<its path under assets/>"""
    return _under(root, ASSETS, ORIGINALS, _rel(asset_file, root))


def kept_path(asset_file, root='.'):
    """where a generated file's change is kept: asset_patches/<its path under assets/>, a text's with .patch"""
    return _under(root, PATCHES, _rel(asset_file, root) + ('' if is_whole(asset_file) else '.patch'))


def is_image(path):
    return path.endswith(IMAGE_KIND)


def is_whole(path):
    """a generated file kept whole when changed (an image or a sound), not as a text patch"""
    return path.endswith(WHOLE_KINDS)


def _what(path):
    return 'image' if is_image(path) else 'sound'


# -- the files and the records, by what stays theirs --------------------------------------------------------------------
class Names:
    """the present tree's files by their identities, the paths they had, and the records by their place in the original ROM
    (what ./configure wrote down with tools/asset_files.py; empty where it has not run)"""

    def __init__(self, root='.'):
        self.root = root
        rows = asset_files.read(root)
        self.path = {r.id: r.path for r in rows if r.id}
        self.id = {r.path: r.id for r in rows if r.id}
        self.listed = {r.path for r in rows}
        self.row = {r.id: r for r in rows if r.id}
        self._former, self._at, self._names, self._home = None, None, None, None

    def former(self):
        """{the path a file had when changes were kept without an identity: the file's identity}"""
        if self._former is None:
            self._former = {}
            p = os.path.join(self.root, FORMER)
            if self.path and os.path.isfile(p):
                with open(p, encoding='utf-8') as f:
                    self._former = {l.rstrip('\n').split('\t')[1]: l.split('\t')[0] for l in f if l.startswith('asset-')}
        return self._former

    def at(self, name):
        """a record's first byte in the original ROM, or None"""
        if self._at is None:
            self._at = asset_files.read_records(self.root)
        return self._at.get(name)

    def now(self, place):
        """the names the record at that byte of the original ROM has now"""
        if self._names is None:
            self.at('')
            self._names = collections.defaultdict(list)
            for n, r in self._at.items():
                self._names[r].append(n)
        return self._names.get(place, [])

    def owner(self, rel):
        """the identity of the file that a change kept without one was made for: the file that had the path then"""
        return self.former().get(rel) or self.id.get(rel)

    def home(self, name):
        """the one generated file whose untouched text has a record of that name, or None"""
        if self._home is None:
            self._home = {}
            for rel in sorted(self.listed):
                p = os.path.join(self.root, ASSETS, ORIGINALS, rel)
                if rel.endswith(TEXT_KINDS) and os.path.isfile(p):
                    for n, _, _ in records(_read(p).splitlines(True), rel):
                        self._home[n] = rel if self._home.get(n, rel) == rel else None
        return self._home.get(name)


# -- text ----------------------------------------------------------------------------------------------------------
Hunk = collections.namedtuple('Hunk', 'start entries record')       # entries: [(' ', '-' or '+', the line)]
Patch = collections.namedtuple('Patch', 'id against records hunks')


def old_side(entries):
    return [t for g, t in entries if g in (' ', '-')]


def new_side(entries):
    return [t for g, t in entries if g in (' ', '+')]


def _lines(text):
    lines = text.splitlines(True)
    if lines and not lines[-1].endswith('\n'):
        lines[-1] += '\n'
    return lines


def begins(path):
    """the pattern of the line that begins a record in a generated text file of that name"""
    return next((r for e, r in _BEGINS.items() if path.endswith(e)), None)


def records(lines, path):
    """[(name, first line, the line after its last)] of a generated text's records: each to where the next begins"""
    b = begins(path)
    at = [(m.group(1), i) for i, l in enumerate(lines) for m in [b.match(l)] if m] if b else []
    return [(n, i, at[k + 1][1] if k + 1 < len(at) else len(lines)) for k, (n, i) in enumerate(at)]


def _hunks(old, new, path):
    """the changes from lines `old` to lines `new` as a unified diff writes them, three lines of context round each. Where both
    have the same records, each is compared with its own namesake: two that look alike are never taken for one another"""
    b = begins(path)
    cuts = [[0] + [i for i, l in enumerate(x) if b and b.match(l)] + [len(x)] for x in (old, new)]
    name = lambda x, i: b.match(x[i]).group(1)
    if [name(old, i) for i in cuts[0][1:-1]] != [name(new, i) for i in cuts[1][1:-1]]:
        cuts = [[0, len(old)], [0, len(new)]]           # a record added, taken out or renamed: the texts as wholes
    ops = []
    for a, a2, c, c2 in zip(cuts[0], cuts[0][1:], cuts[1], cuts[1][1:]):
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old[a:a2], new[c:c2]).get_opcodes():
            if ops and tag == ops[-1][0] == 'equal':
                ops[-1][2], ops[-1][4] = a + i2, c + j2
            else:
                ops.append([tag, a + i1, a + i2, c + j1, c + j2])
    whole = difflib.SequenceMatcher(None, [], [])
    whole.opcodes = [tuple(x) for x in ops]
    span = lambda a, b: '%d' % (a + 1) if b - a == 1 else '%d,%d' % (a + (b > a), b - a)
    out = []
    for group in whole.get_grouped_opcodes(3) if any(x[0] != 'equal' for x in ops) else ():
        out.append('@@ -%s +%s @@\n' % (span(group[0][1], group[-1][2]), span(group[0][3], group[-1][4])))
        for tag, i1, i2, j1, j2 in group:
            if tag == 'equal':
                out += [' ' + l for l in old[i1:i2]]
            else:
                out += ['-' + l for l in old[i1:i2]] + ['+' + l for l in new[j1:j2]]
    return out


def make(pristine, edited, rel, names=None):
    """the patch of a generated file's text (untouched -> edited), with its header; '' when they are equal (a file's
    missing final newline is given one: a patch line always ends with its newline). With `names` it has the file's
    identity, and each hunk its record"""
    old = _lines(pristine)
    diff = _hunks(old, _lines(edited), rel)
    if not diff:
        return ''
    diff = ['--- a/%s/%s\n' % (ASSETS, rel), '+++ b/%s/%s\n' % (ASSETS, rel)] + diff
    hunks = sum(1 for l in diff if l.startswith('@@'))
    ident = names.id.get(rel) if names else None
    head = '# asset_patches: %smade against %s, %d hunk%s\n' % (ident + ', ' if ident else '', text_sha1(pristine), hunks,
                                                              '' if hunks == 1 else 's')
    if ident:
        spans, said = records(old, rel), {}
        for k, l in enumerate(diff):
            m = _HUNK.match(l)
            if m:                                       # the record that holds the hunk's first changed line
                first = next(j for j in range(k + 1, len(diff)) if diff[j][0] in '+-')
                at = int(m.group(1)) - 1 + first - k - 1
                inside = [n for n, a, b in spans if a <= max(at - (diff[first][0] == '+'), 0) < b]
                if inside:
                    diff[k] = l.rstrip('\n') + ' ' + inside[0] + '\n'
                    said.setdefault(inside[0], names.at(inside[0]))
            elif k > 1:
                for n in re.findall(r'[A-Za-z_]\w+', l[1:]):
                    said.setdefault(n, names.at(n))
        head += ''.join('# record %s 0x%X\n' % (n, at) for n, at in sorted(said.items()) if at is not None)
    return head + ''.join(diff)


def parse(patch, name='patch'):
    """a patch's text as a Patch; raises PatchError for one that is cut or is none"""
    lines = patch.replace('\r\n', '\n').splitlines(True)
    ident, made_against, want_hunks, said, i = None, None, None, {}, 0
    while i < len(lines) and not lines[i].startswith('@@'):
        m = _HEADER.match(lines[i].rstrip('\n'))
        if m:
            ident, made_against, want_hunks = m.group(1), m.group(2), int(m.group(3))
        m = _RECORD.match(lines[i].rstrip('\n'))
        if m:
            said[m.group(1)] = int(m.group(2), 16)
        i += 1
    hunks = []
    while i < len(lines):
        m = _HUNK.match(lines[i])
        if not m:
            raise PatchError('%s: line %d is not a hunk header' % (name, i + 1))
        old_start, old_n = int(m.group(1)), int(m.group(2) or 1)
        new_n, record = int(m.group(4) or 1), m.group(5)
        i += 1
        entries = []
        while i < len(lines) and not lines[i].startswith('@@'):
            l = lines[i]
            if l.startswith('\\'):                      # "\ No newline at end of file": the line before has none
                if not entries:
                    raise PatchError('%s: line %d: a no-newline mark with no line before it' % (name, i + 1))
                entries[-1] = (entries[-1][0], entries[-1][1].rstrip('\n'))
                i += 1
                continue
            tag, text = l[:1], l[1:]
            if tag not in (' ', '-', '+'):
                raise PatchError('%s: line %d is not part of a hunk' % (name, i + 1))
            if not text.endswith('\n'):
                raise PatchError('%s: line %d has no newline: the patch is cut' % (name, i + 1))
            entries.append((tag, text))
            i += 1
        if len(old_side(entries)) != old_n or len(new_side(entries)) != new_n:
            raise PatchError('%s: the hunk at line %d has %d/%d lines, its header says %d/%d: the patch is cut' % (
                name, old_start, len(old_side(entries)), len(new_side(entries)), old_n, new_n))
        if not old_side(entries):
            raise PatchError('%s: the hunk at line %d has no context line, so nothing places it; make patches with '
                             '`asset_patches.py save`' % (name, old_start))
        hunks.append(Hunk(old_start, entries, record))
    if not hunks:
        raise PatchError('%s: no hunk' % name)
    if want_hunks is not None and want_hunks != len(hunks):
        raise PatchError('%s: %d hunks, its header says %d: the patch is cut' % (name, len(hunks), want_hunks))
    return Patch(ident, made_against, said, hunks)


def _found(src, old, lo, hi):
    """the lines of src[lo:hi] where the lines `old` stand"""
    return [j for j in range(lo, hi - len(old) + 1) if src[j:j + len(old)] == old]


def parts(hunk, path):
    """a hunk as [(record name, the entries that belong to the record)]: its lines cut where one record ends and the next
    begins, and the cuts without a change left out. None where a change stands in no record that the hunk names"""
    b, cut, cur, name = begins(path), [], [], None
    if b is None:
        return None
    for g, t in hunk.entries:
        m = b.match(t) if g != '+' else None
        if m:                                           # what stood before it belongs to the record before
            cut.append((name, cur))
            cur, name = [], m.group(1)
        cur.append((g, t))
        if g != '+' and path.endswith('.inc.c') and t.startswith('};'):
            cut.append((name, cur))
            cur, name = [], None
    cut.append((name, cur))
    out = []
    for k, (n, entries) in enumerate(cut):
        if any(g != ' ' for g, _ in entries):
            if n is None and not any(x for x, _ in cut[:k]):    # the record began above the hunk's first line
                n = hunk.record
            if n is None or not old_side(entries):
                return None
            out.append((n, entries))
    return out


def place(patch, src, path, name='patch', notes=None, names=None):
    """where a patch goes: {generated file's path under assets/: [(first line, the line after the last, the new lines)]}.
    `src` is the untouched text of `path`, the file the patch belongs to; raises PatchError where a hunk has no place or
    more than one"""
    say = notes.append if notes is not None else lambda s: None
    out, text = collections.defaultdict(list), ''.join(src)
    same_text = patch.against is not None and patch.against == text_sha1(text)
    renamed, lost = {}, set()
    if patch.against is None:
        say('%s has no asset_patches header: applied by its context' % name)
    elif not same_text:
        say('%s was made against another generated text (%s, now %s): applied by its context' % (
            name, patch.against[:12], text_sha1(text)[:12]))
        for n, at in patch.records.items() if names else ():
            now = names.now(at)
            if now and n not in now:
                renamed[n] = now[0]
            elif not now and names.at(n) is not None:
                lost.add(n)                             # another record has the name now, and this one no place of its own
        if renamed:
            say('%s: records with another name now: %s' % (name, ', '.join('%s is %s' % x for x in sorted(renamed.items()))))
    word = re.compile(r'\b(%s)\b' % '|'.join(map(re.escape, renamed))) if renamed else None
    pos = 0
    spans = records(src, path) if patch.id and names and names.path else None
    for k, hunk in enumerate(patch.hunks):
        for n in sorted(lost):
            if n == hunk.record or any(re.search(r'\b%s\b' % n, t) for _, t in hunk.entries):
                raise PatchError('%s: hunk %d (line %d) speaks of %s, and another record has that name now: the one that had it '
                                 'is part of another (docs/ASSETS.md, "When a kept change no longer fits")' % (
                                     name, k + 1, hunk.start, n))
        if word:
            hunk = Hunk(hunk.start, [(g, word.sub(lambda m: renamed[m.group(1)], t)) for g, t in hunk.entries],
                        renamed.get(hunk.record, hunk.record))
        old, want = old_side(hunk.entries), hunk.start - 1
        if same_text:
            if want < pos or src[want:want + len(old)] != old:
                raise PatchError('%s: hunk %d does not match at line %d of the text it was made against: the patch was '
                                 'edited; remake it with `asset_patches.py save`' % (name, k + 1, hunk.start))
            at = want
        else:
            for n in _defines(hunk.entries, path):      # a record that this version has in another place
                if names and names.path and names.home(n) is not None:
                    raise PatchError('%s: hunk %d (line %d) would write the record %s a second time; make the change again in %s/%s '
                                     'and keep it with `save` (docs/ASSETS.md, "When a kept change no longer fits")' % (
                                         name, k + 1, hunk.start, n, ASSETS, names.home(n)))
            # another text: the context must occur exactly once after the previous hunk, wherever it is
            cands = _found(src, old, pos, len(src))
            if spans is not None:                       # and only in the record that the change was made in
                cands = [c for c in cands if _record_of(hunk.entries, c, spans) == hunk.record]
            if len(cands) != 1:
                if names and names.path and _by_record(hunk, src, path, names, out, say, '%s: hunk %d' % (name, k + 1)):
                    continue
                whose, home = '', 'the current file'
                if hunk.record and names and names.path:    # the record may lie in another file by now: say which
                    lies = path if any(n == hunk.record for n, _, _ in records(src, path)) else names.home(hunk.record)
                    whose, home = (', of the record ' + hunk.record, '%s/%s' % (ASSETS, lies)) if lies else (
                        ', of the record %s, which no file has any more' % hunk.record, home)
                raise PatchError('%s: hunk %d (line %d%s) matches %s; make the change again in %s and keep it with '
                                 '`save` (docs/ASSETS.md, "When a kept change no longer fits")' % (
                                     name, k + 1, hunk.start, whose, 'nowhere' if not cands else '%d places' % len(cands), home))
            at = cands[0]
            if at != want:
                say('%s: hunk %d placed at line %d, not %d' % (name, k + 1, at + 1, hunk.start))
        out[path].append((at, at + len(old), new_side(hunk.entries)))
        pos = at + len(old)
    return out


def _defines(entries, path):
    """the records that a hunk adds, and does not take out as well"""
    b = begins(path)
    by = {g: {m.group(1) for h, t in entries if h == g for m in [b.match(t)] if m} for g in '+-'} if b else {'+': set(), '-': set()}
    return sorted(by['+'] - by['-'])


def _record_of(entries, at, spans):
    """the record that a hunk's first changed line stands in, with the hunk's old lines at line `at`"""
    k = next(i for i, (g, _) in enumerate(entries) if g != ' ')
    line = max(at + k - (entries[k][0] == '+'), 0)
    return next((n for n, a, b in spans if a <= line < b), None)


def _by_record(hunk, src, path, names, out, say, name):
    """place a hunk in the record, or the records, that it stands in: True when every part of it has one place there"""
    found = []
    for rec, entries in parts(hunk, path) or ():
        home, lines = path, src
        span = next(((a, b) for n, a, b in records(lines, home) if n == rec), None)
        if span is None:
            home = names.home(rec)
            if home is None:
                return False
            lines = _read(os.path.join(names.root, ASSETS, ORIGINALS, home)).splitlines(True)
            span = next((a, b) for n, a, b in records(lines, home) if n == rec)
        cands = _found(lines, old_side(entries), *span)
        if len(cands) != 1:
            return False
        found.append((rec, home, (cands[0], cands[0] + len(old_side(entries)), new_side(entries))))
    for rec, home, edit in found:
        out[home].append(edit)
        say('%s: placed in the record %s%s, line %d' % (
            name, rec, '' if home == path else ' of %s/%s' % (ASSETS, home), edit[0] + 1))
    return bool(found)


def put(src, edits, name):
    """the untouched lines with the edits in them; raises PatchError where two edits meet, or a line would lose its end"""
    out, pos = [], 0
    for a, b, new in sorted(edits, key=lambda e: e[:2]):
        if a < pos:
            raise PatchError('%s: two kept changes meet at line %d' % (name, a + 1))
        out += src[pos:a] + new
        pos = b
    result = out + src[pos:]
    if any(not l.endswith('\n') for l in result[:-1]):
        raise PatchError('%s: a line without its newline lands before the end of the file' % name)
    return ''.join(result)


def apply(pristine, patch, name='patch', notes=None):
    """the untouched text with the patch applied, exactly (see the module's notes); raises PatchError. A note on how it
    was placed, when not at the lines it names in the text it was made against, is appended to `notes`"""
    src = pristine.splitlines(True)
    return put(src, place(parse(patch, name), src, name, name, notes)[name], name)


# -- images ----------------------------------------------------------------------------------------------------------
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


def image_key(data, name='image'):
    """(SHA-1 of a PNG's image, (width, height, bit depth, colour type)): the size, format, palette, transparency
    and pixel rows, decompressed and unfiltered, so the same image written by another PNG writer has the same key;
    raises PatchError for anything that is not a PNG this reads (interlaced PNGs are refused)"""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise PatchError('%s is not a PNG' % name)
    pos, ihdr, plte, trns, idat = 8, None, b'', b'', []
    while pos + 8 <= len(data):
        n, typ = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if len(body) != n:
            raise PatchError('%s: a chunk is cut' % name)
        pos += 12 + n
        if typ == b'IHDR':
            ihdr = body
        elif typ == b'PLTE':
            plte = body
        elif typ == b'tRNS':
            trns = body
        elif typ == b'IDAT':
            idat.append(body)
        elif typ == b'IEND':
            break
    if ihdr is None or len(ihdr) != 13 or not idat:
        raise PatchError('%s: no image header or no image data' % name)
    w, h, depth, ctype, _comp, _filt, interlace = struct.unpack('>IIBBBBB', ihdr)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None or interlace:
        raise PatchError('%s: colour type %d%s is not read here' % (name, ctype, ', interlaced' if interlace else ''))
    stride = (w * channels * depth + 7) // 8
    bpp = max(1, channels * depth // 8)
    try:
        raw = zlib.decompress(b''.join(idat))
    except zlib.error as ex:
        raise PatchError('%s: its image data does not decompress (%s)' % (name, ex))
    if len(raw) < h * (stride + 1):
        raise PatchError('%s: its image data is cut' % name)
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        ft, line = raw[p], bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ft == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ft == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 0xFF
            elif ft == 4:
                line[x] = (line[x] + _paeth(a, b, c)) & 0xFF
            elif ft != 0:
                raise PatchError('%s: filter type %d in a row' % (name, ft))
        rows.append(bytes(line))
        prev = line
    digest = hashlib.sha1(b'%d %d %d %d\n' % (w, h, depth, ctype))
    for part in (plte, trns):
        digest.update(b'%d\n' % len(part) + part)
    for r in rows:
        digest.update(r)
    return digest.hexdigest(), (w, h, depth, ctype)


CI8_KIND = '.ci8.png'           # the spell bank's CI8 textures (splat's ci8tex type)
CI4_KIND = '.ci4.png'           # the font sheet (splat's ci4tex type)


def png_palette(data, name='image'):
    """(colour type, PLTE bytes, tRNS bytes) of a PNG"""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise PatchError('%s is not a PNG' % name)
    pos, ctype, plte, trns = 8, None, b'', b''
    while pos + 8 <= len(data):
        n, typ = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b'IHDR' and len(body) == 13:
            ctype = body[9]
        elif typ == b'PLTE':
            plte = body
        elif typ == b'tRNS':
            trns = body
        elif typ == b'IEND':
            break
    return ctype, plte, trns


def ci_palette_problem(f, kept_data, pristine_data):
    """a kept CI8 or CI4 image whose palette is not the extracted one's, or None. The build reads only a colour-indexed
    image's indices (tools/image_converter.py ci8, ci4); its colours come from palettes kept elsewhere (a CI8 texture's
    from the palette record its material names, the spell bank's four palette records; the font sheet's from the text
    palettes, interface/fonts/text_palettes.tlut.rgba16.png, one palette per row), and the PNG's palette is a copy for
    viewing. A colour changed in an image editor would be lost without a word, so the kept image must carry the extracted palette."""
    if f.endswith(CI8_KIND):
        kind, why = 'CI8', ('its colours are the palette record its material names (the spell bank\'s palette records); '
                            'keep the extracted palette in the image (same colours, same order) and change colours in '
                            'the palette record')
    elif f.endswith(CI4_KIND):
        kind, why = 'CI4', ('its colours are the text palettes (interface/fonts/text_palettes.tlut.rgba16.png, one palette '
                            'per row, the row a string\'s {pal N} picks); keep the extracted palette in the image (same colours, '
                            'same order) and change colours in the palettes image')
    else:
        return None
    if png_palette(kept_data, f) != png_palette(pristine_data, 'the untouched ' + f):
        return ('%s: a %s image whose palette is not the extracted one: the build reads only its colour indices, and %s'
                % (f, kind, why))
    return None


def sound_key(data, name='sound'):
    """(SHA-1 of a WAV file's sound, ('sound', channels, sample width, rate, frames)): its format and sample values, so
    the same sound written by another WAV writer (other chunks, another header) has the same key; raises PatchError for
    anything that is not a WAV file this reads"""
    import io
    import wave
    try:
        with wave.open(io.BytesIO(data), 'rb') as w:
            fmt = ('sound', w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes())
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as ex:
        raise PatchError('%s: not a WAV file this reads (%s)' % (name, ex))
    return hashlib.sha1(('%d %d %d\n' % fmt[1:4]).encode() + frames).hexdigest(), fmt


def whole_key(path, data, name=None):
    """the content key of a file kept whole (by the generated file's kind): image_key's or sound_key's"""
    return (sound_key if path.endswith(SOUND_KIND) else image_key)(data, name or path)


def _describe(fmt):
    if fmt[0] == 'sound':
        return '%d channel(s), %d-bit, %d Hz, %d samples' % (fmt[1], 8 * fmt[2], fmt[3], fmt[4])
    w, h, depth, ctype = fmt
    return '%dx%d, colour type %d, depth %d' % (w, h, ctype, depth)


def _read_base(path):
    """(the identity, or None, the content's SHA-1) that a kept image's or sound's .base file names"""
    with open(path, encoding='utf-8') as f:
        first = f.readline().rstrip('\n')
    m = _BASE.match(first)
    if not m:
        raise PatchError('%s: its first line does not name the image it replaces (save the image again)' % path)
    return m.group(1), m.group(2)


def _base_line(f, root, ident, key, fmt):
    return '# asset_patches: %sreplaces the extracted %s %s (%s) of %s/%s\n' % (
        ident + ', ' if ident else '', _what(f), key, _describe(fmt), ASSETS, _rel(f, root))


# -- what the kept changes make of the files ---------------------------------------------------------------------------
# a kept change: its own file, 'text', 'image' or 'other', the generated files it changes, and whether it is in the form
# and at the path that `save` gives it now
Kept = collections.namedtuple('Kept', 'path kind files present')


class Plan:
    """every kept change placed, before any file is written: `content` {generated file: what it becomes}, `kept` [Kept],
    `by` {generated file: [the kept files that change it]}, `notes` {kept file: [how it was placed]}, `errors` {kept file:
    (the generated file or None, why it does not apply)}"""

    def __init__(self, root='.', names=None):
        self.root, self.names = root, names or Names(root)
        self.content, self.kept, self.notes, self.errors = {}, [], {}, {}
        self.by, self.edits = collections.defaultdict(list), collections.defaultdict(list)
        for kind, p, rel in _kept(root):
            if kind == 'other':
                self.kept.append(Kept(p, kind, (), True))
                continue
            self.notes[p] = []
            try:
                files, present = (self._whole if kind == 'image' else self._text)(p, rel)
            except (PatchError, OSError) as ex:
                f = self._file(p, rel)
                self.errors[p] = (f, str(ex))
                files, present = (f,) if f else (), True
            self.kept.append(Kept(p, kind, files, present))
            for f in files:
                self.by[f].append(p)
        for f, es in self.edits.items():
            whose = sorted({p for p, _ in es})
            if any(p in self.errors for p in whose):
                continue
            try:
                self.content[f] = put(_read(original(f, root)).splitlines(True), [e for _, e in es], ' and '.join(whose))
            except (PatchError, OSError) as ex:
                for p in whose:
                    self.errors[p] = (f, str(ex))

    def _target(self, ident, rel):
        """the generated file of a kept change: its identity's; without one, the one that had the path it was kept under"""
        n = self.names
        ident = ident or n.owner(rel)
        if ident is not None and n.path:
            if ident not in n.path:
                raise PatchError('no file has the identity %s any more: its piece is gone from eltail.jp.yaml '
                                 '(docs/CATALOGUE.md, "What a change does to identities")' % ident)
            rel = n.path[ident]
        return _under(self.root, ASSETS, rel)

    def _file(self, p, rel):
        """the generated file of a kept change that does not apply, as far as it can be told"""
        try:
            return self._target(_read_base(p + BASE)[0] if is_whole(rel) else parse(_read(p), p).id, rel)
        except (PatchError, OSError):
            return _under(self.root, ASSETS, rel)

    def _present(self, p, f, ident):
        return os.path.normpath(p) == kept_path(f, self.root) and (ident is not None or not self.names.path)

    def _whole(self, p, rel):
        if not os.path.isfile(p + BASE):
            raise PatchError('%s has no %s naming the %s it replaces: save the edit again' % (p, p + BASE, _what(rel)))
        ident, base = _read_base(p + BASE)
        f = self._target(ident, rel)
        pf = original(f, self.root)
        if not os.path.isfile(pf):
            return (f,), True                           # the split wrote no such file: the caller says so
        key, _ = whole_key(f, _read_bytes(pf), pf)
        if key != base:
            raise PatchError('%s: the extracted %s is not the one %s replaces (it was %s, it is now %s): look at '
                             'the new %s and save the edit again, or remove the kept %s' % (
                                 f, _what(f), p, base[:12], key[:12], _what(f), _what(f)))
        whole_key(f, _read_bytes(p), p)                 # it must still be a PNG (a WAV file) this reads
        problem = ci_palette_problem(f, _read_bytes(p), _read_bytes(pf)) if is_image(f) else None
        if problem:
            raise PatchError(problem)
        if f in self.content:
            raise PatchError('%s has two kept %ss: %s and %s' % (f, _what(f), self.by[f][0], p))
        self.content[f] = _read_bytes(p)
        return (f,), self._present(p, f, ident)

    def _text(self, p, rel):
        patch = parse(_read(p), p)
        f = self._target(patch.id, rel)
        if not f.endswith(TEXT_KINDS):
            raise PatchError('%s is no generated text this step puts changes into' % f)
        pf = original(f, self.root)
        if not os.path.isfile(pf):
            return (f,), True
        placed = place(patch, _read(pf).splitlines(True), _rel(f, self.root), p, self.notes[p], self.names)
        files = tuple(_under(self.root, ASSETS, x) for x in placed)
        for x, es in zip(files, placed.values()):
            self.edits[x] += [(p, e) for e in es]
        return files, self._present(p, f, patch.id) and not self.notes[p]

    def expected(self, f):
        """what the extraction leaves at generated file f: its untouched copy with its kept change (bytes for an image,
        text otherwise); raises PatchError when the kept change does not apply"""
        for p in self.by.get(f, ()):
            if p in self.errors:
                raise PatchError(self.errors[p][1])
        if f in self.content:
            return self.content[f]
        pf = original(f, self.root)
        return _read_bytes(pf) if is_whole(f) else _read(pf)


# -- files, state ----------------------------------------------------------------------------------------------------
def _read(path):
    try:
        with open(path, encoding='utf-8') as f:        # universal newlines: a CRLF copy reads as LF
            return f.read()
    except UnicodeDecodeError:
        raise PatchError('%s is not UTF-8 text: save it as UTF-8' % path)


def _read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def _sha1_file(path):
    return hashlib.sha1(_read_bytes(path)).hexdigest()


def _norm(f, root='.'):
    return os.path.normpath(os.path.relpath(f, root)).replace(os.sep, '/')


def _state_path(root='.'):
    return os.path.join(root, ASSETS, STATE)


def _marker_path(root='.'):
    return os.path.join(root, ASSETS, MARKER)


State = collections.namedtuple('State', 'file original holds id')       # a row of the state file


def _read_state(root='.'):
    """{generated file: State} as ./configure's last step left them: the file's SHA-1, its untouched copy's or None, the digest
    of the kept change that is in it ('' for none, None where an earlier version of this tool wrote the row), its identity"""
    out = {}
    p = _state_path(root)
    if os.path.isfile(p):
        with open(p, encoding='utf-8') as f:
            for line in f:
                row = line.rstrip('\n').split('\t')
                if not line.startswith('#') and len(row) >= 2:
                    row += [''] * (3 - len(row))
                    out[row[0]] = State(row[1], row[2] or None, *((row[3], row[4] or None) if len(row) > 4 else (None, None)))
    return out


def _save_state(root, rows):
    _write(_state_path(root), '# written by tools/asset_patches.py: each generated file, its untouched copy, the kept change in '
           'it and its identity, as the last ./configure left them\n' + ''.join(
               '%s\t%s\t%s%s\n' % (r, s.file, s.original or '', '' if s.holds is None else '\t%s\t%s' % (s.holds, s.id or ''))
               for r, s in sorted(rows.items())))


def _digest(content):
    return hashlib.sha1(content if isinstance(content, bytes) else content.encode('utf-8')).hexdigest()


def _holds(root, names, f, content):
    """write down that generated file f has the kept change in it that makes it `content` (None: it has none)"""
    rows, key = _read_state(root), _norm(f, root)
    row = rows.get(key, State('', None, '', None))
    rows[key] = row._replace(holds=_digest(content) if content is not None else '', id=row.id or names.id.get(_rel(f, root)))
    _save_state(root, rows)


def _includes(src, edits, text):
    """whether `text` has everything in it that `edits` make of the untouched lines `src`"""
    want, have = ''.join(put(src, edits, 'the kept change')).splitlines(True), _lines(text)
    changed = [(a, b) for t, _, _, a, b in difflib.SequenceMatcher(None, src, want).get_opcodes() if t != 'equal']
    same = [(a, b) for t, a, b, _, _ in difflib.SequenceMatcher(None, want, have).get_opcodes() if t == 'equal']
    return all(any(x <= a and b <= y and (a < b or x < a < y) for x, y in same) for a, b in changed)


def _generated(root='.'):
    """every generated file under assets/ this tool follows: those with an untouched copy"""
    base = os.path.join(root, ASSETS, ORIGINALS)
    for d, _, files in os.walk(base):
        for name in sorted(files):
            yield _under(root, ASSETS, os.path.relpath(os.path.join(d, name), base))


def _earlier(root, names, state=None):
    """{file that an earlier version left and the present one has not written since: its state}: its path is in no list now,
    or another file's (the state has the identity), or its untouched copy is still where versions up to Snapshot 27 had it"""
    if not names.listed:
        return {}
    out = {}
    for r, s in (_read_state(root) if state is None else state).items():
        f, rel = _under(root, r), r[len(ASSETS) + 1:]
        if os.path.isfile(f) and (rel not in names.listed or _identity(s, rel, names) != names.id.get(rel) or (
                os.path.isfile(f + '.pristine') and not os.path.isfile(original(f, root)))):
            out[f] = s
    return out


def _identity(state, rel, names):
    """the identity of the file that stood at a path when its state was written down"""
    return state.id or names.owner(rel)


def _earlier_original(f, state, root):
    """the untouched copy that the version which wrote the file left: up to Snapshot 27 beside it"""
    there = [p for p in (original(f, root), f + '.pristine') if os.path.isfile(p)]
    return next((p for p in there if state.original in (None, _sha1_file(p))), there[0] if there else original(f, root))


def _kept_for(root, names):
    """{identity: [the kept changes of that file]}, by what each says of itself (by its path where it says nothing)"""
    out = collections.defaultdict(list)
    for kind, p, rel in _kept(root):
        if kind != 'other':
            try:
                with open(p + BASE if kind == 'image' else p, encoding='utf-8') as f:
                    m = (_BASE if kind == 'image' else _HEADER).match(f.readline().rstrip('\n'))
            except (OSError, ValueError):
                m = None
            out[m and m.group(1) or names.owner(rel)].append(p)
    return out


def _earlier_edited(f, state, root, names, kept):
    """whether a file that an earlier version left holds an edit that is not kept: it changed since the last ./configure, and
    no kept change of it makes it what it is"""
    if state.file == _sha1_file(f):
        return False
    old = _earlier_original(f, state, root)
    for p in kept.get(_identity(state, _rel(f, root), names), ()):
        try:
            if state.original in (None, _sha1_file(old)) and same_content(
                    f, _read_bytes(p) if is_whole(f) else apply(_read(old), _read(p), p)):
                return False
        except (PatchError, OSError):
            pass
    return True


def _write_state(root='.', names=None, holds=None):
    """after a split that went through: each generated file as it is now, with the kept change that is in it (`holds`
    {file: content}); what an earlier version left stays known until `migrate`"""
    names, holds = names or Names(root), holds or {}
    rows = {r: s for r, s in _read_state(root).items() if names.listed and r[len(ASSETS) + 1:] not in names.listed and
            os.path.isfile(os.path.join(root, r))}
    for f in _generated(root):
        if os.path.isfile(f) and _norm(f, root) not in rows:
            rows[_norm(f, root)] = State(_sha1_file(f), _sha1_file(original(f, root)), _digest(holds[f]) if f in holds else '',
                                         names.id.get(_rel(f, root)))
    _save_state(root, rows)


def same_content(f, exp):
    """generated file f has the content `exp` (as Plan.expected gives it): an image by its image key, so a PNG written
    again with the same pixels compares equal; text with its final newline as a patch line has it"""
    if isinstance(exp, bytes):
        data = _read_bytes(f)
        if data == exp:
            return True
        try:
            return whole_key(f, data)[0] == whole_key(f, exp, 'the expected content')[0]
        except PatchError:
            return False
    return ''.join(_lines(_read(f))) == ''.join(_lines(exp))


def edits(root='.', plan=None):
    """(the generated files holding an edit not kept, those that are their extracted form without their kept change,
    error lines for files whose state cannot be told, files checked): the guard's rule, also `save --all`'s"""
    found, unapplied, errors, n = [], [], [], 0
    state, plan = _read_state(root), plan or Plan(root)
    seen = set(_earlier(root, plan.names, state))       # `migrate` sees to these
    for f in list(_generated(root)) + [_under(root, r) for r in state]:
        if f in seen or not os.path.isfile(f):
            continue
        seen.add(f)
        n += 1
        entry = state.get(_norm(f, root))
        pf = original(f, root)
        try:
            if entry and entry[0] == _sha1_file(f):
                continue                                # as the last ./configure left it
            if entry and (not os.path.isfile(pf) or (entry[1] is not None and entry[1] != _sha1_file(pf))):
                errors.append('%s changed since the last ./configure, and so did its untouched copy %s (edited, '
                              'replaced or removed), so whether it holds an edit that is not kept cannot be told: if it '
                              'holds one you want, copy it somewhere safe; then delete %s and %s and run ./configure'
                              % (f, pf, f, pf))
                continue
            if not os.path.isfile(pf):
                continue                                # no record and no untouched copy: nothing to compare it with
            if same_content(f, plan.expected(f)):
                continue                                # its untouched copy with its kept change (as save and restore leave it)
            pristine = _read_bytes(pf) if is_whole(f) else _read(pf)
            if f in plan.content and same_content(f, pristine):
                unapplied.append(f)                     # a revert, or the split run outside ./configure
            else:
                found.append(f)
        except (PatchError, OSError) as ex:
            errors.append('%s changed since the last ./configure, and whether it holds an edit that is not kept cannot '
                          'be told: %s' % (f, ex))
    return found, unapplied, errors, n


def _remove_built(f, root='.'):
    """remove a generated file and its build objects, so that `ninja` run alone stops on it"""
    gone = []
    rel = _norm(f, root)
    for p in (f, os.path.join(root, BUILD, rel + '.o'), os.path.join(root, BUILD, rel + '.j'),
              os.path.join(root, BUILD, rel[:-len(IMAGE_KIND)] + '.j') if is_image(f) else None,
              os.path.join(root, BUILD, rel[:-len(SOUND_KIND)] + '.vadpcm') if f.endswith(SOUND_KIND) else None):
        if p and os.path.isfile(p):
            os.remove(p)
            gone.append(p)
    return gone


def _write(path, content):
    """a file written whole, then put in place: never one cut short"""
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path + '.part', 'wb') as w:
        w.write(content if isinstance(content, bytes) else content.encode('utf-8'))
    os.replace(path + '.part', path)


def _remove(top, *paths):
    """remove the files that are there, and the folders below `top` that they leave empty"""
    for path in paths:
        if os.path.isfile(path):
            os.remove(path)
            d = os.path.dirname(path)
            while os.path.normpath(d) != os.path.normpath(top) and not os.path.islink(d) and not os.listdir(d):
                os.rmdir(d)
                d = os.path.dirname(d)


# -- the commands --------------------------------------------------------------------------------------------------
def save(f, root='.', plan=None):
    """keep generated file f's change; returns (ok, message)"""
    f, plan = os.path.normpath(f), plan or Plan(root)
    pf = original(f, root)
    if not os.path.isfile(pf):
        return False, ('%s: no %s: nothing puts a kept change back into this file (only the generated files with an '
                       'untouched copy under %s/%s/; run ./configure first)' % (f, pf, ASSETS, ORIGINALS))
    entry = _read_state(root).get(_norm(f, root))
    if f in _earlier(root, plan.names):
        return False, ('%s: not saved: an earlier version of this repository wrote this file: run `python3 '
                       'tools/asset_patches.py migrate`, which keeps its edit for the file that has its data now' % f)
    if entry and entry[1] is not None and entry[1] != _sha1_file(pf):
        return False, ('%s: not saved: its untouched copy %s changed since the last ./configure, so a change made '
                       'against it would not be the one made against the extracted file' % (f, pf))
    rel, kept, ident = _rel(f, root), kept_path(f, root), plan.names.id.get(_rel(f, root))
    mine = [k for k in plan.kept if f in k.files]
    if any(len(k.files) > 1 for k in mine):
        return False, ('%s: not saved: a change that was kept for one file belongs to several now (%s): run `python3 '
                       'tools/asset_patches.py migrate --write` first' % (f, ', '.join(k.path for k in mine)))
    if any(os.path.normpath(k.path) == kept and f not in k.files for k in plan.kept):
        return False, ('%s: not saved: %s is the change of another file, which had this path before: run `python3 '
                       'tools/asset_patches.py migrate --write`, which moves it, then save again' % (f, kept))
    # the kept change goes only where it is in the file, so that the new one includes it; one that does not apply is put aside
    fail = [k.path for k in mine if k.path in plan.errors]
    if mine and not fail and not _in_it(f, pf, entry, plan):
        return False, ('%s: not saved: the kept change %s is not in this file (it came after the last ./configure, or was '
                       'changed since), and would be lost. Copy your edited file somewhere, run `python3 '
                       'tools/asset_patches.py restore %s`, which puts the kept change in, make your edit there again and save' % (
                           f, ', '.join(k.path for k in mine), f))
    aside = '; the one that did not apply: %s/' % os.path.normpath(_keep_before(root, fail)) if fail else ''
    # the same file's change, kept at a path that the file had before: the new one takes its place
    earlier = [x for k in mine if os.path.normpath(k.path) != kept for x in (k.path, k.path + BASE)]
    top = os.path.join(root, PATCHES)
    if is_whole(f):
        pdata, edata = _read_bytes(pf), _read_bytes(f)
        try:
            pkey, pfmt = whole_key(f, pdata, pf)
            ekey, efmt = whole_key(f, edata, f)
        except PatchError as ex:
            return False, '%s: not saved: %s' % (f, ex)
        problem = ci_palette_problem(f, edata, pdata) if ekey != pkey and is_image(f) else None
        if problem:
            return False, problem + ': not saved'
        if ekey == pkey:
            removed = [k.path for k in mine] or [x for x in (kept, kept + BASE) if os.path.isfile(x)]
            _remove(top, kept, kept + BASE, *earlier)
            _holds(root, plan.names, f, None)
            return True, '%s: the extracted %s%s%s' % (f, _what(f), '; removed %s' % ', '.join(removed) if removed else '', aside)
        _write(kept + BASE, _base_line(f, root, ident, pkey, pfmt))
        _write(kept, edata)
        _remove(top, *earlier)
        _holds(root, plan.names, f, edata)
        if is_image(f):
            note = '' if efmt == pfmt else (' (it was %s, it is %s: the display list that loads it must load the new '
                                            'one)' % (_describe(pfmt), _describe(efmt)))
        else:
            note = (' (it was %s, it is %s: the codebook and loop of the wavetables that play it must suit it: '
                    'docs/AUDIO.md)' % (_describe(pfmt), _describe(efmt)))
        return True, '%s: saved %s whole%s%s' % (f, kept, note, aside)
    pristine, edited = _read(pf), _read(f)
    diff = make(pristine, edited, rel, plan.names)
    if not diff:
        removed = [k.path for k in mine] or ([kept] if os.path.isfile(kept) else [])
        _remove(top, kept, *earlier)
        _holds(root, plan.names, f, None)
        return True, '%s: no change from the generated text%s%s' % (f, '; removed %s' % ', '.join(removed) if removed else '', aside)
    if apply(pristine, diff, kept) != ''.join(_lines(edited)):   # the patch must rebuild the edited file
        return False, '%s: the patch would not rebuild the edited file: not saved' % f
    _write(kept, diff)
    _remove(top, *earlier)
    _holds(root, plan.names, f, apply(pristine, diff, kept))
    tags = [g for h in parse(diff).hunks for g, _ in h.entries]
    return True, '%s: saved %s (+%d -%d lines)%s' % (f, kept, tags.count('+'), tags.count('-'), aside)


def _in_it(f, pf, entry, plan):
    """whether generated file f has its kept change in it: it was there when the file was last written or saved, or it can be
    seen in the file"""
    content = plan.content.get(f)
    if content is None or entry and entry.holds == _digest(content) or same_content(f, content):
        return True
    return not is_whole(f) and _includes(_read(pf).splitlines(True), [e for _, e in plan.edits[f]], _read(f))


CUT_OFF = ('the last ./configure was cut off during its split (%s is still there): a file that split rewrote cannot be '
           'told from an edit made since. If no generated file was edited since, run `python3 tools/asset_patches.py '
           'resync`, then ./configure; if one was, copy it somewhere safe first')


def guard(root='.', begin_split=False):
    """./configure's step before the split; returns the list of error lines. With begin_split (./configure's call), a
    passing guard leaves the marker that `extracted` or `resync` removes"""
    if os.path.isfile(_marker_path(root)):
        return [CUT_OFF % _marker_path(root)]
    if _moving(root):
        return [_moving(root)]
    plan = Plan(root)
    found, unapplied, errors, n = edits(root, plan)
    for f in found:
        errors.append('%s holds an edit that is not kept: keep it with `python3 tools/asset_patches.py save %s`, or '
                      'drop it with `python3 tools/asset_patches.py restore %s`' % (f, f, f))
    for f in unapplied:
        errors.append('%s is its extracted form without its kept change (reverted by hand, or split outside '
                      './configure): `python3 tools/asset_patches.py restore %s` puts the kept change back; `python3 '
                      'tools/asset_patches.py save %s` removes the kept change' % (f, f, f))
    earlier, kept = _earlier(root, plan.names), _kept_for(root, plan.names)
    for f, s in sorted(earlier.items()):
        if _earlier_edited(f, s, root, plan.names, kept):
            errors.append('%s holds an edit that is not kept, and an earlier version of this repository wrote the file: '
                          '`python3 tools/asset_patches.py migrate` shows how it keeps the edit, `migrate --write` does '
                          'it' % f)
    for f, kind in _own_bytes(root, plan.names):
        errors.append('%s has other bytes than the original ROM, and ./configure would write the original over it. This tool '
                      'keeps no change of a %s. Put your file into a folder of your own, outside %s/%s, then delete this one' % (
                          f, *(('song', ASSETS, ', and name it in %s/audio/songs.seqbank.s (docs/AUDIO.md, "Changing the audio")' % ASSETS)
                               if kind == 'song' else ('binary piece', ASSETS, ''))))
    if not errors:
        print('asset_patches: guard: %d generated files checked, none holds an edit that is not kept' % n)
        if earlier:
            print('asset_patches: note: %d unedited files in %s/ are of an earlier version of this repository: `python3 '
                  'tools/asset_patches.py migrate --write` clears away what this one does not write' % (len(earlier), ASSETS))
        if begin_split:
            os.makedirs(os.path.join(root, ASSETS), exist_ok=True)
            rows = ['%s\t%s\n' % (_norm(f, root), _sha1_file(f)) for f in _split_written(root, plan.names)]
            tmp = _marker_path(root) + '.tmp'           # written whole, then put in place: never a marker cut short
            with open(tmp, 'w', encoding='utf-8', newline='\n') as w:
                w.write('# asset_patches split snapshot: %d files (written by tools/asset_patches.py guard before the '
                        'split: each generated file as it was; removed when the split is followed, by extracted or '
                        'resync)\n' % len(rows))
                w.writelines(sorted(rows))
            os.replace(tmp, _marker_path(root))
    return errors


def _own_bytes(root, names):
    """the songs and the binary pieces in assets/ that are not the original ROM's bytes any more"""
    rom = os.path.join(root, asset_files.BASEROM)
    rows = [r for r in names.row.values() if r.kind in ('song', 'raw')]
    if not rows or not os.path.isfile(rom):
        return []
    data, out = _read_bytes(rom), []
    for r in rows:
        f = _under(root, ASSETS, r.path)
        if os.path.isfile(f) and _read_bytes(f) != data[r.rom:r.rom + r.size]:
            out.append((f, r.kind))
    return sorted(out)


def _split_written(root='.', names=None):
    """the generated files whose untouched copies this tool keeps, as they stand in assets/ (what an earlier version left
    at another path is none of them)"""
    listed = (names or Names(root)).listed
    for d, _, files in asset_files.walk(os.path.join(root, ASSETS)):
        for name in sorted(files):
            f = os.path.normpath(os.path.join(d, name))
            if name.endswith(TEXT_KINDS + WHOLE_KINDS) and (not listed or _rel(f, root) in listed):
                yield f


_SNAPSHOT = re.compile(r'# asset_patches split snapshot: (\d+) files\b')


def _read_marker(root='.'):
    """({file: SHA-1} as the guard found them just before the split, whether the snapshot is whole: its first line
    states how many files it holds, and it holds that many; a marker from an earlier version has no such line)"""
    out, want = {}, None
    with open(_marker_path(root), encoding='utf-8') as f:
        for k, line in enumerate(f):
            m = _SNAPSHOT.match(line) if k == 0 else None
            if m:
                want = int(m.group(1))
            elif not line.startswith('#'):
                parts = line.rstrip('\n').split('\t')
                if len(parts) == 2:
                    out[parts[0]] = parts[1]
    return out, want is not None and want == len(out)


def _keep_original(f, root):
    pf = original(f, root)
    os.makedirs(os.path.dirname(pf), exist_ok=True)
    shutil.copyfile(f, pf)


def resync(root='.'):
    """after a split that stopped: each generated file that changed since the guard ran just before it (the marker holds
    them as they were then) is the split's output and becomes its new untouched copy; a file the split did not reach keeps
    its own. Writes the state, removes the marker. Returns False when there is no marker (no split to follow)"""
    if not os.path.isfile(_marker_path(root)):
        print('asset_patches: resync: no %s: no split was cut off, nothing to do' % _marker_path(root))
        return False
    before, whole = _read_marker(root)
    if not whole:
        print('asset_patches: resync: not done: %s holds no whole snapshot of the files before the split (it was '
              'written by an earlier version of this tool), so what the split rewrote cannot be told from kept changes. '
              'Copy any generated file you edited since the last ./configure somewhere safe, then remove the assets/ '
              'folder (kept changes are under asset_patches/ and come back) and run ./configure' % _marker_path(root))
        return False
    names, rows, taken = Names(root), _read_state(root), []
    for f in list(_split_written(root, names)):
        if before.get(_norm(f, root)) != _sha1_file(f) or not os.path.isfile(original(f, root)):
            _keep_original(f, root)
            taken.append(f)
    plan = Plan(root, names)                            # the kept changes back into what the split wrote, where they apply
    for f in taken:
        back = f in plan.content and not any(p in plan.errors for p in plan.by[f])
        if back:
            _write(f, plan.content[f])
        rows[_norm(f, root)] = State(_sha1_file(f), _sha1_file(original(f, root)), _digest(plan.content[f]) if back else '',
                                     names.id.get(_rel(f, root)))
    _save_state(root, {r: s for r, s in rows.items() if os.path.isfile(os.path.join(root, r))})     # the others' as they were
    os.remove(_marker_path(root))
    print('asset_patches: resync: %d generated files that the split rewrote taken as their untouched copies; the state '
          'recorded' % len(taken))
    return True


def extracted(root='.'):
    """./configure's step after the split; returns the list of error lines"""
    errors, copies, applied, names, holds = [], 0, 0, Names(root), {}
    try:
        for f in list(_split_written(root, names)):
            _keep_original(f, root)
            copies += 1
        plan = Plan(root, names)
        for k in plan.kept:
            if k.kind == 'other':
                errors.append('%s: not a kept change (a text patch ends in .patch, a kept image or sound is a .png or '
                              '.wav file with its .base): remove it or save the change again' % k.path)
            elif k.path in plan.errors:
                f, why = plan.errors[k.path]
                gone = _remove_built(f, root) if f else []
                errors.append('%s: the kept change does not apply: %s%s' % (
                    f or k.path, why, ' (removed %s, so that `ninja` alone stops; to remake the change, copy %s to %s, '
                    'make the edit again and save it)' % (', '.join(gone), original(f, root), f) if gone else ''))
            elif not all(os.path.isfile(f) for f in k.files):
                errors.append('%s: the split wrote no %s, the file it changes: remove it or remake it' % (
                    k.path, ', '.join(k.files)))
        for f, content in sorted(plan.content.items()):
            if os.path.isfile(f) and not any(p in plan.errors for p in plan.by[f]):
                _write(f, content)
                holds[f] = content
                applied += 1
                print('asset_patches: %s: applied %s' % (f, ', '.join(plan.by[f])))
        for p, notes in sorted(plan.notes.items()):
            for note in notes if p not in plan.errors else ():
                print('asset_patches: note: %s' % note)
        late = sum(1 for k in plan.kept if not k.present)
        if late and not errors:
            print('asset_patches: note: %d kept change(s) are in an earlier form or at an earlier path. They apply as they '
                  'are; `python3 tools/asset_patches.py migrate` writes them anew' % late)
    finally:
        if os.path.isdir(os.path.join(root, ASSETS)):
            _write_state(root, names, holds)            # also after an error: the files are as this step left them
        if os.path.isfile(_marker_path(root)):
            os.remove(_marker_path(root))
    if not errors:
        print('asset_patches: extracted: %d untouched copies written, %d file(s) with a kept change' % (copies, applied))
    return errors


def _kept(root='.'):
    """every kept change: (kind, kept file, the path under assets/ that its own path says); kind 'text' or 'image';
    anything else 'other'"""
    base, been = os.path.join(root, PATCHES), set()
    for d, dirs, files in os.walk(base, followlinks=True):      # a folder in it may be a link to where you keep your changes
        dirs[:] = sorted(x for x in dirs if os.path.realpath(os.path.join(d, x)) not in been)
        been.update(os.path.realpath(os.path.join(d, x)) for x in dirs)
        for name in sorted(files):
            p = os.path.normpath(os.path.join(d, name))
            rel = os.path.relpath(p, base).replace(os.sep, '/')
            if name.endswith('.patch'):
                yield 'text', p, rel[:-len('.patch')]
            elif name.endswith(WHOLE_KINDS):
                yield 'image', p, rel
            elif name.endswith(tuple(k + BASE for k in WHOLE_KINDS)):
                if not os.path.isfile(p[:-len(BASE)]):
                    yield 'other', p, None          # a .base whose image is missing
            else:
                yield 'other', p, None


# -- after an update of the repository ---------------------------------------------------------------------------------
def migrate(root='.', write=False):
    """(status, the lines to print): see the module's notes"""
    names = Names(root)
    if not names.listed:
        return 1, ['migrate: no %s: run ./configure (it writes the list first, also where it then stops)' % asset_files.LIST]
    if os.path.isfile(_marker_path(root)):
        return 1, ['migrate: not done: %s' % (CUT_OFF % _marker_path(root))]
    again = []
    if _moving(root):
        if not write:
            return 1, [_moving(root)]
        again = [_resume(root)]
    rc, said, earlier, pieces = 0, again, _earlier(root, names), _earlier_pieces(root, names)
    if earlier or pieces:
        rc, more = _migrate_files(root, names, write, earlier, pieces)
        said = said + more
    if not any(os.path.isfile(original(os.path.join(ASSETS, x), root)) for x in names.listed):
        return (rc, said + ['now run ./configure']) if earlier or pieces else (1, ['migrate: run ./configure first: there are no untouched '
                                                                      'copies of the present files yet'])
    rc2, said2 = _migrate_kept(root, names, write)
    return rc or rc2, said + said2


def _keep_before(root, only=None):
    """a whole copy of asset_patches/ beside it, under a name that is free; or (`only`) of some of its files, and then the name"""
    dst, k = os.path.join(root, BEFORE), 1
    while os.path.exists(dst):
        k += 1
        dst = os.path.join(root, '%s.%d' % (BEFORE, k))
    if only is not None:
        for p in only:
            for x in (p, p + BASE):
                if os.path.isfile(x):
                    _write(os.path.join(dst, os.path.relpath(x, os.path.join(root, PATCHES))), _read_bytes(x))
        return dst
    shutil.copytree(os.path.join(root, PATCHES), dst + '.part')
    os.rename(dst + '.part', dst)
    return 'your changes as they were kept: %s/' % os.path.normpath(dst)


def _earlier_pieces(root, names):
    """the binary pieces and songs that an earlier version left at other paths, where they are the original ROM's bytes still
    (this tool keeps no edit of them)"""
    rom, out = None, []
    for rel, ident in names.former().items():
        r, f = names.row.get(ident), _under(root, ASSETS, rel)
        if rel not in names.listed and r and r.kind in ('raw', 'song') and os.path.isfile(f):
            rom = rom or _read_bytes(os.path.join(root, asset_files.BASEROM))
            if _read_bytes(f) == rom[r.rom:r.rom + r.size]:
                out.append(f)
    for d, _, files in os.walk(os.path.join(root, ASSETS)):     # the untouched copies of files that are no more, and those that
        for n in files:                                         # versions up to Snapshot 27 kept beside their files
            f = os.path.normpath(os.path.join(d, n))
            if n.endswith('.pristine'):
                of = f[:-len('.pristine')]
                if not os.path.isfile(of) or os.path.isfile(original(of, root)):
                    out.append(f)
            elif _rel(f, root).startswith(ORIGINALS + '/'):
                rel = _rel(f, root)[len(ORIGINALS) + 1:]
                if rel not in names.listed and not os.path.isfile(_under(root, ASSETS, rel)):
                    out.append(f)
    return out


def _migrate_files(root, names, write, earlier, pieces):
    """the files that an earlier version left: their edits kept, the rest cleared away. Nothing is cleared before its edit is
    written, and no row of the state is touched but the cleared files'"""
    kept, taken = _kept_for(root, names), set()
    rc, said, keep, clear = 0, [], [], [(p, p) for p in pieces]
    for f, state in sorted(earlier.items()):
        rel, old = _rel(f, root), _earlier_original(f, state, root)
        ident = _identity(state, rel, names)
        stays = names.path.get(ident) == rel            # the same file at the same path: only its copy is of the earlier version
        if not _earlier_edited(f, state, root, names, kept):
            # a file that ./configure left so stays; one that holds its kept change since is written again with it
            clear.append((old if stays and state.file == _sha1_file(f) else f, old))
            continue
        try:
            if ident not in names.path:
                raise PatchError('no file of this version has its data')
            if not os.path.isfile(old) or state.original not in (None, _sha1_file(old)):
                raise PatchError('its untouched copy is gone or changed, so its edit cannot be told')
            new, there = _under(root, ASSETS, names.path[ident]), kept.get(ident, [])
            for p in there:
                if not _had(root, f, old, p, state):
                    raise PatchError('%s is a kept change of it that it did not hold, and would be lost' % p)
            if is_whole(f):
                key, fmt = whole_key(f, _read_bytes(old), old)
                whole_key(f, _read_bytes(f), f)
                problem = ci_palette_problem(f, _read_bytes(f), _read_bytes(old)) if is_image(f) else None
                if problem:
                    raise PatchError(problem)
                content, base = _read_bytes(f), _base_line(new, root, ident, key, fmt)
            else:
                content, base = make(_read(old), _read(f), rel), None
                if not content:
                    clear.append((f, old))
                    continue
                content = content.replace('# asset_patches: ', '# asset_patches: %s, ' % ident, 1)
        except (PatchError, OSError) as ex:
            said.append('%s: left as it is: %s. Copy it somewhere safe, then delete it' % (f, ex))
            rc = 1
            continue
        to = kept_path(new, root)
        if to in taken or os.path.isfile(to) and to not in map(os.path.normpath, there):
            to = _under(root, PATCHES, ident, os.path.basename(to))     # another file's change has the place until it is moved
        taken.add(to)
        said.append('%s: its edit%s kept as %s' % (f, ', with the change of it that %s holds,' % there[0] if there else '', to))
        keep.append((f, old, to, content, base, there))
    said.append('%d file(s) of an earlier version: %d edit(s) to keep, %d unedited to clear away%s' % (
        len(earlier) + len(pieces), len(keep), len(clear), '' if write else ' (nothing done: `migrate --write` does it)'))
    if write:
        top, rows = os.path.join(root, PATCHES), _read_state(root)
        if any(row[-1] for row in keep):
            said.append(_keep_before(root))
        for f, old, to, content, base, there in keep:
            if base:
                _write(to + BASE, base)
            _write(to, content)
            for p in there:
                if os.path.normpath(p) != to:
                    _remove(top, p, p + BASE)
            clear.append((f, old))
        for f, old in clear:
            _remove(os.path.join(root, ASSETS), f, old)
            rows.pop(_norm(f, root), None)
        _save_state(root, rows)
    return rc, said


def _had(root, f, old, p, state):
    """whether the kept change p was in file f when it was edited further, as far as it can be told"""
    if is_whole(f):                                     # an earlier version's state cannot tell; the copy that `migrate` makes has it
        return state.holds is None or state.holds == _digest(_read_bytes(p))
    src, rel = _read(old).splitlines(True), _rel(f, root)
    edits = place(parse(_read(p), p), src, rel, p)[rel]
    content = put(src, edits, p)
    return _digest(content) == (state.file if state.holds is None else state.holds) or _includes(src, edits, _read(f))


def _groups(plan, files):
    """the files in groups that have to be written together, because a kept change of one changes the others"""
    left, out = set(files), []
    while left:
        group, more = set(), {min(left)}
        while more:
            group |= more
            more = {f for k in plan.kept if set(k.files) & group for f in k.files} - group
        left -= group
        out.append(sorted(group))
    return out


def _migrate_kept(root, names, write):
    """every kept change in the present form, at its file's present path, once it is proved to make the same file"""
    plan, said, new, rc = Plan(root, names), [], {}, 0
    for k in plan.kept:
        if k.kind == 'other':
            said.append('%s: not a kept change: left as it is' % k.path)
        elif k.path in plan.errors:
            said.append('%s: does not apply, left as it is: %s' % (k.path, plan.errors[k.path][1]))
    groups, whose = [], lambda gs: {os.path.normpath(p) for g in gs for f in g for p in plan.by[f]}
    for g in _groups(plan, [f for k in plan.kept if not k.present for f in k.files]):
        wrong = {os.path.normpath(p) for p in plan.errors} & whose([g])
        if not wrong:
            groups.append(g)
        elif whose([g]) - wrong:
            said.append('%s: left as it is: it changes a file that %s changes too' % (
                ', '.join(sorted(whose([g]) - wrong)), ', '.join(sorted(wrong))))
    while True:                                         # the place of a change that stays is not written over
        stuck = [(g, kept_path(f, root)) for g in groups for f in g
                 if os.path.isfile(kept_path(f, root)) and kept_path(f, root) not in whose(groups)]
        if not stuck:
            break
        rc = 1
        groups.remove(stuck[0][0])
        said.append('%s: left as it is: %s has its place, and stays there' % (', '.join(sorted(whose([stuck[0][0]]))), stuck[0][1]))
    late = [f for g in groups for f in g]
    for f in late:
        content, pf, kept = plan.content[f], original(f, root), kept_path(f, root)
        if is_whole(f):
            new[kept + BASE] = _base_line(f, root, names.id.get(_rel(f, root)), *whole_key(f, _read_bytes(pf), pf))
            new[kept] = content
        else:
            new[kept] = make(_read(pf), content, _rel(f, root), names)
            if apply(_read(pf), new[kept], kept) != ''.join(_lines(content)):
                return 1, said + ['%s: the change written anew would not make the same file: nothing written' % f]
        said.append('%s -> %s' % (', '.join(plan.by[f]), kept))
    total = sum(1 for k in plan.kept if k.kind != 'other')
    said.append('%d kept change(s): %d file(s) to write anew, %d change(s) that do not apply%s' % (
        total, len(late), len(plan.errors), ' (nothing done: `migrate --write` does it)' if late and not write else ''))
    if write and late:
        before, olds = _keep_before(root), whose(groups)
        said.append(before)
        _write(_moving_path(root), before.split(': ', 1)[1].rstrip('/') + '\n')        # until all is done: `_resume`
        for p, content in sorted(new.items(), key=lambda x: os.path.exists(x[0])):      # first what is in no one's place
            _write(p, content)
        for p in sorted(olds - set(new)):
            _remove(os.path.join(root, PATCHES), p, p + BASE)
        after = Plan(root, names)
        bad = [f for f in late if f not in after.content or after.content[f] != plan.content[f]]
        if bad:
            return 1, said + ['%s: the change written anew makes another file; the copy above has your changes whole, and '
                              '`migrate --write` starts from it' % ', '.join(bad)]
        os.remove(_moving_path(root))
        said.append('done: every file that they change is the same as before')
    return 1 if plan.errors else rc, said


def _moving_path(root='.'):
    return os.path.join(root, ASSETS, MOVING)


def _moving(root='.'):
    """what every other command says while a `migrate --write` that was cut off waits to be finished, or None"""
    if not os.path.isfile(_moving_path(root)):
        return None
    return ('`migrate --write` was cut off while it wrote %s/ anew. %s/ has your changes whole: run `python3 '
            'tools/asset_patches.py migrate --write` again, which starts from them' % (PATCHES, _read(_moving_path(root)).strip()))


def _resume(root):
    """asset_patches/ again as it was before a `migrate --write` that was cut off"""
    src, top = os.path.join(root, _read(_moving_path(root)).strip()), os.path.join(root, PATCHES)
    if not os.path.isdir(src):
        raise PatchError('%s/ is gone, the copy that a `migrate --write` made of %s/ before it was cut off: look at what is '
                         'there, then remove %s' % (src, PATCHES, _moving_path(root)))
    for d, _, files in os.walk(src):
        for n in files:
            p = os.path.join(d, n)
            _write(os.path.join(top, os.path.relpath(p, src)), _read_bytes(p))
    for _, p, _ in list(_kept(root)):
        for x in (p, p + BASE):
            if not os.path.isfile(os.path.join(src, os.path.relpath(x, top))):
                _remove(top, x)
    os.remove(_moving_path(root))
    return '%s/ is as it was before the `migrate --write` that was cut off' % PATCHES


def main(argv):
    cmds = ('save', 'restore', 'check', 'list', 'guard', 'extracted', 'resync', 'migrate')
    if not argv or argv[0] not in cmds:
        print(__doc__)
        return 2
    cmd, rc = argv[0], 0
    if cmd in ('guard', 'extracted'):
        errors = guard(begin_split='--begin-split' in argv[1:]) if cmd == 'guard' else extracted()
        for e in errors:
            print('Error: asset_patches: %s' % e, file=sys.stderr)
        if errors and cmd == 'guard':
            print('Error: asset_patches: ./configure stopped before the split, which would overwrite what %d file(s) '
                  'hold' % len(errors), file=sys.stderr)
        return 1 if errors else 0
    if cmd == 'resync':
        return 0 if resync() else 1
    if cmd == 'migrate':
        if argv[1:] not in ([], ['--write']):
            print('migrate: it takes --write, or nothing')
            return 2
        try:
            rc, said = migrate(write=argv[1:] == ['--write'])
        except PatchError as ex:
            rc, said = 1, ['migrate: stopped: %s' % ex]
        print('\n'.join(said))
        return rc
    stop = CUT_OFF % _marker_path('.') if cmd in ('save', 'restore') and os.path.isfile(_marker_path('.')) else _moving()
    if stop:
        print('%s: not done: %s' % (cmd, stop))
        return 1
    argv = argv[:1] + [os.path.relpath(os.path.realpath(x), os.path.realpath('.')) if os.path.isabs(x) else x for x in argv[1:]]
    plan = Plan()
    if cmd == 'save':
        files = argv[1:]
        if files == ['--all']:
            files, unapplied, errors, _ = edits(plan=plan)
            for e in errors:
                print('not checked: %s' % e)
                rc = 1
            for f in unapplied:
                print('not saved: %s is its extracted form without its kept change; `restore %s` puts the change back, '
                      '`save %s` (named) removes it' % (f, f, f))
                rc = 1
            if not files and not errors and not unapplied:
                print('save --all: no generated file holds an edit that is not kept')
        elif not files:
            print('save: name the edited files under %s/, or --all' % ASSETS)
            return 2
        for f in files:
            try:
                ok, msg = save(f, plan=plan)
            except (PatchError, OSError) as ex:
                ok, msg = False, '%s: not saved: %s' % (f, ex)
            print(msg)
            rc = rc if ok else 1
    elif cmd == 'restore':
        if len(argv) < 2:
            print('restore: name the generated files under %s/' % ASSETS)
            return 2
        left = _earlier('.', plan.names)
        for f in map(os.path.normpath, argv[1:]):
            try:
                if f in left:
                    raise PatchError('an earlier version of this repository wrote it: run `python3 tools/asset_patches.py '
                                     'migrate` to keep its edit, or delete the file to drop it')
                if not os.path.isfile(original(f)):
                    print('%s: no %s: nothing to restore it from' % (f, original(f)))
                    rc = 1
                    continue
                _write(f, plan.expected(f))
                _holds('.', plan.names, f, plan.content.get(f))
                print('%s: restored (its untouched copy%s)' % (f, ' and its kept change' if f in plan.content else ''))
            except (PatchError, OSError) as ex:
                print('%s: not restored: %s' % (f, ex))
                rc = 1
    elif cmd == 'check':
        for k in plan.kept:
            missing = [original(f) for f in k.files if not os.path.isfile(original(f))]
            if k.kind == 'other':
                print('FAIL %s: not a kept change' % k.path)
                rc = 1
            elif k.path in plan.errors:
                print('FAIL %s' % plan.errors[k.path][1])
                rc = 1
            elif missing:
                print('FAIL %s: %s is missing (run ./configure)' % (k.path, ', '.join(missing)))
                rc = 1
            else:
                try:
                    same = all(os.path.isfile(f) and same_content(f, plan.expected(f)) for f in k.files)
                except PatchError:
                    same = False                        # another change of the file does not apply: it has its own line
                print('ok   %s -> %s%s' % (k.path, ', '.join(k.files), '' if same else
                                           ' (the file on disk differs: run ./configure, or save it)'))
                for note in plan.notes[k.path]:
                    print('     note: %s' % note)
        print('%d kept change(s), %s' % (len(plan.kept), 'all apply' if rc == 0 else 'some do not apply'))
    else:
        for k in plan.kept:
            print('%s -> %s' % (k.path, ', '.join(k.files) if k.files else '(not a kept change)'))
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
