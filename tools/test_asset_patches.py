#!/usr/bin/env python3
"""test_asset_patches.py: what tools/asset_patches.py promises about your changes (docs/ASSETS.md, "Changing a file, and
keeping the change"), each promise tried in a small tree of its own, with identities and without: made-up files under assets/, "split" again as
./configure splits them, with the tool run by its commands. A change is put back exactly or not at all, and no edit is
overwritten without a word.

    python3 tools/test_asset_patches.py

Writes only into a temporary folder. Exit status 1 when a promise does not hold. Python 3 standard library only."""
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import zlib

TOOLS = os.path.dirname(os.path.abspath(__file__))
fails, done = 0, 0


def check(ok, what):
    global fails, done
    done += 1
    fails += not ok
    print('%s %s' % ('ok  ' if ok else 'FAIL', what))


def png(w, h, rows, ctype=6, palette=None, level=9):
    """a PNG file: `rows` holds the bytes of each row (RGBA, or palette indices with ctype 3)"""
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    out = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ctype, 0, 0, 0))
    if palette:
        out += chunk(b'PLTE', palette)
    return out + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + r for r in rows), level)) + chunk(b'IEND', b'')


def picture(seed, w=4, h=4, level=9):
    return png(w, h, [bytes((seed + x * 7 + y * 31) & 0xFF for x in range(4 * w)) for y in range(h)], level=level)


def indexed(seed, palette):
    return png(4, 4, [bytes((seed + x + y) % 4 for x in range(4)) for y in range(4)], 3, palette)


def sound(values):
    import io
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(struct.pack('<%dh' % len(values), *values))
    return b.getvalue()


LIST = ''.join('    gsDPPipeSync(), /* %d */\n' % i for i in range(30))
TEXT = '#include "common.h"\n\nGfx gList[] = {\n' + LIST + '};\n'
PAL, PAL2 = bytes(range(12)), bytes(range(1, 13))
FILES = {'assets/a/list.gfx.inc.c': TEXT, 'assets/a/run.vtx.inc.c': TEXT.replace('Gfx gList', 'Vtx gRun'),
         'assets/a/pic.rgba16.png': picture(1), 'assets/a/pic.ci8.png': indexed(0, PAL),
         'assets/a/beep.wav': sound([0, 100, -100, 50])}
L, V, P, C, S = FILES


KIND = {'.cmf': 'song', '.gfx.inc.c': 'display-list', '.vtx.inc.c': 'vertices', '.records.inc.c': 'records', '.png': 'texture', '.wav': 'sound', '.strings.txt': 'text'}
IDENTITIES = False


class Tree:
    """a tree with the tool in it; `files` is what the split writes. `ids` {file: identity} and `records` {record name: its
    first byte in the original ROM} are what ./configure writes down first (tools/asset_files.py)"""

    def __init__(self, files=FILES):
        self.dir = tempfile.mkdtemp(prefix='asset_patches_')
        shutil.copytree(TOOLS, os.path.join(self.dir, 'tools'), ignore=lambda d, names: [
            n for n in names if os.path.isdir(os.path.join(d, n)) or not n.endswith(('.py', '.tsv'))])
        self.files = dict(files)
        self.ids = {f: 'asset-%05d' % (i + 1) for i, f in enumerate(files)} if IDENTITIES else {}
        self.records = {'gList': 0x1000, 'gRun': 0x2000} if IDENTITIES else {}
        self.former = {}

    def p(self, f):
        return os.path.join(self.dir, f)

    def read(self, f):
        with open(self.p(f), 'rb') as h:
            return h.read()

    def text(self, f):
        return self.read(f).decode('utf-8')

    def write(self, f, data):
        os.makedirs(os.path.dirname(self.p(f)), exist_ok=True)
        with open(self.p(f), 'wb') as h:
            h.write(data.encode('utf-8') if isinstance(data, str) else data)

    def has(self, f):
        return os.path.isfile(self.p(f))

    def tool(self, *args):
        r = subprocess.run([sys.executable, '-B', 'tools/asset_patches.py', *args], cwd=self.dir, capture_output=True,
                           text=True)
        return r.returncode, r.stdout + r.stderr

    def lists(self):
        if self.ids:
            self.write('assets/.files.tsv', '# id\tpath\n' + ''.join('%s\t%s\t%s\tseg\t0x%X\t0x10\n' % (
                i, f[len('assets/'):], next(k for e, k in KIND.items() if f.endswith(e)), 16 * n) for n, (f, i) in enumerate(self.ids.items())))
            self.write('assets/.records.tsv', '# first byte\tname\n' + ''.join('0x%X\t%s\n' % (a, n) for n, a in self.records.items()))
            self.write('tools/asset_former_paths.tsv', '# identity\tformer path\n' + ''.join('%s\t%s\n' % (i, p) for p, i in self.former.items()))

    def split(self):
        for f, data in self.files.items():
            self.write(f, data)

    def configure(self):
        """./configure's three steps; returns (0 or the failing step's status, everything said)"""
        self.lists()
        rc, said = self.tool('guard', '--begin-split')
        if rc:
            return rc, said
        self.split()
        rc, more = self.tool('extracted')
        return rc, said + more

    def original(self, f):
        """the untouched copy the tool keeps of a generated file"""
        hidden = 'assets/.original/' + f[len('assets/'):]
        return hidden if self.has(hidden) else f + '.pristine'

    def kept(self):
        """the kept changes' files, as paths under asset_patches/"""
        out = []
        for d, _, names in os.walk(self.p('asset_patches')):
            out += [os.path.relpath(os.path.join(d, n), self.p('asset_patches')).replace(os.sep, '/') for n in names]
        return sorted(out)

    def edit(self, f, old, new):
        t = self.text(f)
        assert t.count(old) == 1, (f, old)
        self.write(f, t.replace(old, new))

    def __enter__(self):
        rc, said = self.configure()
        assert rc == 0, said
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.dir)


