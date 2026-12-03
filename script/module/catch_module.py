#!/usr/bin/env python3
"""Create CATCH HDPRM TDC calibration data.

This script creates the HDPRM TDC calibration output for CATCH.

Prerequisites:
    Before running this script, generate the required ROOT files.
    - CFT, BGO

Execution:
    1. Run make to build the required programs before executing this script.
    2. Execute this script with the target run number.
    3. Check the generated PDF file after execution.

Arguments:
    run_number: Run number to be processed (required).

Examples: (run03597)
    make
    python3 script/catch_01_hdprm_tdc.py 3597
"""

import argparse
import sys
import time
from datetime import datetime
from typing import Optional

import subprocess
from pathlib import Path

# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(prog=Path(sys.argv[0]).name)

    # required
    parser.add_argument('run_number', type=int,
                        help='run number to be processed')

    parser.add_argument('count', type=int, nargs='?',
                        default=None,
                        help='number of times the program was run (need script:catch_03_01..., catch_05...)')

    args = parser.parse_args(argv)
    args.program_name = parser.prog

    # return parser.parse_args(argv)
    return args

# _____________________________________________________________________________
def check_directory(run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    output_pdf_dir = script_dir.parent / 'output' / 'pdf' / f'run{run_number:05}'
    output_txt_dir = script_dir.parent / 'output' / 'txt' / f'run{run_number:05}'
    rootfile_dir = script_dir.parent / 'rootfile' / f'run{run_number:05}'

    output_pdf_dir.mkdir(parents=True, exist_ok=True)
    output_txt_dir.mkdir(parents=True, exist_ok=True)
    rootfile_dir.mkdir(parents=True, exist_ok=True)

# _____________________________________________________________________________
def hadd_root(usr: str, run_number: int, output_name: str) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    root_dir = script_dir.parent / 'rootfile' / f'run{run_number:05}'

    # The output file is left out: its name can contain usr too, and
    # hadd stops if a file is both its target and one of its inputs.
    root_files = sorted(
        file for file in root_dir.glob('run*.root')
        if usr in file.name and file.name != output_name
    )

    if not root_files:
        raise FileNotFoundError(
            f'No ROOT files containing "{usr}" were found.'
        )

    # Execute hadd
    output_file = root_dir / output_name

    subprocess.run(
        ['hadd', '-f', str(output_file)]
        + [str(file) for file in root_files],
        check=True
    )


# _____________________________________________________________________________
def program_catch(program: str, run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'param-maker' / 'CATCH'

    try:
        subprocess.run(
            [f'./bin/{program}', str(run_number)],
             cwd=work_dir,
             check=True
        )
    except subprocess.CalledProcessError as e:
        print(f'error: {program} faild (exit code: {e.returncode})',
              file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: executable or working directory no found: {e}',
              file=sys.stderr)
        return 1

# _____________________________________________________________________________
def program_count(program: str, run_number: int, count:int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'param-maker' / 'CATCH'

    try:
        subprocess.run(
            [f'./bin/{program}', str(run_number), str(count)],
             cwd=work_dir,
             check=True
        )
    except subprocess.CalledProcessError as e:
        print(f'error: {program} faild (exit code: {e.returncode})',
              file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: executable or working directory no found: {e}',
              file=sys.stderr)
        return 1

# _____________________________________________________________________________
def program_cft_layer(program: str, run_number: int, layer: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'param-maker' / 'CATCH'

    try:
        subprocess.run(
            [f'./bin/{program}', str(run_number), str(layer)],
             cwd=work_dir,
             check=True
        )
    except subprocess.CalledProcessError as e:
        print(f'error: {program} faild (exit code: {e.returncode})',
              file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: executable or working directory no found: {e}',
              file=sys.stderr)
        return 1

# _____________________________________________________________________________
def program_calib(program: str, par0: int, par1: int, par2: int, par3:int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'param-maker' / 'CATCH'

    try:
        result = subprocess.run(
            [f'./bin/{program}', str(par0), str(par1), str(par2), str(par3)],
            cwd=work_dir,
            capture_output=True,
            text=True,
            check=True
        )

        entries = int(result.stdout.strip().splitlines()[-1].split(":")[0])
        return entries
    except subprocess.CalledProcessError as e:
        print(f'error: {program} faild (exit code: {e.returncode})',
              file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: executable or working directory no found: {e}',
              file=sys.stderr)
        return 1

# _____________________________________________________________________________
def setup_simulation(run_number: int, entries: int, count: int) -> None:
    change_beamOn(entries)
    change_symboliclink(run_number, count)

# _____________________________________________________________________________
def change_beamOn(entries: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'hyps-geant4' / 'simulation'
    file_path = Path(work_dir / 'run.analysis-tools.mac')

    lines = file_path.read_text().splitlines()

    items = lines[-1].split()
    items[-1] = str(entries)

    lines[-1] = " ".join(items)

    file_path.write_text("\n".join(lines)  + "\n")

# _____________________________________________________________________________
def change_symboliclink(run_number: int, count: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    target_dir = script_dir.parent / 'output' / 'txt' / f'run{run_number:05}'
    # The name that makeCalibtxt writes (see makeCalibtxt.cc).
    target_path = (target_dir / f'catch_makeCalibtxt.txt.{run_number:05}.{count}').resolve()

    # Only the directory is resolved: resolving the link itself would
    # give the file that an old link points to, and unlink() below would
    # then remove that file instead of the link.
    link_dir = (script_dir.parent / 'hyps-geant4' / 'simulation').resolve()
    link_path = link_dir / 'lambda_decay_info.txt'

    if link_path.is_symlink():
        link_path.unlink()
    elif link_path.exists():
        raise FileExistsError(f'{link_path} is not a symbolic link; '
                              'it is not replaced')
    link_path.symlink_to(target_path)


# _____________________________________________________________________________
def program_simulation(run_number: int, switch: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    if switch == 0:
        work_dir = script_dir.parent / 'hyps-geant4' / 'simulation'
    elif switch == 1:
        work_dir = script_dir.parent / 'hyps-geant4' / 'analyzer'
    else:
        print("#E choose switch number [0/1]")
        return 1

    run_sim = run_number+100000

    try:
        subprocess.run(
            [f'./script/Submitter_analysis-tools.sh', str(run_sim)],
            cwd=work_dir,
            check=True
        )

    except subprocess.CalledProcessError as e:
        print(f'error: Submitter_analysis-tools.sh in {work_dir} faild '
              f'(exit code: {e.returncode})', file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: executable or working directory no found: {e}',
              file=sys.stderr)
        return 1

# _____________________________________________________________________________
def cat_file_cft(filename: str, run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'output' / 'txt' / f'run{run_number:05}'

    files = [
        Path(work_dir / f"{filename}_layer0"),
        Path(work_dir / f"{filename}_layer1"),
        Path(work_dir / f"{filename}_layer2"),
        Path(work_dir / f"{filename}_layer3"),
        Path(work_dir / f"{filename}_layer4"),
        Path(work_dir / f"{filename}_layer5"),
        Path(work_dir / f"{filename}_layer6"),
        Path(work_dir / f"{filename}_layer7"),
    ]

    output = Path(work_dir / f"{filename}")

    with output.open("wb") as f_out:
        for file in files:
            f_out.write(file.read_bytes())

# _____________________________________________________________________________
def cat_file(files: list[str], output: str, run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'output' / 'txt' / f'run{run_number:05}'

    files_path = [work_dir / file for file in files]

    output = Path(work_dir / f"{output}")

    with output.open("wb") as f_out:
        for file in files_path:
            f_out.write(file.read_bytes())

# _____________________________________________________________________________
def program_tag(program: str, run_number: int) -> None:
    script_dir = Path(__file__).resolve().parent.parent
    work_dir = script_dir.parent / 'param-maker' / 'TAG'

    try:
        subprocess.run(
            ['root', '-l', '-b', '-q',
             f'{program}.C({run_number})'],
             cwd=work_dir,
             check=True
        )
    except subprocess.CalledProcessError as e:
        print(f'error: make_tof_ud_param failed (exit code: {e.returncode})',
              file=sys.stderr)
        return 1
    except FileNotFoundError as e:
        print(f'error: root or macro not found: {e}',
              file=sys.stderr)
        return 1
