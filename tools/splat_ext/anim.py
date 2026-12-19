"""anim.py: splat's `anim` segment type, a model's animation records as typed C.

A subsegment of this type holds a run of animation records: in a boss file, everything from the file's start to its
first texture (each part's keyframe array, each animation's part table, the display-list table, the animation table);
in a monster set, one model's records. splat writes it as assets/<dir>/<name>.anim.inc.c, which configure.py compiles
like splat's .gfx.inc.c and .vtx.inc.c files. One definition of the format: the project's own C types. (The `records`
type, tools/splat_ext/records.py, is this writer under another name, for records that are not animation data.)
  - Every record in the run is a symbol in symbol_addrs.txt (its segment, address and size), declared with its C type
    in a header the generated C includes (DECL_HEADERS: `extern ModelKeyFrame gGuiltyAnim0Part05Keys[];`).
  - The types' layouts and field names are read from the project's headers (TYPE_HEADERS) by tools/c_layout.py.
  - Each record becomes a C array of its type, in ROM order, one element a line. A pointer is the name of the record it
    leads to (so it follows a layout change), NULL where it is zero, with a cast where that record is declared with
    another type. A count the game's code reads as an array's length is written ARRAY_COUNT(that array) where the two
    agree (COUNTS), so adding or removing an element keeps it right. Floats are the shortest decimals that give the
    same bits; above each record, the field names in initializer order and the note on its symbol_addrs.txt line (text
    in parentheses). A u8 array (a name string: the monster sets' are in the HUD font's encoding,
    text/hud_font.json) is written as bytes, 16 a line.
  - A whole number that stands for something is written as its name: an id (src/<system>/<what>_ids.h), a kind, a set of bits.
    tools/record_columns.tsv says of every integer field what its number is, and tools/splat_ext/columns.py writes it; a
    field without a row there, or a value the row does not cover, stops the extraction. What other records name by its
    number, a vertex or a placed model, carries that number in a comment before its row, or the id the number has. A
    list that others enter at a place inside it (a map's tile lists, its wall indices) is written a run a line, each with
    its place.
  - Fields named unk... keep the placeholder name the type gives them: no code establishes their meaning.
  - A record declared as one value (`extern u8 D_8006CC74;`, not an array) is written as one: TYPE NAME = value;.
  - In a type that sets TEXT (tools/splat_ext/textrecords.py), every u8 array is a text in the dialogue's encoding
    (text/encoding.json, tools/text_codec.py): its bytes must decode to one string that encodes back to them. The text
    goes to assets/<dir>/<name>.strings.txt (@NAME, then the text) and the array is written NAME_TEXT, its
    initializer, which tools/text_build.py defines from that file at build time (build/include/strings/<name>.h).
  - A record declared RawWord or RawByte (RAW_TYPES) is raw data: bytes nothing the game's C code is known to do
    reads, so no type is claimed for them. Its words are written in hex, except a word that is the address of a named
    record of the same file, which is written as that name so it follows a layout change; a word that lies in the file
    and names no record stops the extraction (it could not follow).
It stops (and with it the extraction) on anything it cannot represent: a symbol with no size, no declaration or a type
the headers do not lay out, a gap between records other than the compiler's own pad of an array to 4 bytes, a size
that is not a whole number of elements, a pointer to no named record, a union whose first member does not cover it.
And on what would be written but could not follow a change of layout, or would hide a wrong declaration: a pointer
to a record declared with another C type (the cast is written only where the target is declared raw), an integer
field or a RawByte record that holds an address of the file, a raw word that reads as an address outside the file.
Stopping, it removes the file an earlier extraction left and that file's object, so no later build uses them
(./configure stops when splat fails, but `ninja` run on its own would still build what the last extraction wrote).

Authored changes: the generated text is written to <file>.pristine; if asset_patches/<dir>/<name>.anim.inc.c.patch
exists, it is applied (tools/asset_patches.py: exactly, or the extraction stops) and the result is <file>. Edit the
file, then keep the change with `python3 tools/asset_patches.py save assets/<dir>/<name>.anim.inc.c`: it survives
./configure, and a clean clone with the original ROM and asset_patches/ rebuilds the same ROM.

Three options a records unit's yaml dict may give (for the Controller Pak manager's data, which the
original compiled into one unit with the module's code; docs/ASSETS.md):
  - `include_in: <dir>/<C file>`: a C file under src/ includes this file (`#include "assets/<dir>/<name>....inc.c"`
    before its functions), so its records are that unit's .data, which the C file's own `.data` subsegment (at the
    same address, just before this one) links: this one links nothing, configure.py builds no object of it (the
    file's first line says so), and the file includes only the headers it names.
    IDO starts and pads every unit's sections on 16 bytes; a run of records on 4- and 8-byte boundaries between two
    others (and a function's statics after it, the unit's own) can only be one unit with its code.
  - `images: [[NAME, KIND, STEM, WIDTH, HEIGHT, PALETTE], ...]`: records whose bytes are an image (KIND ci4 or ci8,
    PALETTE the record whose first colours the PNG shows) or a palette (KIND tlut, its colours WIDTH x HEIGHT, no
    PALETTE): each is written as the PNG <STEM>.ci4.png, .ci8.png or .tlut.rgba16.png beside the file (kept like every
    image: tools/asset_patches.py) and its array as `TYPE NAME[] = NAME_PNG;   /* FILE */`, whose initializer
    tools/png_arrays.py makes from the PNG at build time (build/include/png/<name>.h). The array takes its size from
    the picture: a picture of another size moves the records after it, and every pointer to them follows.
  - `hex: [NAME, ...]`: integer records written in hex (fixed RAM addresses, which in decimal read as nothing).
A pointer into a record of the file, on an element of the record's type, is written `&NAME[k]`.
"""
import hashlib
import importlib.util
import re
import sys
from pathlib import Path
from typing import Optional

from util import options, log

from segtypes.common.codesubsegment import CommonSegCodeSubsegment


def _load(name):
    """tools/<name>.py, loaded by its path (nothing is added to sys.path, so no tools/ name can shadow splat's)"""
    path = Path(__file__).resolve().parent.parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"eltale_tools_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _beside(name):
    """tools/splat_ext/<name>.py, loaded by its path"""
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"eltale_splat_ext_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


c_layout = _load("c_layout")
asset_patches = _load("asset_patches")
columns = _beside("columns")
_columns = None                 # the one reading of tools/record_columns.tsv, made at the first file

# the headers whose typedefs give the records' layouts, and the headers that declare each record with its type
TYPE_HEADERS = ('include/game_types.h', 'src/actors/actor_types.h', 'src/battle/battle_types.h', 'src/graphics/graphics_types.h',
                'src/world/world_types.h', 'src/interface/interface_types.h', 'src/system/system_types.h',
                'src/interface/save_menu.h', 'src/cutscenes/ending_text.h',
                'src/cutscenes/staff_credits.h', 'src/cutscenes/scene2d.h',
                'src/interface/text.h', 'src/interface/pak_menu/pak_menu.h',   # FontMetrics; PakSprite
                'src/interface/hud_items.h',   # IconRect
                'src/cutscenes/epilogue/epilogue_data.h')   # EpilogueBackdropPicture
DECL_HEADERS = ('src/actors/boss_data.h', 'src/actors/monster_data.h', 'src/world/map_data.h', 'src/battle/spell_data.h',
                'src/actors/npc_data.h', 'src/actors/player_model.h', 'src/interface/interface_data.h', 'src/cutscenes/ending_data.h',
                'src/cutscenes/ending_text.h', 'src/cutscenes/staff_credits_data.h', 'src/cutscenes/staff_credits.h',
                'src/interface/title/title_data.h', 'src/cutscenes/epilogue/epilogue_data.h',
                'src/interface/pak_menu/pak_menu.h',   # the Controller Pak manager's data (its records are pak_menu.c's .data)
                # the records that main's C files include in their .data (cdata)
                'src/actors/npc_enemy_tables.h', 'src/world/map_tables.h', 'src/world/spirits.h',
                'src/actors/boss_tables.h',   # the bosses' data in the resident bank
                'src/interface/hud_items.h',   # the HUD's art and records in the resident bank   # those records other units read
                # main's names for segment 1's lists (records of its first units)
                'src/system/main.h', 'src/actors/player.h', 'src/world/map.h', 'src/graphics/shadow.h')
