#!/usr/bin/env python3
"""List required raw-data runs and request staging of tape-only files.

Usage: stage_from_tape.py <production|counter|sdc|catch> <first> [last]
An omitted last means first. For calibration keys the supplied interval
selects valid_runs, not input_runs. Missing rawdata files are skipped.
Exit codes: 0 = all remaining files on disk,
1 = error, 2 = staging required (also for --dry-run or existing requests).
"""

import argparse
import os
import subprocess
import sys
import tempfile
from datetime import datetime

from module.calib_run_map import MAX_RUN, load_map, return_production_run

RAW_TEMPLATE = "/ghi/fs02/had/sks/HYPS/rawdata/run{run:05d}.dat"
BOOKMARK_TEMPLATE = "/ghi/fs02/had/sks/HYPS/rawdata/bookmark/run{run:05d}_bookmark.dat"

REQUEST_DIR = "/ghi/fs02/hstage/requests"
MAX_REQUEST_ENTRIES = 10000
# TAGPL/TAGSF share T0's calibration map.
KEY_MAPS = {
    "counter": ("TOF", "RF", "T0"),
    "sdc": ("SDC",),
    "catch": ("CATCH",),
}
DISK_STATUSES = ("G", "GP", "B", "BP")


def select_runs(key, run_start, run_end):
    """Return sorted, unique input/pedestal/hyps runs for valid_runs overlap."""
    if not 0 <= run_start <= run_end <= MAX_RUN:
        raise ValueError(f"expected 0 <= first <= last <= {MAX_RUN}")

    if key == "production":
        return sorted(set(return_production_run(run_start, run_end)))
    if key not in KEY_MAPS:
        raise ValueError(f"unsupported key: {key}")

    runs = set()
    for detector in KEY_MAPS[key]:
        for entries in load_map(detector).values():
            for entry in entries:
                if entry.valid_from > run_end:
                    continue
                if entry.valid_to is not None and entry.valid_to < run_start:
                    continue
                runs.update(entry.input_runs)
                for run in (entry.pedestal_run, entry.hyps_run):
                    if run is not None:
                        runs.add(run)
    return sorted(runs)


def ghils_status(path):
    # stat reads metadata even for tape-only files; it does not recall data.
    # Only ENOENT with an accessible parent means a missing run. Permission
    # errors or an unavailable rawdata directory must not be skipped.
    try:
        os.stat(path)
    except FileNotFoundError:
        try:
            os.stat(os.path.dirname(path))
        except OSError:
            return "UNKNOWN"
        return "MISSING"
    except OSError:
        return "UNKNOWN"

    try:
        out = subprocess.check_output(
            ["ghils", path],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, OSError):
        return "UNKNOWN"

    tokens = out.strip().split()
    if len(tokens) != 2 or tokens[1] != path:
        return "UNKNOWN"
    return tokens[0]


def need_stage(status):
    return status in ["H", "HP"]


def existing_request_files(paths):
    """Find exact paths in active requests, regardless of key or interval.

    Requests already moved into done/ are not active requests. Another
    user's unreadable request is reported but cannot be checked.
    """
    remaining = set(paths)
    found = {}
    with os.scandir(REQUEST_DIR) as requests:
        for request in requests:
            if not request.is_file(follow_symlinks=False):
                continue
            try:
                with open(request.path, errors="replace") as source:
                    for line in source:
                        path = line.strip()
                        if path in remaining:
                            found[path] = request.path
                            remaining.remove(path)
            except FileNotFoundError:
                # The hstage service can move a request while we scan it.
                continue
            except PermissionError:
                print(f"WARNING: cannot check request: {request.path}",
                      file=sys.stderr)
            if not remaining:
                break
    return found


def write_requests(paths, key, run_start, run_end, dry_run=False):
    """Publish complete lists, with at most 10,000 paths per request."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    prefix = (f"hstage_request_{key}_run{run_start:05d}_{run_end:05d}_"
              f"{timestamp}_{os.getpid()}")
    for part, start in enumerate(range(0, len(paths), MAX_REQUEST_ENTRIES), 1):
        request_file = os.path.join(REQUEST_DIR, f"{prefix}_{part:03d}.lst")
        if dry_run:
            print(f"Dry run. Request file would be: {request_file}")
            continue
        # Keep the unfinished list in a private subdirectory. Publishing a
        # hard link is atomic, never overwrites a request, and exposes only
        # a complete file to the staging service.
        with tempfile.TemporaryDirectory(prefix=".hyps_stage_",
                                         dir=REQUEST_DIR) as temporary:
            temporary_file = os.path.join(temporary, "request.lst")
            with open(temporary_file, "x") as output:
                for path in paths[start:start + MAX_REQUEST_ENTRIES]:
                    output.write(path + "\n")
                # The service must be able to read the published list even
                # when the caller uses a restrictive umask (e.g. 077).
                os.fchmod(output.fileno(), 0o644)
            os.link(temporary_file, request_file)
        print(f"Created hstage request: {request_file}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=("production", *KEY_MAPS))
    parser.add_argument("run_start", type=int)
    parser.add_argument("run_end", type=int, nargs="?",
                        help="inclusive last run (default: run_start)")
    parser.add_argument("--dry-run", action="store_true",
                        help="list runs and status without creating requests")
    args = parser.parse_args(argv)
    if args.run_end is None:
        args.run_end = args.run_start

    try:
        runs = select_runs(args.key, args.run_start, args.run_end)
        if not runs:
            raise ValueError(f"no input runs for {args.key} in valid-run "
                             f"interval {args.run_start}..{args.run_end}")
        print(f"Selected runs ({len(runs)}):")
        print(" ".join(f"{run:05d}" for run in runs))

        stage_list = []
        errors = []
        missing_runs = []
        available_runs = []
        for run in runs:
            path = RAW_TEMPLATE.format(run=run)
            status = ghils_status(path)
            print(f"{status} {path}")
            if status == "MISSING":
                missing_runs.append(run)
                continue
            if need_stage(status):
                stage_list.append(path)
            elif status not in DISK_STATUSES:
                errors.append(path)
                continue
            available_runs.append(run)

        if missing_runs:
            print(f"Skipped missing runs ({len(missing_runs)}):")
            print(" ".join(f"{run:05d}" for run in missing_runs))

        # Check the whole selection before registering any request.
        if errors:
            raise ValueError(f"cannot determine residency for {len(errors)} "
                             "file(s); no staging requests created")
        if not available_runs:
            raise ValueError("no existing rawdata files remain after excluding "
                             "missing runs; no staging requests created")
        print(f"Available runs ({len(available_runs)}):")
        print(" ".join(f"{run:05d}" for run in available_runs))
        if not stage_list:
            print("All existing files are on disk.")
            return 0

        print(f"Files need staging ({len(stage_list)}):")
        for path in stage_list:
            print(path)

        existing = existing_request_files(stage_list)
        for path in stage_list:
            if path in existing:
                print(f"Already requested: {path} ({existing[path]})")
        pending = [path for path in stage_list if path not in existing]
        if pending:
            write_requests(pending, args.key, args.run_start, args.run_end,
                           dry_run=args.dry_run)
        else:
            print("All tape-only files already have active requests.")
        print("Staging is still required; files are not yet all on disk.")
        return 2
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
