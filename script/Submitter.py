#!/usr/bin/env python3
"""Launch do_run.sh in parallel tmux sessions and wait for their results.

    python3 Submitter.py 7035 DC_make
"""

import argparse
import fcntl
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from module.catch_module import check_directory
from module.calib_run_map import find_entry, param_filename, return_production_run
from make_runlist import return_confname

TARGET_SCRIPT = Path(__file__).resolve().with_name("do_run.sh")


# _____________________________________________________________________________
def build_params(number: int, key: str):
    if key == "DC_make":
        entry = find_entry("SDC", "DCTDC", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["SdcInTracking", first_run, last_run, dir_run, "others"], ["SdcOutTracking", first_run, last_run, dir_run, "others"], None
    elif key == "DC_check":
        entry = find_entry("SDC", "DCTDC", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        hyps_run = entry.hyps_run
        return dir_run, ["SdcInTracking", first_run, last_run, dir_run, "others"], ["SdcOutTracking", first_run, last_run, dir_run, "others"], ["HypsTracking", hyps_run, hyps_run, dir_run, "production"]
    elif key == "Counter_hodo":
        entry = find_entry("T0", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        pedestal_run = entry.pedestal_run
        return (dir_run,
                ["Hodoscope", first_run, last_run, dir_run, "production"],
                ["Hodoscope_pedrun", pedestal_run, pedestal_run, dir_run, "others"],
                None)
    elif key == "RF_phc":
        entry = find_entry("RF", "HDPHC", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["Hodoscope", first_run, last_run, dir_run, "production"], None, None
    elif key == "TOF_hodo_1run":
        entry = find_entry("TOF", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["Hodoscope", first_run, last_run, dir_run, "production"], None, None
    elif key == "TOF_hyps_1run":
        entry = find_entry("TOF", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["HypsTracking", first_run, last_run, dir_run, "production"], None, None
    elif key == "TOF_hyps_2run":
        entry = find_entry("TOF", "HDPHC", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = min(entry.input_first + 1, entry.input_last)
        return dir_run, ["HypsTracking", first_run, last_run, dir_run, "production"], None, None
    elif key == "TOF_phc":
        entry = find_entry("TOF", "HDPHC", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["HypsTracking", first_run, last_run, dir_run, "production"], None, None
    elif key == "CATCH_hodo":
        entry = find_entry("CATCH", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.filename_run
        last_run = entry.filename_run
        return dir_run, ["CFT", first_run, last_run, dir_run, "production"], ["BGO", first_run, last_run, dir_run, "production"], None
    elif key == "CFT_ped":
        entry = find_entry("CATCH", "CFTPED", number)
        dir_run = entry.filename_run
        first_run = entry.filename_run
        last_run = entry.filename_run
        return dir_run, ["CFT", first_run, last_run, dir_run, "others"], None, None
    elif key == "CFT_pos":
        entry = find_entry("CATCH", "CFTPOS", number)
        dir_run = entry.filename_run
        first_run = entry.filename_run
        last_run = entry.filename_run
        return dir_run, ["CFTTrackingCosmic", first_run, last_run, dir_run, "others"], None, None
    elif key == "CFT_phc":
        entry = find_entry("CATCH", "HDPHC", number)
        dir_run = entry.filename_run
        first_run = entry.filename_run
        last_run = entry.filename_run
        return dir_run, ["CFTTracking", first_run, last_run, dir_run, "production"], None, None
    elif key == "CATCH_pid":
        entry = find_entry("CATCH", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.filename_run
        last_run = entry.filename_run
        return dir_run, ["CATCH", first_run, last_run, dir_run, "production"], None, None
    elif key == "CFT_mip":
        entry = find_entry("CATCH", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["MIPCFT", first_run, last_run, dir_run, "production"], None, None
    elif key == "CATCH_ene":
        entry = find_entry("CATCH", "HDPRM", number)
        dir_run = entry.filename_run
        first_run = entry.input_first
        last_run = entry.input_last
        return dir_run, ["GammaCATCHHypsTracking", first_run, last_run, dir_run, "production"], None, None
    else:
        raise ValueError(f"Unsupported key: {key}")


# _____________________________________________________________________________
def prepare_jobs(*lists):
    jobs = []
    for data in lists:
        if data is None:
            continue
        if not isinstance(data, (list, tuple)) or len(data) != 5:
            raise ValueError("Each job must contain [program, first_run, last_run, output_name, run_type]")
        program, first, last, output, run_type = data
        if not isinstance(program, str) or not program or any(c.isspace() for c in program):
            raise ValueError(f"Invalid program: {program!r}")
        if (type(first) is not int or type(last) is not int or
                first < 0 or last < first):
            raise ValueError(f"Invalid input run range: {first!r}..{last!r}")
        if type(output) is not int or output < 0:
            raise ValueError("Output run must be a nonnegative integer")
        if run_type not in ("production", "others"):
            raise ValueError(f"Invalid run type: {run_type!r}")
        jobs.append(list(data))
    if not jobs:
        raise ValueError("No jobs to launch")
    return jobs


# _____________________________________________________________________________
def check_inputs(jobs):
    checked = set()
    for program, first, last, output, run_type in jobs:
        runs = (return_production_run(first, last) if run_type == "production"
                else range(first, last + 1))
        if not runs:
            raise ValueError(f"No {run_type} runs in {first}..{last}")
        for run in runs:
            if run not in checked:
                if return_confname(run) is None:
                    raise ValueError(f"No conf.txt entry covers run {run}")
                checked.add(run)


# _____________________________________________________________________________
def read_job_status(job):
    try:
        with job["status_path"].open() as f:
            # runmanager also locks this file while writing it.
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                data = json.load(f)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except (OSError, ValueError) as error:
        return False, f"Cannot read status file: {error}"

    if not isinstance(data, dict):
        return False, "Invalid status file format"

    all_done = bool(job["runs"])
    messages = []
    for run in job["runs"]:
        entry = data.get(str(run))
        if not isinstance(entry, dict):
            all_done = False
            messages.append(f"run{run:05d}: Status not yet available")
            continue
        status = entry.get("stat", "UNKNOWN")
        progress = entry.get("prog", "?")
        total = entry.get("nseg", "?")
        messages.append(f"run{run:05d}: {status} ({progress}/{total})")
        if status != "DONE":
            all_done = False
    return all_done, "; ".join(messages)


# _____________________________________________________________________________
def wait_jobs(jobs):
    pending = list(jobs)
    previous = {}
    failed = []
    while pending:
        for job in pending[:]:
            session = job["session"]
            result = subprocess.run(
                ["tmux", "has-session", "-t", session],
                capture_output=True, text=True,
            )
            if result.returncode not in (0, 1):
                raise RuntimeError(
                    f"Failed to check tmux session: {result.stderr.strip()}"
                )
            running = result.returncode == 0
            all_done, message = read_job_status(job)
            display = message
            if not running:
                display = ("Completed (ROOT files merged)" if all_done else
                           f"Successful completion could not be confirmed: {message}")
            if previous.get(session) != display:
                print(f'[{job["program"]}] {display}', flush=True)
                previous[session] = display
            if not running:
                pending.remove(job)
                if not all_done:
                    failed.append(job)
        if pending:
            time.sleep(5)
    if failed:
        print("Successful completion could not be confirmed for the following jobs:", file=sys.stderr)
        for job in failed:
            print(f'  {job["program"]}: {job["status_path"]}', file=sys.stderr)
        return 1
    print("All jobs completed successfully.", flush=True)
    return 0


# _____________________________________________________________________________
def launch_tmux(run, *lists, dry_run=False):
    jobs = prepare_jobs(*lists)
    worker = TARGET_SCRIPT
    if not worker.is_file():
        raise FileNotFoundError(worker)
    if not dry_run:
        check_inputs(jobs)
        if shutil.which("tmux") is None:
            raise ValueError("tmux was not found")
    batch = uuid4().hex[:8]
    worker_path = os.pathsep.join(dict.fromkeys(os.get_exec_path()))
    # The analyzer is found through the symbolic link hyps-analyzer at
    # the top of this repository (see README.md).
    runmanager_dir = (worker.parent.parent / "hyps-analyzer" / "runmanager").resolve()
    if not dry_run and not runmanager_dir.is_dir():
        raise ValueError(
            f"{runmanager_dir} is not a directory; make a symbolic link named "
            "hyps-analyzer at the top of this repository to the directory "
            "of the analyzer that has bin/ and runmanager/")
    launched = []
    for i, data in enumerate(jobs, start=1):
        program, first, last, output, run_type = data
        session = f"job_{run}_{batch}_{i}"
        runlist_name = (f"runlist_{program}_{run_type}_"
                        f"{first}_{last}_{batch}_{i}.yml")
        command = shlex.join([
            "env", f"PATH={worker_path}",
            f"PYTHON_EXECUTABLE={sys.executable}",
            f"SUBMITTER_RUNLIST_NAME={runlist_name}", "bash", str(worker),
            *(str(value) for value in data),
        ])
        if dry_run:
            print(shlex.join(["bash", str(worker), *(str(value) for value in data)]))
            continue
        runs = (list(return_production_run(first, last)) if run_type == "production"
                else list(range(first, last + 1)))
        if not runs:
            raise ValueError(f"No {run_type} runs in {first}..{last}")
        try:
            subprocess.run([
                "tmux", "new-session", "-d", "-s", session,
                "-c", str(worker.parent), command,
            ], check=True)
        except (OSError, subprocess.CalledProcessError):
            # Already launched workers keep running if a later launch fails.
            if launched:
                print("Launch failed. Waiting for already launched jobs to finish.",
                      file=sys.stderr, flush=True)
                wait_jobs(launched)
            raise
        launched.append({
            "program": program,
            "session": session,
            "runs": runs,
            "status_path": runmanager_dir / "stat"
                           / Path(runlist_name).with_suffix(".json").name,
        })
        print("start session:", session, flush=True)
    return launched


# _____________________________________________________________________________
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("run", type=int, help="Enter a run number")
    parser.add_argument("key", type=str, help="Enter a key \n""e.g., Counter_hodo, RF_phc, DC_make, DC_check, TOF_hodo_1run, TOF_hyps_1run, TOF_phc, CATCH_hodo, CFT_ped, CFT_pos, CFT_phc, CATCH_pid, CFT_mip, CATCH_ene")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without starting jobs")
    args = parser.parse_args()
    if(args.key == "TOF_hyps_1run"):
        flag = "TOF"
    else:
        flag = "other"
    # conf.sh is next to this script; it is given by its full path so
    # that this script can be started from any directory.
    subprocess.run(["bash", str(TARGET_SCRIPT.with_name("conf.sh")),
                    str(args.run), flag], check=True)
    try:
        output_name, *lists = build_params(args.run, args.key)
        check_directory(output_name)
        jobs = launch_tmux(args.run, *lists, dry_run=args.dry_run)
        time.sleep(10)
        if not args.dry_run:
            raise SystemExit(wait_jobs(jobs))
    except KeyboardInterrupt:
        print("\nMonitoring stopped. Processes in tmux and submitted jobs will continue running.",
              file=sys.stderr)
        raise SystemExit(130)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Error: {error}\n")


# _____________________________________________________________________________
if __name__ == "__main__":
    sys.exit(main())
