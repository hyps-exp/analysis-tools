# TOF Calibration

TOF Up/Down ADC/TDC calibration (CId=14), plus two further passes
that refine the absolute timing and time-walk using tracking
(`HypsTracking.root`): an absolute-timing offset folded into HDPRM
("ttof-stof"), and a time-walk (PHC) correction with its own
absolute-timing offset folded into HDPHC ("ttof-cstof").

## Generated Parameters
- HDPRM (CId=14), from `Hodoscope.root` (steps 1-2):
  ADC pedestal/MIP and TDC peak+slope, per segment/Up-Down
- HDPRM (CId=14), from `HypsTracking.root` (step 3, "ttof-stof"):
  replaces the TDC p0 with a track-based absolute-timing offset
  (p1 is always rewritten to the fixed TDC slope)
- HDPHC (CId=14), from `HypsTracking.root` (step 4, PHC):
  Up/Down time-walk slewing correction (p0,p1,p2), per segment
- HDPHC (CId=14), from `HypsTracking.root` (step 5, "ttof-cstof"):
  keeps step 4's p0/p1 and refits only p2 (absolute offset)

## Required Inputs
- `run<run>_Hodoscope.root` (`UserHodoscope`) — steps 1-2
- `run<run>_HypsTracking.root` (tracking analyzer) — steps 3-5; needs
  reconstructed tracks (vertex z, target-angle beam-veto cuts,
  `tTofCalc[idx]` per mass hypothesis: 0=e,1=π,2=K,3=p)
- step 3 also needs step 1's output file; step 5 also needs step 4's
  output file (both under `output/txt/run<run>/`)

## Procedure
0. Run `UserHodoscope` and the tracking analyzer ([details](#0-generate-rootfiles))
1. Execute `make_tof_ud_param.C` ([details](#1-tdc-updown))
2. Execute `make_TOF_ADC_param.C` ([details](#2-adc-pedestalmip)) → write steps 1+2 as HDPRM
3. Execute `make_tof_ttof-stof_param.C` ([details](#3-absolute-timing-ttof-stof)) — needs step 1's output
4. Execute `update_PHC_TOF.C` ([details](#4-time-walk-phc)) → write as HDPHC
5. Execute `make_tof_ttof-cstof_param.C` ([details](#5-absolute-timing-ttof-cstof)) — needs step 4's output
6. Re-run the analyzer if a later step needs the updated parameters ([details](#6-re-run-the-analyzer))

## How to Use

### 0. Generate rootfiles
Go to `hyps-analyzer`, run `UserHodoscope` for the run, and also run
the tracking analyzer to produce `run<run>_HypsTracking.root` (needed
from step 3 on). Use the conf file that matches the run's current
parameters.

### 1. TDC (Up/Down)
```bash
python3 script/tof_01_tdc_param.py <run_number>
```
Writes `output/txt/run<run>/run<run>_TOF_HDPRM_TDC.txt` (p0=TDC peak,
p1=slope, per segment/Up-Down).
PDF: `output/pdf/run<run>/tof_ud_calib_up_run<run>.pdf` and `..._dn_run<run>.pdf`.

### 2. ADC (pedestal/MIP)
```bash
python3 script/tof_02_adc_param.py <run_number>
```
Per-segment/Up-Down MIP fit ranges come from
`param-maker/config/TOF/tof_mip_fit_range.txt` (`seg ud fit_min fit_max`); edit
it if a segment's peak is fit incorrectly, then re-run.
Writes `output/txt/run<run>/run<run>_TOF_HDPRM_ADC.txt`.
PDF: `output/pdf/run<run>/make_TOF_ADC_param_<run>.pdf`.

Write steps 1+2 together into `param/HDPRM/`:
```bash
./script/param_writer.sh <run_number> HDPRM TOF_raw [input_run]
```

### 3. Absolute timing (ttof-stof)
```bash
python3 script/tof_03_ttof_stof_param.py <run_number>
```
Needs step 1's `run<run>_TOF_HDPRM_TDC.txt` as input, and
`run<run>_HypsTracking.root`. Writes the same CId/PlId/SegId/UorD key
as step 1, but p0 is replaced by the fitted absolute-timing offset
(p1 is always rewritten to the fixed TDC slope; the input file's p1
is ignored): `output/txt/run<run>/run<run>_TOF_HDPRM_ttof-stof.txt`.
PDF: `output/pdf/run<run>/tof_abs_fit_stof_run<run>.pdf`.

Write into `param/HDPRM/` (overwrites just the TDC p0 lines from step 1+2):
```bash
./script/param_writer.sh <run_number> HDPRM TOF_col [input_run]
```

### 4. Time-walk (PHC)
```bash
python3 script/tof_04_phc_param.py <run_number>
```
Needs `run<run>_HypsTracking.root`. Writes
`output/txt/run<run>/run<run>_TOF_HDPHC.txt` (Up/Down slewing
p0/p1/p2 per segment).
PDF: `output/pdf/run<run>/update_PHC_TOF_<run>.pdf`.

Write into `param/HDPHC/`:
```bash
./script/param_writer.sh <run_number> HDPHC TOF_PHC [input_run]
```

### 5. Absolute timing (ttof-cstof)
```bash
python3 script/tof_05_ttof_cstof_param.py <run_number>
```
Needs step 4's `run<run>_TOF_HDPHC.txt` as input, and
`run<run>_HypsTracking.root`. Keeps p0/p1 from step 4 and refits only
p2 (the absolute offset) against cstof-tTofCalc:
`output/txt/run<run>/run<run>_TOF_HDPHC_ttof-cstof.txt`.
PDF: `output/pdf/run<run>/tof_abs_fit_cstof_run<run>.pdf`.

Write into `param/HDPHC/` (overwrites just the p2 lines from step 4):
```bash
./script/param_writer.sh <run_number> HDPHC TOF_PHC_col [input_run]
```

### 6. Re-run the analyzer
After writing the updated HDPRM/HDPHC into `param/`, re-run
`UserHodoscope`/the tracking analyzer if a later calibration step (or
another detector's calibration) needs the updated TOF parameters
applied.
