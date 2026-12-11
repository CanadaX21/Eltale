"""samplebank.py: splat's `samplebank` segment type, a sound bank's sample table (.tbl) with each sample its own PCM
file.

A sound bank's samples are VADPCM data in a .tbl file that the synthesizer streams from the ROM (alBnkfNew adds the
table's ROM address to each wavetable's base). Each sample here is decoded from the ROM to PCM, the file
assets/<dir>/samples/<wavdir>/sample_NN.wav (tools/vadpcm.py, ZeldaRET's VADPCM code: the decoder searches for the PCM
whose encoding is the ROM's frames), and the build encodes it back with the codebook of the wavetable that plays it.
Before it writes anything, this type encodes every decoded sample again and compares it with the ROM's bytes (every
frame, the length and the pad byte) and each loop's state with the bank's: any difference stops the extraction, and no
sample is ever kept as the ROM's bytes instead. The samples' order, numbering and users come from the bank file
(audiobank.py's samples(): a sample's index is its place in the table by offset). Every WAV's header says 22,050 Hz
(tools/vadpcm.py's PLAYBACK_RATE), the nominal rate the game's audio runs at, not its bank's sampleRate: the sound
effects' bank says 44,100, which the sound player never reads (docs/AUDIO.md).

The file assets/<dir>/<name>.samplebank.s holds the table as assembler data: for each sample its label, the .incbin of
its encoded form (configure.py's rule for each .incbin runs tools/vadpcm.py encode), its end label and its _len symbol
(the assembler's count of its bytes, which the bank's wavetables name as their length); each sample starts on an 8-byte
boundary and the table ends on a 16-byte one, as the original's do (zero fill). The segment is linked at address 0, so
a label is the sample's offset in the table. A sample may be replaced by a WAV of any length, or one added: docs/AUDIO.md.

yaml: [start, samplebank, name, prefix, ctl start, ctl end, ctl prefix, ctl name, wavdir, what]: the samples' labels
begin with prefix (gMusicSample00); the bank file is the ROM's ctl start to ctl end, its records named with ctl prefix
(audiobank.py's), its typed records assets/<dir>/<ctl name>.audiobank.inc.c; the WAV files go to
assets/<dir>/samples/<wavdir>/. It stops if a sample does not
start at the 8-byte boundary after the one before, the bytes between samples or after the last are not zero, the
table does not end at the 16-byte boundary after its last sample, or a sample's encoding is not the ROM's.
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

from util import options


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HERE = Path(__file__).resolve().parent
anim = _load("eltale_splat_ext_anim_samplebank", HERE / "anim.py")
audiobank = _load("eltale_splat_ext_audiobank_samplebank", HERE / "audiobank.py")
vadpcm = _load("eltale_tools_vadpcm_samplebank", HERE.parent / "vadpcm.py")


def a8(n):
    return (n + 7) & ~7


def a16(n):
    return (n + 15) & ~15


class N64SegSamplebank(anim.N64SegAnim):
    SUFFIX = "samplebank"
    WHAT = "a sound bank's sample table (.tbl)"
    WRITER = "tools/splat_ext/samplebank.py"

    def cache(self):
        files = [self.patch_path(), Path(__file__).resolve(), HERE / "audiobank.py", HERE.parent / "vadpcm.py",
                 Path(vadpcm.STAMP)]
        digest = hashlib.sha1()
        for p in files:
            digest.update(str(p).encode() + (p.read_bytes() if p.is_file() else b"<none>"))
        return (self.yaml, self.rom_end, digest.hexdigest())

    def out_path(self) -> Path:
        return options.opts.asset_path / self.dir / f"{self.name}.{self.SUFFIX}.s"

    def render(self, rom_bytes: bytes) -> str:
        args = list(self.args or [])
        if len(args) != 7:
            raise ValueError("yaml: [start, samplebank, name, prefix, ctl start, ctl end, ctl prefix, ctl name, wavdir, "
                             "what]")
        prefix, ctl_start, ctl_end, ctl_prefix, ctl_name, wavdir, what = [str(a) for a in args]
        ctl_start, ctl_end = int(ctl_start, 0), int(ctl_end, 0)
        self.ctl_name = ctl_name
        ctl = bytes(rom_bytes[ctl_start:ctl_end])
        table = bytes(rom_bytes[self.rom_start:self.rom_end])
        recs, nb = audiobank.walk(ctl)
        names, users = audiobank.names_of(ctl, recs, nb, ctl_prefix)
        smp = audiobank.samples(ctl, recs)

        # the packing: each sample at the 8-byte boundary after the one before, zero fill, the end at a 16-byte one
        pos = 0
        for s in smp:
            if s['base'] != a8(pos):
                raise ValueError(f"sample {s['index']} at 0x{s['base']:X}: not at the 8-byte boundary after the one "
                                 f"before (0x{a8(pos):X})")
            if any(table[pos:s['base']]):
                raise ValueError(f"non-zero bytes before sample {s['index']} at 0x{pos:X}")
            if s['base'] + s['len'] > len(table):
                raise ValueError(f"sample {s['index']} runs past the table's end")
            pos = s['base'] + s['len']
        if a16(pos) != len(table) or any(table[pos:]):
            raise ValueError(f"the table ends at 0x{len(table):X}, not with zero fill at the 16-byte boundary after its "
                             f"last sample (0x{a16(pos):X})")

        # every sample: decoded, encoded again, and compared with the ROM; the loop's state with the bank's
        vadpcm.build()
        rel = (options.opts.asset_path / self.dir / "samples" / wavdir).relative_to(options.opts.base_path)
        self.samples = []
        for s in smp:
            data = table[s['base']:s['base'] + s['len']]
            try:
                pcm = vadpcm.decode(s['book'], data)
                enc, state = vadpcm.encode(s['book'], pcm, (s['loop']['start'], s['loop']['end']) if s['loop'] else None)
            except vadpcm.VadpcmError as e:
                raise ValueError(f"sample {s['index']}: {e}")
            if enc != data:
                first = next((i for i in range(0, min(len(enc), len(data)), 9) if enc[i:i + 9] != data[i:i + 9]), None)
                raise ValueError(f"sample {s['index']} (0x{s['base']:X}, {s['len']} bytes): its decoded PCM encodes to "
                                 f"other bytes than the ROM's ({len(enc)} bytes; the first different frame at byte "
                                 f"{first}). The codec or its build differs from the one that was checked "
                                 f"(tools/vadpcm/PROVENANCE.md); the extraction stops rather than keep any sample as "
                                 f"the ROM's bytes")
            if s['loop'] and state != s['loop']['state']:
                raise ValueError(f"sample {s['index']}: its encoding computes another loop state than the bank's")
            self.samples.append((s, pcm))
        self.rate = vadpcm.PLAYBACK_RATE
        self.wav_rel = rel

        def users_of(s):
            out = []
            for w in s['waves']:
                out.append(names[w] + ((': ' + ', '.join(sorted(set(users.get(w, []))))) if users.get(w) else ''))
            return '; '.join(out)

        bank_c = (options.opts.asset_path / self.dir / f"{self.ctl_name}.audiobank.inc.c").relative_to(
            options.opts.base_path)
        out = [f"/* {self.name}: {what}, the sample table (.tbl) at ROM 0x{self.rom_start:X}-0x{self.rom_end:X} of the "
               f"original:",
               f"   {len(smp)} samples in VADPCM, each kept as PCM, {rel}/sample_NN.wav, decoded from the ROM",
               f"   ({self.WRITER} writes this file and the samples). The build encodes each one back with the codebook of",
               f"   the wavetable that plays it (tools/vadpcm.py encode: configure.py's rule for each .incbin below), which",
               f"   gives the ROM's bytes. Linked at address 0: a label is the sample's offset in the table, which the",
               f"   bank's wavetables name as their base, and its _len symbol, the assembler's count of the sample's bytes,",
               f"   as their length. Each sample starts on an 8-byte boundary and the table ends on a 16-byte one, as the",
               f"   original's do (zero fill). To use another sample, or add one: docs/AUDIO.md; keep a change to this",
               f"   file with python3 tools/asset_patches.py save <this file>.",
               f"   vadpcm-bank: {bank_c} */",
               ".section .data"]
        for i, (s, pcm) in enumerate(self.samples):
            lab = f"{prefix}{s['index']:02d}"
            loop = (f"; loops {s['loop']['start']}-{s['loop']['end']}" if s['loop'] else "")
            out.append(f".global {lab}")
            out.append(f"{lab}:  /* {s['len']} bytes{loop}; played by {users_of(s)} */")
            out.append(f".incbin \"build/{rel}/sample_{s['index']:02d}.vadpcm\"")
            out.append(f"{lab}_end:")
            out.append(f".global {lab}_len")
            out.append(f".set {lab}_len, {lab}_end - {lab}")
            if i + 1 < len(self.samples):
                out.append(".balign 8")
        out.append(".balign 16")
        return "\n".join(out) + "\n"

    def _write(self):
        d = options.opts.base_path / self.wav_rel
        d.mkdir(parents=True, exist_ok=True)
        for s, pcm in self.samples:
            vadpcm.write_wav(str(d / f"sample_{s['index']:02d}.wav"), pcm, self.rate)
        super()._write()
