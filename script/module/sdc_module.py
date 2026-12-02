"""Helpers shared by the sdc_* scripts.

This file is a module: it is imported, not run.

Use from a script in script/:
    from module.sdc_module import MAKE_PARAM_DIR, copy_with_version, run_macro

    run_macro('initial_XT_SDCIn.C', ['run07162_SdcInTracking', 7162],
              MAKE_PARAM_DIR)
    if copy_with_version(directory, 'run07162_DC_DCDRFT_in.txt') is None:
        return 1
"""

import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Sequence, Union

# This file is script/module/sdc_module.py, so the top of the repository
# is three levels up.
SDC_DIR = Path(__file__).resolve().parent.parent.parent / 'param-maker' / 'SDC'

# Macros that make the parameters, and macros that draw the histograms
# to check them. A macro is run in its directory, because it is given
# to root by its name alone.
MAKE_PARAM_DIR = SDC_DIR / 'make_param'
CHECK_HIST_DIR = SDC_DIR / 'check_hist'

# An argument of a ROOT macro.
MacroArg = Union[str, int]


# _____________________________________________________________________________
def format_arg(value: MacroArg) -> str:
    """Format a Python value as a ROOT macro argument."""
    if isinstance(value, str):
        return f'"{value}"'
    return str(value)


# _____________________________________________________________________________
def run_macro(macro: str, args: Sequence[MacroArg], cwd: Path) -> None:
    """Run `root -l -b -q 'macro(args...)'` in cwd.

    Raise subprocess.CalledProcessError if root fails, and
    FileNotFoundError if there is no root command.
    """
    expr = f'{macro}({", ".join(format_arg(a) for a in args)})'
    cmd = ['root', '-l', '-b', '-q', expr]
    print(f'[{cwd.name}] root -l -b -q \'{expr}\'', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


# _____________________________________________________________________________
def copy_with_version(directory: Path, filename: str) -> Optional[Path]:
    """Keep a numbered copy of directory/filename in the same directory.

    The copy is <name>_ver<n><suffix>, such as
    run07162_DC_DCTDC_TDC_ver1.txt. n is one more than the number of
    copies that already exist; if that name is taken, n goes up until
    a free name is found. A macro overwrites its output every time it
    runs, so the copies keep the result of each run. Nothing reads
    them: param_writer.py reads the file without a number.

    Return the path of the copy. If it cannot be made, print why and
    return None.
    """
    directory = Path(directory)
    if not directory.is_dir():
        print(f'error: no such directory: {directory}')
        return None
    src = directory / filename
    if not src.is_file():
        print(f'error: no such file: {src}')
        return None

    stem, suffix = src.stem, src.suffix
    pattern = re.compile(rf'^{re.escape(stem)}_ver\d+{re.escape(suffix)}$')
    ver = 1 + sum(1 for p in directory.iterdir()
                  if p.is_file() and pattern.match(p.name))
    dst = directory / f'{stem}_ver{ver}{suffix}'
    while dst.exists():
        ver += 1
        dst = directory / f'{stem}_ver{ver}{suffix}'

    try:
        shutil.copy2(src, dst)  # keeps the time stamp of the file
    except OSError as e:
        print(f'error: cannot copy: {e}')
        return None
    print(f'copied: {src.name} -> {dst.name}')
    return dst
