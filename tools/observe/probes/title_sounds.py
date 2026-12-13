"""title_sounds: cursor sounds asked for at a steady pace on the title's menu, to see which of them play; and four smaller
facts about the audio that the same run shows. Class: input (Start through the intro, then the stick).

**The defect** (docs/AUDIO.md, "How a sound plays"; marked `BUG` at `StartSound`). A sound is played only when the sound
player has it stopped, and a script's end only posts the stop. The cursor's script is 6 retraces long. So a second cursor
sound taken in the retrace the first one's script ends finds it not yet stopped. It is not played, and the stop then
ends it: its whole script runs silent. AUDIO.md says what was seen: 6 retraces apart, every other one silent; 8 and 20
apart, all played; "7 apart was not tried".

**What it does.** At the title's menu each push of the stick to a side asks for one `SFX_CURSOR`, and the title reads the
controller at every retrace. The probe pushes left and right in turn, one poll each, in series of 12 at 8, 20, 6 and 7
retraces apart, with a second's rest before each series. `StartSound` is called once for each request the audio thread
takes, and calls `alSndpPlay` only for one it plays: the probe counts both.

**What it checks:** every sound of the 8 and 20 series played; at 6 apart, every other one lost; at 7, all played. And,
on the way:
- the pace of the splash's and the title's frames: one read of the controller a retrace in each;
- the output rate the library took for the 22,050 Hz asked for: 22,047;
- no song plays at the title that Start skips to;
- the menu's decide sound: its sample is 3,934 bytes in the bank, and 3,933 once a voice has used it (`alLoadParam`
  rounds it down to whole frames, in RAM)."""
import struct

import scenario

NAME = 'title_sounds'
CLASS = 'input'
CLAIMS = ['docs/AUDIO.md, "How a sound plays": cursor sounds 6 retraces apart, every other one silent; 8 or 20 apart, all '
          'played, and 7 apart too',
          'docs/AUDIO.md: osAiSetFrequency(22050) gives the library an output rate of 22,047',
          'docs/AUDIO.md: the title that Start skips to plays no song',
          'docs/AUDIO.md, "The samples": SFX_DECIDE\'s sample, 3,934 bytes in the bank, reads 3,933 from its second voice on',
          'docs/VIEW.md, "Pacing": the splash and the title run at 60 frames a second']

SERIES = (8, 20, 6, 7)
PUSHES = 12
REST = 60
PUSH = 80
CURSOR, DECIDE = 0, 1                   # SFX_CURSOR, SFX_DECIDE (include/game/sound_ids.h)
RATE, SAMPLE = 22047, (3934, 3933)      # AUDIO.md


