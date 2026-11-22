"""textrecords.py: splat's `textrecords` segment type, a run of data records whose byte arrays are texts.

The anim type's writer (tools/splat_ext/anim.py) with TEXT set: every u8 array record is a text in the dialogue's
encoding (text/encoding.json: the glyph table DrawString draws), written to assets/<dir>/<name>.strings.txt and
given to its array as NAME_TEXT, which tools/text_build.py defines at build time from that file
(build/include/strings/<name>.h). A text may change length: the arrays after it move, and every pointer to one
follows. The other records are typed as the records type types them: the project's C types, a pointer as the name
of the record it leads to. yaml: [start, textrecords, name, header, ...]: the headers that define the records' types
and declare them (the file includes them, then its strings header).
The first: main's save and title pages' texts, their tables and the save places' names (RAM 0x8006C0C0-0x8006CC80);
the second: the cutscene bank's item tail, the Wings' destinations, the item records, names and descriptions, the item
lights (RAM 0x803AAA40-0x803AB390).
"""
import importlib.util
from pathlib import Path


def _anim():
    """anim.py beside this file, loaded by its path (as it loads tools/c_layout.py)"""
    path = Path(__file__).resolve().parent / "anim.py"
    spec = importlib.util.spec_from_file_location("eltale_splat_ext_anim", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anim = _anim()


class N64SegTextrecords(anim.N64SegAnim):
    SUFFIX = "textrecords"
    WHAT = "data records and their texts"
    WRITER = "tools/splat_ext/textrecords.py (the anim type's writer)"
    TYPES_HEADER = "the project's headers"
    TEXT = True

    @property
    def TYPES(self):
        return ", ".join(getattr(self, "types_seen", [])) or "none"

    @property
    def EXTRA_INCLUDES(self):
        heads = [a for a in (self.args or []) if isinstance(a, str)]
        return "\n".join([f'#include "{h}"' for h in heads] + [f'#include "strings/{self.name}.h"'])
