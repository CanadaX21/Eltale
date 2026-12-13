"""session.py: one run of the ROM in ares for a probe: ares started with its own settings, the probe attached through
its GDB server, the run's guard, and every stop classified.

**The settings** are ares's own options, nothing patched: the GDB server on (`DebugServer/*`), the power-on hold
(`Boot/AwaitGDBClient`), audio, input and video drivers None (no device is needed; the window shows nothing),
`Input/Defocus=Allow` (an unfocused window keeps running), the CPU core (the recompiler by default, the
interpreter on request: `General/ForceInterpreter`), and two that set the console up:
- `Nintendo64/ExpansionPak=false`: the stock console's 4 MB of RAM (ares's default is 8 MB). No code of the game
  reads the RAM's size (`osMemSize`), so this changes no path the game takes, only how much RAM exists;
- `Paths/Saves`: the run's own `saves/` folder, emptied before every run. ares keeps the Controller Pak's image
  there (beside the ROM by default), so no run sees a pak another run wrote, and nothing lands beside your ROM. It
  writes the image every 30 seconds while a game runs, and the kit's end of a run writes nothing (`pak_written`). A
  probe that powers the console off and on again (a save, then its load) starts a second session with
  `start(saves_from=...)`: that folder is emptied too, then given a copy of the first session's.
A fresh settings file in the output folder holds ares's defaults and these only.

**The guard.** `Boot/AwaitGDBClient` holds ares at power-on, but ares lets the console run as soon as a client
connects, so where the first stop falls is the host's timing. `start()` sets a breakpoint at the game's entry (the
boot address of the build's ROM header) before anything else and requires it to be the first stop. Then no game code
ran before the probe was attached; otherwise the run stops with GuardFailed.

**Stops** (`Stop.kind`): `break` (an execution breakpoint: signal 05), `watch` (a watchpoint: signal 05 with a
`watch`, `rwatch` or `awatch` field naming the address), `exception` (any other signal: an exception the game takes,
such as `S10` at a thread's first floating-point instruction, where libultra enables the FPU for that thread).
`next()` continues through exception stops, records them, and returns the next breakpoint or watchpoint stop."""
import os
import shutil
import struct
import subprocess

from rsp import Rsp

SETTINGS = ['DebugServer/Enabled=true', 'DebugServer/UseIPv4=true', 'Boot/AwaitGDBClient=true', 'Audio/Driver=None',
            'Input/Driver=None', 'Video/Driver=None', 'Input/Defocus=Allow', 'Nintendo64/ExpansionPak=false']


class GuardFailed(RuntimeError):
    pass


class Stop:
    def __init__(self, reply, pc, interrupt=False):
        self.reply, self.pc = reply, pc
        self.watch, self.addr = None, None
        for part in reply.split(';'):
            body = part[3:] if part[:1] == 'T' and len(part) > 3 else part
            for kind in ('rwatch', 'awatch', 'watch'):
                if body.startswith(kind + ':'):
                    self.watch, self.addr = kind, int(body.split(':', 1)[1], 16)
                    break
            if self.watch:
                break
        sig = reply[1:3] if reply[:1] in ('S', 'T') else ''
        if self.watch:
            self.kind = 'watch'
        elif interrupt or sig == '02':
            self.kind = 'interrupt'             # ares answers the interrupt with signal 05: the client knows
        else:
            self.kind = 'break' if sig == '05' else 'exception'

    def __repr__(self):
        return '<%s %s at 0x%08X%s>' % (self.kind, self.reply[:3], self.pc,
                                         ' on 0x%08X' % self.addr if self.addr is not None else '')