def run(s, b, rep):
    sc = scenario.Scenario(s, b, rep)
    r = s.r
    asked, played = [], []
    start = b.elf.sym('StartSound')
    st = dict(k=0, n=0, poll=0, log={}, t0=None)

    def on_start(stop):
        if r.regs()['a0'] == CURSOR:
            asked.append((st['k'], sc.now()))
        return False

    def on_play(stop):
        ra = r.regs()['ra']
        if start['value'] <= ra < start['value'] + start['size'] and asked and len(played) < len(asked):
            played.append(len(asked) - 1)
        return False

    sc.breaks[b.addr('StartSound')] = on_start
    sc.breaks[b.addr('alSndpPlay')] = on_play

    splash = [None, 0, None]

    def count_splash(sc, t):
        """The controller idle for two seconds of the splash, its reads counted."""
        if sc.mode != sc.MODE['splash']:
            return splash[2] is not None
        if splash[0] is None:
            splash[0] = sc.now()

            def poll():
                splash[1] += 1
                return 0, 0
            sc.hold_stick(poll, 'the controller idle, its reads counted in the splash')
        elif t >= splash[0] + 120:
            sc.release()
            splash[2] = sc.now()
            return True
        return False
    count_splash.why = 'two seconds of the splash'

    def to_menu(sc, t):
        if sc.mode == sc.MODE['splash']:
            sc.press(sc.START, 'Start in MODE_SPLASH')
        elif sc.mode == sc.MODE['title']:
            ms, ch = r.u32(b.addr('gTitleMenuState')), r.read(b.addr('gTitleChoice'), 1)[0]
            if ms == 0:
                sc.press(sc.START, 'Start at PUSH START (gTitleMenuState 0)')
            return ms == 2 and bool(ch & sc.D('TITLE_CHOICE_MASK'))
        return False
    to_menu.why = 'the title\'s menu'

    def stick():
        """One poll: the rest before a series, then a push at every Nth."""
        if st['k'] >= len(SERIES):
            return 0, 0
        gap, i = SERIES[st['k']], st['poll'] - REST
        if st['poll'] == 0:
            st['log'][gap] = [sc.now(), None]
        st['poll'] += 1
        if i < 0:
            return 0, 0
        if i >= gap * PUSHES + 12:
            st['log'][gap][1] = sc.now()
            st.update(k=st['k'] + 1, poll=0)
            return 0, 0
        return (PUSH if (i // gap) % 2 == 0 else -PUSH, 0) if i % gap == 0 and i // gap < PUSHES else (0, 0)

    def series(sc, t):
        if sc.hold is None and st['k'] < len(SERIES):
            sc.hold_stick(stick, 'cursor pushes in series of %d at %s retraces apart' % (PUSHES, ', '.join(map(str, SERIES))))
        if st['k'] >= len(SERIES):
            sc.release()
            return True
        return False
    series.why = 'the series pushed'

    sc.write_canaries()
    sc.run([count_splash, to_menu, series], 120)
    sc.finish()

    for k, gap in enumerate(SERIES):
        mine = [i for i, (j, _) in enumerate(asked) if j == k]
        heard = [i in played for i in mine]
        times = [asked[i][1] for i in mine]
        apart = sorted(set(b_ - a for a, b_ in zip(times, times[1:])))
        t0, t1 = st['log'][gap]
        pace = (REST + gap * PUSHES + 12) / float(t1 - t0) if t1 and t1 > t0 else 0
        what = '%d asked for, %s retraces apart; played: %s' % (len(mine), '/'.join(map(str, apart)),
                                                                ''.join('#' if h else '.' for h in heard))
        if gap in (8, 20):
            rep.check('cursor sounds %d retraces apart all play (AUDIO.md)' % gap, len(mine) == PUSHES and all(heard), what)
        elif gap == 7:
            rep.check('cursor sounds 7 retraces apart all play (AUDIO.md)', len(mine) == PUSHES and all(heard), what)
        elif gap == 6:
            alternate = [not (i % 2) for i in range(len(mine))]
            rep.check('cursor sounds 6 retraces apart: every other one is lost (AUDIO.md)', len(mine) == PUSHES and
                      heard == alternate, what)
        if gap == SERIES[0]:
            sp = splash[1] / float(splash[2] - splash[0]) if splash[2] else 0
            rep.check('the splash and the title run a frame a retrace (VIEW.md)', abs(sp - 1) < 0.03 and abs(pace - 1) < 0.03,
                      '%.2f reads of the controller a retrace in the splash, %.2f at the title' % (sp, pace))
    cfg = b.addr('gSynConfig') + b.layout('ALSynConfig', sdk=('PR/libaudio.h',)).member('outputRate').offset
    rate = r.u32(cfg)
    rep.check('the library\'s output rate is %d (AUDIO.md)' % RATE, rate == RATE, 'gSynConfig.outputRate %d' % rate)
    song = struct.unpack('>b', r.read(b.addr('gMusicPlaying'), 1))[0]
    rep.check('no song plays at the title Start skips to (AUDIO.md)', song == -1, 'gMusicPlaying %d' % song)
    inst = r.u32(b.addr('gSfxInstrument'))
    sound = r.u32(inst + b.layout('ALInstrument', sdk=('PR/libaudio.h',)).member('soundArray').offset + 4 * DECIDE)
    wave = r.u32(sound + b.layout('ALSound', sdk=('PR/libaudio.h',)).member('wavetable').offset)
    n = r.u32(wave + b.layout('ALWaveTable', sdk=('PR/libaudio.h',)).member('len').offset)
    rep.check('SFX_DECIDE\'s sample is %d bytes once used (AUDIO.md: %d in the bank)' % (SAMPLE[1], SAMPLE[0]), n == SAMPLE[1],
              '%d bytes in RAM after the menu\'s decide sounds' % n)
