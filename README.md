# analysis-tools

## Requirements

The scripts in `script/` run in the conda environment that is used for
the Analyzer. `script/module/calib_run_map.py` needs the `tomli` package in
that environment (Python 3.10 or older):

```bash
conda activate <your environment>
conda install tomli
```

## Installation

Clone this repository in the environment of
[Requirements](#requirements), and run `install.sh`:

```bash
git clone https://github.com/hyps-exp/analysis-tools.git
cd analysis-tools
./install.sh
```

`install.sh` makes the following three symbolic links at the top of
this repository.

- `hyps-analyzer`
- `param`
- `hyps-geant4`

It also copies the settings of the macros (fit ranges and so on) from
`param-maker/config/template/` to `param-maker/config/`, and builds the
programs of CATCH. The copies in `param-maker/config/` are the files
that the macros read. Edit them for your runs: git does not track them,
so your edits stay in your clone.

It can be run again at any time. A link or a file that already exists
is not changed. It is reported with `[WARN]` if it differs from the
default link or from the template.

To get the templates again, for example after the form of a template
was changed, run `./install.sh --overwrite-config`. It replaces your
files in `param-maker/config/` with the templates. A file that differs
from its template is moved to `param-maker/config/backup/` first, under
the same path, as `<name>.bak.<date>_<time>`, so you can write your
values again in the new file.

> [!NOTE]
> `install.sh` makes the links to the default places below. If your
> directories are in other places, make the links again by yourself,
> for example `ln -sfn <your directory> hyps-analyzer`.
>
> - `hyps-analyzer` points to `~/work/HYPS/hyps-analyzer/pro`
> - `param` points to `~/work/HYPS/param/pro`
> - `hyps-geant4` points to `~/work/HYPS/hyps-geant4/pro`

`output` and `rootfile` are symbolic links kept in this repository.
They point to the directories that everyone shares:

| link | points to | holds |
|---|---|---|
| `output` | `/group/had/sks/HYPS/param-maker_out/output` | the text and PDF files that the macros write |
| `rootfile` | `/group/had/sks/HYPS/param-maker_out/rootfile` | the ROOT files of the analyzer that the macros read |

> [!CAUTION]
> Do not make or change `output` and `rootfile` by yourself.
>
> If you already have a directory named `output` or `rootfile` here,
> move it away before `git pull`: git replaces it with the link and
> removes the files in it without a warning.

`script/do_run.sh` writes the real paths of `hyps-analyzer` and `param`
into the runlist that it makes from `runlist_template.yml`, so the
template has no path to edit.

## Calibration run map

`calib-run-map/<detector>.toml` tells, for each parameter of one
detector, which runs are analyzed to make it and for which runs it is
used. See [calib-run-map/README.md](calib-run-map/README.md) for how to
write and check a map.

Read the maps through `script/module/calib_run_map.py`, not by parsing the
files, so that the file format can change without changing the scripts.
The first argument is the detector name, that is, the file name without
`.toml`:

```python
from module.calib_run_map import CalibRunMapError, find_entry

try:
    entry = find_entry('TOF', 'HDPHC', 7005)   # the entry used for run 7005
except CalibRunMapError as e:           # the map is wrong, or no entry covers 7005
    sys.exit(f'error: {e}')

entry.valid_from, entry.valid_to        # runs that use the parameter (valid_to is None if written as -1)
entry.is_open_ended                     # True if valid_to is None
entry.filename_run                      # run number for the name of the output file
entry.input_first, entry.input_last     # runs to analyze
entry.input_runs                        # the same, as a list of runs
entry.pedestal_run                      # pedestal run (None if the entry has no pedestal_run)
```

`load_map('TOF')` returns all the entries of a map as
`{parameter name: [entry, ...]}`.

## Writing calibration parameters

`script/param_writer.py` (or the `script/param_writer.sh` wrapper)
writes the output of the scripts above into the shared `param/<TYPE>/`
file for a run, instead of editing it by hand:

```bash
./script/param_writer.sh <run_number> <param_type> <detector> [input_run]
```

- `run_number`: the run whose param file to write (its `filename_run`).
- `param_type`/`detector`: which calibration to write; currently
  implemented (see `SOURCES` in `param_writer.py`):
  - `HDPRM`: `RF`, `T0`, `TOF_raw`, `TOF_col`, `CATCH_TDC`, `CFT_LG`,
    `CFT_Calib`, `TAG_PL`, `TAG_SF`
  - `HDPHC`: `CFT_PHC`, `TOF_PHC`, `TOF_PHC_col`, `RF_PHC`
  - `USER`: `RF` (bunch interval)
  - `DCTDC`, `DCDRFT`: `SDC`
  - `CFTPED`: `CFT_Ped`
  - `CFTPOS`: `CFT_Pos_1`, `CFT_Pos_2`, `CFT_Pos_3`
  - `BGOCALIB`: `BGO_Calib`
  - `CATCHPID`: `CATCH_PID`
- `input_run` (optional): the run that was analyzed to make the
  calibration. When omitted, it is looked up in
  `calib-run-map/<detector's toml>.toml` for `run_number`.

The target file under `param/<param_type>/` must already exist;
`param_writer.py` never creates one, it only replaces matching lines
(or, for the `cp`-method entries above, copies the source file onto
it).

## Directory Structure

```
analysis-tools/
├── README.md
├── .gitignore
├── install.sh              # make the symbolic links, copy the settings of the macros and build the programs of CATCH
├── production.lst          # production runs, one run number in a line
├── runlist_template.yml    # runlist for runmanager without runs; script/do_run.sh copies it for each job
├── calib-run-map/          # calibration run maps, one TOML file for each detector
├── images/                 # images shown in the README files
├── param-maker/            # macros and programs that make the parameters
│   ├── CATCH/              # C++ programs; install.sh builds them
│   ├── config/             # settings read by the macros (fit ranges, coefficients); your copies, not tracked by git
│   │   └── template/       # templates of the settings, tracked by git; install.sh copies them to config/
│   ├── include/            # headers shared by the macros and the programs
│   ├── RF/
│   ├── SDC/
│   ├── T0/
│   ├── TAG/
│   └── TOF/
├── script/                 # scripts to run
│   └── module/             # modules imported by the scripts (not run as commands)
├── hyps-analyzer           # symbolic link (ex. ~/work/HYPS/hyps-analyzer/pro)
├── param                   # symbolic link (ex. ~/work/HYPS/param/pro)
├── output                  # symbolic link in this repository, to the shared directory
├── rootfile                # symbolic link in this repository, to the shared directory
└── hyps-geant4             # symbolic link (ex. ~/work/HYPS/hyps-geant4/pro)
```
