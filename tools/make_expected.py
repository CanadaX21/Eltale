"""make_expected.py: expected/build/, the objects objdiff compares with, as this build made them (build.ninja's
build/eltail.jp.ok runs it after the ROM). It mirrors the build's live outputs: every file of build/ that a rule of
the build files makes (with its depfile) is copied, and every other file of expected/build/ is removed, so an object
whose rule is gone (a piece typed or re-split since) does not stay there. The build files: catalogue.ninja, which
includes build.ninja (and with it objdiff.ninja), else build.ninja."""
import os
import shutil
import subprocess

SRC, DST = 'build', 'expected/build'


def live_outputs():
    ninja_file = 'catalogue.ninja' if os.path.exists('catalogue.ninja') else 'build.ninja'
    out = subprocess.run(['ninja', '-f', ninja_file, '-t', 'targets', 'all'], capture_output=True, text=True,
                         check=True).stdout
    return {line.rsplit(':', 1)[0].strip() for line in out.splitlines() if ':' in line}


def main():
    live = live_outputs()

    def is_live(rel):
        p = SRC + '/' + rel.replace(os.sep, '/')
        return p in live or (p.endswith('.d') and p[:-2] in live)

    os.makedirs(DST, exist_ok=True)
    for root, dirs, files in os.walk(SRC):
        for name in files:
            src = os.path.join(root, name)
            rel = os.path.relpath(src, SRC)
            if is_live(rel):
                dst = os.path.join(DST, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
    removed = 0
    for root, dirs, files in os.walk(DST, topdown=False):
        for name in files:
            dst = os.path.join(root, name)
            if not is_live(os.path.relpath(dst, DST)):
                os.remove(dst)
                removed += 1
        if root != DST and not os.listdir(root):
            os.rmdir(root)
    if removed:
        print('make_expected.py: removed %d file(s) of expected/build/ that no rule makes' % removed)


if __name__ == '__main__':
    main()