E = ('    gsDPPipeSync(), /* 12 */\n', '    gsDPPipeSync(), /* 12, edited */\n')


def promises():
    # -- nothing edited, then an edit that is not kept
    with Tree() as t:
        check(t.configure()[0] == 0 and all(t.read(f) == (d.encode() if isinstance(d, str) else d) for f, d in FILES.items()),
              'a tree with no edit is split again, every file as the split writes it')
        for f, edit in ((L, lambda: t.edit(L, *E)), (P, lambda: t.write(P, picture(2))), (S, lambda: t.write(S, sound([5, 6, 7, 8])))):
            edit()
            before = t.read(f)
            rc, said = t.configure()
            check(rc != 0 and f in said and t.read(f) == before, 'an edit not kept stops ./configure before the split: ' + f)
            rc, said = t.tool('restore', f)
            check(rc == 0 and t.configure()[0] == 0, '`restore` drops it, and ./configure goes on: ' + f)

    # -- a kept change comes back, whatever the kind
    with Tree() as t:
        t.edit(L, *E), t.write(P, picture(2, 8, 4)), t.write(S, sound([5, 6, 7, 8, 9])), t.write(C, indexed(1, PAL))
        want = {f: t.read(f) for f in (L, P, S, C)}
        rc, said = t.tool('save', L, P, S, C)
        check(rc == 0 and len(t.kept()) == 7, 'a text, an image of another size, a sound of another length and an indexed image are kept')
        for n in (1, 2):
            rc, said = t.configure()
            check(rc == 0 and all(t.read(f) == d for f, d in want.items()), 'they come back at ./configure number %d, byte for byte' % n)
        check(t.tool('check')[0] == 0, '`check` says that all apply')
        said = t.tool('list')[1]
        check(all(f in said for f in want), '`list` names each file they change')
        patches = os.path.join(t.dir, 'kept_elsewhere')
        shutil.copytree(t.p('asset_patches'), patches)
        with Tree() as u:
            shutil.copytree(patches, u.p('asset_patches'))
            rc, said = u.configure()
            check(rc == 0 and all(u.read(f) == d for f, d in want.items()), 'a clean tree with the kept changes gives the same files')
        t.write(L, FILES[L]), t.write(P, FILES[P])
        rc, said = t.configure()
        check(rc != 0 and L in said and P in said, 'a file put back by hand to its extracted form stops ./configure: the kept change is not dropped unsaid')
        rc, said = t.tool('save', '--all')
        check(rc != 0 and len(t.kept()) == 7, '`save --all` does not take that for a wish to drop the kept change')
        rc, said = t.tool('save', L, P)
        check(rc == 0 and len(t.kept()) == 4 and t.configure()[0] == 0, 'a named `save` of it does')
        check(t.read(L) == FILES[L].encode() and t.read(S) == want[S], 'and the others stay')

    # -- the same picture or sound written by another program is no edit
    with Tree() as t:
        t.write(P, picture(1, level=1))
        check(t.read(P) != FILES[P] and t.configure()[0] == 0, 'the same pixels in another PNG file are no edit')

    # -- the split writes another text (a newer version of the repository)
    with Tree() as t:
        t.edit(L, *E)
        t.tool('save', L)
        t.files[L] = TEXT.replace('Gfx gList', '/* a new line */\n/* and another */\nGfx gList')
        rc, said = t.configure()
        check(rc == 0 and '12, edited' in t.text(L) and 'a new line' in t.text(L) and 'by its context' in said,
              'in another text a change is placed by its context, and the tool says so')
        t.files[L] = TEXT.replace('};\n', '};\nGfx gSecond[] = {\n' + LIST + '};\n')
        rc, said = t.configure()
        if not IDENTITIES:
            check(rc != 0 and '2 places' in said and not t.has(L), 'where its context stands twice ./configure stops, and the file is taken away so that ninja stops too')
        else:                                               # the kept change names its record
            check(rc == 0 and t.text(L).index('12, edited') < t.text(L).index('gSecond'), 'where its context stands in two records the change goes into its own')
            t.files[L] = TEXT.replace(LIST, LIST + LIST)
            rc, said = t.configure()
            check(rc != 0 and '2 places' in said and not t.has(L), 'where its context stands twice in its record ./configure stops, and the file is taken away so that ninja stops too')
        kept = t.text('asset_patches/' + t.kept()[0])
        t.files[L] = TEXT.replace('/* 11 */', '/* eleven */')
        shutil.rmtree(t.p('assets'))
        rc, said = t.configure()
        check(rc != 0 and 'nowhere' in said and t.text('asset_patches/' + t.kept()[0]) == kept, 'where its context is gone ./configure stops and leaves the kept change as it is')

    # -- the split writes another picture or sound
    with Tree() as t:
        t.write(P, picture(2)), t.write(S, sound([1, 2, 3, 4]))
        t.tool('save', P, S)
        for f, other in ((P, picture(9)), (S, sound([0, 100, -100, 51]))):
            was, t.files[f] = t.files[f], other
            rc, said = t.configure()
            check(rc != 0 and f in said, 'a kept %s is not put over one that it was not made for' % ('image' if f == P else 'sound'))
            t.files[f] = was
            shutil.rmtree(t.p('assets'))
            check(t.configure()[0] == 0, 'and goes back over the one that it was made for')

    # -- a damaged patch
    with Tree() as t:
        t.edit(L, *E), t.edit(L, '/* 25 */', '/* 25, edited */')
        t.tool('save', L)
        k = 'asset_patches/' + t.kept()[0]
        good = t.text(k)
        rows = good.splitlines(True)
        second = [i for i, l in enumerate(rows) if l.startswith('@@')][1]
        changed = [i for i, l in enumerate(rows) if l.startswith('+ ')][0]
        for what, bad in (('cut inside a hunk', ''.join(rows[:-2])), ('cut between two hunks', ''.join(rows[:second])),
                          ('cut inside a line', good[:-6]), ('with a context line changed', good.replace('/* 10 */', '/* ten */')),
                          ('with no context', ''.join(rows[:[i for i, l in enumerate(rows) if l.startswith('@@')][0]]) + '@@ -5,0 +5 @@\n' + rows[changed]),
                          ('with a line of another kind', good + 'not a patch line\n')):
            t.write(k, bad)
            shutil.rmtree(t.p('assets'))
            rc, said = t.configure()
            check(rc != 0 and not t.has(L), 'a patch %s is refused' % what)
        t.write(k, good.replace('\n', '\r\n'))
        shutil.rmtree(t.p('assets'))
        check(t.configure()[0] == 0 and '12, edited' in t.text(L), 'a patch with another system\'s line ends is the same patch')

    # -- a kept picture's own faults
    with Tree() as t:
        t.write(P, picture(2))
        t.tool('save', P)
        base = [k for k in t.kept() if k.endswith('.base')][0]
        whole = t.read('asset_patches/' + base)
        os.remove(t.p('asset_patches/' + base))
        shutil.rmtree(t.p('assets'))
        check(t.configure()[0] != 0, 'a kept image without the note of what it replaces is refused')
        t.write('asset_patches/' + base, whole)
        t.write('asset_patches/' + base[:-len('.base')], b'not a picture')
        check(t.configure()[0] != 0, 'a kept image that is no PNG is refused')
    with Tree() as t:
        t.write(P, b'not a picture')
        check(t.tool('save', P)[0] != 0 and not t.kept(), '`save` does not keep a file that is no PNG')
        t.tool('restore', P)
        t.write(C, indexed(1, PAL2))
        check(t.tool('save', C)[0] != 0 and not t.kept(), '`save` refuses an indexed image with other colours: the build reads its indices alone')
        t.write(C, indexed(1, PAL))
        t.tool('save', C)
        k = [x for x in t.kept() if not x.endswith('.base')][0]
        t.write('asset_patches/' + k, indexed(1, PAL2))
        shutil.rmtree(t.p('assets'))
        check(t.configure()[0] != 0, 'and ./configure refuses one that was given other colours since')

    # -- files that belong to nothing
    with Tree() as t:
        t.write('asset_patches/notes.txt', 'mine')
        check(t.configure()[0] != 0, 'a file under asset_patches/ that is no kept change stops ./configure')
        os.remove(t.p('asset_patches/notes.txt'))
        t.edit(V, *E)
        t.tool('save', V)
        del t.files[V]
        shutil.rmtree(t.p('assets'))
        rc, said = t.configure()
        check(rc != 0 and t.kept(), 'a kept change whose file the split no longer writes stops ./configure, and stays')

    # -- the untouched copy is gone or changed, and the file too
    with Tree() as t:
        for what, act in (('changed', lambda o: t.write(o, TEXT.replace('/* 3 */', '/* three */'))), ('removed', lambda o: os.remove(t.p(o)))):
            t.edit(L, *E)
            act(t.original(L))
            rc, said = t.configure()
            check(rc != 0 and L in said, 'an edited file whose untouched copy was %s stops ./configure: what it holds cannot be told' % what)
            check(t.tool('save', L)[0] != 0, 'and `save` does not make a change against such a copy')
            shutil.rmtree(t.p('assets'))
            t.configure()

    # -- a split that was cut off
    with Tree() as t:
        t.edit(V, *E)
        t.tool('save', V)
        t.configure()
        newer = TEXT.replace('/* 3 */', '/* three */')
        rc, said = t.tool('guard', '--begin-split')
        t.write(L, newer)                                   # the split got this far
        for cmd in (('guard', '--begin-split'), ('save', L), ('restore', L)):
            check(t.tool(*cmd)[0] != 0, 'after a split that was cut off `%s` refuses' % cmd[0])
        check(t.tool('resync')[0] == 0 and t.text(L) == newer and '12, edited' in t.text(V), '`resync` takes what the split wrote, and nothing else')
        t.files[L] = newer
        rc, said = t.configure()
        check(rc == 0 and '12, edited' in t.text(V), 'and ./configure goes on, the kept change with it')
        check(t.tool('resync')[0] != 0, '`resync` with no split to follow does nothing')


