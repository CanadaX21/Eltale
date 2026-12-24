"""configure.py [--non-matching]: writes build.ninja, which says how each file of the ROM is built (docs/BUILDING.md).
./configure runs it once your ROM is split and your kept changes are back. It does four things:
  - it lists what there is to build: the C of src/, files of your own in src/mods/, the assembly, and what the split wrote
    into assets/ (records as C, texts, pictures, sounds);
  - it gives every kind of file its rule: IDO 5.3 with the flags each C file was compiled with, the assembler, a converter
    for each format of picture, text and sample, and the checks that the build runs;
  - it completes the link script that splat wrote (eltail.ld): the places that follow from what lies before them, the RAM
    layout (tools/memory_layout.tsv), files of your own;
  - it ends the build with the ROM: compared with the original's SHA-1, or, where it cannot be the original, with its boot
    checksum written."""
import ninja_syntax
import os
import shlex
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
from asset_files import walk_listed as asset_folders    # os.walk over the files of this configuration alone

# `./configure --non-matching` (docs/PORTING.md, "The non-matching configuration"): the functions the original
# build keeps as assembly compile from the equivalent C beside their GLOBAL_ASM (#ifdef NON_MATCHING). The ROM is
# then not the original's: its step writes the boot checksum instead of checking the original's SHA-1, and the
# expected objects are not rewritten from it. Without the option the build is the original's, byte for byte.
NON_MATCHING = '--non-matching' in sys.argv[1:]
NM_DEFINE = ' -DNON_MATCHING' if NON_MATCHING else ''

# The assembly asm-processor compiles into C units (asm/nonmatchings/, INCLUDE_ASM) keeps no end labels: the
# pinned asm-processor assembles it with its own prelude, which has no endlabel macro, and gives those
# functions their type and size itself. splat writes `endlabel` after every function (eltail.jp.yaml,
# asm_end_label); here those lines are taken out again.
for root, dirs, files in os.walk('asm/nonmatchings'):
    for file in files:
        if file.endswith('.s'):
            path = os.path.join(root, file)
            with open(path, encoding='utf-8') as f:
                lines = f.readlines()
            kept = [line for line in lines if not line.startswith('endlabel ')]
            if len(kept) != len(lines):
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.writelines(kept)

dir_path = 'src/'
asm_path = 'asm/'
assets_path = 'assets/'

optO2_files = ['pimgr.c']  # libultra pimgr.o: -O2 without -g

optO1_files = ['initialize.c', 'createthread.c', 'startthread.c', 'createmesgqueue.c', 'visetevent.c']  # libultra os/ objects built -O1 (Quest's build has createthread, startthread, pimgr, createmesgqueue and visetevent -O1; pimgr is -O2 here, above)

optg0_files = ['title_screen.c', 'title_menu.c', 'title_fade.c', 'player_model.c', 'intro.c', 'intro_screens.c', 'intro_data.c', 'epilogue.c']  # the title overlay's files (Quest 64's build compiles its title overlay -O2 -g0), player_model.c, Brian's model tables, and the intro's two files and the epilogue's first (the 2D scene engine's FindSprite matches in both overlays only at -g0, as the intro's splash screens do)

c_files = []
for root, dirs, files in os.walk(dir_path):
    for file in files:
        # an .inc.c file is source a unit includes (src/cutscenes/scene2d.inc.c, which both 2D-scene overlays include),
        # not a unit of its own
        if file.endswith('.c') and not file.endswith('.inc.c'):
            c_files.append(os.path.join(root, file))

# Files of one's own (docs/NEW_FILES.md): src/mods/NAME.c is one more unit of main, src/mods/blocks/NAME.c a block of the
# ROM of its own. Their place says that they are new: eltail.jp.yaml describes the original ROM and does not list them, so
# they are linked here (own_files, below).
MOD_UNITS = sorted(f for f in c_files if os.path.dirname(f) == 'src/mods')
MOD_BLOCKS = sorted(f for f in c_files if os.path.dirname(f) == 'src/mods/blocks')
_lost = sorted(f for f in c_files if f.startswith('src/mods/') and f not in MOD_UNITS + MOD_BLOCKS)
if _lost:
    raise SystemExit('configure.py: %s: a file of your own goes into src/mods/ (code and data of main) or into '
                     'src/mods/blocks/ (a block of its own), not into a folder below them (docs/NEW_FILES.md)' % ' '.join(_lost))

# the typed assets splat writes as C (the boss files' and monster sets' display lists, vertices, animation records
# and data records) are C units of their own. They hold data only and are compiled without debug information
# (-g0): with -g3 every object repeated every record the asset headers declare (270 KB an object).
ASSET_C = ('.gfx.inc.c', '.vtx.inc.c', '.anim.inc.c', '.records.inc.c', '.maprecords.inc.c', '.spellrecords.inc.c', '.npcrecords.inc.c',
           '.gfxrecords.inc.c', '.textrecords.inc.c', '.audiobank.inc.c')
import re as _png_re
PNG_ARRAY = _png_re.compile(r'^(?:u8|u16|u32|u64)\s+\w+\[\](?:\[\d+\])?\s*=\s*\w+_PNG;\s*/\*\s*(\S+\.png)\s*\*/', _png_re.M)

