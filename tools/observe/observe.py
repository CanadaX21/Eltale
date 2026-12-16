#!/usr/bin/env python3
"""observe.py: the observation kit's runner (docs/OBSERVING.md). The kit is optional: nothing in the build, the
modification tests or the byte-identity check uses it.

    python3 tools/observe/observe.py --ares PATH [--rom ROM] [--interpreter] [--show] [--list] [PROBE ...]

Runs each named probe (when none is named, every one but those --list marks as long) in its own run of the ROM in ares, from
power-on, and writes
`build/observe/PROBE.json` and `PROBE.txt`: each check's verdict and detail, what was recorded, the class, the claims.
The results hold addresses, sizes, counts and hashes only: never memory contents, a ROM's bytes or a saved state.
Exit status 1 when a check fails.

**The ROM** (`--rom`, by default `baserom.jp.z64` in the repository's root, your own copy) must be the build's own
ROM (`build/eltail.jp.z64`) byte for byte, so that the ELF's addresses are the running code's: for the original game
that is a byte-identical build. **ares** is v148 (docs/OBSERVING.md, Requirements): `--ares` names its executable.
On a machine without a display, run it under `xvfb-run -a`."""
import argparse
import importlib
import json
import os
import signal
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import Build  # noqa: E402
from session import GuardFailed, Session  # noqa: E402

PROBES = ['interface', 'startup_memory', 'boot_to_title', 'new_game', 'bosses', 'pak_manager', 'places', 'save_load',
          'battle_spells', 'sound_queue', 'carried_input', 'volley_gap', 'leftover_npcs', 'effect_slots',
          'known_defects', 'title_sounds', 'pacing', 'movement', 'key_doors', 'hidden_spirit', 'enemy_reach',
          'boss_reach', 'first_field', 'first_turns', 'brian_spells', 'item_spells', 'staff_swings', 'unread_settings']
BY_NAME = ['story_route']           # an hour on Linux, several on Windows: run only when it is named


class Report:
    def __init__(self, name, cls, claims):
        self.name, self.cls, self.claims = name, cls, claims
        self.checks, self.records, self.notes, self.details = [], [], [], []

    def check(self, what, ok, detail):
        self.checks.append(dict(what=what, ok=ok, detail=detail))
        print('  %-48s %s  %s' % (what, 'PASS' if ok else 'FAIL', detail), flush=True)

    def record(self, what, value):
        self.records.append(dict(what=what, value=value))
        print('  %-48s %s' % (what, value), flush=True)

    def note(self, text):
        self.notes.append(text)
        print('  note: %s' % text, flush=True)

    def detail(self, line):
        self.details.append(line)

    def failed(self):
        return [c['what'] for c in self.checks if not c['ok']]