# a records unit's `images` (the module's notes): the PNG each kind is written as, and its bits a texel
PNG_KINDS = {'ci4': ('.ci4.png', 4), 'ci8': ('.ci8.png', 8), 'tlut': ('.tlut.rgba16.png', 16),
             'i8': ('.i8.png', 8), 'rgba16': ('.rgba16.png', 16)}
PNG_PALETTED = ('ci4', 'ci8')     # the kinds whose row names the palette its PNG shows
# count fields the game's code reads as the length of a sibling pointer's array: DrawModel loops over anim->count
# parts; SampleSpline reads keyCount keys (1: a still pose); DrawModelPart indexes dlistFrames by frame;
# PickEnemyAIOption picks among aiOptionCount options
COUNTS = {('AnimEntry', 'count'): 'parts', ('ModelPart', 'keyCount'): 'keys',
          ('ModelPart', 'dlistFrameCount'): 'dlistFrames', ('MonsterBaseData', 'aiOptionCount'): 'aiOptions',
          # the maps: each count the code reads as its sibling pointer's length (LoadMap, DrawMapFrame, the collision
          # and wall checks, InitRoomCamera, SetupNPCs, SpawnMapObjects)
          ('Submap', 'doorCount'): 'doors', ('MapModelData', 'transform_count'): 'transforms',
          ('MapModelData', 'model_count'): 'non_tiled', ('ModelGeometry', 'face_count'): 'faces',
          ('MapLight', 'count'): 'keys', ('NavMeshData', 'group_count'): 'groups', ('MapCameras', 'count'): 'setups',
          ('sMapList', 'count'): 'list', ('MapObjList', 'count'): 'recs',
          # the encounter records (InitEncounters, IsInEncounterCircle, CreateEncounter)
          ('EncounterZoneList', 'count'): 'zones', ('EncounterSet', 'circle_count'): 'circles',
          ('EncounterPack', 'num_enemy_types'): 'spawn_data',
          # the ending's scenes (LoadEndingScene: SpawnNPCs reads npcCount records, StepEndingText textPageCount pages)
          ('EndingScene', 'npcCount'): 'npcs', ('EndingScene', 'textPageCount'): 'textPages',
          # a camera path (StepCameraPath, SampleSpline: keyCount keys)
          ('CameraPath', 'keyCount'): 'keys',
          # the 2D scene (the epilogue's tables): a cue list's count, the header's sprite count
          ('Scene2DCueList', 'count'): 'cues', ('Scene2DSpriteList', 'count'): 'sprites'}
# Such a count is written ARRAY_COUNT(that array) where the array stands earlier in the file, and where it stands in another file if its header
# declares it with its length (`sized`, below): the compiler then compares the length with the rows the other file gives it, and stops on a row too
# many. A count of any other array is the number.
# the two records with more fields than an eye can count along: what stands before the first field of a group in each row
GROUPS = {('SpellDef', 'lifetime'): 'lifetime, power, hit rate', ('SpellDef', 'radius'): 'radius, shots, gap, delay, origin',
          ('SpellDef', 'homing'): 'homing, gravity, launch direction, speed, launch speed', ('SpellDef', 'effects'): 'statuses',
          ('SpellAnimDef', 'model'): 'itself', ('SpellAnimDef', 'trail_model'): 'its trail', ('SpellAnimDef', 'land_model'): 'where it lands',
          ('SpellAnimDef', 'hit_model'): 'what it hits', ('SpellAnimDef', 'sound'): 'sounds and their delays: itself, hit, landing, trail'}
# arrays whose length the game's code takes from a named count, not from the array: EndingLoop and
# FadeSceneMusic step through ENDING_SCENE_COUNT ending scenes, StepSequenceScene and EndSequenceScene through
# CREDIT_SCENE_COUNT staff-credit scenes; and tables one index reads alike: the item names,
# descriptions and records, by item id (ITEM_COUNT, ITEM_RECORD_COUNT: src/interface/interface_data.h). The written file checks the array's rows against the count when it builds:
# two extern declarations of one name, the second sized 1 when they agree and 2 when not, which IDO stops on as a
# redeclaration (a negative array size is only its warning 654). No symbol, no data. A row added or removed
# without the count, or the count changed without the rows, stops the build.
COUNT_CHECKS = {'gEndingScenes': 'ENDING_SCENE_COUNT', 'gSceneSequence': 'CREDIT_SCENE_COUNT',
                'gItemNamePtrs': 'ITEM_COUNT', 'gItemDescriptionPtrs': 'ITEM_COUNT', 'gItemData': 'ITEM_RECORD_COUNT'}
# the checks whose count no code reads: a table one index reads alike with the others (the written comment says so)
COUNT_ALIKE = {'gItemNamePtrs', 'gItemDescriptionPtrs', 'gItemData'}
# fields that hold a string's offset in the dialogue bank's NPC part, written as the string's name
# (src/interface/dialogue.h, DLG_NPC_<offset>: the build's offset, so the field follows a string that moves): an NPC
# record's message, which StartNPCTalk reads for every talk type, and its altMessage where StartNPCTalk reads it
# (the talk types NPC_TALK_ITEM and NPC_TALK_BOSS_FLAG, which _definitions reads from src/actors/actor_types.h, the one
# definition the C uses; elsewhere the field stays the number it holds)
DIALOGUE = {('NpcRecord', 'message'): None,
            ('NpcRecord', 'altMessage'): ('talkType', ('NPC_TALK_ITEM', 'NPC_TALK_BOSS_FLAG'))}
# declared types that claim nothing about the bytes (include/raw_data.h defines them): name -> element size
RAW_TYPES = {'RawWord': 4, 'RawByte': 1, 'RawGfx': 8, 'RawVtx': 16}
# the opcodes of the commands whose second word is an address (F3DEX's G_MTX, G_MOVEMEM, G_VTX, G_DL; the RDP's
# G_SETTIMG, G_SETZIMG, G_SETCIMG): in a RawGfx record that word is written as the name of what it points at;
# every other command's words stay numbers (a G_TEXTURE scale or a colour can look like an address)
GFX_ADDRESS_OPS = (0x01, 0x03, 0x04, 0x06, 0xFD, 0xFE, 0xFF)
# the console's RAM as the game's code addresses it, above the boot vectors: a raw word in it reads as an address
RAM_LO, RAM_HI = 0x80000400, 0x80800000

# extern TYPE NAME[]; or with its length; or a 2-D byte array, extern u8 NAME[][N]; (the spell bank's colours: "u8[N]")
_DECL = re.compile(r'^\s*extern\s+([A-Za-z_]\w*(?:\s*\*)*)\s*([A-Za-z_]\w*)\s*\[\s*(?P<length>\d+)?\s*\]\s*(?P<row>\[\s*\d+\s*\])?\s*;', re.M)
_SYM = re.compile(r'^\s*([A-Za-z_]\w*)\s*=\s*0x[0-9A-Fa-f]+\s*;\s*//(.*)$')
# extern TYPE NAME; a one-value record (TYPE may be a pointer: extern u16* gPakMenuPalette;)
_SDECL = re.compile(r'^\s*extern\s+([A-Za-z_]\w*(?:\s*\*)*)\s*(?<=[\s*])([A-Za-z_]\w*)\s*;', re.M)