def closer():
    """promises where one refusal could hide behind another: each tried so that only the one named can stop it"""
    with Tree() as t:
        t.edit(L, *E)
        t.tool('save', L)
        k = 'asset_patches/' + t.kept()[0]
        rows = t.text(k).splitlines(True)
        at = [i for i, l in enumerate(rows) if l.startswith('@@')][0]
        t.write(k, ''.join(rows[:at]) + '@@ -5,0 +5 @@\n' + [l for l in rows if l.startswith('+ ')][0])
        shutil.rmtree(t.p('assets'))
        rc, said = t.configure()
        check(rc != 0 and 'no context' in said, 'a patch of added lines alone is refused for that')
    with Tree() as t:
        t.tool('guard', '--begin-split')                # cut off before the split wrote anything
        rc, said = t.tool('guard', '--begin-split')
        check(rc != 0 and 'cut off' in said, 'a split that was cut off is seen although no file looks edited')
        check(t.tool('resync')[0] == 0 and t.configure()[0] == 0, 'and `resync` ends it')
    with Tree() as t:
        t.edit(L, *E)
        t.write(t.original(L), TEXT.replace('/* 3 */', '/* three */'))
        check('cannot be told' in t.configure()[1], 'a changed untouched copy is named as the reason')
    with Tree() as t:
        t.edit(V, *E)
        t.tool('save', V)
        t.configure()
        t.tool('guard', '--begin-split')
        t.write(L, TEXT.replace('/* 3 */', '/* three */'))
        t.tool('resync')
        check('edited' not in t.text(t.original(V)), '`resync` does not take a file with its kept change for an untouched one')


