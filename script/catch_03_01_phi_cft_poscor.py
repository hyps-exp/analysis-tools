#!/usr/bin/env python3
"""Correct the CFT position.

This script performs position correction for CFT PHI layer.

Prerequisites:
    Before running this script, generate the required ROOT file.
    - CFTTrackingCosmic

Execution:
    1. Run make to build the required programs before executing this script.
    2. Execute this script with the target run number.
    3. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required).

Examples: (run03597)
    make
    python3 script/catch_03_01_phi_cft_poscor.py 3597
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
from module.catch_module import program_count

from module.calib_run_map import find_entry, CalibRunMapError

# _____________________________________________________________________________
def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    # Check run number
    if args.count is None:
        print(f'error: incorrect arguments \n {args.program_name} <run_number> <count>',
              file=sys.stderr)
        return 1

    run_number = args.run_number
    count = args.count

    try:
        entry = find_entry('CATCH', 'CFTPOS', run_number)
    except CalibRunMapError as e:
        sys.exit(f'error: {e}')

    filename_run = entry.filename_run

    check_directory(filename_run)

    start = datetime.now()
    t0 = time.perf_counter()

    try:
        program0 = "calPhiResidual_16layer"
        program_count(program0, filename_run, count)
        program1 = "MergePhiPosCor"
        program_count(program1, filename_run, count)

        # rewrite HDPRM
        # end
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
