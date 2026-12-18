"""seqbank.py: splat's `seqbank` segment type, the sequence bank (ALSeqFile) with each song its own file.

libultra's sequence bank (the N64 programming manual's 19.3): "S1", the song count, then each song's offset from the
file's start and its length; the songs are libultra's compressed MIDI (19.4), which alCSeqNew plays. Each song is
extracted to assets/<dir>/songs/song_NN.cmf, the ROM's bytes; the file assets/<dir>/<name>.seqbank.s holds the bank
as assembler data (configure.py assembles it with the s_file rule, whose depfile lists the songs): the header, whose
offsets and lengths the assembler computes from each song's labels, then each song by .incbin, then the bytes the
original carries after it, aligned to 4. The segment is
linked at address 0, so a song's label is its offset in the file, as alSeqFileNew expects. A song may be replaced by
another file of any length: point its .incbin at that file (outside assets/, which ./configure rewrites) and keep the
change (python3 tools/asset_patches.py save <the .s file>). The game reads a song into a 0x8000-byte buffer
(InitMusicPlayer), so the file asserts each song's length: the assembler stops on a longer one.

yaml: [start, seqbank, name]. It stops if the header is not "S1", a song lies outside the file, two songs overlap,
the bytes between songs are more than the original's leftover before a 4-byte boundary, or the file does not end
where the last song's leftover and IDO's pad to 16 end.
"""
import hashlib
import importlib.util
import struct
from pathlib import Path

from util import options