def following():
    """what identities are for: a change finds its file and its record wherever a later version puts them"""
    old, new = 'assets/a/list.gfx.inc.c', 'assets/actors/hare/dl_00.gfx.inc.c'

    def move(t, f, to):
        """a later version writes file f at another path: the same identity"""
        t.files[to], t.ids[to] = t.files.pop(f), t.ids.pop(f)
        return to

    # -- another path
    with Tree() as t:
        t.edit(L, *E), t.write(P, picture(2)), t.write(S, sound([5, 6, 7, 8]))
        t.tool('save', L, P, S)
        want = {f: t.read(f) for f in (L, P, S)}
        kept = t.kept()
        to = {f: move(t, f, f.replace('assets/a/', 'assets/somewhere/else/')) for f in (L, P, S)}
        rc, said = t.configure()
        check(rc == 0 and all(t.read(to[f]) == want[f] for f in to), 'kept changes follow their files to other paths')
        check(t.kept() == kept and 'migrate' in said, 'the kept files stay where they are, and the tool says how to write them anew')
        check(t.tool('migrate')[0] == 0 and t.kept() == kept, '`migrate` alone writes nothing')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and all(k.startswith('somewhere/else/') for k in t.kept()) and len(t.kept()) == len(kept), '`migrate --write` puts them at the present paths')
        check(t.has('asset_patches.before/' + kept[0]), 'and leaves the earlier ones whole beside')
        rc, said = t.configure()
        check(rc == 0 and all(t.read(to[f]) == want[f] for f in to) and 'migrate' not in said, 'the files are the same after it')

    # -- a change kept by its path alone, as before identities
    with Tree() as t:
        t.edit(L, *E), t.write(P, picture(2))
        t.tool('save', L, P)
        want = {f: t.read(f) for f in (L, P)}
        for k in t.kept():
            if k.endswith(('.patch', '.base')):
                text = t.text('asset_patches/' + k)
                text = re.sub(r'asset-\d+, |^# record .*\n|(?<=@@) g\w+$', '', text, flags=re.M)
                assert 'asset-' not in text and 'record' not in text
                t.write('asset_patches/' + k, text)
        t.former = {f[len('assets/'):]: t.ids[f] for f in (L, P)}
        to = {f: move(t, f, f.replace('assets/a/', 'assets/b/')) for f in (L, P)}
        t.files[to[L]] = t.files[to[L]].replace('#include "common.h"\n', '#include "other.h"\n#include "more.h"\n')
        rc, said = t.configure()
        check(rc == 0 and t.read(to[P]) == want[P] and '12, edited' in t.text(to[L]), 'a change kept before identities finds its file by the path the file had')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and 'asset-' in t.text('asset_patches/b/list.gfx.inc.c.patch').split('\n')[0], 'and `migrate --write` gives it its identity')
        t.former = {}
        check(t.configure()[0] == 0 and '12, edited' in t.text(to[L]), 'which it then goes by')

    # -- the first lines of a record, under other include lines
    with Tree() as t:
        first = ('    gsDPPipeSync(), /* 0 */\n', '    gsDPPipeSync(), /* 0, edited */\n')
        t.edit(L, *first)
        t.tool('save', L)
        t.files[L] = t.files[L].replace('#include "common.h"\n', '#include "renamed.h"\n')
        rc, said = t.configure()
        check(rc == 0 and '0, edited' in t.text(L) and 'renamed.h' in t.text(L), 'an edit at the top of a record does not hang on the lines above the record')

    # -- another name for the record, another file, another order
    two = TEXT + '\nGfx gNext[] = {\n' + LIST.replace('/* ', '/* n') + '};\n'
    with Tree({**FILES, L: two}) as t:
        t.records['gNext'] = 0x1800
        t.lists()
        t.edit(L, *E), t.edit(L, '/* n0 */', '/* n0, edited */')
        t.tool('save', L)
        want = t.text(L)
        t.records = {'gHareList': 0x1000, 'gRun': 0x2000, 'gNext': 0x1800}
        t.files[L] = two.replace('gList', 'gHareList')
        rc, said = t.configure()
        check(rc == 0 and t.text(L) == want.replace('gList', 'gHareList'), 'a record under another name is found by its place in the original ROM')
        t.files[L] = two.replace('gList', 'gHareList').replace('gNext', 'gOther')
        t.records = {'gHareList': 0x1000, 'gRun': 0x2000, 'gOther': 0x1800}
        rc, said = t.configure()
        check(rc == 0 and 'n0, edited' in t.text(L) and 'gNext is gOther' in said, 'also where the name stands in the lines around the change')
        t.records = {'gHareList': 0x1000, 'gRun': 0x2000, 'gNext': 0x1800}
        head, a, b = two.split('Gfx ')
        t.files[L] = head + 'Gfx ' + b.rstrip('\n') + '\n\nGfx ' + a.rstrip('\n').replace('gList', 'gHareList') + '\n'
        rc, said = t.configure()
        check(rc == 0 and '12, edited' in t.text(L).split('gHareList')[1] and 'n0, edited' in t.text(L).split('gHareList')[0], 'two records in the other order each get their change')
        other = 'assets/b/next.gfx.inc.c'
        t.files[L], t.files[other] = head + 'Gfx ' + a.replace('gList', 'gHareList'), head + 'Gfx ' + b
        t.ids[other] = 'asset-00099'
        rc, said = t.configure()
        check(rc == 0 and '12, edited' in t.text(L) and 'n0, edited' in t.text(other), 'where a later version makes two files of one, each change goes with its record')
        check(t.tool('save', other)[0] != 0, '`save` of such a file waits for `migrate`')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and len(t.kept()) == 2 and t.configure()[0] == 0 and 'n0, edited' in t.text(other), '`migrate --write` makes a change of each')
        t.files[L], merged = two.replace('gList', 'gHareList'), None
        del t.files[other], t.ids[other]
        rc, said = t.configure()
        check(rc != 0 and 'asset-00099' in said, 'a change whose identity no file has any more stops ./configure, by name')

    # -- an edit not kept, in a file that an earlier version wrote at another path
    with Tree() as t:
        t.edit(L, *E), t.write(P, picture(2)), t.write(S, sound([5, 6, 7, 8]))
        t.tool('save', S)
        want = {f: t.read(f) for f in (L, P, S)}
        for f in FILES:                                 # as versions before identities left a tree
            shutil.copyfile(t.p(t.original(f)), t.p(f + '.pristine'))
        shutil.rmtree(t.p('assets/.original'))
        t.former = {f[len('assets/'):]: i for f, i in t.ids.items()}
        to = {f: move(t, f, f.replace('assets/a/', 'assets/c/')) for f in FILES}
        rc, said = t.configure()
        check(rc != 0 and L in said and P in said and 'migrate' in said, 'it stops ./configure')
        rc, said = t.tool('migrate')
        check(rc == 0 and t.read(L) == want[L] and len(t.kept()) == 2, '`migrate` alone says what it would do')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and not os.path.isdir(t.p('assets/a')), '`migrate --write` keeps the edits and clears the old files away')
        rc, said = t.configure()
        check(rc == 0 and all(t.read(to[f]) == want[f] for f in want), 'and ./configure puts them into the files at their new paths')
    with Tree() as t:
        t.edit(L, *E)
        for f in FILES:
            shutil.copyfile(t.p(t.original(f)), t.p(f + '.pristine'))
        shutil.rmtree(t.p('assets/.original'))
        os.remove(t.p(L + '.pristine'))
        t.former = {f[len('assets/'):]: i for f, i in t.ids.items()}
        before = t.read(L)
        for f in FILES:
            move(t, f, f.replace('assets/a/', 'assets/c/'))
        t.lists()
        rc, said = t.tool('migrate', '--write')
        check(rc != 0 and t.read(L) == before, 'an edit that cannot be told is left as it is, and `migrate` says so')


