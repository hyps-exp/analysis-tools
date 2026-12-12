#!/usr/bin/env python3
"""Create TOF absolute timing (tTofCalc - stof) calibration data.

This script runs the TOF ttof-stof calibration ROOT macro, chaining
the first 2 production runs of the HDPRM entry's input_runs
(calib-run-map/TOF.toml) for more statistics. It reads the TOF TDC
param written by script/tof_01_tdc_param.py, so run that script first.

Prerequisites:
    Before running this script, generate the required files.
    - run{run:05d}_HypsTracking.root, for the first 2 production runs of the
      HDPRM entry's input_runs that covers run_number
    - output/txt/run{run:05d}/run{run:05d}_TOF_HDPRM_TDC.txt
      (from script/tof_01_tdc_param.py)

Execution:
    1. Execute script/tof_01_tdc_param.py with the target run number.
    2. Execute this script with the target run number.
    3. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required); also looked up
        in calib-run-map/TOF.toml's HDPRM table for the 2 runs to
        chain (output and input-param paths still key off run_number
        itself, matching script/tof_01_tdc_param.py's HDPRM/TOF_col).

Examples: (run07013)
    python3 script/tof_01_tdc_param.py 7013
    python3 script/tof_03_ttof_stof_param.py 7013
"""

import argparse
import sys
import time
from datetime import datetime
from typing import Optional

import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from module.calib_run_map import find_entry, CalibRunMapError, return_production_run

# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    # required
    parser.add_argument('run_number', type=int,
                        help='run number to be processed')

    return parser.parse_args(argv)

# _____________________________________________________________________________
def make_tof_ttof_stof_param(run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir.parent
    macro = base_dir / 'param-maker' / 'TOF' / 'make_tof_ttof-stof_param.C'

    # Chain the first 2 production runs of the HDPRM entry's input_runs for more
    # tracking statistics. The output and input-param paths stay keyed
    # by run_number itself (unrelated to HDPRM's filename_run), same
    # as before this only chained a single run.
    try:
        entry = find_entry('TOF', 'HDPRM', run_number)
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')
    chain_runs = return_production_run(entry.input_first, entry.input_last)[:2]
    if not chain_runs:
        sys.exit(f'error: no production runs in input_runs '
                 f'[{entry.input_first}, {entry.input_last}]')
    chain_dir = base_dir / 'rootfile' / f'run{entry.filename_run:05d}'
    root_files = ','.join(
        str(chain_dir / f'run{r:05d}_HypsTracking.root')
        for r in chain_runs)

    input_param = (base_dir / 'param' / 'HDPRM'
                  / f'HodoParam_hyps_common_run{run_number:05d}')
    param_out = (base_dir / 'output' / 'txt' / f'run{run_number:05d}'
                / f'run{run_number:05d}_TOF_HDPRM_ttof-stof.txt')
    print(f'[INFO] chaining {len(chain_runs)} run(s) from HDPRM '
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
        make_tof_ttof_stof_param(run_number)
    except subprocess.CalledProcessError as e:
        print(f'error: make_tof_ttof_stof_param failed (exit code: {e.returncode})',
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
