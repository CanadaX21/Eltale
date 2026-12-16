"""rsp.py: the observation kit's client for ares's GDB server (the GDB remote serial protocol), standard library
only. docs/OBSERVING.md says what the server supports and where its stops fall.

What it handles, each found against ares itself:
- **The greeting.** ares drops a client whose first byte is not '+' (a check against browsers), so '+' goes first.
- **Unaligned reads.** A read of exactly 2, 4 or 8 bytes at an address not aligned to that size is answered with the
  aligned access's bytes. `read` makes such a read as the 16-aligned span around it and slices it; `read_raw` sends a
  request exactly as asked, to show the server's own answer. Every other read goes as asked, so a memory-mapped
  register is read the way the caller wrote it.
- **Leaving a breakpoint.** On a plain continue from an execution breakpoint, ares reports the same PC again.
  `resume` lifts the breakpoint and sets a second one at the next instruction, and at that stop swaps them back,
  so each execution of the instruction is one stop. Where the next instruction is not certain to run next (a
  branch-likely, eret, syscall, break or trap at the breakpoint, or the breakpoint in a delay slot) it refuses
  rather than step: a step in ares is not one instruction.
- **Registers.** The 'g' packet carries 64-bit registers. They are read as 32-bit values (the game is 32-bit code)
  and written sign-extended."""
import os
import socket
import struct
import sys
import time

TRACE = os.environ.get('OBSERVE_TRACE') == '1'   # every packet, with its time, to stderr

RAM, LONGEST = 0x800000, 0x10000     # the most RAM the console has; more than any probe reads at once
REGNAMES = ['zero', 'at', 'v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7',
            's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 't8', 't9', 'k0', 'k1', 'gp', 'sp', 'fp', 'ra',
            'sr', 'lo', 'hi', 'bad', 'cause', 'pc']


def has_delay_slot(w):
    """A MIPS branch or jump: the instruction after it runs before the target does."""
    op, rs, rt, fn = w >> 26, (w >> 21) & 0x1F, (w >> 16) & 0x1F, w & 0x3F
    return (op in (2, 3, 4, 5, 6, 7, 0x14, 0x15, 0x16, 0x17) or (op == 1 and rt in (0, 1, 2, 3, 0x10, 0x11, 0x12, 0x13))
            or (op == 0 and fn in (8, 9)) or (op in (0x10, 0x11, 0x12) and rs == 8))


def may_skip_next(w):
    """An instruction after which the one at the next address may not run: a branch-likely (its delay slot is
    dropped when the branch is not taken), eret, syscall, break, a trap."""
    op, rs, rt, fn = w >> 26, (w >> 21) & 0x1F, (w >> 16) & 0x1F, w & 0x3F
    return (op in (0x14, 0x15, 0x16, 0x17) or (op == 1 and rt in (2, 3, 0x12, 0x13, 8, 9, 0xA, 0xB, 0xC, 0xE))
            or (op in (0x10, 0x11, 0x12) and rs == 8 and rt & 2 != 0) or w == 0x42000018
            or (op == 0 and (fn in (0xC, 0xD) or 0x30 <= fn <= 0x36)))