# Only the files this configuration uses get a rule. splat writes each piece's file and deletes nothing, so
# a piece typed or re-split since leaves its old file in assets/, and a rule for every file found there went on building
# it (linked nowhere) for make_expected.py to keep in expected/. A file under assets/ is in use when the linker script
# splat wrote in this ./configure (eltail.ld) links its object (build/<file>.o), or when a file in use reads it: a
# records file a C file includes (its first line says so), a PNG-backed array's picture (PNG_ARRAY), a textrecords
# file's .strings.txt. The others are an old split's leftovers: they get no rule and are listed here, to be deleted.
ASSET_RULE_KINDS = ASSET_C + ('.seqbank.s', '.samplebank.s', '.bin', '.dialogue.txt', '.npcnames.txt', '.strings.txt', 'ia4.png',
                              'rgba16.png', '.i8.png', '.ci8.png', '.ci4.png', 'i4.png')


def _assets_not_in_use():
    with open('eltail.ld', encoding='utf-8') as f:
        linked = set(_png_re.findall(r'(build/[^\s()]+?\.o)\(', f.read()))
    files = [os.path.join(r, n) for r, _, ns in asset_folders(assets_path) for n in ns]
    used = {f for f in files if 'build/' + f + '.o' in linked}
    for f in files:
        if f.endswith(ASSET_C):
            with open(f, encoding='utf-8') as h:
                text = h.read()
            if text.startswith('/* included by src/'):
                used.add(f)
            if f in used:
                used.update(os.path.join(os.path.dirname(f), p) for p in PNG_ARRAY.findall(text))
    used.update(f for f in files if f.endswith('.strings.txt')
                and f[:-len('.strings.txt')] + '.textrecords.inc.c' in used)
    return sorted(f for f in files if f.endswith(ASSET_RULE_KINDS) and f not in used)


ASSETS_NOT_IN_USE = set(_assets_not_in_use())
if ASSETS_NOT_IN_USE:
    print('configure.py: %d file(s) in assets/ this configuration does not use (an old split left them) get no rule; '
          'delete them: %s' % (len(ASSETS_NOT_IN_USE), ' '.join(sorted(ASSETS_NOT_IN_USE)[:8])
                               + (' ...' if len(ASSETS_NOT_IN_USE) > 8 else '')))


def _walk_assets():
    for root, dirs, files in asset_folders(assets_path):
        yield root, dirs, [f for f in files if os.path.join(root, f) not in ASSETS_NOT_IN_USE]


for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith(ASSET_C):
            c_files.append(os.path.join(root, file))

# PNG-backed arrays (tools/splat_ext/anim.py, a records unit's `images`): an array whose bytes are a PNG
# beside its records file, `TYPE NAME[] = NAME_PNG;   /* FILE */`, takes its initializer from build/include/png/<name>.h,
# which tools/png_arrays.py writes from those PNGs; they are not images of their own. A records file a C file includes
# (`include_in`; its first line says so) is that file's .data, not a unit of its own: its C file reads it, and the
# compile's depfile (tools/c_deps.py) lists it. A file of one's own may have such arrays too: its header is png/mods/<name>.h.
png_sources, png_headers, png_inputs = [], [], []
for f in [c for c in c_files if c.endswith(ASSET_C)] + MOD_UNITS + MOD_BLOCKS:
    with open(f, encoding='utf-8') as fh:
        text = fh.read()
    if text.startswith('/* included by src/'):
        c_files.remove(f)
    pngs = PNG_ARRAY.findall(text)
    if pngs:
        png_sources.append(f)
        png_headers.append('build/include/png/' + ('mods/' if f.startswith('src/mods/') else '') + os.path.basename(f).split('.')[0] + '.h')
        png_inputs.append([os.path.join(os.path.dirname(f), p) for p in pngs])
png_array_files = {p for ps in png_inputs for p in ps}

s_files = []
for root, dirs, files in os.walk(asm_path):
    for file in files:
        if file.endswith('.s'):
            s_files.append(os.path.join(root, file))
# the sequence bank (tools/splat_ext/seqbank.py): assembler data whose songs the s_file rule's depfile lists; the
# sample tables (tools/splat_ext/samplebank.py) too, whose samples are encoded first (below)
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.seqbank.s') or file.endswith('.samplebank.s'):
            s_files.append(os.path.join(root, file))

bin_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.bin'):
            bin_files.append(os.path.join(root, file))

def append_extension(filename, extension='.o'):
    return filename + extension

ia4_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('ia4.png'):
            ia4_files.append(os.path.join(root, file))
            
rgba16_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('rgba16.png'):
            rgba16_files.append(os.path.join(root, file))
            
i8_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.i8.png'):        # not .ci8.png
            i8_files.append(os.path.join(root, file))

# CI8 textures (the spell bank's, splat's ci8tex type): the build reads their colour indices; the palette is a record
ci8_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.ci8.png'):
            ci8_files.append(os.path.join(root, file))

# CI4 textures (the font sheet, splat's ci4tex type): the build reads their colour indices; the palettes are an
# image of their own (assets/interface/fonts/text_palettes.tlut.rgba16.png)
ci4_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.ci4.png'):
            ci4_files.append(os.path.join(root, file))

# the dialogue bank (splat's dialogue type): each part's source text is encoded at build time (tools/text_build.py)
# into its object and a header of its strings' names (build/include/dialogue/<part>.h), which the records that
# name a string include through src/interface/dialogue.h: every C compile waits for the headers (order-only), and
# a header is rewritten only when a name's value changes
dialogue_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.dialogue.txt'):
            dialogue_files.append(os.path.join(root, file))
dialogue_headers = ['build/include/dialogue/' + os.path.basename(f)[:-len('.dialogue.txt')] + '.h'
                    for f in dialogue_files]

i4_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('i4.png') and not file.endswith('.ci4.png'):    # not .ci4.png
            i4_files.append(os.path.join(root, file))

