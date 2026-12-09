#!/usr/bin/env python3
"""Create TOF time-walk (PHC) calibration data.

This script runs the TOF PHC calibration ROOT macro, chaining every
run in the HDPHC entry's input_runs (calib-run-map/TOF.toml) for more
statistics. Its output (run{filename_run:05d}_TOF_HDPHC.txt) is
required by script/tof_05_ttof_cstof_param.py.

Prerequisites:
    Before running this script, generate the required ROOT files.
    - run{run:05d}_HypsTracking.root, for every run in the HDPHC
      entry's input_runs

Execution:
    1. Execute this script with the target run number.
    2. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required); looked up in
        calib-run-map/TOF.toml's HDPHC table for the input_runs to
        chain and the filename_run to write to.

Examples: (run07013)
    python3 script/tof_04_phc_param.py 7013
"""

import argparse
import sys
import time
from datetime import datetime
from typing import Optional

import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from module.calib_run_map import find_entry, CalibRunMapError

# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    # required
    parser.add_argument('run_number', type=int,
                        help='run number to be processed')

    return parser.parse_args(argv)

# _____________________________________________________________________________
def update_phc_tof(run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir.parent
    macro = base_dir / 'param-maker' / 'TOF' / 'update_PHC_TOF.C'

    try:
        entry = find_entry('TOF', 'HDPHC', run_number)
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')

    run_dir = base_dir / 'rootfile' / f'run{entry.filename_run:05d}'
    root_files = ','.join(
        str(run_dir / f'run{r:05d}_HypsTracking.root')
        for r in entry.input_runs)
    param_out = (base_dir / 'output' / 'txt'
                / f'run{entry.filename_run:05d}'
                / f'run{entry.filename_run:05d}_TOF_HDPHC.txt')
    print(f'[INFO] chaining {len(entry.input_runs)} run(s) '
          f'[{entry.input_first}, {entry.input_last}] -> '
          f'run{entry.filename_run:05d}')

    subprocess.run(
        ['root', '-l', '-b', '-q',
         f'{macro}("{root_files}", "{param_out}")'],
         cwd=base_dir,
         check=True
    )


# _____________________________________________________________________________
def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    # Check run number
    if args.run_number <= 0:
        print(f'error: invalid run number ({args.run_number})',
              file=sys.stderr)
        return 1

    run_number = args.run_number

    start = datetime.now()
    t0 = time.perf_counter()

    try:
        update_phc_tof(run_number)
    except subprocess.CalledProcessError as e:
        print(f'error: update_PHC_TOF failed (exit code: {e.returncode})',
              file=sys.stderr)
        return e.returncode
    except OSError as e:
        print(f"error: cannot run the command 'root': {e}",
              file=sys.stderr)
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
