"""pad.py: the observation kit's controller input, given the way the game reads it.

Each frame the game calls `ReadController`, which has libultra read every controller into `gContPads` (its call of
`osContGetReadData`) and then copies the pad of `gControllerChannel`, the first usable controller, into
`gButtonsHeld`, `gStickX`, `gStickY` and `gButtonsPressed`. The kit stops at the instruction after that call, found in
the build's code (never a fixed address), and writes the probe's buttons and stick into that pad, so the game sees them
as the controller's. That is input, not a forced state: the game's own code takes it from the place a controller's
data arrives. The buttons are the SDK's names (`START_BUTTON`, `A_BUTTON`, ...), read from its `os.h`.

Code that reads the pads itself works the same way: `Pad(session, 'ControllerPakMenu')` gives input at each of that
function's calls of `osContGetReadData`. Where the call's buffer is not a global, it is found in the code: the nearest
instruction before the call that sets its argument (`a0`) must be `addiu a0, sp, X`, with no other call in between, and
the buffer is then `sp + X` in the stopped function's frame."""
import struct

SP, A0 = 29, 4


class Pad:
    def __init__(self, session, func='ReadController', buffer='gContPads', check_skip=True):
        self.s, b = session, session.build
        fn = b.elf.sym(func)
        call = b.addr('osContGetReadData')
        code = b.elf.bytes_at(fn['value'], fn['size'], section=fn['section'])
        jal = (3 << 26) | ((call >> 2) & 0x3FFFFFF)
        hits = [i for i in range(0, len(code), 4) if struct.unpack_from('>I', code, i)[0] == jal]
        if not hits:
            raise RuntimeError('%s does not call osContGetReadData in the build' % func)
        if func == 'ReadController' and len(hits) != 1:
            raise RuntimeError('ReadController calls osContGetReadData %d times in the build, not once' % len(hits))
        self.sites = {}                          # the instruction after each call: the pad buffer there
        for h in hits:
            site = fn['value'] + h + 8
            self.sites[site] = ('abs', b.addr(buffer)) if buffer else ('sp', self._stack_arg(code, h, func))
            if check_skip:
                # a branch that skips the call (osRecvMesg failed) must land on the site, so the site runs every call
                for i in range(0, h, 4):
                    w = struct.unpack_from('>I', code, i)[0]
                    if w >> 26 in (1, 4, 5, 6, 7, 0x14, 0x15, 0x16, 0x17):
                        tgt = fn['value'] + i + 4 + (((w & 0xFFFF) ^ 0x8000) - 0x8000) * 4
                        if tgt > fn['value'] + h and tgt != site:
                            raise RuntimeError('%s branches past the call to 0x%08X, not to the input site' % (func, tgt))
        self.site = next(iter(self.sites))       # the first (ReadController's only) site
        self.channel = b.addr('gControllerChannel')
        self.size = b.layout('OSContPad', sdk=('PR/os.h',)).size
        self.polls = 0

    @staticmethod
    def _stack_arg(code, h, func):
        """The X of `addiu a0, sp, X` that sets the call's argument: the delay slot, else the nearest write of a0
        before the call with no call between."""
        def writes_a0(w):
            op, rs, rt, rd = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31
            if op == 0:
                return rd == A0
            return rt == A0 and op not in (1, 2, 3, 4, 5, 6, 7, 0x28, 0x29, 0x2B, 0x31, 0x35, 0x39, 0x3D, 0x3F)

        def addiu_sp(w):
            return w >> 26 == 9 and (w >> 21) & 31 == SP and (w >> 16) & 31 == A0
        order = [h + 4] + list(range(h - 4, -4, -4))
        for i in order:
            w = struct.unpack_from('>I', code, i)[0]
            if i != h + 4 and w >> 26 in (2, 3):
                break
            if writes_a0(w):
                if addiu_sp(w):
                    return ((w & 0xFFFF) ^ 0x8000) - 0x8000
                break
        raise RuntimeError('%s: the pad buffer of the call at +0x%X is not an addiu a0, sp, X' % (func, h))

    def button(self, name):
        return self.s.build.define(name, sdk=('PR/os.h',))

    def arm(self):
        for site in self.sites:
            self.s.r.break_at(site)

    def disarm(self):
        for site in self.sites:
            self.s.r.unbreak(site)

    def give(self, buttons=0, x=0, y=0, at=None):
        """At a stop at a site (`at`, else the first): this poll's input for the game's controller."""
        kind, v = self.sites[at if at is not None else self.site]
        pads = v if kind == 'abs' else (self.s.r.regs()['sp'] + v) & 0xFFFFFFFF
        ch = struct.unpack('>b', self.s.r.read(self.channel, 1))[0]
        data = struct.pack('>HbbB', buttons & 0xFFFF, x, y, 0).ljust(self.size, b'\0')
        self.s.r.write(pads + max(ch, 0) * self.size, data)
        self.polls += 1