# the NPC files' name pools (splat's npcnames type): each pool's source text is encoded at build time
# (tools/text_build.py) into an object that defines each name at its string
npcnames_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.npcnames.txt'):
            npcnames_files.append(os.path.join(root, file))

# the textrecords type's texts (tools/splat_ext/textrecords.py): each <name>.strings.txt is encoded at build time
# (tools/text_build.py) into build/include/strings/<name>.h, the initializers of the text arrays the type's C file
# defines; every C compile waits for these headers too (order-only), as for the dialogue's
strings_files = []
for root, dirs, files in _walk_assets():
    for file in files:
        if file.endswith('.strings.txt'):
            strings_files.append(os.path.join(root, file))
strings_headers = ['build/include/strings/' + os.path.basename(f)[:-len('.strings.txt')] + '.h' for f in strings_files]
generated_headers = dialogue_headers + strings_headers + png_headers
# a PNG-backed array's picture becomes its array's initializer (png_headers), not an image object
for _images in (rgba16_files, i8_files, i4_files, ci8_files, ci4_files, ia4_files):
    _images[:] = [f for f in _images if f not in png_array_files]

j_files = []
j_files.extend([f.replace('.png', '.j') for f in rgba16_files + i8_files + i4_files + ci8_files + ci4_files + ia4_files])
            
# Combine the lists and change file extensions
o_files = []
for file in c_files + s_files + bin_files + ia4_files + rgba16_files + i8_files + i4_files + ci8_files + ci4_files + dialogue_files + npcnames_files:
    if 'asm/nonmatchings/' not in file:
        o_files.append("build/" + append_extension(file))

header = (
    "AS = mips-linux-gnu-as\n"
    "CPP = cpp\n"
    "LD = mips-linux-gnu-ld\n"
    "OBJDUMP = mips-linux-gnu-objdump\n"
    "OBJCOPY = mips-linux-gnu-objcopy\n"
    "OBJCOPYFLAGS = -O binary\n"
    # the Python that runs this script (the .venv's when ./configure runs it) also runs the build's Python tools:
    # the image converter needs pypng, which a fresh setup installs only into the .venv (quoted for the shell, $
    # escaped for ninja: it is the build's one absolute path)
    "PYTHON = " + ninja_syntax.escape(shlex.quote(sys.executable)) + "\n"
    "cflags = -G 0 -Xfullwarn -Xcpluscomm -signed -nostdinc -non_shared -Wab,-r4300_mul -D_LANGUAGE_C -D_FINALROM -DF3DEX_GBI -DWIN32 -woff 649,838\n"
    "include_cflags = -I . -I include -I src -I include/2.0I -I include/2.0I/PR -I build/include\n"
    "ido_cc = tools/ido_5.3/usr/lib/cc\n"
    "mips_version = -mips2 -o32\n"
    "DEFINES = -D_LANGUAGE_C -DF3DEX_GBI -DNDEBUG" + NM_DEFINE + "\n"
    "CFLAGS = -woff 649,838,513 $include_cflags\n"
    "DEPFLAGS = -nostdinc -D_LANGUAGE_C -D_FINALROM -DF3DEX_GBI -DWIN32 -DNDEBUG" + NM_DEFINE + " $include_cflags\n"
    "ASM_PROC = python3 tools/asm-processor/build.py\n"
    "ASM_PROC_FLAGS = --input-enc=utf-8 --output-enc=euc-jp\n"
    "ASFLAGS = -EB -mtune=vr4300 -march=vr4300 -mabi=32 -Iinclude -Isrc\n"
    "XGCC = mips-linux-gnu-gcc\n"
    "IMG_CONVERT = tools/image_converter.py\n"
    "MAKE_EXPECTED = tools/make_expected.py\n"
    "LD_SCRIPT = eltail.ld\n"
    "LDFLAGS = -T $LD_SCRIPT -Map build/eltail.jp.map -T undefined_syms_auto.txt -T undefined_funcs_auto.txt -T undefined_syms.jp.txt -T memory_layout.ld --no-check-sections\n"
)

# Create a Ninja build file object
with open('build.ninja', 'w') as file:
    file.write(f'{header}')
ninja_file = ninja_syntax.Writer(open('build.ninja', 'a'))

# Header dependencies: before each compile, tools/c_deps.py lists the files the C file reads (its headers, as the
# host preprocessor finds them with DEPFLAGS, and the assembly its GLOBAL_ASM lines include); ninja keeps the lists
# (deps = gcc), so an incremental build recompiles every file that includes an edited header
C_DEPS = '$PYTHON tools/c_deps.py $out $in $DEPFLAGS $dep_include && '

#has -g3
ninja_file.rule('main_cc',
    depfile = '$out.d', deps = 'gcc',
    command = C_DEPS + '$ASM_PROC $ASM_PROC_FLAGS $ido_cc -- $AS $ASFLAGS -- -c -32 $cflags $DEFINES $CFLAGS -O2 -g3 $mips_version -o $out $in',
    description = 'Compiling -O2 .c file' )
#doesn't have -g3
ninja_file.rule('O2g0_cc',
    depfile = '$out.d', deps = 'gcc',
    command = C_DEPS + '$ASM_PROC $ASM_PROC_FLAGS $ido_cc -- $AS $ASFLAGS -- -c -32 $cflags $DEFINES $CFLAGS -O2 -g0 $mips_version -o $out $in',
    description = 'Compiling -O2 -g0 .c file')

