#!/usr/bin/env python3
"""Check the format of a calibration run map and print it.

A calibration run map is calib-run-map/<detector>.toml. How to write it
is described in calib-run-map/README.md. The map is read with
script/module/calib_run_map.py, which checks it while reading.

If the map is correct, its entries are printed. If not, one line tells
the file, the parameter and the number of the entry, and the exit code
is 1.

Examples (from the top of the repository):
    ./script/check_map_format.py calib-run-map/TOF.toml
    ./script/check_map_format.py calib-run-map/TOF.toml HDPHC
    ./script/check_map_format.py calib-run-map/TOF.toml HDPHC -r 7005
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Optional

from module.calib_run_map import (CalibRunMapError, Entry, OPEN_ENDED,
                                  find_entry, load_map_and_same_as)


# _____________________________________________________________________________
def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    # required
    parser.add_argument('map_file',
                        help='path of the map to check, such as '
                             'calib-run-map/TOF.toml')
    # optional
    parser.add_argument('param', nargs='?', default=None,
                        help='parameter name such as HDPRM '
                             '(default: all in the file)')
    parser.add_argument('-r', '--run', type=int, default=None,
                        help='print only the entry used for this run '
                             '(needs param)')
    return parser.parse_args(argv)


# _____________________________________________________________________________
def print_entries(param: str, entries: list[Entry],
                  same_as: Optional[str] = None) -> None:
    """Print the entries of param as a table."""
    def text(value: Any) -> Any:
        return '-' if value is None else value

    print(f'[{param}]' + (f' (same as {same_as})' if same_as else ''))
    print(f'  {"valid_from":>10} {"valid_to":>8} {"filename_run":>12} '
          f'{"input_first":>11} {"input_last":>10} '
          f'{"pedestal_run":>12} {"hyps_run":>8} {"pattern":>7}')
    for e in entries:
        valid_to = OPEN_ENDED if e.is_open_ended else e.valid_to
        print(f'  {e.valid_from:>10} {valid_to:>8} {e.filename_run:>12} '
              f'{text(e.input_first):>11} {text(e.input_last):>10} '
              f'{text(e.pedestal_run):>12} {text(e.hyps_run):>8} {text(e.pattern):>7}')


# _____________________________________________________________________________
def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    if args.run is not None and args.param is None:
        print('error: --run needs param', file=sys.stderr)
        return 1

    map_file = Path(args.map_file)
    if map_file.suffix != '.toml':
        print(f'error: {args.map_file} is not the path of a map; give '
              'a path such as calib-run-map/TOF.toml', file=sys.stderr)
        return 1
    detector, map_dir = map_file.stem, map_file.parent

    try:
        if args.run is not None:
            entry = find_entry(detector, args.param, args.run, map_dir)
            print_entries(args.param, [entry])
            return 0

        entries, same_as = load_map_and_same_as(detector, map_dir)
        if args.param is not None and args.param not in entries:
            print(f'error: {map_file} has no {args.param}',
                  file=sys.stderr)
            return 1
    except CalibRunMapError as e:
        print(f'error: {e}', file=sys.stderr)
        return 1

    for param, items in entries.items():
        if args.param in (None, param):
            print_entries(param, items, same_as.get(param))
    return 0


# _____________________________________________________________________________
if __name__ == '__main__':
    sys.exit(main())
