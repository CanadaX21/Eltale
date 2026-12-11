"""vadpcm.py: the build's VADPCM front end: the audio samples are PCM, encoded at build time.

The sound banks' samples (their .tbl files) are kept as PCM, one WAV file each (assets/audio/samples/<bank>/
sample_NN.wav, written by tools/splat_ext/samplebank.py from the ROM). The build encodes each one to the N64's VADPCM
with the codebook of the wavetable that plays it, read from the bank's typed records (assets/audio/<bank>.audiobank.inc.c),
and the encoding of every original sample is the ROM's bytes. The codec is ZeldaRET's CC0-1.0 VADPCM code with the
decompilation's own command line around it (tools/vadpcm/, PROVENANCE.md).

    python3 tools/vadpcm.py build
        Compile tools/vadpcm/ into tools/vadpcm/bin/vadpcm_tool (./configure runs it before the split). It refuses
        when a vendored file differs from tools/vadpcm/upstream.tsv, and builds again when a source, the flags or the
        compiler changes.
    python3 tools/vadpcm.py encode --bank BANK.inc.c --sample LABEL IN.wav OUT.vadpcm
        The build's step for one sample (configure.py writes one per .incbin of a .samplebank.s file): the wavetables
        whose base is LABEL give the codebook and the loop; their length must be LABEL_len (the table's own count).
        With a loop, the state the encoding computes must be the loop record's: otherwise it stops and prints the
        record to write.
    python3 tools/vadpcm.py book IN.wav
        Design a codebook for a new sample (the SDK tool's defaults: order 2, 4 predictors) and print it as a bank
        record's initializer (a BookRec2x4).
    python3 tools/vadpcm.py loop --bank BANK.inc.c --book NAME --start S --end E IN.wav
        Print the loop record for IN.wav encoded with the codebook record NAME and looping from sample S to sample E.

A WAV here is 16-bit PCM, one channel. Its rate is informational: the encoding never reads it. The game's sound player
plays an effect's sample at the audio library's output rate times the sound's pitch, and reads no bank's sampleRate
(the sound-effect bank's 44,100 is not the effects' rate; the music bank's says 22,050). The game asks for 22,050 Hz
(osAiSetFrequency); on NTSC the output runs at about 22,047.9 Hz and the library computes with 22,047. The extraction
writes every sample at PLAYBACK_RATE, the nominal 22,050, within 0.01% of that, and `encode` warns when a WAV says
another rate: a sound recorded at that rate plays at another speed and pitch, while an edit of the game's own sample
under an older header plays as it should. A sample's length is rounded up to whole 16-sample frames with silence.
Python 3 standard library only.
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL_DIR = os.path.join(ROOT, 'tools', 'vadpcm')
BIN = os.path.join(TOOL_DIR, 'bin', 'vadpcm_tool')
STAMP = BIN + '.stamp'
# the rate every extracted WAV's header says: the nominal rate the game asks its audio for (osAiSetFrequency(22050));
# the NTSC output runs at about 22,047.9 Hz, and an effect's sample plays at the output rate times its sound's pitch
PLAYBACK_RATE = 22050
FLAGS = ['-std=gnu11', '-O2', '-ffp-contract=off']
SOURCES = ['vadpcm_tool.c', 'codec/vadpcm.c', 'codec/vadpcm_tabledesign.c']
HEADERS = ['glue.h', 'util.h', 'codec/codec.h', 'codec/vadpcm.h']


class VadpcmError(Exception):
    pass


# ---- the tool -----------------------------------------------------------------------------------------------------

def _sha1(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def check_upstream():
    """the vendored files are upstream's, unmodified (tools/vadpcm/upstream.tsv)"""
    rows = []
    with open(os.path.join(TOOL_DIR, 'upstream.tsv'), encoding='utf-8') as f:
        for line in f:
            if line.strip() and not line.startswith('#'):
                rows.append(line.rstrip('\n').split('\t'))
    for path, sha1, licence, upstream in rows:
        got = _sha1(os.path.join(TOOL_DIR, path))
        if got != sha1:
            raise VadpcmError('tools/vadpcm/%s is not the vendored file (SHA-1 %s, upstream.tsv %s): the codec is '
                              'ZeldaRET\'s %s code unmodified (PROVENANCE.md)' % (path, got, sha1, licence))
    return len(rows)