ninja_file.rule('O2_cc',
    depfile = '$out.d', deps = 'gcc',
    command = C_DEPS + '$ASM_PROC $ASM_PROC_FLAGS $ido_cc -- $AS $ASFLAGS -- -c -32 $cflags $DEFINES $CFLAGS -O2 $mips_version -o $out $in',
    description = 'Compiling -O2 .c file' )

ninja_file.rule('O1_cc',
    depfile = '$out.d', deps = 'gcc',
    command = C_DEPS + '$ASM_PROC $ASM_PROC_FLAGS $ido_cc -- $AS $ASFLAGS -- -c -32 $cflags $DEFINES $CFLAGS -O1 $mips_version -o $out $in',
    description = 'Compiling -O1 .c file' )
    
ninja_file.rule('s_file',
    depfile = '$out.d', deps = 'gcc',
    command = 'iconv --from UTF-8 --to EUC-JP $in | $AS $ASFLAGS --MD $out.d -o $out',
    description = 'Assembling .s file' )

ninja_file.rule('bin_file',
    command = '$LD -r -b binary -o $out $in')

# every C declaration of a variable an assembly .bss row reserves must fit the row's space (tools/check_storage.py)
ninja_file.rule('check_storage',
                 command = '$PYTHON tools/check_storage.py > $out.log && mv $out.log $out',
                 description = 'Checking C declarations against the assembly-reserved storage')

# the save format's layout and its machine-readable definition (tools/save_format.py --check against
# tools/save_format.json): a part that outgrows its place in the note, a copy that outgrows its game variable, a
# field saved and restored through different variables, or a definition behind the source stops the build
ninja_file.rule('check_save_format',
                 command = '$PYTHON tools/save_format.py --check > $out.log || { cat $out.log; exit 1; }; mv $out.log $out',
                 description = 'Checking the save format against its definition')

ninja_file.rule('make_elf',
    command = '$LD $LDFLAGS -o $out',
    description = 'Linking ELF')

# Brian's model's link address: splat writes a segment's vram, the address its records are extracted
# and named at, as its section's address in the linker script. Brian's model is placed at brian_model_LINK instead
# (undefined_syms.jp.txt: the original's 0x80206000), so a modified build can lower it to give the model more room:
# every reference into the model is a name, and the link's asserts keep it above the animation buffer's largest file
# and below the overlay slot. The extraction stays at the original address, where the ROM's own pointers name records.
import re as _re
with open('eltail.ld', encoding='utf-8') as _f:
    _ld = _f.read()
_ld, _n = _re.subn(r'(\n\s*\.brian_model )0x80206000( :)', r'\1brian_model_LINK\2', _ld)
if _n != 1 and not _re.search(r'\n\s*\.brian_model brian_model_LINK :', _ld):   # not rewritten by an earlier run
    raise SystemExit('configure.py: the linker script does not place brian_model at 0x80206000 (its yaml vram)')
# the base chain: the maps above gameplay_common and interiors_common are linked where those blocks end
# (splat's follows_vram writes `.map_00 gameplay_common_VRAM_END :`). splat rounds a segment's ROM size to 16 bytes
# and LoadMap reads it whole, but leaves its RAM end where its last piece ends: so a follower is linked at the end
# rounded up to 16 as well, where the leader's read ends and the follower's own ROM starts. Every one of the 37 must
# be (undefined_syms.jp.txt asserts each address too).
_ld, _n2 = _re.subn(r'(\n\s*\.(?:map_\d\d|interiors_common) )(gameplay_common|interiors_common)_VRAM_END( :)',
                    r'\1ALIGN(\2_VRAM_END, 16)\3', _ld)
_chain = len(_re.findall(r'\n\s*\.(?:map_\d\d|interiors_common) ALIGN\((?:gameplay_common|interiors_common)_VRAM_END, 16\) :', _ld))
if _chain != 37:
    raise SystemExit('configure.py: %d of the 37 maps and interiors_common are linked where the block below them ends '
                     '(the base chain: each needs follows_vram in eltail.jp.yaml)' % _chain)