class Session:
    def __init__(self, build, ares, rom, out, port=9200, interpreter=False, show=False, settings=()):
        self.build, self.ares, self.rom, self.out, self.port = build, ares, rom, out, port
        self.interpreter, self.show, self.extra = interpreter, show, list(settings)
        self.proc = self.r = None
        self.exceptions = []
        self.unexpected = []

    def settings(self):
        s = [x for x in SETTINGS if not (self.show and x.startswith('Video/'))]
        s += ['DebugServer/Port=%d' % self.port, 'Paths/Saves=%s/' % self.saves().replace(os.sep, '/'),
              'General/ForceInterpreter=%s' % ('true' if self.interpreter else 'false')]
        return s + self.extra

    def saves(self):
        return os.path.abspath(os.path.join(self.out, 'saves'))

    def start(self, saves_from=None):
        # ares v148 loads no game from a folder it cannot write (seen on Linux with a read-only mount): it starts,
        # shows an empty window and never opens its GDB server, with no message. Say so before launching.
        if not os.access(os.path.dirname(os.path.abspath(self.rom)), os.W_OK):
            raise GuardFailed('the ROM\'s folder %s is not writable: ares loads no game from there (and opens no '
                              'GDB server); put the ROM in a writable folder' % os.path.dirname(os.path.abspath(self.rom)))
        os.makedirs(self.out, exist_ok=True)
        if os.path.isdir(self.saves()):
            shutil.rmtree(self.saves())
        if saves_from is not None:
            shutil.copytree(saves_from, self.saves())
        else:
            os.makedirs(self.saves())
        sf = os.path.join(self.out, 'ares-settings.bml')
        if os.path.exists(sf):
            os.remove(sf)
        args = [self.ares, '--system', 'Nintendo 64', '--no-file-prompt', '--settings-file', sf]
        for s in self.settings():
            args += ['--setting', s]
        self.proc = subprocess.Popen(args + [self.rom], stdout=open(os.path.join(self.out, 'ares.out'), 'w'),
                                     stderr=subprocess.STDOUT)
        try:
            self.r = Rsp(self.port)
        except OSError as e:
            raise GuardFailed('ares opened no GDB server on port %d (%s): it loaded no game, or it did not start '
                              '(its output: %s)' % (self.port, e, os.path.join(self.out, 'ares.out')))
        entry = self.build.entry
        self.r.break_at(entry)
        st = self.cont()
        if st.kind != 'break' or st.pc != entry:
            raise GuardFailed('the first stop was %r, not the entry 0x%08X: game code may have run before the probe '
                              'was attached; run again' % (st, entry))
        self.r.unbreak(entry)
        return st

    def cont(self, at=None):
        """Continue (from breakpoint `at` if the target is stopped on one) and return the next Stop, whatever it is."""
        reply, pc = self.r.resume(at) if at is not None and at in self.r.bps else self.r.stop()
        return Stop(reply, pc, self.r.last_interrupt)

    def next(self, at=None):
        """Continue to the next breakpoint or watchpoint stop, through exception stops (recorded)."""
        st = self.cont(at)
        while st.kind == 'exception':
            self.exceptions.append(dict(pc='0x%08X' % st.pc, where=self.build.label(st.pc), reply=st.reply[:3]))
            st = self.cont()
        return st

    def run(self, handlers, first=None):
        """The event loop of a probe: continue, and at each breakpoint stop call handlers[pc](stop), at each
        watchpoint stop handlers['watch'](stop); resume from the breakpoint after each, until a handler returns
        True. An interrupt's stop (the client's `interrupt_after`) goes to handlers['interrupt']. A stop no handler
        takes is recorded in `unexpected` and continued. Returns the stop that ended it."""
        st = first or self.next()
        while True:
            h = handlers.get(st.kind) if st.kind in ('watch', 'interrupt') else handlers.get(st.pc)
            if h is None:
                self.unexpected.append('%r at %s' % (st, self.build.label(st.pc)))
                if len(self.unexpected) > 50:
                    raise RuntimeError('more than 50 unexpected stops')
            elif h(st):
                return st
            st = self.next(at=st.pc if st.kind == 'break' else None)

    def pak_written(self):
        """When ares last wrote a Controller Pak's image in this run (the file's time), or None. ares v148 writes it by
        itself, every 30 seconds while a game runs; the end of a session (`close`) writes nothing."""
        paks = [os.path.join(d, f) for d, _, fs in os.walk(self.saves()) for f in fs if f.endswith('.pak')]
        return max(os.path.getmtime(p) for p in paks) if paks else None

    def close(self):
        """The client disconnected, then ares ended. No packet of its server ends the program (GDB's kill only
        disconnects, and the game runs on), so ares is terminated, which writes nothing: a probe that needs the
        Controller Pak's image waits for `pak_written` first. A second call does nothing."""
        if self.r is not None:
            self.r.kill()
            self.r = None
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc = None