class Rsp:
    def __init__(self, port, host='127.0.0.1', connect_timeout=60, timeout=30):
        t0 = time.time()
        while True:
            try:
                self.s = socket.create_connection((host, port), timeout=5)
                # the client writes a small '+' and then its next packet: with TCP's delay of small packets on, the second
                # waits for the first's acknowledgement, which Linux holds back 40 ms (45 ms a round trip, 0.2 without)
                self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                break
            except OSError:
                if time.time() - t0 > connect_timeout:
                    raise
                time.sleep(0.5)
        self.s.settimeout(timeout)
        self.buf = b''
        self.bps = set()      # the caller's execution breakpoints
        self.hops = {}        # a resume's second breakpoint -> the breakpoint it stands in for
        self._hop_ok = {}     # breakpoint address -> whether its next instruction always runs next
        self.extra_stops = [] # stop replies the server sent beyond the one a continue answers (see drain)
        self.interrupt_after = None  # seconds: a continue with no stop by then is interrupted (0x03)
        self.sent_interrupt = self.last_interrupt = False
        self.s.sendall(b'+')
        self.supported = self.cmd('qSupported:swbreak+;hwbreak+').decode('ascii', 'replace')

    # -- packets --------------------------------------------------------------------------------------------------
    def _send(self, data):
        self.s.sendall(b'$' + data + b'#' + b'%02x' % (sum(data) & 0xFF))

    def _recv(self):
        while True:
            while b'#' not in self.buf or len(self.buf) < self.buf.index(b'#') + 3:
                chunk = self.s.recv(65536)
                if not chunk:
                    raise ConnectionError('ares closed the connection')
                self.buf += chunk
            self.buf = self.buf.lstrip(b'+')
            if not self.buf.startswith(b'$'):
                i = self.buf.find(b'$')
                self.buf = self.buf[i:] if i >= 0 else b''
                continue
            end = self.buf.index(b'#')
            if len(self.buf) < end + 3:
                continue
            data = self.buf[1:end]
            self.buf = self.buf[end + 3:]
            if TRACE:
                sys.stderr.write('%.3f < %s\n' % (time.time(), data[:60].decode('ascii', 'replace')))
            self.s.sendall(b'+')
            return data

    def _pkt(self, c):
        data = c.encode() if isinstance(c, str) else c
        if TRACE:
            sys.stderr.write('%.3f > %s\n' % (time.time(), data[:60].decode('ascii', 'replace')))
        return b'$' + data + b'#' + b'%02x' % (sum(data) & 0xFF)

    def _answer(self, c):
        """The answer to packet `c`. A stop reply ('S' or 'T' and a two-digit signal) can come late, after a
        continue's drain: no answer to a memory, register or point packet has that form, so one that arrives for
        another packet is kept in extra_stops and the answer read after it."""
        data = c.encode() if isinstance(c, str) else c
        r = self._recv()
        if data[:1] not in (b'c', b's', b'?', b'v'):
            while r[:1] in (b'S', b'T') and len(r) >= 3 and all(ch in b'0123456789abcdefABCDEF' for ch in r[1:3]):
                self.extra_stops.append(r.decode('ascii', 'replace'))
                r = self._recv()
        return r

    def cmd(self, c):
        """Send a packet and return its answer."""
        self.s.sendall(self._pkt(c))
        return self._answer(c)

    def drain(self, wait=0.01):
        """Collect stop replies the server sent beyond the one a continue answers. One continue can bring more
        than one: a watchpoint over several words that one recompiled block writes (the boot's .bss clear over a
        16-byte range) gives further replies, how many depending on the host. Left unread, the next command would
        read a stop reply as its answer (cmd() also sets aside one that comes later)."""
        old = self.s.gettimeout()
        self.s.settimeout(wait)
        got = []
        try:
            while True:
                got.append(self._recv().decode('ascii', 'replace'))
        except (socket.timeout, TimeoutError):
            pass
        finally:
            self.s.settimeout(old)
        self.extra_stops += got
        return got

    # -- memory ---------------------------------------------------------------------------------------------------
    def read_raw(self, addr, n):
        r = self.cmd('m%x,%x' % (addr & 0xFFFFFFFF, n))
        if len(r) == 3 and r.startswith(b'E'):
            raise IOError('read %08X: %s' % (addr, r))
        return bytes.fromhex(r.decode())

    def _read_one(self, addr, n):
        if n in (2, 4, 8) and addr % n:
            lo = addr & ~15
            span = ((addr + n + 15) & ~15) - lo
            return self.read_raw(lo, span)[addr - lo:addr - lo + n]
        return self.read_raw(addr, n)

    def read(self, addr, n):
        if n > LONGEST or (addr & 0x1FFFFFFF) + n > RAM:       # it would go on for an hour, or meet an address with nothing behind it,
            raise ValueError('a read of 0x%X bytes at 0x%08X: a wrong pointer or count' % (n, addr & 0xFFFFFFFF))     # and freeze the CPU
        out = b''
        addr &= 0xFFFFFFFF
        while n:
            k = min(n, 0x400)
            out += self._read_one(addr, k)
            addr += k
            n -= k
        return out

    def u16(self, addr):
        return struct.unpack('>H', self.read(addr, 2))[0]

    def u32(self, addr):
        return struct.unpack('>I', self.read(addr, 4))[0]

    def write(self, addr, data):
        r = self.cmd('M%x,%x:%s' % (addr & 0xFFFFFFFF, len(data), data.hex()))
        if r != b'OK':
            raise IOError('write %08X: %s' % (addr, r))

    # -- registers ------------------------------------------------------------------------------------------------
    def regs(self):
        r = bytes.fromhex(self.cmd('g').decode())
        width = 8
        vals = [int.from_bytes(r[i * width:(i + 1) * width], 'big') & 0xFFFFFFFF for i in range(len(REGNAMES))]
        return dict(zip(REGNAMES, vals))

    def g_packet_bytes(self):
        return len(bytes.fromhex(self.cmd('g').decode()))

    def set_reg(self, name, value):
        """Write one register while stopped: 'P', else a read-modify-write of 'G'. Returns the packet used."""
        i = REGNAMES.index(name)
        v = value & 0xFFFFFFFF
        v = v | 0xFFFFFFFF00000000 if v & 0x80000000 else v
        if self.cmd('P%x=%016x' % (i, v)) == b'OK':
            return 'P'
        r = bytearray(bytes.fromhex(self.cmd('g').decode()))
        r[i * 8:(i + 1) * 8] = v.to_bytes(8, 'big')
        if self.cmd(b'G' + r.hex().encode()) != b'OK':
            raise IOError('could not write register %s' % name)
        return 'G'

    # -- breakpoints and watchpoints ------------------------------------------------------------------------------
    def point(self, kind, addr, length, on=True):
        """Z/z packets: kind 0 execution, 2 write, 3 read, 4 access. Returns the server's reply as text: 'OK', ''
        (not supported) or an error."""
        return self.cmd('%s%d,%x,%x' % ('Z' if on else 'z', kind, addr & 0xFFFFFFFF, length)).decode('ascii', 'replace')

    def break_at(self, addr):
        self.bps.add(addr & 0xFFFFFFFF)
        r = self.point(0, addr, 4)
        if r != 'OK':
            raise IOError('breakpoint %08X: %r' % (addr, r))

    def unbreak(self, addr):
        self.bps.discard(addr & 0xFFFFFFFF)
        self.point(0, addr, 4, on=False)

    def _hoppable(self, a):
        ok = self._hop_ok.get(a)
        if ok is None:                       # the code around a breakpoint does not change: read it once
            prev, w = struct.unpack('>II', self.read(a - 4, 8))
            ok = self._hop_ok[a] = not may_skip_next(w) and not has_delay_slot(prev)
        return ok and (a + 4) not in self.bps and (a + 4) not in self.hops

    def batch(self, cmds):
        """Several packets in one write, and their answers in order. While the console is halted, ares's server
        handles every packet waiting in its socket in one pass and then sleeps (on Windows one tick of the system's
        timer, about 16 ms), so packets sent together cost one such wait, not one each."""
        self.s.sendall(b''.join(self._pkt(c) for c in cmds))
        return [self._answer(c) for c in cmds]

    def cont_reply(self, prefix=()):
        """'c' and its stop reply, after the packets in `prefix` (sent in the same write; each must answer OK).
        With interrupt_after set, a continue that brings no stop in that many seconds is interrupted (the byte
        0x03, GDB's interrupt) and the stop it makes is returned: a probe that needs the emulated time checks it
        there instead of stopping at every frame. ares answers the interrupt with signal 05, a breakpoint's, at
        wherever the CPU was, so the client remembers that it sent one (stop() decides)."""
        self.sent_interrupt = False
        self.s.sendall(b''.join(self._pkt(c) for c in list(prefix) + ['c']))
        for c in prefix:
            a = self._answer(c)
            if a != b'OK':
                raise IOError('%s: %r' % (c, a))
        if self.interrupt_after is None:
            return self._recv()
        old = self.s.gettimeout()
        self.s.settimeout(self.interrupt_after)
        try:
            return self._recv()
        except (socket.timeout, TimeoutError):
            self.s.settimeout(old)
            self.s.sendall(b'\x03')
            self.sent_interrupt = True
            return self._recv()
        finally:
            self.s.settimeout(old)

    def stop(self, prefix=()):
        """Continue (after `prefix`) until the next stop that is not a resume's second breakpoint. Returns
        (reply, pc). Only a watchpoint's or an interrupt's stop can bring further stop replies, so only those wait
        for them (drain)."""
        while True:
            reply = self.cont_reply(prefix).decode('ascii', 'replace')
            prefix = ()
            if 'watch' in reply or self.sent_interrupt:
                self.drain(0.05)
            pc = self.regs()['pc']
            # the interrupt's stop: one the client asked for, at no breakpoint of its own, no watchpoint's
            self.last_interrupt = (self.sent_interrupt and 'watch' not in reply and pc not in self.bps
                                   and pc not in self.hops)
            a = self.hops.pop(pc, None)
            if a is None:
                return reply, pc
            swap = ['Z0,%x,4' % a] if a in self.bps else []
            if pc in self.bps:                 # the caller has a breakpoint of its own here: a real stop
                if swap:
                    self.batch(swap)
                return reply, pc
            prefix = swap + ['z0,%x,4' % pc]    # swap back, in the same write as the next continue

    def resume(self, at):
        """Continue from a stop at breakpoint `at` (ares re-reports the same PC on a plain continue): the breakpoint
        is lifted, a second one set at the next instruction, both in the continue's own write, and the two swapped
        back at that stop."""
        a = at & 0xFFFFFFFF
        prefix = []
        if a in self.bps:
            if not self._hoppable(a):
                raise RuntimeError('%08X: the next instruction may not run next; no safe resume' % a)
            prefix = ['z0,%x,4' % a, 'Z0,%x,4' % (a + 4)]
            self.hops[a + 4] = a
        return self.stop(prefix)

    def kill(self):
        try:
            self._send(b'k')
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass
