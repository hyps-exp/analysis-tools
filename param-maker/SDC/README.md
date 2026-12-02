# SDC Calibration

SDC0–SDC3 calibration for DCTDC (per-wire TDC gain and offset) and
DCDRFT (per-layer drift-time-to-distance, or X–T, relation).
SDCIn covers SDC0/SDC1; SDCOut covers SDC2/SDC3.
The macros use the detector definitions and TDC slope in
[`param-maker/include/hyps_constant.hh`](../include/hyps_constant.hh) through
[`param-maker/include/sdc_common.hh`](../include/sdc_common.hh).

## Generated Parameters

- **DCTDC**: `LayerId WireId p1 p0`, with wire IDs starting at zero.
  The SDC gain `p1` is set to `module_lsb::kHulLrTdc`
  (currently 0.8333 ns/ch). Initial calibration fits each wire's TDC
  edge; subsequent manual corrections update the offset `p0`.
- **DCDRFT**: `LayerId WireId Type NParam p0 p1 p2 p3 p4 p5`.
  Each layer has one fifth-order polynomial (`WireId=0`, `Type=6`,
  `NParam=6`), with `p0=0` fixed.

The calibration scripts write candidates under `output/txt/`.
Use `param_writer.sh` to apply them to the shared parameter files;
running a macro alone does not update `param/`.

## Required Inputs

- Python 3.10 or later, and ROOT available as `root` in `PATH`.
- `run<inout_run>_SdcInTracking.root` and
  `run<inout_run>_SdcOutTracking.root`, created by the corresponding
  tracking analyzers.
  - Initial DCTDC uses the raw per-wire TDC histograms.
  - Initial DCDRFT uses the drift-time distributions: currently
    `h(100*layer+12)` for In and `h(100*layer+30)` for Out.
  - DCDRFT updates use the 2D histograms `h(100*layer+22)`.
    These layer indices are local to In/Out, starting at one.
- `run<hyps_run>_HypsTracking.root` for the full tracking check.
- [`calib-run-map/SDC.toml`](../../calib-run-map/SDC.toml), and conf
  files referring to the parameters appropriate for the input runs.
- Existing destination DCTDC/DCDRFT files under `param/` before
  applying results with `param_writer.sh`.

All commands below are run from the **analysis_tools repository root**.
Run numbers in filenames and directory names are zero-padded to five digits.

### Run numbers and directories

`Submitter.py` and `sdc_check_hist_all.py` consult SDC.toml:

| TOML field | Use |
| --- | --- |
| `valid_runs` | Select the calibration entry for the requested run |
| `filename_run` | Output directory run, called `dir_run` below |
| `input_runs` | In/Out input run range; the full-check script uses only `input_first` |
| `hyps_run` | HypsTracking input run for the full check |

ROOT files are placed under `rootfile/run<dir_run>/`.
For example, the current entry covering run 7162 selects:

```text
rootfile/run07162/run07162_SdcInTracking.root
rootfile/run07162/run07162_SdcOutTracking.root
rootfile/run07162/run07163_HypsTracking.root
```

The four `sdc_initial_*.py` / `sdc_update_*.py` scripts and
`sdc_check_hist_inout.py` use their run argument directly for both the
input filename and the directory; they do **not** resolve it through TOML.
Their examples below use 7162, for which `filename_run=input_first=7162`.
If these numbers differ, call the relevant macro directly with the input
filename and directory run separately. The wrappers also do not merge
multiple input ROOT files.

## Procedure