def own_files(ld):
    """splat's linker script with the files of src/mods/ in it (docs/NEW_FILES.md). A unit's four sections follow the
    last of main's. A block is a section before the ROM's end padding, with the names splat gives a segment. In RAM the
    blocks stand one behind the other in the room between segment 1 and the spell bank (docs/MEMORY.md, "Unused RAM"),
    but for one whose file says another place: `/* RAM: with NAME */`, where that block starts, to take turns with it;
    `/* RAM: after NAME */`, behind a segment of the original, as the maps stand behind gameplay_common;
    `/* RAM: 0x80...... */`. Without such files the text is as it was"""
    ld = _re.sub(r' *build/src/mods/\w+\.c\.o\(\.\w+\);\n', '', ld)                             # an earlier run's
    ld = _re.sub(r' */\* src/mods/blocks \*/\n.*? */\* src/mods/blocks: end \*/\n', '', ld, flags=_re.S)
    for part, sec in (('TEXT', 'text'), ('DATA', 'data'), ('RODATA', 'rodata'), ('BSS', 'bss')):
        end = '        main_%s_END = .;\n' % part
        if MOD_UNITS:
            if ld.count(end) != 1:
                raise SystemExit('configure.py: the linker script does not end main\'s .%s where a file of src/mods/ '
                                 'would follow' % sec)
            ld = ld.replace(end, ''.join('        build/%s.o(.%s);\n' % (f, sec) for f in MOD_UNITS) + end)
    if not MOD_BLOCKS:
        return ld
    where = {}
    for f in MOD_BLOCKS:
        n = os.path.basename(f)[:-2]
        if not _re.fullmatch(r'[A-Za-z_]\w*', n) or _re.search(r'\b%s_ROM_START\b' % n, ld):
            raise SystemExit('configure.py: %s: the block\'s name becomes %s_ROM_START and the like: it has to be a C '
                             'identifier that no segment of eltail.jp.yaml has' % (f, n))
        with open(f, encoding='utf-8') as h:
            m = _re.search(r'/\*\s*RAM:\s*(.*?)\s*\*/', h.read())
        where[n] = (f, m.group(1) if m else '')
    # a block and those that share its RAM stand together, so that the next block starts behind the longest of them
    share = {n: _re.sub(r'^with ', '', says) for n, (f, says) in where.items() if says.startswith('with ')}
    behind = {n: _re.sub(r'^after ', '', says) for n, (f, says) in where.items() if says.startswith('after ')}
    for n, (f, says) in where.items():
        if n in share:
            good = share[n] in where and share[n] not in share
        elif n in behind:
            good = _re.search(r'\b%s_VRAM_END = ' % _re.escape(behind[n]), ld)
        else:
            good = not says or _re.fullmatch(r'0x8[0-9A-Fa-f]{6}[08]', says)
        if not good:
            raise SystemExit('configure.py: %s: "RAM: %s" is neither "with" another block of src/mods/blocks/ that has a '
                             'place of its own, nor "after" a segment of eltail.jp.yaml, nor an address of RAM on 8 '
                             'bytes (docs/NEW_FILES.md)' % (f, says))
    out = ['    /* src/mods/blocks */\n']
    end = 'ALIGN(main_VRAM_END, 16) + segment1_gfx_ROM_END - segment1_gfx_ROM_START'
    for first in sorted(n for n in where if n not in share):
        group = [first] + sorted(n for n in share if share[n] == first)
        for n in group:
            f, says = where[n]
            if n != first:
                at = '%s_VRAM' % first
            elif n in behind:
                at = 'ALIGN(%s_VRAM_END, 16)' % behind[n]
            else:
                at = says or 'ALIGN(%s, 16)' % end
            out.append('    {n}_ROM_START = __romPos;\n    {n}_VRAM = ADDR(.{n});\n'
                       '    .{n} {at} : AT({n}_ROM_START) SUBALIGN(16)\n    {{\n'.format(n=n, at=at)
                       + ''.join('        build/%s.o(.%s);\n' % (f, s) for s in ('text', 'data', 'rodata', 'bss'))
                       + '    }}\n    __romPos += SIZEOF(.{n});\n    __romPos = ALIGN(__romPos, 16);\n'
                         '    {n}_ROM_END = __romPos;\n    {n}_VRAM_END = .;\n'.format(n=n))
            limit = None
            if not where[first][1]:
                limit = ('0x800C0000', 'no room left below the spell bank, 0x800C0000')
            elif behind.get(first) in ('gameplay_common', 'interiors_common'):           # a map's place (docs/MAPS.md)
                limit = ('0x801C0000', 'a map ends before the ending\'s data, gEventBlob, 0x801C0000')
            if limit:
                out.append('    ASSERT(%s_VRAM_END <= %s, "%s: %s (docs/NEW_FILES.md)")\n' % (n, limit[0], f, limit[1]))
        if not where[first][1]:
            end = '%s_VRAM_END' % first
            for n in group[1:]:
                end = 'MAX(%s, %s_VRAM_END)' % (end, n)
    pad = '    rom_padding_ROM_START = __romPos;\n'
    if ld.count(pad) != 1:
        raise SystemExit('configure.py: the linker script has no end padding for a block of src/mods/blocks/ to stand before')
    return ld.replace(pad, ''.join(out) + '    /* src/mods/blocks: end */\n' + pad)


_own = own_files(_ld)
if _n or _n2 or _own != _ld:
    with open('eltail.ld', 'w', encoding='utf-8') as _f:
        _f.write(_own)
# the RAM layout: the definition tools/memory_layout.tsv (docs/MEMORY.md) places its managed regions:
# here each occupant of a region that follows a segment is linked at that segment's RAM end rounded to 16; ninja
# then writes the fragment memory_layout.ld (the regions' names and asserts, last on the link line) and checks every
# region against the link map (build/memory_layout.ok)
import subprocess as _sp
_sp.run([sys.executable, 'tools/memory_layout.py', 'rewrite', 'eltail.ld'], check=True)

# the original ROM's SHA-1; when the ROM differs, tools/bss_order.py check says whether a C unit's .bss left the
# original layout (a header or declaration change: `python3 tools/bss_order.py fix` rewrites the BSS_ORDER_PAD
# values; docs/DECLARATIONS.md). A modified build differs on purpose and fails this step as before. One with files of its
# own cannot be the original, so there is nothing to compare: the step writes the boot checksum, after the same check of
# the original units' .bss, which a header of one's own can move too.
if NON_MATCHING:
    ninja_file.rule('make_z64',
        command = '($OBJCOPY -O binary $in $out) && $PYTHON tools/n64crc.py $out',
        description = 'Making z64 (the non-matching configuration: its boot checksum written)')
elif MOD_UNITS or MOD_BLOCKS:
    ninja_file.rule('make_z64',
        command = '($OBJCOPY -O binary $in $out) && { $PYTHON tools/bss_order.py check > $out.bss_order; s=$$?; '
                  'grep -E "^(FAIL|bss_order)" $out.bss_order; [ $$s = 0 ]; } && $PYTHON tools/n64crc.py $out',
        description = 'Making z64 (a build with files of its own, src/mods/: its boot checksum written)')
