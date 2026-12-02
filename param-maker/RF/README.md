# RF Calibration

RF timing calibration (CId=1). Produces the RF TDC peak position
(HDPRM), the RF slewing/time-walk correction (HDPHC), and the RF bunch
interval used by other detectors' PHC fits (USER/BunchInterval).

## Generated Parameters
- HDPRM (CId=1, PlId=0): RF TDC peak position (p0), fixed slope (p1)
- HDPHC (CId=1, PlId=1): RF slewing correction vs T0 dE, Up/Down (UorD=0/1)
- USER: `BunchInterval` — the RF bunch spacing (ns) for the current
  accelerator filling pattern; written from config, not fitted

## Required Inputs
- Rootfile created by `UserHodoscope` (`run<run>_Hodoscope.root`)
  - For HDPRM/USER: 1 run, raw tree only (branch `rft`)
  - For HDPHC: a rootfile analyzed **after** the run's RF and T0 HDPRM
    have already been applied (needs the calibrated branches `nhT0`,
    `RF1st`, `udeT0`, `ddeT0`); more statistics is better — merge
    several runs by listing them in `param-maker/config/RF/RF_PHC_param.txt`
    (comma-separated `root_file`)

## Procedure
0. Run `UserHodoscope` ([details](#0-generate-rootfiles))
1. Execute `make_rf_param.C` ([details](#1-make-hdprm-and-user)) → HDPRM + USER
2. Check the fit result ([details](#2-check-the-fit-result))
3. Write HDPRM/USER into `param/` with `param_writer.sh`, then
   re-run `UserHodoscope` with the updated parameters
4. Execute `make_rf_phc_param.C` on the re-run rootfile ([details](#4-make-hdphc)) → HDPHC
5. Check the fit result, then write HDPHC with `param_writer.sh`

## How to Use

### 0. Generate rootfiles
Go to `hyps-analyzer` and run `UserHodoscope` for the target run,
with the conf file that matches the run's current parameters.
This produces `rootfile/run<run>/run<run>_Hodoscope.root`.

### 1. Make HDPRM and USER
```bash
python3 script/rf_01_rf_param.py <run_number>
```
This runs `make_rf_param.C` on `run<run>_Hodoscope.root` and writes:
- `output/txt/run<run>/run<run>_RF_HDPRM_TDC.txt`
- `output/txt/run<run>/run<run>_RF_USER_Bunch.txt`

The RF bunch interval is **not fitted**: it is read from
`param-maker/config/RF/rf_fit_conf.txt` (`bunch_interval`, in ns), together with
`peak_rank` (which TDC peak to fit, counted from the right) and the
other fit-window fractions. Before running, make sure
`bunch_interval` matches the accelerator filling pattern for this run
(see the `FILLING` table in `calib-run-map/RF.toml`: A/C/F/H-mode
etc. have different bunch spacings).

To write the results into `param/HDPRM/` and `param/USER/`:
```bash
./script/param_writer.sh <run_number> HDPRM RF   [input_run]
./script/param_writer.sh <run_number> USER  RF   [input_run]
```

### 2. Check the fit result
The fit result is plotted as a PNG file:
`output/pdf/run<run>/rf_full_run<run>.png`
(left pad: the fitted peak; right pad: the full TDC spectrum).

If the wrong peak was picked, adjust `peak_rank` in
`param-maker/config/RF/rf_fit_conf.txt` and re-run.

### 3. Re-run the analyzer
After writing the new RF HDPRM (and T0 HDPRM, if also updated) into
`param/`, re-run `UserHodoscope` for the same run so its output tree
carries the calibrated `RF1st`/`udeT0`/`ddeT0` branches that
`make_rf_phc_param.C` needs.

### 4. Make HDPHC
```bash
python3 script/rf_02_rf_phc_param.py <run_number>
```
This runs `make_rf_phc_param.C` on the **re-run** `run<run>_Hodoscope.root`
and writes `output/txt/run<run>/run<run>_RF_HDPHC.txt` (Up/Down
slewing correction, fit against T0 dE).

Fit settings (slewing fit range, number of dE slices, RF fold period,
etc.) are read from `param-maker/config/RF/RF_PHC_param.txt`; see the per-mode
blocks in that file (B/H/A-mode) for the values to uncomment when
switching filling pattern. To combine multiple runs for more
statistics, set `root_file` to a comma-separated list of
`run<run>_Hodoscope.root` filenames instead of calling the script.

The fit result is plotted as a PDF file:
`output/pdf/run<run>/rf_phc_run<run>.pdf`

To write the result into `param/HDPHC/`:
```bash
./script/param_writer.sh <run_number> HDPHC RF_PHC [input_run]
```
