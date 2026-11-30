#!/usr/bin/env python3
"""Create SDC initial XT calibration data.

Run the SDC initial XT calibration macros for the given run.

Prerequisites:
    Generate the required ROOT files beforehand (initial dctdc generate).
    - run<run>_SdcInTracking.root
    - run<run>_SdcOutTracking.root
    (<run> is the run number zero-padded to 5 digits, e.g. 07162)

Execution:
    1. Run this script with the target run number.
    2. Check the generated PDF files after execution.

Arguments:
    run: run number to be processed (required).

Macros executed (in make_param/):
    initial_XT_SDCIn.C("<run>_SdcInTracking", <run>)
    initial_XT_SDCOut.C("<run>_SdcOutTracking", <run>)

Examples:
    python3 script/sdc_initial_dcdrft.py 7162
"""
 
import argparse
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence, Union

MAKE_PARAM_DIR = (Path(__file__).resolve().parent.parent / 'param-maker' / 'SDC' / 'make_param')
 
MacroArg = Union[str, int]
 
 
# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Run initial_XT_SDCIn.C and initial_XT_SDCOut.C.')
    parser.add_argument('run', type=int,
                        help='run number')
    return parser.parse_args(argv)
 
 
# _____________________________________________________________________________
def format_arg(value: MacroArg) -> str:
    if isinstance(value, str):
        return f'"{value}"'
    return str(value)
 
 
# _____________________________________________________________________________
def run_macro(macro: str, args: Sequence[MacroArg], cwd: Path) -> None:
    expr = f'{macro}({", ".join(format_arg(a) for a in args)})'
    cmd = ['root', '-l', '-b', '-q', expr]
    print(f'[{cwd.name}] root -l -b -q \'{expr}\'', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
 
# _____________________________________________________________________________
SCRIPT = Path(__file__).parent /"../param-maker/SDC/script/copy_with_ver.py"

def run_copy(directory: str, filename: str) -> bool:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), directory, filename],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print("失敗:", result.stderr.strip())
        return False
    print(result.stdout.strip())  # 例: コピーしました: report.txt -> report_ver1.txt
    return True

# _____________________________________________________________________________
def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    if args.run < 0:
        print(f'error: run must be 0 or more (got {args.run})',
              file=sys.stderr)
        return 1
    if not MAKE_PARAM_DIR.is_dir():
        print(f'error: directory not found: {MAKE_PARAM_DIR}',
              file=sys.stderr)
        return 1
 
    run = args.run
    rid = f'{run:05d}'  # e.g. 07162
 
    start = datetime.now()
    t0 = time.perf_counter()

    directory = ( Path(__file__).resolve().parent.parent / "output" / "txt" / f"run{rid}" )
    
    try:
        run_macro('initial_XT_SDCIn.C',
                  [f'run{rid}_SdcInTracking', run], MAKE_PARAM_DIR)
        run_macro('initial_XT_SDCOut.C',
                  [f'run{rid}_SdcOutTracking', run], MAKE_PARAM_DIR)
        if not run_copy(str(directory), f"run{rid}_DC_DCDRFT_in.txt"):
            return 1
        if not run_copy(str(directory), f"run{rid}_DC_DCDRFT_out.txt"):
            return 1
        
    except subprocess.CalledProcessError as e:
        print(f'error: command failed (exit code {e.returncode}): '
              f'{" ".join(e.cmd)}', file=sys.stderr)
        return e.returncode
    except FileNotFoundError:
        print("error: 'root' command not found in PATH", file=sys.stderr)
        return 1
 
    elapsed = time.perf_counter() - t0
    end = datetime.now()
    print(f'Started at : {start:%Y-%m-%d %H:%M:%S}')
    print(f'Finished at: {end:%Y-%m-%d %H:%M:%S}')
    print(f'Elapsed    : {elapsed:.3f} s')
    return 0
 
 
# _____________________________________________________________________________
if __name__ == '__main__':
    sys.exit(main())
 