def build():
    """compile the tool if it is missing or out of date; returns its path"""
    n = check_upstream()
    cc = os.environ.get('CC', 'cc')
    try:
        version = subprocess.run([cc, '--version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    except (OSError, subprocess.CalledProcessError, IndexError) as e:
        raise VadpcmError('no C compiler for the VADPCM codec (%s: %s): install one, or set CC' % (cc, e))
    digest = hashlib.sha1()
    for p in SOURCES + HEADERS:
        with open(os.path.join(TOOL_DIR, p), 'rb') as f:
            digest.update(p.encode() + b'\0' + f.read() + b'\0')
    digest.update(' '.join([cc, version] + FLAGS).encode())
    want = digest.hexdigest()
    if os.path.isfile(BIN) and os.path.isfile(STAMP):
        with open(STAMP, encoding='utf-8') as f:
            if f.read().strip() == want:
                return BIN
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    tmp = BIN + '.tmp'
    cmd = [cc] + FLAGS + ['-o', tmp] + [os.path.join(TOOL_DIR, s) for s in SOURCES] + ['-lm']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise VadpcmError('the VADPCM codec did not compile:\n%s\n%s' % (' '.join(cmd), r.stderr))
    os.replace(tmp, BIN)
    with open(STAMP, 'w', encoding='utf-8') as f:
        f.write(want + '\n')
    print('vadpcm: built tools/vadpcm/bin/vadpcm_tool (%d vendored files checked; %s %s)' % (n, version, ' '.join(FLAGS)))
    return BIN


def _tool(args, tmp):
    if not os.path.isfile(BIN):
        build()
    r = subprocess.run([BIN] + args, capture_output=True, text=True, cwd=tmp)
    if r.returncode != 0:
        raise VadpcmError(r.stderr.strip() or 'vadpcm_tool %s failed (%d)' % (args[0], r.returncode))
    return r.stdout


def _write_book(path, book):
    order, npred, coefs = book
    if len(coefs) != 8 * order * npred:
        raise VadpcmError('a codebook of order %d with %d predictors has %d coefficients, not %d' % (
            order, npred, 8 * order * npred, len(coefs)))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('%d %d\n%s\n' % (order, npred, ' '.join(str(v) for v in coefs)))


def decode(book, data):
    """the matching decode of VADPCM bytes (whole frames, one zero pad byte allowed): PCM values, 16 per frame"""
    with tempfile.TemporaryDirectory() as tmp:
        _write_book(os.path.join(tmp, 'book'), book)
        with open(os.path.join(tmp, 'in.vadpcm'), 'wb') as f:
            f.write(data)
        _tool(['decode', 'book', 'in.vadpcm', 'out.pcm'], tmp)
        with open(os.path.join(tmp, 'out.pcm'), 'rb') as f:
            raw = f.read()
    return [int.from_bytes(raw[i:i + 2], 'little', signed=True) for i in range(0, len(raw), 2)]


def encode(book, pcm, loop=None):
    """VADPCM bytes for PCM values (padded with silence to whole frames) and, with a loop (start, end), its state"""
    pcm = list(pcm) + [0] * (-len(pcm) % 16)
    if not pcm:
        raise VadpcmError('an empty sample')
    with tempfile.TemporaryDirectory() as tmp:
        _write_book(os.path.join(tmp, 'book'), book)
        with open(os.path.join(tmp, 'in.pcm'), 'wb') as f:
            f.write(b''.join(int(v).to_bytes(2, 'little', signed=True) for v in pcm))
        args = ['encode', 'book', 'in.pcm', 'out.vadpcm'] + ([str(loop[0]), str(loop[1])] if loop else [])
        out = _tool(args, tmp)
        with open(os.path.join(tmp, 'out.vadpcm'), 'rb') as f:
            data = f.read()
    state = [int(v) for v in out.split()] if loop else None
    if loop and len(state) != 16:
        raise VadpcmError('the encoder printed %d loop state values, not 16' % len(state))
    return data, state


def design(pcm):
    """a codebook (order, npredictors, coefficients) designed for PCM values"""
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, 'in.pcm'), 'wb') as f:
            f.write(b''.join(int(v).to_bytes(2, 'little', signed=True) for v in pcm))
        _tool(['design', 'in.pcm', 'out.book'], tmp)
        with open(os.path.join(tmp, 'out.book'), encoding='utf-8') as f:
            nums = [int(v) for v in f.read().split()]
    return nums[0], nums[1], nums[2:]


# ---- WAV files ----------------------------------------------------------------------------------------------------

