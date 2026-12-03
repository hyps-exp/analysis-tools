#!/usr/bin/env python3
"""Perform CFT energy calibration for a specified run.

This script performs CFT energy calibration.

Prerequisites:
    1. Run GammaCATCHCFT usr to create the required ROOT file.
    2. Run make before executing this script.

Arguments:
    run_number: Run number used for BGO energy calibration.

After execution:
    Check the generated PDF file to confirm the calibration results.

Examples: run07035
    python3 script/catch_08_cft_enecalib.py 7035
"""

import argparse
import sys
import time
from datetime import datetime
from typing import Optional

import subprocess
from pathlib import Path

from module.catch_module import parse_args
from module.catch_module import check_directory
from module.catch_module import hadd_root
from module.catch_module import program_calib
from module.catch_module import setup_simulation
from module.catch_module import program_simulation

from module.calib_run_map import find_entry, CalibRunMapError

# _____________________________________________________________________________
def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    # Check run number
    if args.run_number is None:
        print(f'error: incorrect arguments \n {args.program_name} <run_number>',
              file=sys.stderr)
        return 1

    run_number = args.run_number
    count = args.count

    try:
        entry = find_entry('CATCH', 'HDPRM', run_number)
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')

    filename_run = entry.filename_run
    start_number = entry.input_first
    end_number = entry.input_last

    check_directory(filename_run)

    start = datetime.now()
    t0 = time.perf_counter()

    try:
        usr = 'GammaCATCHHypsTracking'
        output_name = f'GammaCATCHHypsTracking_{start_number:05}_{end_number:05}.root'
        hadd_root(usr, filename_run, output_name)

        program0 = 'makeCalibtxt'
        entries = program_calib(program0, filename_run, start_number, end_number, 1)

        setup_simulation(filename_run, entries, 1)
        program_simulation(filename_run, 0)
        program_simulation(filename_run, 1)

        program1 = 'makeCalibroot'
        dummy = program_calib(program1, filename_run, filename_run+100000, start_number, end_number)

        program2 = 'cft_calib'
        dummy = program_calib(program2, filename_run, filename_run+100000, start_number, end_number)
    except subprocess.CalledProcessError as e:
        print(f'error: {e.cmd[0]} failed (exit code: {e.returncode})',
              file=sys.stderr)
        return e.returncode
    except OSError as e:
        print(f'error: {e}', file=sys.stderr)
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