0. Generate the In/Out ROOT files ([details](#0-generate-rootfiles)).
1. Make and inspect initial DCTDC, apply it, then re-run the In/Out
   analyzers ([details](#1-initial-dctdc)).
2. Make and inspect initial DCDRFT, apply it, then re-run the In/Out
   analyzers ([details](#2-initial-dcdrft)).
3. Update DCDRFT from the new tracking results, inspect and apply it,
   and repeat the analysis as needed ([details](#3-update-dcdrft)).
4. If a layer needs a TDC offset adjustment, update DCTDC and re-run
   the analysis before further X–T calibration
   ([details](#4-update-dctdc)).
5. Generate the final tracking results and inspect the In/Out/Hyps
   histograms ([details](#5-check-tracking-histograms)).

## How to Use

### 0. Generate rootfiles

Use the current conf files and existing seed parameters to run
SdcInTracking/SdcOutTracking:

```bash
python3 script/Submitter.py 7162 DC_make
```

This selects `input_runs` from SDC.toml and starts the two analyzers
in separate tmux sessions. Wait for both analyses to finish and
confirm that the ROOT files exist before running calibration macros.
After applying new parameters, repeat this step so the next calibration
uses tracking results made with those parameters.

### 1. Initial DCTDC

```bash
python3 script/sdc_initial_dctdc.py 7162
```

Runs [`make_dctdc_t0.C`](make_param/make_dctdc_t0.C) with both In/Out
ROOT files and a time shift of **0 ns**. The wrapper selects the template
[`DCTdcCalib_hyps_default_ver1`](DCTdcCalib_hyps_default_ver1) for
runs below 3135, or
[`DCTdcCalib_hyps_default_ver2`](DCTdcCalib_hyps_default_ver2) otherwise.

The macro fits the raw TDC edge per wire and writes
`p0 = - fitted_edge + time_shift_ns / p1`.
Wires whose edge cannot be accepted retain the template offset;
inspect the accepted/kept summary and per-wire plots before applying
the result. The gain is set to the common TDC slope.

Outputs:

- `output/txt/run07162/run07162_DC_DCTDC_TDC.txt`
- `output/pdf/run07162/make_dctdc_t0_run07162.pdf`

Apply the checked result:

```bash
./script/param_writer.sh 7162 DCTDC SDC
```

Then re-run the In/Out analyzers before making DCDRFT.

### 2. Initial DCDRFT

```bash
python3 script/sdc_initial_dcdrft.py 7162
```

Runs [`initial_XT_SDCIn.C`](make_param/initial_XT_SDCIn.C) and
[`initial_XT_SDCOut.C`](make_param/initial_XT_SDCOut.C).
Each macro integrates the layer's drift-time distribution, normalizes
it to the configured maximum drift length, and fits a fifth-order
polynomial with its constant term fixed to zero.

Outputs:

| Parameter candidate | Fit PDF |
| --- | --- |
| `output/txt/run07162/run07162_DC_DCDRFT_in.txt` | `output/pdf/run07162/Initial_XT_SDCIn_07162.pdf` |
| `output/txt/run07162/run07162_DC_DCDRFT_out.txt` | `output/pdf/run07162/Initial_SDCOut_07162.pdf` |

The drift-time windows and maximum drift lengths are currently set
in each macro (`Mindt`, `Maxdt`, `MaxL`). Inspect the PDFs and adjust
these settings if the fitted range does not match the distribution.

Apply both In/Out results together:

```bash
./script/param_writer.sh 7162 DCDRFT SDC
```

Then re-run the In/Out analyzers before updating DCDRFT.

### 3. Update DCDRFT

```bash
python3 script/sdc_update_dcdrft.py 7162
```

Runs [`update_XT_SdcIn.C`](make_param/update_XT_SdcIn.C) and
[`update_XT_SdcOut.C`](make_param/update_XT_SdcOut.C).
The macros project the 2D histograms into slices, fit each slice with
a Gaussian, and fit the accepted mean values with a fifth-order
polynomial with its constant term fixed to zero.
Projection bins, Gaussian fit settings and polynomial ranges are
currently specified in the macros.

The parameter filenames are the same as in step 2. Fit PDFs are:

- `output/pdf/run07162/Update_DCDriftParam_in_07162.pdf`
- `output/pdf/run07162/Update_DCDriftParam_out_07162.pdf`

Inspect the slice fits and X–T curves, then apply the candidates:

```bash
./script/param_writer.sh 7162 DCDRFT SDC
```

Re-run the analyzers with the updated parameters before another iteration.

### 4. Update DCTDC

Edit `param-maker/config/SDC/diff_t0.txt` (your copy of the
[template](../config/template/SDC/diff_t0.txt)) with
one correction per layer, in SDC0, SDC1, SDC2, SDC3 order.
The file requires all four headings and respectively 4, 6, 5, 5 values:

```text
#SDC0
0, 0, 0, 0
#SDC1
0, 0, 0, 0, 0, 0
#SDC2
0, 0, 0, 0, 0
#SDC3
0, 0, 0, 0, 0
```

Corrections are in **raw TDC channels**, not ns. The same correction
is applied to every wire in the layer: `new_p0 = old_p0 - diff`.
Zero preserves the offset. The gain is reset to the common TDC slope.

```bash
python3 script/sdc_update_dctdc.py 7162
```

Runs [`read_write_T0.C`](make_param/read_write_T0.C), reading
`param/DCTDC/DCTdcCalib_hyps_common_run07162` and writing
`output/txt/run07162/run07162_DC_DCTDC_TDC.txt`.
This step reads the correction file and previous DCTDC; it does not
fit a ROOT histogram or generate a PDF.

Apply the result, then re-run the analyzers:

```bash
./script/param_writer.sh 7162 DCTDC SDC
```

### 5. Check tracking histograms

After applying the chosen DCTDC/DCDRFT, generate In/Out and Hyps
tracking results:

```bash
python3 script/Submitter.py 7162 DC_check
```

This uses `input_runs` for In/Out and `hyps_run` for HypsTracking,
with all results stored under `rootfile/run<filename_run>/`.
Wait for all analyses to finish, then run:

```bash
python3 script/sdc_check_hist_all.py 7162
```

This resolves the input names and directory from SDC.toml and runs
[`show_hist_hyps.C`](check_hist/show_hist_hyps.C),
[`show_hist_sdcin.C`](check_hist/show_hist_sdcin.C) and
[`show_hist_sdcout.C`](check_hist/show_hist_sdcout.C).

For the current 7162 entry, PDFs are:

- `output/pdf/run07162/07163_HypsTracking.pdf`
- `output/pdf/run07162/07162_SdcInTracking.pdf`
- `output/pdf/run07162/07162_SdcOutTracking.pdf`

To check only In/Out, using the supplied run directly:

```bash
python3 script/sdc_check_hist_inout.py 7162
```

Inspect drift-time distributions, residuals and their fitted
means/widths, and the layer-by-layer tracking histograms.
These check macros only produce plots; they do not modify parameters.

### 6. Apply results and retain versions

For SDC, `param_writer.sh` replaces matching `(LayerId, WireId)` rows
in an existing destination selected through SDC.toml. DCDRFT combines
the In and Out candidates. Other rows are retained. Check its messages
for keys that had no destination row.

The optional final argument selects the candidate's input run:

```bash
./script/param_writer.sh <target_run> DCTDC SDC [input_run]
./script/param_writer.sh <target_run> DCDRFT SDC [input_run]
```

If omitted, `input_run` is taken from the first `input_runs` value
(or `filename_run` when there is no input range).
An explicit input run must satisfy the TOML entry.

After generating candidates, all four initial/update wrappers call
`copy_with_version()` of
[`script/module/sdc_module.py`](../../script/module/sdc_module.py)
to save a numbered copy
such as `run07162_DC_DCDRFT_in_ver1.txt` in the same directory.
The unversioned candidate remains and is overwritten by a later run;
`param_writer.sh` reads this **unversioned** file, not the numbered copies.
PDF filenames are also reused on later runs.

## Calling macros directly

Python wrappers set the working directory automatically. For direct
ROOT calls, start `root` in any directory inside `analysis-tools` and
give the macro by its path, or enter its directory and give its name.
The macros find `rootfile/`, `output/` and `param/` of the
`analysis-tools` that contains the current directory. A template
argument that contains `/` is taken relative to the current directory.

For the X–T and plotting macros, pass the input filename stem first
and the directory run second. For example:

```bash
cd param-maker/SDC/check_hist
root -l -b -q 'show_hist_hyps.C("run07163_HypsTracking", 7162)'
```

The initial DCTDC macro takes In stem, Out stem, directory run,
time shift in ns, and the template path. For example, from
`param-maker/SDC/make_param/`:

```bash
root -l -b -q 'make_dctdc_t0.C("07162_SdcInTracking", "07162_SdcOutTracking", 7162, 0, "../DCTdcCalib_hyps_default_ver2")'
```

Its direct-call default time shift is 1.5 ns, whereas the Python
wrapper explicitly passes 0 ns. Specify it when calling directly.
A bare template filename is resolved under `output/txt/run<run>/`;
use a path containing `/` to select a template elsewhere.
