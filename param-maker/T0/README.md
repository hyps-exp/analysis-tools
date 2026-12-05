# T0 Calibration

T0 ADC/TDC calibration (CId=11). Produces HDPRM: for each side
(Up/Down), the ADC pedestal and MIP peak, and the TDC peak position
with a fixed slope.

## Generated Parameters
- HDPRM (CId=11, PlId=0, SegId=0):
  - AorT=0 (ADC), UorD=0/1 (Up/Down): p0=pedestal, p1=MIP peak
  - AorT=1 (TDC), UorD=0/1 (Up/Down): p0=T0 TDC peak (updated), p1=slope (fixed)

## Required Inputs
Two rootfiles for the **same run number**, both created by `UserHodoscope`:
- `run<run>_Hodoscope.root` — the physics run; used for the TDC peak
  fit and the ADC MIP fit
- `run<run>_Hodoscope_pedrun.root` — a dedicated pedestal run; used
  only for the ADC pedestal fit (no beam, so the ADC spectrum is pure
  pedestal)

Both files must sit under `rootfile/run<run>/` for the same `<run>`.

## Procedure
0. Run `UserHodoscope` for the physics run and its pedestal run
   ([details](#0-generate-rootfiles))
1. Execute `update_T0_param.C` ([details](#1-make-hdprm))
2. Check the fit result ([details](#2-check-the-fit-result))
3. Write HDPRM with `param_writer.sh`, then re-run `UserHodoscope`
   with the updated parameters if other calibrations depend on it
   ([details](#3-re-run-the-analyzer))

## How to Use

### 0. Generate rootfiles
Go to `hyps-analyzer` and run `UserHodoscope` for the physics run,
and `UserHodoscope_pedrun` for the dedicated pedestal run, with the
conf file that matches the run's current parameters. Place both
resulting rootfiles under `rootfile/run<run>/` (same run number) as
`run<run>_Hodoscope.root` and `run<run>_Hodoscope_pedrun.root`.

### 1. Make HDPRM
```bash
python3 script/t0_01_update_param.py <run_number>
```
This runs `update_T0_param.C` on both rootfiles and writes
`output/txt/run<run>/run<run>_T0_HDPRM_ADC_TDC.txt`.

The fit ranges and fallback values are read from
`param-maker/config/T0/t0_fit_conf.txt`:
- **TDC**: by default (`tdc_fit_lo/hi_up/dn` all `0`), auto peak-find
  + two-pass Gaussian fit (seeds from the histogram's FWHM, then
  refines within ±`tdc_nsigma`σ, `2.5` by default). Set a real range
  (`lo < hi`) on both Up and Down to force a fixed fit range instead.
- **ADC pedestal/MIP**: fixed Gaussian fit windows, by default
  `ped=[150,250]/[180,300]` and `mip=[330,430]/[430,530]` for
  Up/Down (`adc_ped_lo/hi_up/dn`, `adc_mip_lo/hi_up/dn`).
- **Fallback values** (`tmpl_adc_ped/mip_up/dn`, `tmpl_tdc_up/dn`):
  used only when the corresponding fit fails, so the output file is
  still complete.

For a one-off override without editing the config file, call the
macro directly with an `adc_range_str` of
`"ped_lo_up,ped_lo_dn,ped_hi_up,ped_hi_dn,mip_lo_up,mip_lo_dn,mip_hi_up,mip_hi_dn"`
and/or a `tdc_range_str` of `"lo_up,lo_dn,hi_up,hi_dn"`; either takes
priority over the config file.

To write the result into `param/HDPRM/`:
```bash
./script/param_writer.sh <run_number> HDPRM T0 [input_run]
```

### 2. Check the fit result
The fit result is printed as a PDF file:
`output/pdf/run<run>/update_T0_param_<run>.pdf`
(row 1: TDC Up/Down from the physics run; row 2: ADC pedestal Up/Down
from the pedestal run; row 3: ADC MIP Up/Down from the physics run).

If a peak was fit incorrectly, adjust the relevant range in
`param-maker/config/T0/t0_fit_conf.txt` and re-run, or for a one-off
check, call the macro directly with `adc_range_str`/`tdc_range_str`
set to a better window.

### 3. Re-run the analyzer
After writing the new T0 HDPRM into `param/`, re-run `UserHodoscope`
for the physics run if a later calibration step (e.g. RF's HDPHC,
which reads the calibrated `udeT0`/`ddeT0` branches) needs the
updated T0 parameters applied.
