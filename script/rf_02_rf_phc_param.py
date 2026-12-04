#!/usr/bin/env python3
"""Create RF time-walk (PHC) calibration data.

This script runs the RF PHC calibration ROOT macro for a given run.

Prerequisites:
    Before running this script, generate the required ROOT file.
    - run{run:05d}_Hodoscope.root

Execution:
    1. Execute this script with the target run number.
    2. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required).

Examples: (run07013)
    python3 script/rf_02_rf_phc_param.py 7013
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
from module.rf_mode_config import resolve

PHC_MODE_KEYS = ['bunch_interval', 'de_lo', 'de_hi', 'nslice', 'de_hist_max',
                 'rf_ny', 'rf_period', 'rf_ylo', 'rf_yhi']

# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    # required
    parser.add_argument('run_number', type=int,
                        help='run number to be processed')

    return parser.parse_args(argv)

# _____________________________________________________________________________
def make_rf_phc_param(run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir.parent
    macro = base_dir / 'param-maker' / 'RF' / 'make_rf_phc_param.C'
    run_dir = base_dir / 'rootfile' / f'run{run_number:05d}'
    root_file = run_dir / f'run{run_number:05d}_Hodoscope.root'

    try:
        mode = find_entry('RF', 'FILLING', run_number).pattern
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')
    conf_path = (base_dir / 'param-maker' / 'config' / 'RF'
                / 'RF_PHC_param.txt')
    try:
        values = resolve(conf_path, mode, PHC_MODE_KEYS)
    except FileNotFoundError:
        sys.exit(f'error: {conf_path} does not exist; run ./install.sh '
                 'first to copy the config templates')
    except ValueError as e:
        sys.exit(f'error: {e}')
    print(f'[INFO] filling pattern {mode}-mode; using {conf_path} '
          f'values: {values}')

    subprocess.run(
        ['root', '-l', '-b', '-q',
         f'{macro}("{root_file}", nullptr, '
         f'{values["bunch_interval"]}, {values["de_lo"]}, '
         f'{values["de_hi"]}, {int(values["nslice"])}, '
         f'{values["de_hist_max"]}, {int(values["rf_ny"])}, '
         f'{values["rf_period"]}, {values["rf_ylo"]}, '
         f'{values["rf_yhi"]})'],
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
        make_rf_phc_param(run_number)
    except subprocess.CalledProcessError as e:
        print(f'error: make_rf_phc_param failed (exit code: {e.returncode})',
              file=sys.stderr)
        return e.returncode
    except FileNotFoundError as e:
        print(f'error: root or macro not found: {e}',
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