else:
    ninja_file.rule('make_z64',
        command = '($OBJCOPY -O binary $in $out) && (sha1sum -c eltail.jp.sha1 || '
                  '{ $PYTHON tools/bss_order.py check | grep -E "^(FAIL|bss_order)"; exit 1; })',
        description = 'Making z64')

ninja_file.rule('make_expected',
    command = '(cp $in $out) && (python3 ./$MAKE_EXPECTED $in)')
    
ninja_file.rule('ia4_build',
                 command = "$PYTHON ./$IMG_CONVERT ia4 $in $out",
                 description = "Converting ia4")
                 
ninja_file.rule('rgba16_convert',
                 command = "($PYTHON ./$IMG_CONVERT rgba16 $in $out)",
                 description = "Converting rgba16") 
                 
ninja_file.rule('i8_convert',
                 command = "($PYTHON ./$IMG_CONVERT i8 $in $out)",
                 description = "Converting i8")

ninja_file.rule('i4_convert',
                 command = "($PYTHON ./$IMG_CONVERT i4 $in $out)",
                 description = "Converting i4")

ninja_file.rule('ci8_convert',
                 command = "($PYTHON ./$IMG_CONVERT ci8 $in $out)",
                 description = "Converting ci8")

ninja_file.rule('ci4_convert',
                 command = "($PYTHON ./$IMG_CONVERT ci4 $in $out)",
                 description = "Converting ci4")

ninja_file.rule('dialogue_build',
                 command = '$PYTHON tools/text_build.py $in $out.s $hdr && $AS $ASFLAGS -o $out $out.s',
                 restat = True,
                 description = 'Encoding dialogue text')

ninja_file.rule('strings_build',
                 command = '$PYTHON tools/text_build.py $in $out',
                 restat = True,
                 description = 'Encoding texts')

ninja_file.rule('npcnames_build',
                 command = '$PYTHON tools/text_build.py $in $out.s && $AS $ASFLAGS -o $out $out.s',
                 description = 'Encoding NPC names')

ninja_file.rule('png_arrays',
                 command = '$PYTHON tools/png_arrays.py $in $out',
                 restat = True,
                 description = 'Converting PNG-backed arrays')

ninja_file.rule('rgba16_build',
                 command = "($LD -r -b binary -o $out $in)",
                 description = "Converting rgba16")   
print (c_files)

# asm-processor turns a unit's statics into local symbols (from its .mdebug) only when it post-processes the unit,
# which by default it does only for a unit with a GLOBAL_ASM block. These units have none, and their statics keep
# their names (the asset catalogue names the display lists among them) with --force. Forcing
# every unit fails: two statics of one name in a unit stop it (src/audio/audio.c's `i`).
KEEP_STATICS = {'src/world/map_tables.c', 'src/world/map.c', 'src/actors/npc_enemy_tables.c', 'src/world/spirits.c', 'src/graphics/effects.c'}

for c_file in c_files:
    keep = {'ASM_PROC_FLAGS': '$ASM_PROC_FLAGS --force'} if c_file in KEEP_STATICS else None
    if os.path.basename(c_file) in optO2_files:
        ninja_file.build("build/" + append_extension(c_file), "O2_cc", c_file, order_only=generated_headers, variables=keep)
    elif os.path.basename(c_file) in optO1_files:
        ninja_file.build("build/" + append_extension(c_file), "O1_cc", c_file, order_only=generated_headers, variables=keep)
    elif os.path.basename(c_file) in optg0_files or c_file.endswith(ASSET_C):
        ninja_file.build("build/" + append_extension(c_file), "O2g0_cc", c_file, order_only=generated_headers, variables=keep)
    else:
        ninja_file.build("build/" + append_extension(c_file), "main_cc", c_file, order_only=generated_headers, variables=keep)
# the samples: a sample table's .incbin "build/X.vadpcm" is the encoding of the PCM file X.wav
# (assets/audio/samples/... as extracted, or a developer's own outside assets/, docs/AUDIO.md), which
# tools/vadpcm.py makes with the codebook and loop of the wavetables that play the sample, in the bank file the
# table names (its "vadpcm-bank:" line). The table's object needs every encoding before it assembles: its depfile
# lists them only after the first assembly. tools/vadpcm.py build makes the codec (./configure runs it first).
SAMPLE_INCBIN = _png_re.compile(r'^(\w+):[^\n]*\n\.incbin "build/([^"]+)\.vadpcm"', _png_re.M)
VADPCM_TOOL = 'tools/vadpcm/bin/vadpcm_tool'
VADPCM_SOURCES = ['tools/vadpcm.py', 'tools/vadpcm/upstream.tsv', 'tools/vadpcm/vadpcm_tool.c', 'tools/vadpcm/glue.h',
                  'tools/vadpcm/util.h', 'tools/vadpcm/codec/codec.h', 'tools/vadpcm/codec/vadpcm.c',
                  'tools/vadpcm/codec/vadpcm.h', 'tools/vadpcm/codec/vadpcm_tabledesign.c']
ninja_file.rule('vadpcm_tool', command='$PYTHON tools/vadpcm.py build', restat=True,
                description='Building the VADPCM codec')
ninja_file.rule('vadpcm_encode', command='$PYTHON tools/vadpcm.py encode --bank $bank --sample $sample $in $out',
                description='Encoding a sample')
sample_encodings = {}
if any(f.endswith('.samplebank.s') for f in s_files):
    ninja_file.build(VADPCM_TOOL, 'vadpcm_tool', implicit=VADPCM_SOURCES)
