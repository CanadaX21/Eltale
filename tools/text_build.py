"""text_build.py IN.dialogue.txt OUT.s OUT.h | IN.npcnames.txt OUT.s | IN.strings.txt OUT.h:
encode one part of the dialogue bank, one NPC file's name pool,
or one textrecords file's texts, at build time.

Reads the part's source text (assets/<dir>/<part>.dialogue.txt, which tools/splat_ext/dialogue.py writes from the
ROM) and the definition (text/encoding.json, through tools/text_codec.py), and writes:
  - OUT.s: the part's bytes in .data, the strings in file order, each on the bank's alignment with 0xFF fill, the part
    padded with 0xFF; a global label at the part's start (the definition's "label": the sign base is defined from it);
  - OUT.h: each string's name defined as its offset from the part's start (what the NPC and sign records hold), and
    the part's size. The header is rewritten only when it changes, so the files that include it recompile only then.
It stops on what the game's code could not read: a string longer than the code reads (the part's limit; 0x20 for a
string marked `name`), an offset past 0xFFFF (the records hold u16), an empty string (it would read as fill), and a
part whose first string is not the one the definition fixes there (`first`, where a part has one). A limit the
definition ties to a C constant (`limit symbol`, `name limit symbol`: MESSAGE_TEXT_SIZE, SPEAKER_NAME_SIZE) must
equal that constant's #define in include/, or the build stops.
A name pool (assets/<file>/names.npcnames.txt, tools/splat_ext/npcnames.py; the definition's `npc_names` bank):
OUT.s defines each string's NAME, a global label, at its bytes: the strings in file order, each on the pool's 4-byte
step with zero fill, the pool padded to 16 with zeros (the original's layout). It stops on a name longer than the
code reads (0x20: StartNPCText copies that many into gSpeakerName; the bank's `limit symbol`, SPEAKER_NAME_SIZE,
must agree), an empty one, or a NAME that is no C identifier.
A textrecords type's texts (assets/<dir>/<name>.strings.txt, tools/splat_ext/textrecords.py; the definition's
`interface` bank), IN.strings.txt OUT.h: OUT.h defines each NAME_TEXT as its text's bytes, the end mark included, the
initializer of the array NAME the type's C file defines (the compiler lays the arrays out). It stops on a text that
does not encode, a NAME that is no C identifier, or a text longer than a fixed-length copy the code makes of it
(COPY_LIMITS: the ending's texts and names); the header is rewritten only when it changes.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import text_codec                                       # noqa: E402

# the fixed-length copies a textrecords file's texts go through, by the file's stem: (a pattern on the
# text's NAME, the C constant the copy's length is). CopyEndingSpeakerName copies MESSAGE_TEXT_SIZE bytes of an ending
# page's text and SPEAKER_NAME_SIZE of its speaker's name, whatever their length: a longer one would lose its end.
# StartBossScene and OnBossDefeated copy a boss scene's name (SPEAKER_NAME_SIZE) and text (MESSAGE_TEXT_SIZE) the
# same way: gBossSceneName0-7, gBossSceneText0-7 and gLastBossDefeatText.
COPY_LIMITS = {'ending': ((r'Text$', 'MESSAGE_TEXT_SIZE'), (r'Name$', 'SPEAKER_NAME_SIZE')),
               'boss_texts': ((r'Text\d*$', 'MESSAGE_TEXT_SIZE'), (r'Name\d*$', 'SPEAKER_NAME_SIZE'))}


def c_define(root, name):
    """the value of `#define NAME value` in the project's headers (include/, src/), or None"""
    pat = re.compile(r'^[ \t]*#[ \t]*define[ \t]+%s[ \t]+(0x[0-9A-Fa-f]+|[0-9]+)\b' % re.escape(name), re.M)
    for dp, dn, fn in [w for top in ('include', 'src') for w in os.walk(os.path.join(root, top))]:
        for f in sorted(fn):
            if f.endswith('.h'):
                m = pat.search(open(os.path.join(dp, f), encoding='utf-8', errors='replace').read())
                if m:
                    return int(m.group(1), 0)
    return None


