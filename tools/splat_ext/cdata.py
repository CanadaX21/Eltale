"""cdata.py: splat's `cdata` segment type: where a C file's own data resumes after a records unit it
includes in the middle of its .data.

`[START, cdata, NAME]`: the bytes from START to the next subsegment are src/NAME.c's own definitions. The C file's
`.data` subsegment (at the start of its data, earlier in the yaml) links the whole of its .data, the records it
includes with it; so this one links nothing and writes nothing. It ends the included records unit before it (a
subsegment's range runs to the next one's start) and is scanned as splat scans a C file's .data.

A records unit a C file includes (`include_in`, tools/splat_ext/anim.py) may so stand anywhere in the file's data, as
the original's art does in map_tables.c's and spirits.c's: IDO starts and pads every unit's sections on 16 bytes, and the
art lies on 4- and 8-byte boundaries between the file's own definitions, so it can only be that file's data
(docs/ASSETS.md).
"""
from segtypes.common.data import CommonSegData


class N64SegCdata(CommonSegData):
    def get_linker_entries(self):
        return []

    def should_split(self) -> bool:
        return False

    def split(self, rom_bytes: bytes):
        return