for s_file in s_files:
    if not s_file.endswith('.samplebank.s'):
        continue
    with open(s_file, encoding='utf-8') as fh:
        text = fh.read()
    bank = _png_re.search(r'vadpcm-bank: (\S+)', text)
    if bank is None:
        sys.exit('configure.py: %s names no bank file (its "vadpcm-bank:" line)' % s_file)
    outs = []
    for label, stem in SAMPLE_INCBIN.findall(text):
        out = 'build/' + stem + '.vadpcm'
        ninja_file.build(out, 'vadpcm_encode', stem + '.wav', implicit=[VADPCM_TOOL, 'tools/vadpcm.py', bank.group(1)],
                         variables={'bank': bank.group(1), 'sample': label})
        outs.append(out)
    if not outs:
        sys.exit('configure.py: %s holds no sample' % s_file)
    sample_encodings[s_file] = outs
for s_file in s_files:
    if "asm/nonmatchings" in s_file:
        continue
    ninja_file.build("build/" + append_extension(s_file), "s_file", s_file, implicit=sample_encodings.get(s_file))
for f, h in zip(dialogue_files, dialogue_headers):
    ninja_file.build("build/" + append_extension(f), "dialogue_build", f,
                     implicit=['text/encoding.json', 'tools/text_codec.py', 'tools/text_build.py',
                               'src/interface/interface_types.h'],      # MESSAGE_TEXT_SIZE: text_build.py checks it
                     implicit_outputs=[h], variables={'hdr': h})
for f, h in zip(strings_files, strings_headers):
    ninja_file.build(h, "strings_build", f,
                     implicit=['text/encoding.json', 'tools/text_codec.py', 'tools/text_build.py',
                               'src/interface/interface_types.h'])     # the copies' limits (COPY_LIMITS) it checks
for f, h, pngs in zip(png_sources, png_headers, png_inputs):
    ninja_file.build(h, "png_arrays", f, implicit=pngs + ['tools/png_arrays.py', 'tools/image_converter.py'])
for f in npcnames_files:
    ninja_file.build("build/" + append_extension(f), "npcnames_build", f,
                     implicit=['text/encoding.json', 'tools/text_codec.py', 'tools/text_build.py',
                               'src/interface/interface_types.h'])     # SPEAKER_NAME_SIZE: text_build.py checks it
for bin_file in bin_files:
    ninja_file.build("build/" + append_extension(bin_file), "bin_file", bin_file)
    
for rgba16_file in rgba16_files:
    ninja_file.build("build/" + append_extension(rgba16_file, '.j'), "rgba16_convert", rgba16_file)
    
for i8_file in i8_files:
    ninja_file.build("build/" + append_extension(i8_file, '.j'), "i8_convert", i8_file)

for i4_file in i4_files:
    ninja_file.build("build/" + append_extension(i4_file, '.j'), "i4_convert", i4_file)

# IA4 textures (Brian's model): converted and linked as the other images are
for ia4_file in ia4_files:
    ninja_file.build("build/" + append_extension(ia4_file, '.j'), "ia4_build", ia4_file)

for ci8_file in ci8_files:
    ninja_file.build("build/" + append_extension(ci8_file, '.j'), "ci8_convert", ci8_file)

for ci4_file in ci4_files:
    ninja_file.build("build/" + append_extension(ci4_file, '.j'), "ci4_convert", ci4_file)

 #j files are png images converted using image_converter.py
for j_file in j_files:
    ninja_file.build("build/" + os.path.splitext(j_file)[0] + ".png.o", "rgba16_build", "build/" + os.path.splitext(j_file)[0] + ".png.j")
       
# the linker script and the symbol lists are inputs of the link too: an edit to one relinks
storage_inputs = ["tools/check_storage.py", "tools/c_layout.py", "eltail.jp.yaml"] + c_files
# a module's header stands beside its C file in src/; what no one module owns is in include/
for top in ("include", "src"):
    for root, dirs, files in os.walk(top):
        storage_inputs += [os.path.join(root, f) for f in sorted(files) if f.endswith(".h")]
for f in sorted(os.listdir("asm/data")):
    if f.endswith(".bss.s"):
        storage_inputs.append(os.path.join("asm/data", f))
ninja_file.build("build/check_storage.ok", "check_storage", [], implicit=storage_inputs)
save_format_inputs = ["tools/save_format.py", "tools/c_layout.py", "tools/save_format.json",
                      "src/interface/save_format.h", "src/actors/actor_types.h", "src/interface/interface_types.h",
                      "undefined_syms.jp.txt"] + c_files
# (the note's name and extension templates are src/system/controller.c's .data, among c_files)
ninja_file.build("build/check_save_format.ok", "check_save_format", [], implicit=save_format_inputs)
ninja_file.rule("memory_layout_ld", command="$PYTHON tools/memory_layout.py ld $out",
                description="Writing the RAM layout's link fragment")
ninja_file.build("memory_layout.ld", "memory_layout_ld", [],
                 implicit=["tools/memory_layout.tsv", "tools/memory_layout.py", "eltail.jp.yaml", "eltail.ld"])
ninja_file.rule("memory_layout_check", command="$PYTHON tools/memory_layout.py check build/eltail.jp.map $out",
                description="Checking the RAM layout")
ninja_file.build("build/eltail.jp.elf", "make_elf ", o_files,
                 implicit=["eltail.ld", "undefined_syms_auto.txt", "undefined_funcs_auto.txt", "undefined_syms.jp.txt",
                           "memory_layout.ld",
                           "build/check_storage.ok", "build/check_save_format.ok"])
