"""Read the per-filling-mode table out of an RF config file.

param-maker/config/RF/rf_fit_conf.txt and RF_PHC_param.txt each hold a
table with one row per filling-pattern mode (A/B/C/D/E/F/H; see
FILLING_PATTERNS in calib_run_map.py):

    mode  bunch_interval
    A     23.6
    B     1.966
    ...

Since calib-run-map/RF.toml's FILLING table already says which mode a
run uses (find_entry('RF', 'FILLING', run).pattern), resolve() reads
the row for that mode straight out of the file.

Use from a script in script/:
    from module.rf_mode_config import resolve
    values = resolve(conf_path, mode, ['bunch_interval'])
    bunch_interval = values['bunch_interval']
"""

from pathlib import Path


# _____________________________________________________________________________
def parse_modes(path: Path) -> dict[str, dict[str, float]]:
    """Return {key: {mode_letter: value}} from the 'mode <key>...'
    table(s) in path. A table starts at a line whose first word is
    'mode' (naming the following columns) and ends at the first blank
    line or line whose first word is not one of that row's columns
    worth of fields; lines outside a table are ignored."""
    table: dict[str, dict[str, float]] = {}
    header: list[str] = []
    for raw_line in Path(path).read_text().splitlines():
        line = raw_line.split('#', 1)[0].strip()
        if not line:
            header = []
            continue
        parts = line.split()
        if parts[0] == 'mode':
            header = parts[1:]
            continue
        if header and len(parts) == len(header) + 1:
            mode, values = parts[0], parts[1:]
            try:
                values = [float(v) for v in values]
            except ValueError:
                header = []
                continue
            for key, value in zip(header, values):
                table.setdefault(key, {})[mode] = value
        else:
            header = []
    return table


# _____________________________________________________________________________
def resolve(path: Path, mode: str, keys) -> dict[str, float]:
    """Return {key: value} of mode for each of keys.

    Exit with a clear error if a key has no column in path's table,
    or the table has no row for mode.
    """
    table = parse_modes(path)
    result = {}
    for key in keys:
        per_mode = table.get(key)
        if not per_mode:
            raise ValueError(f'{path} has no {key!r} column in its mode table')
        if mode not in per_mode:
            raise ValueError(
                f'{path} has no row for mode {mode!r} '
                f'(has: {", ".join(sorted(per_mode))})')
        result[key] = per_mode[mode]
    return result