def same_as_c(root, what, d, key, value):
    """stop when the definition gives `key` a symbol (`key symbol`, a #define in include/) of another value"""
    sym = d.get(key + ' symbol')
    if sym:
        want = c_define(root, sym)
        if want != value:
            sys.exit('text_build: text/encoding.json gives %s the %s 0x%X; the C code\'s %s is %s: '
                     'change both together' % (what, key, value, sym,
                                              'not defined in include/' if want is None else '0x%X' % want))


def main(src, out_s, out_h):
    root = os.path.dirname(HERE)
    enc = text_codec.Encoding(os.path.join(root, 'text', 'encoding.json'))
    bank = enc.data['banks']['dialogue']
    stem = os.path.basename(src)[:-len('.dialogue.txt')]
    part = next((p for p in bank['parts'] if p['name'] == stem), None)
    if part is None:
        sys.exit('text_build: %s: no part %r in text/encoding.json' % (src, stem))
    limit, name_limit = int(part['limit'], 0), int(part.get('name limit', part['limit']), 0)
    same_as_c(root, 'part %s' % stem, part, 'limit', limit)        # the C constant the code sizes the text with
    same_as_c(root, 'part %s' % stem, part, 'name limit', name_limit)  # and a name (gSpeakerName's size)
    names, strings = [], []
    try:
        entries = text_codec.read_source(src)
    except text_codec.TextError as ex:
        sys.exit('text_build: %s' % ex)
    for name, marks, body in entries:
        try:
            b = enc.encode(body)
        except text_codec.TextError as ex:
            sys.exit('text_build: %s: @%s: %s' % (src, name, ex))
        if len(b) < 2:
            sys.exit('text_build: %s: @%s is empty (a lone 0xFF would read as fill)' % (src, name))
        cap = name_limit if 'name' in marks else limit
        if len(b) > cap:
            sys.exit('text_build: %s: @%s is 0x%X bytes; the code reads at most 0x%X' % (src, name, len(b), cap))
        names.append(name)
        strings.append(b)
    if part.get('first') and (not names or names[0] != part['first']):
        sys.exit('text_build: %s: the first string must stay @%s: %s' % (src, part['first'], part.get('first why', '')))
    data, offsets = enc.layout(strings, bank['align'], bank['part pad'])
    for name, off in zip(names, offsets):
        if off > 0xFFFF:
            sys.exit('text_build: %s: @%s starts at 0x%X, past what a u16 offset holds' % (src, name, off))
    label = part['label']
    s = ['# generated by tools/text_build.py from %s: do not edit' % src,
         '.section .data', '.globl %s' % label, '%s:' % label]
    for k in range(0, len(data), 16):
        s.append('.byte ' + ', '.join('0x%02X' % x for x in data[k:k + 16]))
    with open(out_s, 'w', newline='\n') as f:
        f.write('\n'.join(s) + '\n')
    guard = 'DIALOGUE_%s_H' % stem.upper()
    h = ['/* generated by tools/text_build.py from %s: do not edit. Each string\'s offset from the part\'s start. */' % src,
         '#ifndef %s' % guard, '#define %s' % guard]
    h += ['#define %s 0x%04X' % (n, o) for n, o in zip(names, offsets)]
    h += ['#define %s_SIZE 0x%X' % (part['prefix'], len(data)), '#endif', '']
    text = '\n'.join(h)
    old = open(out_h).read() if os.path.isfile(out_h) else None
    if old != text:
        os.makedirs(os.path.dirname(out_h) or '.', exist_ok=True)
        with open(out_h, 'w', newline='\n') as f:
            f.write(text)