def write_wav(path, pcm, rate):
    """PCM values as a 16-bit, one-channel WAV file; written only when its bytes change (ninja reads the time)"""
    with tempfile.TemporaryDirectory() as tmp:
        t = os.path.join(tmp, 'w.wav')
        with wave.open(t, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(b''.join(int(v).to_bytes(2, 'little', signed=True) for v in pcm))
        with open(t, 'rb') as f:
            data = f.read()
    if os.path.isfile(path):
        with open(path, 'rb') as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return True


def read_wav(path):
    """(PCM values, rate) of a 16-bit, one-channel WAV file"""
    try:
        with wave.open(path, 'rb') as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getcomptype() != 'NONE':
                raise VadpcmError('%s: %d channel(s), %d-bit, %s: a sample is 16-bit PCM, one channel' % (
                    path, w.getnchannels(), 8 * w.getsampwidth(), w.getcomptype()))
            raw = w.readframes(w.getnframes())
            rate = w.getframerate()
    except (wave.Error, EOFError) as e:
        raise VadpcmError('%s: not a WAV file this reads (%s)' % (path, e))
    return [int.from_bytes(raw[i:i + 2], 'little', signed=True) for i in range(0, len(raw), 2)], rate


# ---- the bank's typed records (tools/splat_ext/audiobank.py's file) ------------------------------------------------

_WAVE = re.compile(r'^BankWaveTableRec (\w+) = \{ \{ \(u8\*\)(\w+), \(s32\)(\w+), (AL_ADPCM_WAVE|AL_RAW16_WAVE), (\d+), '
                   r'\{ \{ (NULL|\(ALADPCMloop\*\)&\w+), (NULL|\(ALADPCMBook\*\)&\w+) \} \} \} \};', re.M)
_LOOP = re.compile(r'^BankLoopRec (\w+) = \{ \{ (\d+), (\d+), (0x[0-9A-Fa-f]+|\d+), \{ ([-\d, ]+) \} \} \};', re.M)
_BOOK = re.compile(r'^(BookRec\w*) (\w+) = \{ \{ (\d+), (\d+), \{([-\d,\s]+)\}, \{ 0, 0, 0, 0 \} \} \};', re.M)
_BANK = re.compile(r'^BankRec\d+ (\w+) = \{ \{ (\d+), (\d+), (\d+), (\d+), ', re.M)


def parse_bank(text, path='the bank file'):
    """the wavetables, loops, codebooks and banks' rates of a bank file's typed records; stops on a record of those
    kinds it cannot read (a hand edit outside the generated forms)"""
    waves, loops, books, rates = {}, {}, {}, {}
    for line in text.splitlines():
        if line.startswith('BankWaveTableRec ') and not _WAVE.match(line):
            raise VadpcmError('%s: a wavetable this cannot read (its base and length must name a sample and its '
                              '_len symbol): %s' % (path, line[:160]))
        if line.startswith('BankLoopRec ') and not _LOOP.match(line):
            raise VadpcmError('%s: a loop record this cannot read: %s' % (path, line[:160]))
    for m in _WAVE.finditer(text):
        ref = lambda s: None if s == 'NULL' else s.split('&')[1]
        waves[m.group(1)] = dict(base=m.group(2), len=m.group(3), kind=m.group(4), loop=ref(m.group(6)),
                                 book=ref(m.group(7)))
    for m in _LOOP.finditer(text):
        state = [int(v) for v in m.group(5).replace(',', ' ').split()]
        if len(state) != 16:
            raise VadpcmError('%s: %s: a loop state of %d values, not 16' % (path, m.group(1), len(state)))
        loops[m.group(1)] = dict(start=int(m.group(2)), end=int(m.group(3)), count=int(m.group(4), 0), state=state)
    for m in _BOOK.finditer(text):
        order, npred = int(m.group(3)), int(m.group(4))
        coefs = [int(v) for v in m.group(5).replace(',', ' ').split()]
        if len(coefs) != 8 * order * npred:
            raise VadpcmError('%s: %s: %d coefficients, not %d' % (path, m.group(2), len(coefs), 8 * order * npred))
        books[m.group(2)] = (order, npred, coefs)
    for m in _BANK.finditer(text):
        rates[m.group(1)] = int(m.group(5))
    starts = sum(1 for line in text.splitlines() if re.match(r'BookRec\w* \w+ = ', line))
    if starts != len(books):
        raise VadpcmError('%s: %d codebook records, %d this can read' % (path, starts, len(books)))
    return dict(waves=waves, loops=loops, books=books, rates=rates)


def sample_coding(bank, label, path='the bank file'):
    """the codebook and loop record the wavetables playing sample `label` give it (all of them must agree)"""
    users = {n: w for n, w in bank['waves'].items() if w['base'] == label}
    if not users:
        raise VadpcmError('%s: no wavetable plays %s, so nothing gives it a codebook' % (path, label))
    codings = set()
    for n, w in sorted(users.items()):
        if w['len'] != label + '_len':
            raise VadpcmError('%s: %s plays %s with the length %s: a wavetable\'s length is its sample\'s %s_len' % (
                path, n, label, w['len'], label))
        if w['kind'] != 'AL_ADPCM_WAVE' or w['book'] is None:
            raise VadpcmError('%s: %s: not an ADPCM wavetable with a codebook' % (path, n))
        if w['book'] not in bank['books']:
            raise VadpcmError('%s: %s names the codebook %s, which this file does not define' % (path, n, w['book']))
        if w['loop'] is not None and w['loop'] not in bank['loops']:
            raise VadpcmError('%s: %s names the loop %s, which this file does not define' % (path, n, w['loop']))
        codings.add((w['book'], w['loop']))
    if len(codings) > 1:
        raise VadpcmError('%s: %s is played with more than one codebook or loop (%s): a sample has one encoding' % (
            path, label, ', '.join('%s/%s' % c for c in sorted(codings, key=str))))
    book, loop = codings.pop()
    return book, loop, sorted(users)


def _record(name, state, loop):
    return 'BankLoopRec %s = { { %d, %d, 0x%X, { %s } } };' % (name, loop['start'], loop['end'], loop['count'],
                                                             ', '.join(str(v) for v in state))


# ---- the command line ---------------------------------------------------------------------------------------------

def _read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def cmd_encode(bank_path, label, src, out):
    bank = parse_bank(_read(bank_path), bank_path)
    book_name, loop_name, users = sample_coding(bank, label, bank_path)
    pcm, rate = read_wav(src)
    if rate != PLAYBACK_RATE:
        print('vadpcm: warning: %s says %d Hz, and the game plays a sample at %d Hz (nominal) at its natural pitch '
              'whatever its file says: a sound recorded at %d Hz plays at another speed and pitch (resample it to %d '
              'Hz), while an edit of the game\'s own sample plays as it should, only its header being off' % (
                  src, rate, PLAYBACK_RATE, rate, PLAYBACK_RATE), file=sys.stderr)
    loop = bank['loops'][loop_name] if loop_name else None
    data, state = encode(bank['books'][book_name], pcm, (loop['start'], loop['end']) if loop else None)
    if loop and state != loop['state']:
        raise VadpcmError(
            '%s: %s loops from %d to %d, and its encoding with %s computes another loop state than %s holds. Write '
            'the record as\n    %s\nand keep the change (python3 tools/asset_patches.py save %s)' % (
                bank_path, label, loop['start'], loop['end'], book_name, loop_name,
                _record(loop_name, state, loop), bank_path))
    tmp = out + '.tmp'
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, out)


