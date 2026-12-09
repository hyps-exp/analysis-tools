#!/usr/bin/env python3
"""Create TOF absolute timing (cstof - tTofCalc) calibration data.

This script runs the TOF ttof-cstof calibration ROOT macro, chaining
the first 2 runs of the HDPHC entry's input_runs
(calib-run-map/TOF.toml) for more statistics -- the same entry (and
filename_run) that script/tof_04_phc_param.py uses. It reads the TOF
PHC param written by that script, so run it first.

Prerequisites:
    Before running this script, generate the required files.
    - run{run:05d}_HypsTracking.root, for the first 2 runs of the
      HDPHC entry's input_runs that covers run_number
    - output/txt/run{filename_run:05d}/run{filename_run:05d}_TOF_HDPHC.txt
      (from script/tof_04_phc_param.py)

Execution:
    1. Execute script/tof_04_phc_param.py with the target run number.
    2. Execute this script with the target run number.
    3. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required); looked up in
        calib-run-map/TOF.toml's HDPHC table for the input_runs to
        chain and the filename_run to read/write, same as
        script/tof_04_phc_param.py.

Examples: (run07013)
    python3 script/tof_04_phc_param.py 7013
    python3 script/tof_05_ttof_cstof_param.py 7013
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
def make_tof_ttof_cstof_param(run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir.parent
    macro = base_dir / 'param-maker' / 'TOF' / 'make_tof_ttof-cstof_param.C'

    try:
        entry = find_entry('TOF', 'HDPHC', run_number)
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')
    chain_runs = entry.input_runs[:2]
    run_dir = base_dir / 'rootfile' / f'run{entry.filename_run:05d}'
    root_files = ','.join(
        str(run_dir / f'run{r:05d}_HypsTracking.root')
        for r in chain_runs)

    txt_dir = base_dir / 'output' / 'txt' / f'run{entry.filename_run:05d}'
    input_param = txt_dir / f'run{entry.filename_run:05d}_TOF_HDPHC.txt'
    param_out = (txt_dir
                / f'run{entry.filename_run:05d}_TOF_HDPHC_ttof-cstof.txt')
    print(f'[INFO] chaining {len(chain_runs)} run(s) from HDPHC '
          f'input_runs [{entry.input_first}, {entry.input_last}]: '
          f'{chain_runs}')

    subprocess.run(
        ['root', '-l', '-b', '-q',
         f'{macro}("{root_files}", "{input_param}", "{param_out}")'],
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
        make_tof_ttof_cstof_param(run_number)
    except subprocess.CalledProcessError as e:
        print(f'error: make_tof_ttof_cstof_param failed (exit code: {e.returncode})',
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