def _anim():
    path = Path(__file__).resolve().parent / "anim.py"
    spec = importlib.util.spec_from_file_location("eltale_splat_ext_anim_seqbank", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anim = _anim()

# what plays each song (include/game/sound_ids.h), for the comments
SONG_NAMES = {0: 'SONG_BOSS_BATTLE', 1: 'SONG_BARAGOON_TUNNEL', 2: 'SONG_MELRODE', 3: 'SONG_DONDORAN_CASTLE', 5: 'SONG_SHAMWOOD',
              6: 'SONG_SKYE_AND_SHIP_ROOMS', 7: 'SONG_HOUSES', 8: 'SONG_LIMELIN_CASTLE', 9: 'SONG_CRYSTAL_VALLEY', 10: 'SONG_CULL_HAZARD',
              11: 'SONG_BLUE_CAVE_2', 12: 'SONG_CONNOR_FOREST', 13: 'SONG_BATTLE', 14: 'SONG_NEPTYS_LAIR', 15: 'SONG_MELRODE_MONASTERY',
              18: 'SONG_BOIL_HOLE', 19: 'SONG_SAVE_PAGES', 20: 'SONG_EPILOGUE', 21: 'SONG_FIELDS', 22: 'SONG_DINDOM_DRIES',
              23: 'SONG_BLUE_CAVE', 24: 'SONG_GLENCOE_FOREST', 25: 'SONG_DONDORAN', 26: 'SONG_ISLE_OF_SKYE', 27: 'SONG_OPENING',
              30: 'SONG_KNOCKED_DOWN', 31: 'SONG_BRANNOCH_CASTLE', 33: 'SONG_WORLD_OF_MAMMON', 34: 'SONG_LARAPOOL', 35: 'SONG_CONNOR_FORTRESS',
              36: 'SONG_LIMELIN', 37: 'SONG_NORMOON', 38: 'SONG_ENDING', 39: 'SONG_BRANNOCH_AND_MOOR', 41: 'SONG_LAST_BOSS_BATTLE',
              42: 'SONG_ENDING_LAST_SCENE', 43: 'SONG_VICTORY'}


class N64SegSeqbank(anim.N64SegAnim):
    SUFFIX = "seqbank"
    WHAT = "the sequence bank"
    WRITER = "tools/splat_ext/seqbank.py"

    def cache(self):
        files = [self.patch_path(), Path(__file__).resolve()]
        digest = hashlib.sha1()
        for p in files:
            digest.update(str(p).encode() + (p.read_bytes() if p.is_file() else b"<none>"))
        return (self.yaml, self.rom_end, digest.hexdigest())

    def out_path(self) -> Path:
        return options.opts.asset_path / self.dir / f"{self.name}.{self.SUFFIX}.s"

    def songs_dir(self) -> Path:
        return options.opts.asset_path / self.dir / "songs"

    def render(self, rom_bytes: bytes) -> str:
        f = bytes(rom_bytes[self.rom_start:self.rom_end])
        if f[:2] != b'S1':
            raise ValueError("no S1 at the file's start")
        n = struct.unpack_from('>h', f, 2)[0]
        rows = [struct.unpack_from('>II', f, 4 + 8 * i) for i in range(n)]
        head = 4 + 8 * n
        pos = head
        self.songs = []
        for i, (off, ln) in enumerate(rows):
            if off != pos:
                raise ValueError(f"song {i} at 0x{off:X}, not right after the previous one's leftover (0x{pos:X})")
            if off + ln > len(f):
                raise ValueError(f"song {i} runs past the file's end")
            end = off + ln
            nxt = rows[i + 1][0] if i + 1 < n else len(f)
            fill = f[end:nxt]
            limit = 3 if i + 1 < n else 15
            if len(fill) > limit or (i + 1 < n and nxt % 4):
                raise ValueError(f"song {i}: {len(fill)} bytes before the next one (not the original's leftover to 4)")
            self.songs.append((i, f[off:end], fill))
            pos = nxt
        rel = self.songs_dir().relative_to(options.opts.base_path)
        out = [f"/* {self.name}: the sequence bank (ALSeqFile) at ROM 0x{self.rom_start:X}-0x{self.rom_end:X} of the original,",
               f"   {n} songs in libultra's compressed MIDI, each the file {rel}/song_NN.cmf extracted from the ROM",
               f"   ({self.WRITER} writes this file and the songs). Linked at address 0: a song's label is its offset in",
               "   the file, as alSeqFileNew expects. To use another song in a slot, point its .incbin at that file (outside",
               "   assets/) and keep the change: python3 tools/asset_patches.py save <this file>. A song must fit the music",
               "   slots' 0x8000-byte buffers (InitMusicPlayer). The bytes after a song are the original's leftover before the",
               "   next 4-byte boundary: nothing reads them, but LoadSequence rounds an odd length up and reads one.",
               "   The assembler computes each length from the song's labels, refuses a song longer than the buffer, and",
               "   lists the songs as the object's dependencies (configure.py's s_file rule), so a changed song file",
               "   rebuilds it. tools/cmf.py turns a song into a standard MIDI file and back (docs/AUDIO.md). */",
               ".section .data",
               ".global gSequenceBank",
               "gSequenceBank:",
               ".half 0x5331  /* \"S1\": the revision */",
               f".half {n}  /* songs */"]
        for i, data, fill in self.songs:
            note = f"  /* {SONG_NAMES[i]} */" if i in SONG_NAMES else ""
            out.append(f".word gSong{i:02d}, gSong{i:02d}_end - gSong{i:02d}{note}")
        for i, data, fill in self.songs:
            out.append(f".global gSong{i:02d}")
            out.append(f"gSong{i:02d}:")
            out.append(f".incbin \"{rel}/song_{i:02d}.cmf\"")
            out.append(f"gSong{i:02d}_end:")
            out.append(f".if gSong{i:02d}_end - gSong{i:02d} > 0x8000")
            out.append(f".error \"song {i}: longer than the music slots' 0x8000-byte buffer (InitMusicPlayer)\"")
            out.append(".endif")
            if fill:
                out.append(".byte " + ", ".join(f"0x{b:02X}" for b in fill) + "  /* the original's leftover */")
            if i + 1 < n:
                out.append(".balign 4")
        return "\n".join(out) + "\n"

    def _write(self):
        d = self.songs_dir()
        d.mkdir(parents=True, exist_ok=True)
        for i, data, fill in self.songs:
            p = d / f"song_{i:02d}.cmf"
            if not p.is_file() or p.read_bytes() != data:
                p.write_bytes(data)
        super()._write()