ninja_file.build("build/memory_layout.ok", "memory_layout_check", "build/eltail.jp.elf",
                 implicit=["tools/memory_layout.tsv", "tools/memory_layout.py"])
# the signs against their strings and the room table (tools/check_signs.py): before the ROM is written
ninja_file.rule("check_signs", command="$PYTHON tools/check_signs.py build/eltail.jp.elf $out",
                description="Checking the signs")
ninja_file.build("build/check_signs.ok", "check_signs", "build/eltail.jp.elf",
                 implicit=["tools/check_signs.py", "tools/text_codec.py", "tools/c_layout.py", "tools/asset_catalogue.py",
                           "text/encoding.json", "src/world/world_types.h"])
# the pictures against what loads them (tools/check_images.py): before the ROM is written too
ninja_file.rule("check_images", command="$PYTHON tools/check_images.py build/eltail.jp.elf $out",
                description="Checking the pictures against what draws them")
ninja_file.build("build/check_images.ok", "check_images", "build/eltail.jp.elf",
                 implicit=["tools/check_images.py", "tools/asset_catalogue.py", "tools/record_catalogue.py", "tools/asset_files.py",
                           "tools/c_layout.py", "tools/asset_ids.tsv", "tools/asset_constraints.tsv", "tools/record_ids.tsv",
                           "eltail.jp.yaml", "symbol_addrs.txt", "undefined_syms.jp.txt", "build/memory_layout.ok"])
ninja_file.build("build/eltail.jp.z64", "make_z64 ", "build/eltail.jp.elf",
                 implicit=["build/memory_layout.ok", "build/check_signs.ok", "build/check_images.ok"])
if not (NON_MATCHING or MOD_UNITS or MOD_BLOCKS):
    ninja_file.build("build/eltail.jp.ok", "make_expected ", "build/eltail.jp.z64")
# plain `ninja` builds the ROM, checks it against eltail.jp.sha1 and keeps the matching build in expected/
# (tools/make_expected.py); the objdiff targets added below are built only when asked for. In the
# non-matching configuration plain `ninja` builds its ROM, which is not the original and is not checked
ninja_file.default("build/eltail.jp.z64" if NON_MATCHING or MOD_UNITS or MOD_BLOCKS else "build/eltail.jp.ok")


print ("build.ninja generated")
ninja_file.close()

# the asset catalogue (docs/CATALOGUE.md, tools/asset_catalogue.py): a ninja file of its own that includes build.ninja,
# so plain `ninja` and the ROM's SHA-1 step are as they were. `ninja -f catalogue.ninja build/eltail.jp.catalogue.json`
# links the ELF if it must (through the RAM layout's check, build/memory_layout.ok, which follows the link and its map),
# then writes the catalogue and runs its checks, on the original build or a modified one.
# The target is named because the include brings build.ninja's defaults too: where a default is the ROM's check,
# its SHA-1 step would run and stop a modified build.
# The records (tools/record_catalogue.py): their layouts come from the project's headers, and the
# compiler checks them first: check-src writes a C unit of switch statements whose two case labels are equal (an
# error) where a size, an offset or a table's length differs from that reading, compiled as the game's units are.
# check-src finds the types it checks through the yaml and symbol_addrs.txt too (the root tables, main's arrays
# declared without a length), so both are its inputs.
_catalogue_headers = sorted(os.path.join(r, f).replace(os.sep, '/') for top in ('include', 'src') for r, _, fs in os.walk(top) for f in fs
                            if f.endswith('.h') and not r.replace(os.sep, '/').startswith('include/2.0I'))
_catalogue_tools = ('tools/record_catalogue.py tools/record_ids.tsv tools/c_layout.py tools/check_decls.py '
                    'tools/memory_layout.py tools/memory_layout.tsv')
with open('catalogue.ninja', 'w', encoding='utf-8') as _f:
    _f.write('# generated by configure.py: the asset catalogue (docs/CATALOGUE.md)\n'
             'include build.ninja\n\n'
             'rule catalogue_check_src\n'
             '  command = $PYTHON tools/record_catalogue.py check-src $out\n'
             '  description = Writing the compiler check of the records\' layouts\n\n'
             'build build/catalogue_layouts.c: catalogue_check_src | ' + _catalogue_tools + ' eltail.jp.yaml '
             'symbol_addrs.txt ' + ' '.join(_catalogue_headers) + '\n'
             'build build/catalogue_layouts.o: O2g0_cc build/catalogue_layouts.c\n\n'
             'rule asset_catalogue\n'
             '  command = $PYTHON tools/asset_catalogue.py build $out; a=$$?; $PYTHON tools/asset_index.py build $out && exit $$a\n'
             '  description = Writing the asset catalogue\n\n'
             'build build/eltail.jp.catalogue.json: asset_catalogue build/eltail.jp.elf | tools/asset_catalogue.py '
             'tools/asset_ids.tsv tools/asset_constraints.tsv tools/asset_undrawn.tsv eltail.jp.yaml symbol_addrs.txt '
             'undefined_syms.jp.txt build/memory_layout.ok build/catalogue_layouts.o ' + _catalogue_tools + ' '
             'tools/asset_index.py tools/asset_files.py tools/entity_ids.tsv tools/world.py tools/world_names.tsv tools/ids.py '
             + ' '.join(_catalogue_headers) + '\n\n'
             'default build/eltail.jp.catalogue.json\n')

# objdiff support (tools/objdiff_gen.py): objdiff.json and optional per-unit targets
import subprocess, sys
subprocess.run([sys.executable, "tools/objdiff_gen.py"], check=True)
