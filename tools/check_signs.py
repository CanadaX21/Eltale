"""check_signs.py ELF OUT.ok: the signs' records against the strings they name and the room table they fill, checked in
the linked ELF, before the ROM is written (build/check_signs.ok; docs/MAPS.md, "Rows in main's map tables").

LoadSignText copies a sign's name (0x20 bytes) into gSpeakerName and its text (0x200 bytes) into gTextBuffer from the
dialogue bank's sign part, at the offsets the sign's record holds; LoadRoomSigns writes one gRoomSigns slot for each
sign of the room, with no bound. This check stops the build where a sign would be read wrongly:
  - a name whose end (its 0xFF, as tools/text_codec.py finds it) is not within the bytes the code copies (the part's
    "name limit" in text/encoding.json), or a text past its "limit". tools/text_build.py already stops a string marked
    `name` that is longer than the name limit, or any string longer than the limit; this check also covers a string
    that a sign uses as its name without the mark, and a record's offset that is no string's start;
  - a room (map and submap) with more signs than gRoomSigns has slots (its size over SignSlot's).
A copy that runs past the sign part's end reads the bytes after it, harmlessly, while the string ends inside its
window: five of the original's texts do. The original passes.
Python 3 standard library and the project's tools (c_layout, text_codec, asset_catalogue's ELF reader)."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import asset_catalogue                                  # noqa: E402  (its ELF reader)
import c_layout                                         # noqa: E402
import text_codec                                       # noqa: E402

ROOT = os.path.dirname(HERE)
HEADERS = ('src/world/world_types.h',)          # SignObject, SignSlot


def main(elf_path, out):
    enc = text_codec.Encoding(os.path.join(ROOT, 'text', 'encoding.json'))
    part = next(p for p in enc.data['banks']['dialogue']['parts'] if p['name'] == 'signs')
    name_cap, text_cap = int(part['name limit'], 0), int(part['limit'], 0)
    lay = c_layout.Layouts([open(os.path.join(ROOT, h), encoding='utf-8').read() for h in HEADERS])
    rec, slot = lay.get('SignObject'), lay.get('SignSlot')
    f_map, f_sub = rec.member('map').offset, rec.member('submap').offset
    f_name, f_text = rec.member('name').offset, rec.member('text').offset
    elf = asset_catalogue.Elf(elf_path)
    syms = {s[0]: s for s in elf.symbols() if s[0] in ('gSigns', 'gRoomSigns', part['label'])}
    for want in ('gSigns', 'gRoomSigns', part['label']):
        if want not in syms:
            sys.exit('check_signs: %s has no symbol %s' % (elf_path, want))
    _, sv, ssize, _, _, sndx = syms['gSigns']
    if ssize == 0 or ssize % rec.size:
        sys.exit('check_signs: gSigns is 0x%X bytes, not a whole number of SignObject (0x%X)' % (ssize, rec.size))
    signs = elf.read(sndx, sv, ssize)
    slots = syms['gRoomSigns'][2] // slot.size
    _, pv, _, _, _, pndx = syms[part['label']]
    sec = elf.sections[pndx]
    bank = elf.section_data(pndx)[pv - sec['addr']:]          # the sign part: the last part of its section
    align = int(enc.data['banks']['dialogue']['align'])
    problems, rooms, longest = [], collections.Counter(), {'name': 0, 'text': 0}
    past = 0
    for i in range(ssize // rec.size):
        r = signs[i * rec.size:(i + 1) * rec.size]
        m = int.from_bytes(r[f_map:f_map + 4], 'big', signed=True)
        sub = int.from_bytes(r[f_sub:f_sub + 4], 'big', signed=True)
        rooms[(m, sub)] += 1
        for what, off, cap in (('name', int.from_bytes(r[f_name:f_name + 2], 'big'), name_cap),
                               ('text', int.from_bytes(r[f_text:f_text + 2], 'big'), text_cap)):
            if off >= len(bank) or off % align or (off and bank[off - 1] != 0xFF):
                # the builder starts every string on the bank's alignment after the 0xFF that ends the one before
                # (text_build.py); an offset elsewhere reads from inside a string, or from an odd address the PI DMA
                # cannot start at
                problems.append('gSigns[%d] (map %d, submap %d): its %s offset 0x%X is no string\'s start in the sign '
                                'part' % (i, m, sub, what, off))
                continue
            try:
                _, end = enc.decode(bank, off)
            except ValueError:
                problems.append('gSigns[%d] (map %d, submap %d): its %s at +0x%X has no end in the sign part' % (i, m, sub, what, off))
                continue
            n = end - off
            longest[what] = max(longest[what], n)
            if n > cap:
                problems.append('gSigns[%d] (map %d, submap %d): its %s at +0x%X is 0x%X bytes with its end; '
                                'LoadSignText copies 0x%X' % (i, m, sub, what, off, n, cap))
            if what == 'text' and off + cap > len(bank):
                past += 1
    for (m, sub), n in sorted(rooms.items()):
        if n > slots:
            problems.append('map %d, submap %d has %d signs; LoadRoomSigns fills gRoomSigns, %d slots, with no bound' % (m, sub, n, slots))
    if problems:
        for p in problems:
            print('check_signs: ' + p)
        sys.exit('check_signs: %d problem(s); docs/MAPS.md, "Rows in main\'s map tables"' % len(problems))
    with open(out, 'w', newline='\n') as f:
        f.write('%d signs; the longest name 0x%X of 0x%X bytes, text 0x%X of 0x%X; the fullest room %d of %d slots; '
                '%d texts read past the sign part\'s end (harmless: each ends inside its window)\n' % (
                    ssize // rec.size, longest['name'], name_cap, longest['text'], text_cap, max(rooms.values()), slots, past))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