def _text_codec():
    """tools/text_codec.py, loaded by its path (as tools/splat_ext/npcnames.py loads it)"""
    path = Path(__file__).resolve().parent.parent / "text_codec.py"
    spec = importlib.util.spec_from_file_location("eltale_text_codec_records", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Raw(object):
    """a raw record's element: a word or a byte nothing is claimed about"""

    def __init__(self, name):
        self.name, self.size = name, RAW_TYPES[name]
        self.align = min(self.size, 8)


class GfxElem(object):
    """a display list's element (a record declared Gfx): written as gbi macros, not laid out by c_layout"""
    name, size, align = 'Gfx', 8, 8          # the SDK's union holds a long long


class VtxElem(object):
    """a vertex (a record declared Vtx): written as splat's vtx type writes one, position, flag, texture coordinates,
    colour or normal and alpha; not laid out by c_layout (the SDK's union)"""
    name, size, align = 'Vtx', 16, 8         # the SDK's union holds a long long


class VpElem(object):
    """a viewport (a record declared Vp, the SDK's union): its scale and its place, four numbers each"""
    name, size, align = 'Vp', 16, 8          # the union holds a long long


def _fail(msg, seg=None):
    """stop the extraction. ./configure stops when splat fails, but `ninja` run on its own would still build a
    segment's files from an earlier extraction: remove its generated file and that file's object first, so a later
    build stops on them instead of using them (the .pristine copy stays: a patch is regenerated against it)"""
    if seg is not None:
        out = seg.out_path()
        obj = options.opts.build_path / (str(out.relative_to(options.opts.base_path)) + ".o")
        for p in (out, obj):
            if p.is_file():
                p.unlink()
    print('\nError: anim: ' + msg, file=sys.stderr, flush=True)      # at a line's start, after splat's progress bar
    log.error('anim: ' + msg)


class N64SegAnim(CommonSegCodeSubsegment):
    SUFFIX = "anim"                 # the generated file is <name>.<SUFFIX>.inc.c; also the splat mode's name
    WHAT = "animation records"
    WRITER = "tools/splat_ext/anim.py"
    TYPES = "AnimEntry, ModelPart, ModelKeyFrame"
    TYPES_HEADER = "src/actors/actor_types.h"   # where TYPES are defined (the file's comment names it)
    EXTRA_INCLUDES = ""             # headers a type's files need besides the preamble (the spell bank's types)
    TEXT = False                    # u8 arrays are texts in the dialogue's encoding (textrecords.py)

    def __init__(self, rom_start, rom_end, type, name, vram_start, args, yaml):
        super().__init__(rom_start, rom_end, type, name, vram_start, args=args, yaml=yaml)
        self.file_text: Optional[str] = None
        self.strings_text: Optional[str] = None
        self.scalars = set()
        # a yaml dict's options (the module's notes); a dict entry names its headers as `args`
        y = yaml if isinstance(yaml, dict) else {}
        if y.get('args') and not self.args:
            self.args = [str(a) for a in y['args']]
        self.include_in = y.get('include_in')
        self.images = {}            # NAME -> (kind, stem, width, height, palette record or None)
        for row in y.get('images') or []:
            if not (isinstance(row, list) and len(row) >= 5 and row[1] in PNG_KINDS
                    and len(row) == (6 if row[1] in PNG_PALETTED else 5)
                    and all(isinstance(v, int) and v > 0 for v in row[3:5])):
                _fail(f"{name}: images: {row!r} is not [NAME, KIND, STEM, WIDTH, HEIGHT] for a tlut, i8 or "
                      f"rgba16, or [NAME, KIND, STEM, WIDTH, HEIGHT, PALETTE] for a ci4 or ci8", None)
            self.images[str(row[0])] = (row[1], str(row[2]), row[3], row[4], str(row[5]) if len(row) > 5 else None)
        self.hex_records = {str(n) for n in y.get('hex') or []}
        self.png_files = []         # (path, kind, width, height, texels, palette bytes): written at the split

    def get_linker_section(self) -> str:
        return ".data"

    def get_linker_entries(self):
        """`include_in`: the records are that C file's .data, which its own `.data` subsegment (at this one's start,
        before it in the yaml) links; this one is extracted only and links nothing (no object of its own)"""
        if self.include_in:
            return []
        return super().get_linker_entries()

    def png_path(self, stem, kind) -> Path:
        return options.opts.asset_path / self.dir / f"{stem}{PNG_KINDS[kind][0]}"

    def out_path(self) -> Path:
        return options.opts.asset_path / self.dir / f"{self.name}.{self.SUFFIX}.inc.c"

    def strings_path(self) -> Path:
        return options.opts.asset_path / self.dir / f"{self.name}.strings.txt"

    def patch_path(self) -> Path:
        rel = self.out_path().relative_to(options.opts.asset_path)
        return options.opts.base_path / asset_patches.PATCHES / (str(rel) + ".patch")

    def cache(self):
        """splat's --use-cache key: everything the written file depends on besides the ROM"""
        files = [self.patch_path()] + [options.opts.base_path / h for h in TYPE_HEADERS + DECL_HEADERS]
        if self.TEXT:
            files += [options.opts.base_path / "text" / "encoding.json"]
        files += list(options.opts.symbol_addrs_paths)
        # the writer itself: its text decides the written file as much as the definitions do
        here = Path(__file__).resolve().parent
        files += sorted(here.glob("*.py")) + [here.parent / "c_layout.py", here.parent / "asset_patches.py"]
        digest = hashlib.sha1()
        for p in files:
            digest.update(str(p).encode() + (p.read_bytes() if p.is_file() else b"<none>"))
        return (self.yaml, self.rom_end, digest.hexdigest())

    def should_scan(self) -> bool:
        return options.opts.is_mode_active(self.SUFFIX)

    def should_split(self) -> bool:
        return self.extract and options.opts.is_mode_active(self.SUFFIX)

    # -- reading the definitions -----------------------------------------------------------------------------------
    def _read(self, rel):
        p = options.opts.base_path / rel
        if not p.is_file():
            _fail(f"{rel} not found", self)
        return p.read_text(encoding="utf-8")

    def _definitions(self):
        layouts = c_layout.Layouts([self._read(h) for h in TYPE_HEADERS])
        # the values of the named talk types in DIALOGUE, from the header that defines them (once)
        defines = {m.group(1): int(m.group(2), 0) for m in re.finditer(
            r'^#define\s+(\w+)\s+(0x[0-9A-Fa-f]+|\d+)\b', self._read('src/actors/actor_types.h'), re.M)}
        for key, cond in list(DIALOGUE.items()):
            if cond and isinstance(cond[1][0], str):
                missing = [n for n in cond[1] if n not in defines]
                if missing:
                    _fail(f"src/actors/actor_types.h does not define {', '.join(missing)}", self)
                DIALOGUE[key] = (cond[0], tuple(defines[n] for n in cond[1]))
        decls, self.sized = {}, set()
        for h in DECL_HEADERS:
            for m in _DECL.finditer(self._read(h)):
                decls[m.group(2)] = re.sub(r'\s+', '', m.group(1)) + re.sub(r'\s+', '', m.group('row') or '')
                if m.group('length'):
                    self.sized.add(m.group(2))
        self.scalars = set()
        for h in DECL_HEADERS:
            for m in _SDECL.finditer(self._read(h)):
                if m.group(2) not in decls:
                    decls[m.group(2)] = re.sub(r'\s+', '', m.group(1))
                    self.scalars.add(m.group(2))
        notes = {}
        for p in options.opts.symbol_addrs_paths:
            if p.is_file():
                for line in p.read_text(encoding="utf-8").split("\n"):
                    m = _SYM.match(line)
                    if m:
                        found = re.findall(r'\(([^()]*)\)', m.group(2))
                        if found:
                            notes[m.group(1)] = '; '.join(found)
        return layouts, decls, notes

    # -- writing ------------------------------------------------------------------------------------------------------
    def scan(self, rom_bytes: bytes):
        try:
            self.file_text = self.render(rom_bytes)
        except Exception as ex:         # whatever stops the reading stops it through _fail: no stale file is built
            _fail(f"{self.name}: {type(ex).__name__}: {ex}", self)

    def render(self, rom_bytes: bytes) -> str:
        assert isinstance(self.rom_start, int) and isinstance(self.rom_end, int) and isinstance(self.vram_start, int)
        global _columns
        layouts, decls, notes = self._definitions()
        if _columns is None:
            _columns = columns.Columns(options.opts.base_path)
        cols = _columns
        cols.used = set()
        lo, hi = self.vram_start, self.vram_start + self.rom_end - self.rom_start
        seg = self.get_most_parent()
        file_lo = seg.vram_start
        file_hi = file_lo + (seg.rom_end - seg.rom_start)     # the file as loaded: what a raw word may point into
        here = sorted((s for lst in seg.seg_symbols.values() for s in lst
                       if s.user_declared and lo <= s.vram_start < hi), key=lambda s: s.vram_start)
        if not here or here[0].vram_start != lo:
            _fail(f"{self.name}: no record symbol at its start (0x{lo:08X})", self)
        by_addr = {}
        for lst in seg.seg_symbols.values():
            for s in lst:
                if s.user_declared:
                    by_addr.setdefault(s.vram_start, s)

        def elem_type(cdecl, name):
            if cdecl in RAW_TYPES:
                return Raw(cdecl)
            if cdecl == 'Gfx':
                return GfxElem()
            if cdecl == 'Vtx':
                return VtxElem()
            if cdecl == 'Vp':
                return VpElem()
            arr = re.match(r'^(\w+)\[(\d+)\]$', cdecl)
            if arr:
                try:
                    return c_layout.Array(layouts.get(arr.group(1)), int(arr.group(2)))
                except c_layout.LayoutError as ex:
                    _fail(f"{name}: {ex}", self)
            if cdecl.endswith('*'):
                return c_layout.Pointer(cdecl[:-1])
            try:
                return layouts.get(cdecl)
            except c_layout.LayoutError as ex:
                _fail(f"{name}: {ex}", self)

        records = []            # (symbol, declared type text, element type, count)
        for k, s in enumerate(here):
            if not s.given_size:
                _fail(f"{s.name}: no size in symbol_addrs.txt", self)
            if s.name not in decls:
                _fail(f"{s.name}: not declared in {', '.join(DECL_HEADERS)}", self)
            et = elem_type(decls[s.name], s.name)
            if s.name in self.scalars and s.given_size != et.size:
                _fail(f"{s.name}: declared one {decls[s.name]} (0x{et.size:X} bytes), but its size is 0x{s.given_size:X}", self)
            if s.given_size % et.size:
                _fail(f"{s.name}: size 0x{s.given_size:X} is not a whole number of {decls[s.name]} (0x{et.size:X})", self)
            end = s.vram_start + s.given_size
            nxt = here[k + 1].vram_start if k + 1 < len(here) else None
            if nxt is not None and nxt != end:
                # the compiler starts every array on a 4-byte boundary: up to 3 zero bytes after a byte array; and a
                # record of an 8-byte type (Gfx, Vtx, u64, a struct holding one) on an 8-byte boundary: up to 7
                # (the HUD's gCompassDialVtx after gStatusFxDefs)
                at = self.rom_start + end - lo
                nn = here[k + 1].name
                step = max(4, getattr(elem_type(decls[nn], nn), 'align', 4)) if nn in decls else 4
                if not (0 < nxt - end < step and nxt % step == 0 and not any(rom_bytes[at:at + nxt - end])):
                    _fail(f"{s.name}: ends at 0x{end:08X}, the next record starts at 0x{nxt:08X}", self)
            records.append((s, decls[s.name], et, s.given_size // et.size))
        tail = hi - (records[-1][0].vram_start + records[-1][0].given_size)
        if not 0 <= tail < 16 or any(rom_bytes[self.rom_end - tail:self.rom_end]):
            _fail(f"{self.name}: {tail} bytes after the last record that are not its zero pad to 16", self)
        # an initializer writes zeros into a type's padding: a nonzero padding byte could not be stated
        for s, cdecl, et, n in records:
            if isinstance(et, c_layout.Aggregate):
                held = set()
                for _, t, o in layouts.leaves(et):
                    held.update(range(o, o + t.size))
                pad = [o for o in range(et.size) if o not in held]
                base = self.rom_start + s.vram_start - lo
                for k in range(n):
                    if any(rom_bytes[base + k * et.size + o] for o in pad):
                        _fail(f"{s.name}[{k}]: a nonzero byte in {cdecl}'s padding", self)

        counts = {}             # records written so far: name -> element count (ARRAY_COUNT needs a complete type)
        by_name = {s.name: s for s in by_addr.values()}
        rom = lambda ram: self.rom_start + ram - lo

        def global_record(value):
            """A record named outside this file's segment, with its size in symbol_addrs.txt (a buffer,
            another segment's data), that holds value on an element of its declared type: (symbol, index), or None"""
            from util import symbols as all_syms
            hits = {gs.name: gs for gs in all_syms.all_symbols
                    if gs.user_declared and gs.given_size and gs.name in decls and
                    gs.vram_start <= value < gs.vram_start + gs.given_size}
            if len(hits) > 1:
                # two records hold the address (RAM that two segments or buffers share): which one the word means is not
                # the writer's to guess. Whether the record is resident with this file is not checked: the one name
                # given this way (the inventory palette's half, beside the resident bank) is
                _fail(f"0x{value:08X} lies in {', '.join(sorted(hits))}: name it in the yaml or by a symbol of its own", self)
            for gs in hits.values():
                et = elem_type(decls[gs.name], gs.name)
                if (value - gs.vram_start) % et.size == 0:
                    return gs, (value - gs.vram_start) // et.size
            return None

        def pointer_text(value, where, want=None):
            if value == 0:
                return 'NULL'
            s = by_addr.get(value)
            if s is None:
                # an element of a record of this file, of the pointer's own type: &NAME[k] (gPakMenuPalette points
                # at the second of the four-colour palettes in gPakMenuPalettes)
                for hs, hc, het, hn in records:
                    off = value - hs.vram_start
                    if 0 < off < hs.given_size and want is not None and re.sub(r'\s+', '', want) == hc \
                            and off % het.size == 0:
                        return f"&{hs.name}[{off // het.size}]"
                g = global_record(value)
                if g is not None and (want is None or re.sub(r'\s+', '', want) in ('void', decls.get(g[0].name))):
                    return g[0].name if g[1] == 0 else f"&{g[0].name}[{g[1]}]"
                _fail(f"{where}: 0x{value:08X} is not the start of a named record", self)
            have = decls.get(s.name)
            # a void* field names a record of any type: C converts any object pointer to void* without a
            # cast, and the field claims nothing about what it points at (HudImage.image: a CI4 or CI8 texture)
            if want is not None and re.sub(r'\s+', '', want) == 'void':
                return s.name
            if want is not None and have is not None and have != re.sub(r'\s+', '', want):
                # A cast only where the record is declared raw: the field's type is then the one claim made about
                # those bytes. Two different C types for one record is a wrong declaration, and a cast would hide it
                # (the bytes built are the same either way, so nothing else would notice).
                if have not in RAW_TYPES:
                    _fail(f"{where}: points at {s.name}, which is declared {have}, not {want}", self)
                return f"({want}*){s.name}"
            return s.name

        def scalar_text(t, off, where):
            if isinstance(t, c_layout.Pointer):
                return pointer_text(c_layout.decode(t, rom_bytes, off)[1], where, t.target)
            if t.kind == 'f':
                try:
                    return c_layout.float_text(t, rom_bytes, off)
                except c_layout.LayoutError as ex:
                    _fail(f"{where}: {ex}", self)
            value = c_layout.decode(t, rom_bytes, off)
            if t.size == 4 and file_lo <= (value & 0xFFFFFFFF) < file_hi:
                # written as a number it would not follow a change of layout: the type should say pointer
                _fail(f"{where}: an integer field holds 0x{value & 0xFFFFFFFF:08X}, an address in this file", self)
            if where.split('[')[0] in self.hex_records and t.kind in ('u', 's'):
                bits = 8 * t.size
                text = '0x%0*X' % (t.size * 2, value & ((1 << bits) - 1))
                return f"({t.name}){text}" if t.kind == 's' and value < 0 else text
            return str(value)

        areas = {}
        in_file = lambda ram: seg.rom_start + ram - file_lo          # (the segment's other files are read too)

        def spawn_area(addr, where):
            """the area of the rooms whose fights can bring the list of enemies at addr: their numbers are monsters of that area's set
            (Submap.area, gMonsterSets). Read from the map's own lists, so a list shared by rooms of two areas stops here"""
            if not areas:
                table = lambda end: next((s for s in by_addr.values() if re.match(r'gMap\d\d%s$' % end, s.name)), None)
                rooms, sets = table('Submaps'), table('EncounterSets')
                Sub, Set, Pack = (layouts.get(n) for n in ('Submap', 'EncounterSet', 'EncounterPack'))
                get = lambda T, f, ram: c_layout.decode(T.member(f).type, rom_bytes, in_file(ram) + T.member(f).offset)
                for k in range(sets.given_size // Set.size):
                    packs = by_addr.get(get(Set, 'pack_list', sets.vram_start + k * Set.size)[1])
                    for i in range(packs.given_size // Pack.size if packs else 0):
                        a = get(Pack, 'spawn_data', packs.vram_start + i * Pack.size)[1]
                        areas.setdefault(a, set()).add(get(Sub, 'area', rooms.vram_start + k * Sub.size))
            found = areas.get(addr, set())
            if len(found) != 1:
                _fail(f"{where}: the rooms that use this list of enemies are of {len(found)} areas: whose monsters are they?", self)
            return next(iter(found))

        def items(agg, off, where, of=None):
            """an aggregate's initializer items: anonymous members looked through, a union's first member"""
            out, of = [], agg.name or of
            sib = lambda f: c_layout.decode(agg.member(f).type, rom_bytes, off + agg.member(f).offset)
            area = lambda: spawn_area(by_name[where.split('[')[0]].vram_start, where)

            def number(m, t, at, k=None):
                """a whole number: its name where its column has names, else itself"""
                try:
                    text = cols.text(of, m.name, c_layout.decode(t, rom_bytes, at), sib, where, k, area)
                except columns.ColumnError as ex:
                    _fail(str(ex), self)
                return text if text is not None else scalar_text(t, at, f"{where}.{m.name}")
            ms, marks = agg.members, []
            if agg.kind == 'union':
                first = ms[0]
                if first.type.size < agg.size and any(rom_bytes[off + first.type.size:off + agg.size]):
                    _fail(f"{where}: union {agg.name}'s first member does not hold all its bytes", self)
                ms = ms[:1]
            for m in ms:
                o = off + m.offset
                if (agg.name, m.name) in GROUPS:
                    marks.append((len(out), GROUPS[(agg.name, m.name)]))
                if m.name is None and isinstance(m.type, c_layout.Aggregate):
                    out += items(m.type, o, where, of)
                    continue
                pair = COUNTS.get((agg.name, m.name))
                if pair and isinstance(m.type, c_layout.Scalar):
                    ptr = agg.member(pair)
                    target = c_layout.decode(ptr.type, rom_bytes, off + ptr.offset)[1]
                    value = c_layout.decode(m.type, rom_bytes, o)
                    ts = by_addr.get(target)
                    if ts is not None and decls.get(ts.name) not in RAW_TYPES and (counts.get(ts.name) == value or ts.name in self.sized):
                        out.append(f"ARRAY_COUNT({ts.name})")
                        continue
                if (agg.name, m.name) in DIALOGUE and isinstance(m.type, c_layout.Scalar):
                    cond = DIALOGUE[(agg.name, m.name)]
                    sel = agg.member(cond[0]) if cond else None
                    if cond is None or c_layout.decode(sel.type, rom_bytes, off + sel.offset) in cond[1]:
                        out.append(f"DLG_NPC_{c_layout.decode(m.type, rom_bytes, o):04X}")
                        continue
                if isinstance(m.type, c_layout.Scalar) and m.type.kind in 'us':
                    out.append(number(m, m.type, o))
                    continue
                el = m.type.elem if isinstance(m.type, c_layout.Array) else None
                if isinstance(el, c_layout.Scalar) and el.kind in 'us':
                    out.append('{ ' + ', '.join(number(m, el, o + k * el.size, k) for k in range(m.type.count)) + ' }')
                    continue
                out.append(value_text(m.type, o, f"{where}.{m.name}"))
            for k, label in marks:
                out[k] = f"/* {label} */ {out[k]}"
            return out

        def value_text(t, off, where):
            if isinstance(t, VpElem):
                v = [int.from_bytes(rom_bytes[off + 2 * k:off + 2 * k + 2], 'big', signed=True) for k in range(8)]
                return '{ { { %d, %d, %d, %d }, { %d, %d, %d, %d } } }' % tuple(v)
            if isinstance(t, c_layout.Aggregate):
                return '{ ' + ', '.join(items(t, off, where)) + ' }'
            if isinstance(t, c_layout.Array):
                return '{ ' + ', '.join(value_text(t.elem, off + k * t.elem.size, f"{where}[{k}]")
                                        for k in range(t.count)) + ' }'
            return scalar_text(t, off, where)

        def signature(t, of=None):
            """a type's field names, as the comment over its rows gives them; an angle's with its unit"""
            if isinstance(t, c_layout.Aggregate):
                of = t.name or of
                ms = t.members[:1] if t.kind == 'union' else t.members
                parts = []
                for m in ms:
                    if m.name is None and isinstance(m.type, c_layout.Aggregate):
                        parts.append(signature(m.type, of))
                    elif isinstance(m.type, c_layout.Aggregate):
                        parts.append(f"{m.name} {{ {signature(m.type)} }}")
                    elif isinstance(m.type, c_layout.Array):
                        parts.append(f"{m.name}[{m.type.count}]")
                    else:
                        unit = cols.unit(of, m.name)
                        parts.append(f"{m.name} ({unit})" if unit else m.name)
                return ', '.join(parts)
            return ''

        def row_heads(s, cdecl, n):
            """what stands before each of a table's rows: its number or its id, in a comment (columns.row_labels)"""
            labels = cols.row_labels(s.name, cdecl, n)
            if labels is None:
                return ['    '] * n
            wide = max(len(x) for x in labels)
            return ['    /* %s */ ' % (x.rjust(wide) if x.isdigit() else x.ljust(wide)) for x in labels]

        def index_runs(s, et, base, n):
            """a list of numbers that other records enter at places inside it, as one line a run, each with its place: a set's tile lists at
            its tile offsets, a room's wall indices at its walls' first; and a set's tile offsets as its rows of tiles. None where the list has
            no such runs"""
            def lines_of(starts, label):
                wide, rows = len(label) + len(str(len(starts) - 1 if label else starts[-1])), []
                for i, (a, b) in enumerate(zip(starts, starts[1:] + [n])):
                    v = [scalar_text(et, base + k * et.size, f"{s.name}[{k}]") for k in range(a, b)]
                    for k in range(0, len(v), 20):
                        mark = label + str(i if label else a).rjust(wide - len(label))
                        rows.append(('    /* %s */ ' % mark if k == 0 else ' ' * (wide + 11)) + ', '.join(v[k:k + 20]) + ',')
                return rows

            if s.name.endswith('TileOffsets') and n > 1:
                T, sets = layouts.get('MapModelData'), next((x for x in by_name.values() if re.match(r'gMap\d\dModelSets$', x.name)), None)
                for k in range(sets.given_size // T.size if sets else 0):
                    at = in_file(sets.vram_start) + k * T.size
                    get = lambda f: c_layout.decode(T.member(f).type, rom_bytes, at + T.member(f).offset)
                    if get('tile_offsets')[1] == s.vram_start and get('tile_columns') > 0 and n % get('tile_columns') == 0:
                        return lines_of(list(range(0, n, get('tile_columns'))), 'row ')
                return None
            other = (re.sub(r'Lists$', 'TileOffsets', s.name) if s.name.endswith('Lists') else re.sub(r'Indices$', 'Groups', s.name) if s.name.endswith('NavIndices') else None)
            o = by_name.get(other)
            if o is None or o.name == s.name:
                return None
            T, step = (layouts.get('VertexGroup'), layouts.get('VertexGroup').size) if other.endswith('Groups') else (None, 2)
            at = in_file(o.vram_start)
            starts = set()
            for k in range(o.given_size // step):
                v = (c_layout.decode(T.member('index').type, rom_bytes, at + k * step + T.member('index').offset) if T
                     else int.from_bytes(rom_bytes[at + k * step:at + k * step + 2], 'big'))
                starts.add(v)
            starts = sorted(x for x in starts if 0 <= x < n)
            return lines_of(starts, '') if starts and starts[0] == 0 else None

        def raw_word(value, where, typename):
            """a raw word's text: a named record's address as that name, an address inside a named record of this file
            as that record's name and the offset; other values in hex (None: an address nothing here names)"""
            target = by_addr.get(value)
            if target is not None:
                return f"({typename}){target.name}"
            if file_lo <= value < file_hi:
                # a raw word inside a record of this file (a map's position lists no code reads name positions
                # inside others): the record's name and the offset, an address the link resolves, so the word
                # follows the record as a name would; a word into no record stops, as it could not follow
                hosts = [s for lst in seg.seg_symbols.values() for s in lst if s.user_declared and s.given_size
                         and s.vram_start < value < s.vram_start + s.given_size]
                if not hosts:
                    _fail(f"{where}: the raw word 0x{value:08X} lies in this file but in no named record: it "
                          f"could not follow a change of layout", self)
                host = max(hosts, key=lambda s: s.given_size)
                return f"({typename})((u8*){host.name} + 0x{value - host.vram_start:X})"
            return None

        def raw_rows(et, base, n, name, ram):
            """a raw record's rows: words (a word that is a named record's address as that name) or bytes, in hex; a
            RawGfx record a command a row, its second word a name only where the command's opcode makes it an
            address (GFX_ADDRESS_OPS); a RawVtx record a vertex a row, in hex (a vertex holds no address: a row
            that holds an address of the file stops, as a display list hidden among the rows would)"""
            texts = []
            if et.size == 1:
                # bytes cannot name a record: a byte record that holds an address of this file at a word boundary
                # would keep it as numbers, and it would not follow a change of layout. Declare it RawWord.
                for k in range((-ram) % 4, n - 3, 4):
                    value = int.from_bytes(rom_bytes[base + k:base + k + 4], 'big')
                    if file_lo <= value < file_hi:
                        _fail(f"{name}: declared {et.name}, but its bytes at +0x{k:X} are 0x{value:08X}, an address "
                              f"in this file: declare it RawWord, so the address is written as a name", self)
            if et.name in ('RawGfx', 'RawVtx'):
                rows = []
                for k in range(n):
                    off = base + k * et.size
                    ws = [int.from_bytes(rom_bytes[off + 4 * j:off + 4 * j + 4], 'big') for j in range(et.size // 4)]
                    row = ['0x%08X' % x for x in ws]
                    if et.name == 'RawVtx':
                        held = [x for x in ws if file_lo <= x < file_hi]
                        if held:
                            _fail(f"{name}[{k}]: declared RawVtx, but the row holds 0x{held[0]:08X}, an address in this "
                                  f"file: a vertex holds none (a display list among the vertices?), and in hex it could "
                                  f"not follow a change of layout: declare those bytes for what they are", self)
                    if et.name == 'RawGfx' and ws[0] >> 24 in GFX_ADDRESS_OPS:
                        t = raw_word(ws[1], f"{name}[{k}]", 'RawWord')
                        if t is None:
                            _fail(f"{name}[{k}]: the command's address 0x{ws[1]:08X} is no named record's: it could not "
                                  f"follow that record", self)
                        row[1] = t
                    rows.append('    { ' + ', '.join(row) + ' },')
                return rows
            for k in range(n):
                off = base + k * et.size
                if et.size == 4:
                    value = int.from_bytes(rom_bytes[off:off + 4], 'big')
                    t = raw_word(value, f"{name}[{k}]", et.name)
                    if t is not None:
                        texts.append(t)
                    elif RAM_LO <= value < RAM_HI:
                        _fail(f"{name}[{k}]: the raw word 0x{value:08X} reads as an address outside this file: "
                              f"nothing here says what it points at, so it could not follow that thing", self)
                    else:
                        texts.append(f"0x{value:08X}")
                else:
                    texts.append(f"0x{rom_bytes[off]:02X}")
            per = 8 if et.size == 4 else 16
            return ['    ' + ', '.join(texts[k:k + per]) + ',' for k in range(0, len(texts), per)]

        # a Vtx record's range: a display list's vertex load names the run it lies in, at its index
        vtx_ranges = sorted((s.vram_start, s.vram_start + s.given_size, s.name) for lst in seg.seg_symbols.values()
                            for s in lst if s.user_declared and s.given_size and decls.get(s.name) == 'Vtx')

        def gfx_rows(base, n, name):
            """a display list's commands as gbi macros (pygfxd, the microcode splat's gfx type uses), every address
            the name of the record it leads to (a vertex load: the run it lies in, at its index)"""
            import pygfxd as gd
            data = rom_bytes[base:base + 8 * n]

            def named(addr):
                gd.gfxd_printf(pointer_text(addr, f"{name}: an address in its commands"))
                return 1

            def vtx(addr, count):
                for lo_, hi_, nm in vtx_ranges:
                    if lo_ <= addr < hi_ and (addr - lo_) % 16 == 0:
                        gd.gfxd_printf(f"&{nm}[{(addr - lo_) // 16}]")
                        return 1
                _fail(f"{name}: a vertex load at 0x{addr:08X} lies in no Vtx record", self)
                return 1

            def refuse(*args):
                _fail(f"{name}: a command this writer does not name (a matrix, light, viewport or frame buffer)", self)
                return 1

            packets = [0]                     # the commands the macros cover (a load macro covers several)

            def macro():
                packets[0] += gd.gfxd_macro_packets()
                gd.gfxd_puts("    ")
                gd.gfxd_macro_dflt()
                gd.gfxd_puts(",\n")
                return 0

            gd.gfxd_input_buffer(data)
            outbuf = gd.gfxd_output_buffer(bytes(len(data) * 100), len(data) * 100)
            gd.gfxd_target({'f3dex': gd.gfxd_f3dex, 'f3dexb': gd.gfxd_f3dexb}[options.opts.gfx_ucode])
            gd.gfxd_endian(gd.GfxdEndian.big, 4)
            gd.gfxd_macro_fn(macro)
            raised = []                       # pygfxd calls these through ctypes, which drops an exception

            def kept(fn):
                def call(*args):
                    try:
                        return fn(*args)
                    except BaseException as ex:
                        raised.append(ex)
                        return 1
                return call

            gd.gfxd_timg_callback(kept(lambda addr, fmt, size, width, height, pal: named(addr)))
            gd.gfxd_tlut_callback(kept(lambda addr, idx, count: named(addr)))
            gd.gfxd_dl_callback(kept(named))
            gd.gfxd_vtx_callback(kept(vtx))
            for cb in (gd.gfxd_cimg_callback, gd.gfxd_zimg_callback, gd.gfxd_mtx_callback, gd.gfxd_lookat_callback,
                       gd.gfxd_light_callback, gd.gfxd_vp_callback):
                cb(kept(refuse))
            gd.gfxd_execute()
            if raised:
                raise raised[0]
            text = gd.gfxd_buffer_to_string(outbuf)
            rows = [l for l in text.split('\n') if l.strip()]
            if packets[0] != n or len(rows) > n:
                _fail(f"{name}: {len(rows)} macros covering {packets[0]} commands written for {n} commands", self)
            return rows

        # the aggregate types the file's records have (a type's comment names them)
        self.types_seen = sorted(set(re.sub(r'\[.*$', '', c).rstrip('*') for _, c, et, _ in records
                                     if isinstance(et, c_layout.Aggregate) or isinstance(getattr(et, 'elem', None), c_layout.Aggregate)))
        any_raw = any(isinstance(et, Raw) for _, _, et, _ in records)
        all_raw = all(isinstance(et, Raw) for _, _, et, _ in records)
        if self.include_in:
            # the first line: configure.py builds no unit of a file that says it is included (and the C file that
            # includes it already has the preamble's headers)
            head = (f"/* included by src/{self.include_in}.c, whose .data these records are: not a unit of its own */\n"
                    + self.EXTRA_INCLUDES)
        else:
            head = options.opts.generated_c_preamble + ("\n" + self.EXTRA_INCLUDES if self.EXTRA_INCLUDES else "")
        if self.images:
            head += f'\n#include "png/{self.name}.h"'
        where = (f"src/{self.include_in}.c's included" if self.include_in else
                 f"{self.dir if str(self.dir) not in ('', '.') else seg.name}'s")
        lines = [head, "",
                 f"/* {where} {self.WHAT}, "
                 f"ROM 0x{self.rom_start:X}-0x{self.rom_end:X} (RAM 0x{lo:08X}),"]
        if all_raw:
            lines += [f" * written from the ROM at extraction by {self.WRITER}. Every record here is",
                      " * declared raw (include/raw_data.h): no C type's layout is claimed for it."]
        else:
            lines += [f" * written from the ROM at extraction by {self.WRITER}. Layouts and field names: the",
                      f" * project's C types ({self.TYPES_HEADER}: {self.TYPES}). A field named",
                      " * unk... is laid out by its type, but no code establishes what it means. What each whole number is, and",
                      " * why some have no name, is in tools/record_columns.tsv. A comment before a row is the row's number, by which",
                      " * other records name it, or the id that number has."]
        if any_raw:
            lines += [" * A record declared RawWord, RawByte, RawGfx or RawVtx is raw data: nothing the game's C code",
                      " * is known to do reads it, so no type is claimed for it. A word of it that is the address of a",
                      " * named record (in a RawGfx record, the address word of a command that takes one) is written",
                      " * as that name, so it follows a change of layout; a RawVtx row is a vertex and holds none."]
        if self.TEXT:
            lines += [(" * Each byte array is a text" if not self.images else
                       " * Each byte array not written NAME_PNG is a text") + " in the dialogue's encoding (text/encoding.json): the text is in",
                      f" * {self.name}.strings.txt beside this file, which tools/text_build.py encodes at build time",
                      f" * into strings/{self.name}.h: NAME_TEXT, the array's initializer. A text may change length:",
                      " * the arrays after it move, and every pointer to one follows. Keep a text's change as below."]
        if self.include_in:
            lines += [f" * src/{self.include_in}.c includes this file before its functions: these records are its .data, in",
                      " * this order, and its functions' statics follow them. IDO starts and pads every unit's sections",
                      " * on 16 bytes, and these records lie on 4- and 8-byte boundaries next to the code's own data:",
                      " * as in the original, they can only be one unit with it (docs/ASSETS.md)."]
        if self.images:
            lines += [" * An array written NAME_PNG is an image or a palette: its bytes are the PNG its comment names,",
                      f" * beside this file, which tools/png_arrays.py converts at build time into png/{self.name}.h.",
                      " * Change the picture (it is kept as every image is, below); a picture of another size moves",
                      " * the records after it, and every pointer to them follows."]
        lines += [" * To change a record, edit this file, then keep the change with",
                  " * python3 tools/asset_patches.py save <this file> (it goes to asset_patches/): ./configure",
                  " * rewrites this file from the ROM and applies the saved change.",
                  " * The textures (.png), vertex files and display lists in this folder are kept the same way",
                  " * (an image whole). Before the split, ./configure stops when a file here changed since the",
                  " * last ./configure and the change is not kept. */"]
        texts = []              # (name, text, note): the strings file, in record order
        enc = None
        self.png_files = []
        here_names = {s.name for s, _, _, _ in records}
        missing = sorted(set(self.images) - here_names)
        if missing:
            _fail(f"{self.name}: images names {', '.join(missing)}, which are not records of this file", self)
        stems = [self.images[k][1] + PNG_KINDS[self.images[k][0]][0] for k in self.images]
        if len(set(stems)) != len(stems):
            _fail(f"{self.name}: two images would be written to one PNG", self)
        for s, cdecl, et, n in records:
            note = notes.get(s.name)
            lines.append("")
            if note:
                lines.append(f"/* {note} */")
            base = rom(s.vram_start)
            if s.name in self.images:
                # an image or a palette: a PNG beside the file, its array's initializer made from it at build time
                kind, stem, w, h, pal = self.images[s.name]
                suffix, bits = PNG_KINDS[kind]
                size = w * h * bits // 8
                # its element: u8, u16, u32 or u64 (u64 an array the original keeps on 8 bytes, as zeldaret/oot
                # declares textures), or a row of them (TYPE NAME[][N]: frames the code indexes as rows)
                el = et.elem if isinstance(et, c_layout.Array) else et
                if s.name in self.scalars or not (isinstance(el, c_layout.Scalar) and el.name in ('u8', 'u16', 'u32', 'u64')):
                    _fail(f"{s.name}: an image's array is u8, u16, u32 or u64 (or rows of one), not {cdecl}", self)
                if n * et.size != size or (w * bits) % 8:
                    _fail(f"{s.name}: 0x{n * et.size:X} bytes, but a {w} x {h} {kind} is 0x{size:X}", self)
                pal_bytes = None
                if kind in PNG_PALETTED:
                    ps = next((r[0] for r in records if r[0].name == pal), None)
                    if ps is None or self.images.get(pal, ('',))[0] != 'tlut':
                        _fail(f"{s.name}: its palette {pal} is not a tlut among this file's images", self)
                    count = 16 if kind == 'ci4' else 256
                    if ps.given_size < 2 * count:
                        _fail(f"{s.name}: its palette {pal} holds fewer than {count} colours", self)
                    pal_bytes = rom_bytes[rom(ps.vram_start):rom(ps.vram_start) + 2 * count]
                self.png_files.append((self.png_path(stem, kind), kind, w, h, rom_bytes[base:base + size], pal_bytes))
                if isinstance(et, c_layout.Array):
                    lines.append(f"{el.name} {s.name}[][{et.count}] = {s.name}_PNG;   /* {stem}{suffix} */")
                else:
                    lines.append(f"{cdecl} {s.name}[] = {s.name}_PNG;   /* {stem}{suffix} */")
                counts[s.name] = n
                s.defined = True
                continue
            if s.name in self.scalars:
                sig = signature(et)
                lines.append(f"{cdecl} {s.name} = {value_text(et, base, s.name)};" + (f"   /* {sig} */" if sig else ""))
                counts[s.name] = 1
                s.defined = True
                continue
            if self.TEXT and isinstance(et, c_layout.Scalar) and et.name == 'u8':
                if enc is None:
                    codec = _text_codec()
                    enc = codec.Encoding(str(options.opts.base_path / "text" / "encoding.json"))
                try:
                    text, after = enc.decode(rom_bytes, base)
                except Exception as ex:
                    _fail(f"{s.name}: no text in the dialogue's encoding: {ex}", self)
                if after != base + n or enc.encode(text) != rom_bytes[base:base + n]:
                    _fail(f"{s.name}: its 0x{n:X} bytes are not one text the codec gives back byte for byte", self)
                texts.append((s.name, text, note))
                lines.append(f"{cdecl} {s.name}[] = {s.name}_TEXT;")
                counts[s.name] = n
                s.defined = True
                continue
            if isinstance(et, Raw):
                lines.append(f"{cdecl} {s.name}[] = {{")
                lines += raw_rows(et, base, n, s.name, s.vram_start)
            elif isinstance(et, GfxElem):
                lines.append(f"Gfx {s.name}[] = {{")
                lines += gfx_rows(base, n, s.name)
            elif isinstance(et, VtxElem):
                lines.append(f"Vtx {s.name}[] = {{")
                for k in range(n):
                    o = base + 16 * k
                    x, y, z, f, ts, tt = (int.from_bytes(rom_bytes[o + 2 * j:o + 2 * j + 2], 'big', signed=True)
                                          for j in range(6))
                    c = rom_bytes[o + 12:o + 16]
                    lines.append(f"    {{{{{{ {x:5d}, {y:5d}, {z:5d} }}, {f}, {{ {ts:5d}, {tt:5d} }}, "
                                 f"{{ {c[0]:3d}, {c[1]:3d}, {c[2]:3d}, {c[3]:3d} }}}}}},")
            elif isinstance(et, c_layout.Array):
                lines.append(f"{et.elem.name} {s.name}[][{et.count}] = {{")
                heads = row_heads(s, cdecl, n)
                for k in range(n):
                    lines.append(f"{heads[k]}{value_text(et, base + k * et.size, f'{s.name}[{k}]')},")
            elif isinstance(et, c_layout.Scalar) and et.name == 'u8':
                lines.append(f"{cdecl} {s.name}[] = {{")
                texts = [f"0x{rom_bytes[base + k]:02X}" for k in range(n)]
                lines += ['    ' + ', '.join(texts[k:k + 16]) + ',' for k in range(0, n, 16)]
            else:
                sig = signature(et)
                decl = f"{cdecl[:-1]}* {s.name}[]" if cdecl.endswith('*') else f"{cdecl} {s.name}[]"
                lines.append(f"{decl} = {{" + (f"   /* {sig} */" if sig else ""))
                runs = index_runs(s, et, base, n) if isinstance(et, c_layout.Scalar) and et.kind in 'us' else None
                heads = row_heads(s, cdecl, n)
                lines += runs or [f"{heads[k]}{value_text(et, base + k * et.size, f'{s.name}[{k}]')}," for k in range(n)]
            lines.append("};")
            if s.name in COUNT_CHECKS:
                k = COUNT_CHECKS[s.name]
                chk = f"{s.name}_rows_must_equal_{k}"
                what = (f"an item id indexes it like its sibling tables: it holds {k} rows" if s.name in COUNT_ALIKE
                        else f"the code steps through {k} of them")
                lines.append(f"/* {what}: change the two together (the second "
                             f"declaration below\n   differs from the first when they differ, and IDO stops on it) */")
                lines.append(f"extern char {chk}[1];")
                lines.append(f"extern char {chk}[(ARRAY_COUNT({s.name}) == {k}) ? 1 : 2];")
            counts[s.name] = n
            s.defined = True
        lines.append("")
        more = cols.headers(head)           # the headers of the names the records turned out to use
        if more and not self.include_in:
            lines[0] = head + "\n" + "\n".join(more)
        if self.TEXT:
            self.strings_text = self._strings_file(texts, lo)
        return "\n".join(lines)

    def _strings_file(self, texts, lo):
        codec = _text_codec()
        lines = [f"# The texts of {self.name}.textrecords.inc.c: ROM 0x{self.rom_start:X}-0x{self.rom_end:X} of the original "
                 f"(RAM 0x{lo:08X}), written",
                 f"# by {self.WRITER}; tools/text_build.py encodes this file at build time into",
                 f"# strings/{self.name}.h, each text the initializer of the array of its name (NAME_TEXT).",
                 "# Each text: @NAME, then the text; a '#' line above it says what it is. NAME is the array's C symbol.",
                 "# The text (text/encoding.json, tools/text_codec.py): the glyph table's characters; {pal N} {font N} the",
                 "# codes a text starts with; {R,C} the cell in row R; \\n a new line; a line break in this file is only layout.",
                 "# {row N}: a row select the rule would not write; the next glyph of row N follows it, after codes,",
                 "# without another (tools/text_codec.py).",
                 "# {run}: the next glyph without the row select the rule would write: it is drawn from the row",
                 "# already selected (tools/text_codec.py).",
                 "# A text may change length: the arrays after it move, and every pointer to one follows. To keep a change:",
                 "# python3 tools/asset_patches.py save <this file> (./configure rewrites the file from the ROM)."]
        for name, text, note in texts:
            lines.append("")
            if note:
                lines.append(f"# {note}")
            lines.append(f"@{name}")
            lines.extend(codec.body_lines(text))
        return "\n".join(lines) + "\n"

    def split(self, rom_bytes: bytes):
        if self.file_text is None:
            return
        try:
            self._write()
        except Exception as ex:         # as in scan: a stop always goes through _fail
            _fail(f"{self.name}: {type(ex).__name__}: {ex}", self)

    @staticmethod
    def _write_png(path, kind, w, h, texels, pal):
        """an image or palette record as the PNG splat's own image types write (n64img: CI4 and CI8 with a palette
        for viewing, RGBA16, I8), which tools/image_converter.py reads back to the same bytes"""
        from n64img.image import CI4, CI8, I8, RGBA16
        from util.color import unpack_color
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind in ('tlut', 'rgba16'):
            img = RGBA16(texels, w, h)
        elif kind == 'i8':
            img = I8(texels, w, h)
        else:
            img = (CI4 if kind == 'ci4' else CI8)(texels, w, h)
            img.palette = [unpack_color([pal[i], pal[i + 1]]) for i in range(0, len(pal), 2)]
        img.write(path)

    def _write(self):
        out = self.out_path()
        out.parent.mkdir(parents=True, exist_ok=True)
        for path, kind, w, h, texels, pal in self.png_files:
            # the pictures first: tools/asset_patches.py keeps their pristine copies and puts kept ones back after the
            # split, as for every image
            self._write_png(path, kind, w, h, texels, pal)
        if self.strings_text is not None:
            # a text file like the dialogue's: tools/asset_patches.py keeps its pristine copy and puts a kept change back
            with open(self.strings_path(), "w", encoding="utf-8", newline="\n") as f:
                f.write(self.strings_text)
        with open(str(out) + ".pristine", "w", encoding="utf-8", newline="\n") as f:
            f.write(self.file_text)
        text, applied, notes = self.file_text, None, []
        p = self.patch_path()
        if p.is_file():
            try:
                text = asset_patches.apply(self.file_text, p.read_text(encoding="utf-8"),
                                           str(p.relative_to(options.opts.base_path)), notes)
            except asset_patches.PatchError as ex:
                _fail(f"{self.name}: the authored change does not apply: {ex}", self)
            applied = p
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        if applied:
            log.write(f"anim: {out.relative_to(options.opts.base_path)}: applied "
                      f"{applied.relative_to(options.opts.base_path)}")
            for note in notes:
                log.write(f"anim: note: {note}")