def reviewed():
    """where a guess would do harm: what looks the same is not taken for the same, and nothing that was not dealt with is
    called dealt with"""
    many = lambda tag='', n=30: ''.join('    gsDPPipeSync(), /* %d%s */\n' % (i, tag) for i in range(n))
    edited = '/* 12, edited */'

    def move(t, f, to):
        t.files[to], t.ids[to] = t.files.pop(f), t.ids.pop(f)
        return to

    def newcomer(t, f):
        """another file of a later version takes the path that f had"""
        t.files[f], t.ids[f], t.records['gNew'] = '#include "common.h"\n\nVtx gNew[] = {\n' + many('n') + '};\n', 'asset-00077', 0x3000

    def as_before(t):
        """the tree as a version before identities leaves it: the untouched copies beside the files, no identity in its state"""
        for f in FILES:
            shutil.copyfile(t.p(t.original(f)), t.p(f + '.pristine'))
        shutil.rmtree(t.p('assets/.original'))
        state = 'assets/.asset_state.tsv'
        t.write(state, ''.join('\t'.join(l.split('\t')[:3]).rstrip('\n') + '\n' for l in t.text(state).splitlines(True)))
        t.former = {f[len('assets/'):]: i for f, i in t.ids.items()}

    # -- `migrate --write` leaves alone what it does not see to
    with Tree() as t:
        move(t, L, 'assets/b/list.gfx.inc.c')
        t.configure()
        t.edit(V, *E), t.write(P, picture(2))
        mine = t.read(V), t.read(P)
        t.tool('migrate', '--write')
        rc, said = t.configure()
        check(rc != 0 and V in said and P in said and (t.read(V), t.read(P)) == mine, '`migrate --write` does not make an edit of another file look kept')
        check(t.tool('save', '--all')[0] == 0 and t.configure()[0] == 0 and t.read(V) == mine[0], 'and `save --all` still finds it')
    with Tree() as t:
        t.edit(L, *E), t.edit(V, *E)
        mine, to = t.read(V), move(t, L, 'assets/b/list.gfx.inc.c')
        t.configure()
        t.tool('migrate', '--write')
        rc, said = t.configure()
        check(rc != 0 and V in said and t.read(V) == mine, 'where one edit waits for `save` and one for `migrate`, neither loses the other')
        check(t.tool('save', V)[0] == 0 and t.configure()[0] == 0 and t.read(V) == mine and edited in t.text(to), 'and both come through')
    with Tree() as t:                                   # a file at the same path in both versions
        as_before(t)
        t.write(S, sound([5, 6, 7, 8])), t.edit(V, *E)
        mine = t.read(S), t.read(V)
        for f in (L, P, C):
            move(t, f, f.replace('assets/a/', 'assets/c/'))
        rc, said = t.configure()
        check(rc != 0 and S in said and V in said and 'migrate' in said, 'an edit in a file whose path did not change stops an update too')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and t.configure()[0] == 0 and (t.read(S), t.read(V)) == mine, 'and `migrate --write` keeps it')
        check(not [n for d, _, ns in os.walk(t.p('assets')) for n in ns if n.endswith('.pristine')], 'the copies of the earlier version are gone')
    with Tree() as t:                                   # kept, and no ./configure since
        t.edit(V, *E), t.write(S, sound([5, 6, 7, 8]))
        t.tool('save', V, S)
        mine = t.read(S), t.read(V)
        as_before(t)
        for f in (L, P, C):
            move(t, f, f.replace('assets/a/', 'assets/c/'))
        check(t.tool('guard')[0] in (0, 1) and (t.lists(), t.tool('migrate', '--write'))[1][0] == 0, '`migrate --write` after an update, with kept changes that no ./configure has seen')
        rc, said = t.configure()
        check(rc == 0 and (t.read(S), t.read(V)) == mine, 'and the ./configure after it goes through, with them')
    with Tree() as t:                                   # renamed since identities came: no list of former paths names it
        t.edit(L, *E)
        mine, to = t.read(L), move(t, L, 'assets/b/list.gfx.inc.c')
        check(t.configure()[0] != 0 and t.tool('migrate', '--write')[0] == 0 and t.configure()[0] == 0 and t.read(to) == mine, 'an edit not kept finds its file by the identity written down with it')

    with Tree() as t:                                   # the state is gone, and no ./configure between `save` and the update
        os.remove(t.p('assets/.asset_state.tsv'))
        t.edit(L, *E)
        t.tool('save', L)
        mine, to = t.read(L), move(t, L, 'assets/b/list.gfx.inc.c')
        check(t.configure()[0] == 0 and t.read(to) == mine, 'a change kept just before an update is known as kept')

    with Tree() as t:                                   # what this tool keeps no change of
        song = 'assets/audio/songs/song_00.cmf'
        t.files[song], t.ids[song] = b'the song, sixteen'[:16], 'asset-00050'
        at = 16 * list(t.ids).index(song)
        t.write('baserom.jp.z64', b'\0' * at + t.files[song] + b'\0' * 64)
        check(t.configure()[0] == 0 and t.configure()[0] == 0, 'a song of the original passes')
        t.write(song, b'my song, sixteen')
        rc, said = t.configure()
        check(rc != 0 and song in said and 'songs.seqbank.s' in said and t.read(song) == b'my song, sixteen', 'a song of one\'s own in the place of the original\'s is not written over')
        os.remove(t.p(song))
        check(t.configure()[0] == 0 and t.read(song) == t.files[song], 'and once it is elsewhere, ./configure goes on')

    # -- a change goes into its own record, however much another looks like it
    twins = '#include "common.h"\n\nGfx gList[] = {\n' + many() + '};\n\nGfx gNext[] = {\n    gsSPOther(),\n' + many() + '};\n'
    inside = lambda text, name: text.split(name)[1].split('};')[0]
    with Tree({**FILES, L: twins}) as t:
        t.records['gNext'] = 0x1800
        t.lists()
        t.write(L, t.text(L).replace(*E, 1))
        t.tool('save', L)
        t.files[L] = twins.replace('/* 10 */', '/* ten */', 1)
        rc, said = t.configure()
        check(rc != 0 and 'gList' in said and (not t.has(L) or edited not in inside(t.text(L), 'gNext')), 'the only place with the old lines, in another record, is not taken')
        check(t.tool('check')[0] != 0, 'nor by `check`')
    with Tree({**FILES, L: twins}) as t:
        t.records['gNext'] = 0x1800
        t.lists()
        t.write(L, t.text(L).replace(*E, 1))
        t.tool('save', L)
        (head, a, b), other = twins.split('Gfx '), 'assets/b/first.gfx.inc.c'
        t.files[L], t.files[other], t.ids[other] = head + 'Gfx ' + b, head + 'Gfx ' + a, 'asset-00099'
        rc, said = t.configure()
        check(rc == 0 and edited in t.text(other) and edited not in t.text(L), 'a change follows its record to another file, past its twin')
    with Tree({**FILES, L: twins}) as t:                # an edit that adds a record of one's own, beside one that the file loses later
        t.records['gNext'] = 0x1800
        t.lists()
        t.write(L, t.text(L).replace('Gfx gNext[] = {\n', 'Gfx gMine[] = {\n    gsMine(),\n};\n\nGfx gNext[] = {\n'))
        t.tool('save', L)
        want = t.text(L)
        check(t.configure()[0] == 0 and t.text(L) == want, 'a record of one\'s own in a generated file is kept')
        (head, a, b), other = twins.split('Gfx '), 'assets/b/next.gfx.inc.c'
        mine = t.text('asset_patches/a/list.gfx.inc.c.patch')
        t.files[L], t.files[other], t.ids[other] = head + 'Gfx ' + a, head + 'Gfx ' + b, 'asset-00099'
        t.write('asset_patches/a/list.gfx.inc.c.patch', mine.replace('gMine', 'gNext', 1).replace('+Gfx gMine', '+Gfx gNext'))
        check(t.configure()[0] != 0, 'a change that would write a record of another file a second time is refused')
    with Tree() as t:
        t.edit(L, *E)
        t.tool('save', L)
        one, two = 'assets/b/one.gfx.inc.c', 'assets/b/two.gfx.inc.c'
        t.files[one] = t.files[two] = t.files[L]
        t.files[L], t.ids[one], t.ids[two] = t.files[L].replace('gList', 'gElse'), 'asset-00098', 'asset-00099'
        check(t.configure()[0] != 0, 'a record that two other files have is in neither for certain')
    three = '#include "common.h"\n\n' + '\n'.join('Gfx gList_%02d[] = {\n%s};\n' % (i, many()) for i in range(3))
    with Tree({**FILES, L: three}) as t:
        t.records = {'gList_00': 0x1000, 'gList_01': 0x1100, 'gList_02': 0x1200, 'gRun': 0x2000}
        t.lists()
        x = t.text(L).split('Gfx ')
        t.write(L, 'Gfx '.join(x[:2] + [x[2].replace(*E)] + x[3:]))
        t.tool('save', L)
        t.files[L] = '#include "common.h"\n\nGfx gList_00[] = {\n' + many() * 2 + '};\n\nGfx gList_01[] = {\n' + many() + '};\n'
        t.records = {'gList_00': 0x1000, 'gList_01': 0x1200, 'gRun': 0x2000}
        rc, said = t.configure()
        check(rc != 0 and 'gList_01' in said, 'a name that another record has now does not stand for the one that had it')

    # -- `save` never drops a change that the file did not hold
    with Tree() as t:
        t.edit(L, *E)
        t.tool('save', L)
        t.configure()
        t.tool('guard', '--begin-split')
        t.split()
        t.tool('resync')                                # the split failed after it wrote the file
        t.edit(L, '/* 20 */', '/* 20, edited */')
        t.tool('save', L)
        rc, said = t.configure()
        check(edited in ''.join(t.text('asset_patches/' + k) for k in t.kept()), 'a split that failed costs no kept change at the next `save`')
        check(rc == 0 and edited in t.text(L) and '20, edited' in t.text(L), 'and the file holds both edits')
    for ext, f, edit in (('a text', L, lambda t: t.edit(L, '/* 20 */', '/* 20, edited */')), ('an image', P, lambda t: t.write(P, picture(9)))):
        with Tree() as t:
            t.edit(L, *E), t.write(P, picture(2))
            t.tool('save', L, P)
            came = {k: t.read('asset_patches/' + k) for k in t.kept()}
            shutil.rmtree(t.p('asset_patches')), t.split()
            t.configure()
            edit(t)
            mine = t.read(f)
            for k, data in came.items():                # a change that came by other ways after the last ./configure
                t.write('asset_patches/' + k, data)
            rc, said = t.tool('save', f)
            check(rc != 0 and 'restore' in said and t.read(f) == mine and all(t.read('asset_patches/' + k) == d for k, d in came.items()),
                  'a kept change that %s never held is not replaced' % ext)
    with Tree() as t:                                   # the everyday case beside it
        t.edit(L, *E), t.tool('save', L), t.edit(L, edited, '/* 12, edited again */')
        check(t.tool('save', L)[0] == 0 and t.configure()[0] == 0 and 'again' in t.text(L), 'an edit on top of a kept one is kept, without a ./configure between')
        t.edit(L, '12, edited again', '12, a third time')
        check(t.tool('save', L)[0] == 0 and 'third' in t.text('asset_patches/' + t.kept()[0]), 'and after one')
        t.write(L, TEXT.replace('/* 5 */', '/* 5, edited */'))
        rc, said = t.tool('restore', L)
        t.edit(L, '/* 7 */', '/* 7, edited */')
        check(t.tool('save', L)[0] == 0 and 'third' in t.text(L), 'and after a `restore`')

    with Tree() as t:                                   # the same before an update that moves the file
        t.edit(L, *E)
        t.tool('save', L)
        came = t.text('asset_patches/a/list.gfx.inc.c.patch')
        shutil.rmtree(t.p('asset_patches')), t.split()
        t.configure()
        t.edit(L, '/* 20 */', '/* 20, edited */')
        t.write('asset_patches/a/list.gfx.inc.c.patch', came)
        mine = t.text(L)
        move(t, L, 'assets/b/list.gfx.inc.c')
        rc = t.configure()[0], t.tool('migrate', '--write')[0]
        check(rc[0] and rc[1] and t.text(L) == mine and t.text('asset_patches/a/list.gfx.inc.c.patch') == came, 'nor by `migrate`, which leaves both as they are and says so')

    # -- a path is not an identity
    with Tree() as t:
        t.edit(V, *E)
        t.tool('save', V)
        t.configure()
        to = move(t, V, 'assets/a/run2.vtx.inc.c')
        newcomer(t, V)
        t.configure()
        t.edit(V, '/* 5n */', '/* 5n, edited */')
        rc, said = t.tool('save', V)
        check(rc != 0 and 'migrate' in said and edited in t.text('asset_patches/a/run.vtx.inc.c.patch'), 'a file that takes the path of another does not write over its kept change')
        check(t.tool('migrate', '--write')[0] == 0 and t.tool('save', V)[0] == 0 and t.configure()[0] == 0 and edited in t.text(to) and '5n, edited' in t.text(V), 'and after `migrate --write` both are kept')
    with Tree() as t:
        t.write(P, picture(2))
        t.tool('save', P)
        t.configure()
        to = move(t, P, 'assets/a/pic2.rgba16.png')
        t.files[P], t.ids[P] = picture(50), 'asset-00077'
        t.configure()
        t.tool('save', P)
        check(t.configure()[0] == 0 and t.read(to) == picture(2), 'nor does an unedited one remove it')
    with Tree() as t:
        a, b = 'assets/a/dl_00.gfx.inc.c', 'assets/a/dl_01.gfx.inc.c'
        A, B = ('#include "common.h"\n\nGfx gDl%d[] = {\n' % i + many() + '    gsTail(%d),\n};\n' % i for i in (0, 1))
        t.files.update({a: A, b: B}), t.ids.update({a: 'asset-00011', b: 'asset-00012'}), t.records.update(gDl0=0x4000, gDl1=0x4100)
        t.configure()
        t.edit(b, '/* 3 */', '/* 3, edited */'), t.tool('save', b), t.configure()
        t.edit(a, *E)
        t.files[a], t.files[b], t.ids[a], t.ids[b] = B, A, t.ids[b], t.ids[a]
        rc, said = t.configure()
        check(rc != 0 and 'migrate' in said and t.tool('save', a)[0] != 0, 'an edit not kept in one of two files that exchanged names waits for `migrate`')
        rc, said = t.tool('migrate', '--write')
        check(rc == 0 and t.configure()[0] == 0 and edited in t.text(b) and edited not in t.text(a) and '3, edited' in t.text(a), 'which puts it, and the other\'s kept change, where they belong')
    with Tree() as t:
        t.edit(V, *E)
        t.tool('save', V)
        k = 'asset_patches/a/run.vtx.inc.c.patch'
        t.write(k, re.sub(r'asset-\d+, |^# record .*\n|(?<=@@) g\w+$', '', t.text(k), flags=re.M))
        t.former = {V[len('assets/'):]: t.ids[V]}
        t.configure()
        to = move(t, V, 'assets/a/run2.vtx.inc.c')
        newcomer(t, V)
        t.files[V] = t.files[V].replace('n */', ' */') + '/* more */\n'
        check(t.configure()[0] == 0 and edited in t.text(to) and edited not in t.text(V), 'a change kept without an identity goes to the file that had the path, not to the one that has it')

    # -- `migrate --write` loses nothing of asset_patches/
    with Tree({**FILES, L: twins.replace('gsDPPipeSync(), /* 12 */\n', 'gsDPPipeSync(), /* 12 */\n', 1)}) as t:
        t.records['gNext'] = 0x1800
        t.lists()
        t.write(L, t.text(L).replace(*E, 1).replace('gsSPOther()', 'gsSPOther(1)'))
        t.tool('save', L)
        kept = t.text('asset_patches/' + t.kept()[0])
        check(kept.count('\n+ ') == kept.count('\n- ') == 2, 'edits in two records that look alike are kept as edits of each')
        t.configure()
        (head, a, b), other = twins.split('Gfx '), 'assets/b/next.gfx.inc.c'
        t.files[L], t.files[other], t.ids[other] = head + 'Gfx ' + a, head + 'Gfx ' + b, 'asset-00099'
        t.configure()
        t.write('asset_patches/b/more.gfx.inc.c.patch', '# asset_patches: asset-00099, made against %s, 1 hunk\n@@ -20,3 +20,3 @@ gNext\n     gsNowhere(),\n-    gsOld(),\n+    gsNew(),\n     gsNowhere(),\n' % ('0' * 40))
        rc, said = t.tool('migrate', '--write')
        kept = ''.join(t.text('asset_patches/' + k) for k in t.kept())
        check(rc != 0 and edited in kept and 'gsSPOther(1)' in kept, 'a change of two files stays whole where one of them has another that does not apply')
        os.remove(t.p('asset_patches/b/more.gfx.inc.c.patch'))
        check(t.configure()[0] == 0 and edited in t.text(L) and 'gsSPOther(1)' in t.text(other), 'and applies once that one is seen to')
    with Tree() as t:
        t.edit(L, *E), t.edit(V, '/* 20 */', '/* 20, edited */')
        t.tool('save', L, V)
        t.configure()
        to = move(t, V, 'assets/a/run2.vtx.inc.c')
        t.files[to] = t.files[to].replace('/* 20 */', '/* twenty */')
        t.files[V], t.ids[V] = t.files.pop(L).replace('Gfx', 'Vtx'), t.ids.pop(L)
        t.configure()
        rc, said = t.tool('migrate', '--write')
        kept = ''.join(t.text('asset_patches/' + k) for k in t.kept())
        check(rc != 0 and '20, edited' in kept and edited in kept, 'a change that is left as it is is not written over')
    for at in range(1, 16):
        with Tree() as t:
            t.edit(L, *E), t.write(P, picture(2))
            t.tool('save', L, P)
            t.configure()
            want = {}
            for f in (L, P):
                want[f.replace('assets/a/', 'assets/b/')] = t.read(f)
                move(t, f, f.replace('assets/a/', 'assets/b/'))
            t.configure()
            subprocess.run([sys.executable, '-B', '-c', 'import os, sys; sys.path.insert(0, "tools"); import asset_patches as a; n = [0]\n'
                            'def stop(real):\n    def f(*x, **k):\n        n[0] += 1\n        if n[0] == %d: os._exit(9)\n        return real(*x, **k)\n    return f\n'
                            'os.replace = stop(os.replace); os.remove = stop(os.remove)\na.main(["migrate", "--write"])' % at], cwd=t.dir, capture_output=True)
            rc, said = t.configure()
            if rc:                                      # it says that something was cut off, and the same command goes on
                check('migrate' in said, '`migrate --write` cut off at step %d is seen' % at)
                t.tool('migrate', '--write')
                rc, said = t.configure()
            check(rc == 0 and all(t.read(f) == d for f, d in want.items()) and len(t.kept()) == 3, '`migrate --write` cut off at step %d loses nothing' % at)

    # -- folders that are links, paths in full, other encodings
    if hasattr(os, 'symlink') and os.name == 'posix':
        with Tree() as t:
            t.edit(L, *E)
            t.tool('save', L)
            os.makedirs(t.p('mymod'))
            shutil.move(t.p('asset_patches/a'), t.p('mymod/a'))
            os.symlink('../mymod/a', t.p('asset_patches/a'))
            check(t.configure()[0] == 0 and edited in t.text(L), 'kept changes in a folder that is a link apply')
            t.edit(V, *E), t.tool('save', V)
            check(t.configure()[0] == 0 and edited in t.text(V) and os.path.islink(t.p('asset_patches/a')), 'and are kept there')
            t.write(L, TEXT), t.write(V, t.files[V]), t.tool('save', L, V)
            check(t.configure()[0] == 0 and os.path.islink(t.p('asset_patches/a')), 'the link outlives its last change')
    with Tree() as t:
        t.edit(L, *E)
        full = os.path.realpath(t.p(L))
        check(t.tool('save', full)[0] == 0 and t.configure()[0] == 0, '`save` takes a path in full')
        want = t.read(L)
        check(t.tool('restore', full)[0] == 0 and t.read(L) == want, 'and so does `restore`, with the kept change')
    with Tree() as t:
        t.edit(L, *E)
        t.write(L, t.text(L).replace('\n', '\r\n'))
        check(t.tool('save', L)[0] == 0 and t.text('asset_patches/' + t.kept()[0]).count('\n+') == 2 and t.configure()[0] == 0 and edited in t.text(L),
              'line ends that an editor changed are no edit')
    with Tree() as t:
        t.edit(L, *E), t.tool('save', L), t.configure()
        t.write(L, t.text(L).replace('/* 3 */', '/* \u9b54 */').encode('shift-jis'))
        rc, said = t.configure()
        check(rc != 0 and L in said and 'UTF-8' in said and 'Traceback' not in said, 'a text that is not UTF-8 is named as that')
    with Tree() as t:
        t.edit(L, *E), t.tool('save', L), t.configure()
        good = t.text('asset_patches/a/list.gfx.inc.c.patch')
        t.write('asset_patches/old/list.gfx.inc.c.patch', good.replace('/* 12', '/* twelve'))
        rc, said = t.tool('check')
        check(rc != 0 and 'Traceback' not in said and said.count('asset_patches/') >= 2, '`check` goes on after a change that does not apply')


promises()                                              # changes as they were kept before identities, by their path
closer()
IDENTITIES = True
print('-- with identities')
promises()
closer()
following()
reviewed()
print('%d promises tried, %d not kept: %s' % (done, fails, 'OK' if not fails else 'FAILED'))
sys.exit(1 if fails else 0)
