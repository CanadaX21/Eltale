"""elf32.py: the observation kit's reader of the build's symbols and section bytes from its ELF (32-bit,
big-endian MIPS), with no dependency.

Every symbol is keyed by its section, because the overlays share their link addresses: `.title_overlay`,
`.intro_overlay` and `.credits_overlay` all start at 0x8020C0D0, so a bare address or a name alone can be ambiguous.
`Elf.addr(name)` refuses a name that resolves to more than one place unless the section is given. Symbols the link
script defines (`gAudioHeapMemory`, for example) are absolute: section 'ABS'."""
import bisect
import struct

SHN_ABS = 0xFFF1
STT_NAMES = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE'}


class Ambiguous(LookupError):
    pass


class Elf:
    def __init__(self, path):
        d = open(path, 'rb').read()
        if d[:4] != b'\x7fELF' or d[4] != 1 or d[5] != 2:
            raise ValueError('%s: not a 32-bit big-endian ELF' % path)
        self.data = d
        (_, _, _, self.entry, _, shoff, _, _, _, _, shentsize, shnum, shstrndx) = struct.unpack(
            '>HHIIIIIHHHHHH', d[16:52])
        raw = [struct.unpack('>IIIIIIIIII', d[shoff + i * shentsize:shoff + i * shentsize + 40]) for i in range(shnum)]
        names = raw[shstrndx]
        strs = d[names[4]:names[4] + names[5]]
        self.sections = []
        for (name, typ, flags, addr, off, size, link, info, align, entsize) in raw:
            self.sections.append(dict(name=_cstr(strs, name), type=typ, flags=flags, addr=addr, off=off, size=size,
                                      link=link))
        self.by_name = {s['name']: s for s in self.sections if s['name']}
        symtab = next(s for s in self.sections if s['type'] == 2)
        strtab = self.sections[symtab['link']]
        sstr = d[strtab['off']:strtab['off'] + strtab['size']]
        self.symbols = []
        for o in range(symtab['off'] + 16, symtab['off'] + symtab['size'], 16):
            name, value, size, info, _, shndx = struct.unpack('>IIIBBH', d[o:o + 16])
            typ = STT_NAMES.get(info & 0xF, str(info & 0xF))
            if typ in ('SECTION', 'FILE'):
                continue
            if shndx == SHN_ABS:
                sec = 'ABS'
            elif 0 < shndx < len(self.sections):
                sec = self.sections[shndx]['name']
            else:
                sec = 'UND'
            self.symbols.append(dict(name=_cstr(sstr, name), value=value, size=size, type=typ,
                                     bind='GLOBAL' if info >> 4 == 1 else ('WEAK' if info >> 4 == 2 else 'LOCAL'),
                                     section=sec))

    def lookup(self, name, section=None):
        """Every definition of `name` (in `section` if given), globals first."""
        if not hasattr(self, '_by_name'):
            self._by_name = {}
            for s in self.symbols:
                self._by_name.setdefault(s['name'], []).append(s)
        c = [s for s in self._by_name.get(name, ()) if s['section'] != 'UND' and (section is None or s['section'] == section)]
        g = [s for s in c if s['bind'] != 'LOCAL']
        return g or c

    def sym(self, name, section=None):
        c = self.lookup(name, section)
        places = {(s['section'], s['value']) for s in c}
        if not c:
            raise KeyError('%s: not in the ELF%s' % (name, ' section ' + section if section else ''))
        if len(places) > 1:
            raise Ambiguous('%s: %s; give the section' % (name, sorted(places)))
        return c[0]

    def addr(self, name, section=None):
        return self.sym(name, section)['value']

    def section_at(self, addr):
        """The allocated sections whose link addresses hold `addr` (more than one in the overlays' region)."""
        return [s for s in self.sections if s['flags'] & 2 and s['addr'] <= addr < s['addr'] + s['size']]

    def bytes_at(self, addr, n, section=None):
        """The ELF's own bytes for [addr, addr + n) from a PROGBITS section (by name where sections share
        addresses). Used to check that RAM holds what the build put there."""
        cands = [s for s in self.section_at(addr) if s['type'] == 1 and (section is None or s['name'] == section)]
        if len(cands) != 1:
            raise Ambiguous('0x%08X: %s' % (addr, [s['name'] for s in cands] or 'no PROGBITS section'))
        s = cands[0]
        if addr + n > s['addr'] + s['size']:
            raise ValueError('0x%08X+%d runs past %s' % (addr, n, s['name']))
        o = s['off'] + addr - s['addr']
        return self.data[o:o + n]

    def label(self, addr):
        """A name for `addr` from the build: the nearest symbol at or below it in the one section that holds it, or
        among the absolute symbols when no section does. In the overlays' shared region the label names the
        candidate sections instead of guessing."""
        secs = self.section_at(addr)
        if len(secs) > 1:
            return 'shared region (%s)' % ', '.join(s['name'] for s in secs)
        want = secs[0]['name'] if secs else 'ABS'
        if not hasattr(self, '_by_section'):
            # each section's symbols in the order a label prefers them: the nearest; at one address a variable or
            # function before a marker (a file's start), a global first
            self._by_section = {}
            for s in self.symbols:
                if s['type'] in ('OBJECT', 'FUNC', 'NOTYPE') and not s['name'].startswith(('.L', '$')):
                    self._by_section.setdefault(s['section'], []).append(
                        ((s['value'], s['type'] in ('OBJECT', 'FUNC'), s['bind'] != 'LOCAL'), s))
            for v in self._by_section.values():
                v.sort(key=lambda e: e[0])
            self._keys = {k: [e[0] for e in v] for k, v in self._by_section.items()}
        cands = self._by_section.get(want, [])
        keys = self._keys.get(want, [])
        i = bisect.bisect_right(keys, (addr, True, True))
        best = cands[bisect.bisect_left(keys, keys[i - 1])][1] if i else None   # the first of equals, as listed
        if best is None:
            return want
        off = addr - best['value']
        return '%s%s (%s)' % (best['name'], '+0x%X' % off if off else '', want)


def _cstr(tab, off):
    end = tab.index(b'\0', off)
    return tab[off:end].decode('ascii', 'replace')