def names(src, out_s):
    root = os.path.dirname(HERE)
    enc = text_codec.Encoding(os.path.join(root, 'text', 'encoding.json'))
    bank = enc.data['banks']['npc_names']
    step, pad, limit = int(bank['align']), int(bank['pool pad']), int(bank['limit'], 0)
    same_as_c(root, 'the NPC name pools', bank, 'limit', limit)    # gSpeakerName's size, SPEAKER_NAME_SIZE
    try:
        entries = text_codec.read_source(src)
    except text_codec.TextError as ex:
        sys.exit('text_build: %s' % ex)
    s = ['# generated by tools/text_build.py from %s: do not edit' % src, '.section .data']
    pos = 0
    for name, marks, body in entries:
        if not re.match(r'^[A-Za-z_]\w*$', name):
            sys.exit('text_build: %s: @%s is no C identifier' % (src, name))
        try:
            b = enc.encode(body)
        except text_codec.TextError as ex:
            sys.exit('text_build: %s: @%s: %s' % (src, name, ex))
        if len(b) < 2:
            sys.exit('text_build: %s: @%s is empty' % (src, name))
        if len(b) > limit:
            sys.exit('text_build: %s: @%s is 0x%X bytes; the code reads at most 0x%X' % (src, name, len(b), limit))
        if pos % step:
            s.append('.byte ' + ', '.join(['0x00'] * (step - pos % step)))
            pos += step - pos % step
        s += ['.globl %s' % name, '%s:' % name]
        for k in range(0, len(b), 16):
            s.append('.byte ' + ', '.join('0x%02X' % x for x in b[k:k + 16]))
        pos += len(b)
    if pos % pad:
        s.append('.byte ' + ', '.join(['0x00'] * (pad - pos % pad)))
    with open(out_s, 'w', newline='\n') as f:
        f.write('\n'.join(s) + '\n')


def strings(src, out_h):
    root = os.path.dirname(HERE)
    enc = text_codec.Encoding(os.path.join(root, 'text', 'encoding.json'))
    try:
        entries = text_codec.read_source(src)
    except text_codec.TextError as ex:
        sys.exit('text_build: %s' % ex)
    stem = os.path.basename(src)[:-len('.strings.txt')]
    guard = 'STRINGS_%s_H' % re.sub(r'\W', '_', stem).upper()
    h = ['/* generated by tools/text_build.py from %s: do not edit. Each text\'s bytes in the dialogue\'s' % src,
         ' * encoding, its end mark included: the initializer of the array of its name (NAME_TEXT). */',
         '#ifndef %s' % guard, '#define %s' % guard]
    for name, marks, body in entries:
        if not re.match(r'^[A-Za-z_]\w*$', name):
            sys.exit('text_build: %s: @%s is no C identifier' % (src, name))
        try:
            b = enc.encode(body)
        except text_codec.TextError as ex:
            sys.exit('text_build: %s: @%s: %s' % (src, name, ex))
        for pat, sym in COPY_LIMITS.get(stem, ()):
            if re.search(pat, name):
                cap = c_define(root, sym)
                if cap is None:
                    sys.exit('text_build: %s: @%s: no #define %s in include/' % (src, name, sym))
                if len(b) > cap:
                    sys.exit('text_build: %s: @%s is 0x%X bytes with its end mark; the code copies 0x%X of it (%s) '
                             'and would lose its end: shorten it' % (src, name, len(b), cap, sym))
        rows = [', '.join('0x%02X' % x for x in b[k:k + 16]) for k in range(0, len(b), 16)]
        h.append('#define %s_TEXT { \\' % name)
        h += ['    %s, \\' % r for r in rows[:-1]] + ['    %s }' % rows[-1]]
    h += ['#endif', '']
    text = '\n'.join(h)
    old = open(out_h).read() if os.path.isfile(out_h) else None
    if old != text:
        os.makedirs(os.path.dirname(out_h) or '.', exist_ok=True)
        with open(out_h, 'w', newline='\n') as f:
            f.write(text)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1].endswith('.npcnames.txt'):
        names(*sys.argv[1:])
    elif len(sys.argv) == 3 and sys.argv[1].endswith('.strings.txt'):
        strings(*sys.argv[1:])
    elif len(sys.argv) != 4:
        sys.exit(__doc__)
    else:
        main(*sys.argv[1:])