def main():
    root = os.path.dirname(os.path.dirname(HERE))
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--ares', help='the ares v148 executable')
    ap.add_argument('--rom', help='your original ROM (default: baserom.jp.z64 in the root)')
    ap.add_argument('--root', default=root, help='the repository\'s root (default: this checkout)')
    ap.add_argument('--out', help='where the results go (default: build/observe)')
    ap.add_argument('--port', type=int, default=9200)
    ap.add_argument('--interpreter', action='store_true', help='ares\'s interpreter instead of its recompiler')
    ap.add_argument('--show', action='store_true', help='keep ares\'s video driver (watch the run)')
    ap.add_argument('--list', action='store_true', help='list the probes and exit')
    ap.add_argument('probes', nargs='*')
    a = ap.parse_args()
    if a.list:
        for p in PROBES + BY_NAME:
            m = importlib.import_module('probes.' + p)
            print('%-16s %-8s %s%s' % (p, m.CLASS, '(long: only when named) ' if p in BY_NAME else '', m.__doc__.split('\n')[0]))
        return 0
    if not a.ares:
        ap.error('--ares is required (docs/OBSERVING.md, Requirements)')
    if '/' in a.ares or os.sep in a.ares:      # Windows starts no program from a relative path written with '/'
        a.ares = os.path.abspath(a.ares)
    try:
        b = Build(a.root)
    except FileNotFoundError as e:
        print('STOP: %s' % e)
        return 2
    rom = a.rom or os.path.join(a.root, 'baserom.jp.z64')
    sha, own, original = b.check_rom(rom)
    print('ROM %s: SHA-1 %s; %s; %s' % (rom, sha, 'the build\'s own ROM' if own else 'NOT the build\'s ROM',
                                         'the original game' if original else 'a modified build'))
    if not own:
        print('STOP: the ELF\'s addresses are the build\'s; run the ROM the build made (build/eltail.jp.z64) or build '
              'from this ROM')
        return 2
    out = a.out or os.path.join(a.root, 'build', 'observe')
    failed, ended = [], []

    def end(*_):                    # told to stop: the probe under way fails with that, its emulator is closed, and no other starts
        if not ended:               # once: `timeout` sends the signal twice, and the second would break off the report
            ended.append(True)
            raise RuntimeError('ended from outside (SIGTERM)')
    signal.signal(signal.SIGTERM, end)
    for name in a.probes or PROBES:
        if name not in PROBES + BY_NAME:
            print('no probe %s (--list)' % name)
            return 2
        m = importlib.import_module('probes.' + name)
        rep = Report(name, m.CLASS, m.CLAIMS)
        interpreter = a.interpreter or getattr(m, 'INTERPRETER', False)     # a probe that watches reads asks for it itself
        print('== %s (%s)%s' % (name, m.CLASS, ', the interpreter' if interpreter else ''), flush=True)
        s = Session(b, a.ares, rom, os.path.join(out, name), a.port, interpreter, a.show)
        t0 = time.time()
        try:
            s.start()
            m.run(s, b, rep)
        except GuardFailed as e:
            rep.check('the guard', False, str(e))
        except Exception as e:        # a probe that stops on an error still reports what it saw, and fails
            tb = traceback.extract_tb(e.__traceback__)[-1]
            rep.check('the probe ran to its end', False, '%s: %s (%s, line %d)' % (
                type(e).__name__, e, os.path.basename(tb.filename), tb.lineno))
        finally:
            s.close()
        res = dict(probe=name, cls=m.CLASS, claims=m.CLAIMS, rom_sha1=sha, original=original,
                   core='interpreter' if interpreter else 'recompiler', settings=s.settings(),
                   checks=rep.checks, records=rep.records, notes=rep.notes, details=rep.details,
                   exceptions=s.exceptions, seconds=round(time.time() - t0, 1),
                   saves_written=sorted('%s (%d bytes)' % (os.path.relpath(os.path.join(d, f), s.saves()).replace(os.sep, '/'),
                                                         os.path.getsize(os.path.join(d, f)))
                                        for d, _, fs in os.walk(s.saves()) for f in fs))
        os.makedirs(out, exist_ok=True)
        json.dump(res, open(os.path.join(out, name + '.json'), 'w', encoding='utf-8'), indent=1)
        with open(os.path.join(out, name + '.txt'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('%s (%s): %s\n' % (name, m.CLASS, 'PASS' if not rep.failed() else 'FAIL: ' + ', '.join(rep.failed())))
            for c in rep.checks:
                fh.write('%-48s %s  %s\n' % (c['what'], 'PASS' if c['ok'] else 'FAIL', c['detail']))
            for x in rep.records:
                fh.write('%-48s %s\n' % (x['what'], x['value']))
            for n in rep.notes:
                fh.write('note: %s\n' % n)
            fh.write('\n'.join(rep.details) + '\n')
        print('%s: %s (%.1f s)' % (name, 'PASS' if not rep.failed() else 'FAIL', time.time() - t0), flush=True)
        failed += ['%s: %s' % (name, w) for w in rep.failed()]
        if ended:
            break
    print('RESULT: %s' % ('every check passed' if not failed else 'FAILED: ' + '; '.join(failed)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