def cmd_book(src):
    pcm, rate = read_wav(src)
    order, npred, coefs = design(pcm)
    rows = ',\n      '.join(', '.join(str(v) for v in coefs[i:i + 8]) for i in range(0, len(coefs), 8))
    print('/* order %d, %d predictors of 8 coefficients; designed for %s */' % (order, npred, os.path.basename(src)))
    print('BookRec%dx%d NAME = { { %d, %d, {\n      %s }, { 0, 0, 0, 0 } } };' % (order, npred, order, npred, rows))


def cmd_loop(bank_path, book_name, start, end, src):
    bank = parse_bank(_read(bank_path), bank_path)
    if book_name not in bank['books']:
        raise VadpcmError('%s defines no codebook %s' % (bank_path, book_name))
    pcm, rate = read_wav(src)
    data, state = encode(bank['books'][book_name], pcm, (start, end))
    print(_record('NAME', state, dict(start=start, end=end, count=0xFFFFFFFF)))


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='vadpcm.py', description=__doc__.split('\n\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build')
    e = sub.add_parser('encode')
    e.add_argument('--bank', required=True)
    e.add_argument('--sample', required=True)
    e.add_argument('wav')
    e.add_argument('out')
    b = sub.add_parser('book')
    b.add_argument('wav')
    lp = sub.add_parser('loop')
    lp.add_argument('--bank', required=True)
    lp.add_argument('--book', required=True)
    lp.add_argument('--start', type=int, required=True)
    lp.add_argument('--end', type=int, required=True)
    lp.add_argument('wav')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'build':
            build()
        elif a.cmd == 'encode':
            cmd_encode(a.bank, a.sample, a.wav, a.out)
        elif a.cmd == 'book':
            cmd_book(a.wav)
        elif a.cmd == 'loop':
            cmd_loop(a.bank, a.book, a.start, a.end, a.wav)
    except VadpcmError as err:
        print('Error: vadpcm: %s' % err, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
