# TAG Calibration

This directory contains ROOT macros for calibrating the TAG-PL and TAG-SF TDC offsets and fitting the TAG-SF photon-energy relation. The TDC workflows are launched through the Python scripts in [`script/`](../../script/).

## Generated Parameters

- `HDPRM` TDC offsets for TAG-PL and both TAG-SF planes
- Separate quadratic photon-energy coefficients for the front and back TAG-SF planes, printed by the optional energy-fit macro

## Required Inputs

- ROOT on `PATH`, Python 3 with `tomllib` or `tomli`, and a configured `hyps-analyzer` checkout
- A `Hodoscope` ROOT file containing the TAG histograms for the calibration run
- For the optional photon-energy fit, a `GammaPKplusLambda` ROOT file with the `hyps` tree

## Procedure

0. [Prepare the input ROOT file](#0-prepare-the-input-root-file)
1. [Calibrate TAG-PL and TAG-SF TDC offsets](#01-tdc-calibration)
2. [Apply and verify the TDC parameters](#02-apply-and-verify-the-tdc-parameters)
3. [Fit the photon-energy relation, if needed](#03-optional-photon-energy-fit)

## How to Use

### 0. Prepare the input ROOT file

Set up the repository from its root.

```bash
cd ~/work/HYPS/analysis-tools
./install.sh
RUN=7000
```

Both TAG TDC scripts use the `HDPRM` section of [`calib-run-map/T0.toml`](../../calib-run-map/T0.toml). They look up `RUN` in `valid_runs` and open `rootfile/runNNNNN/runNNNNN_Hodoscope.root`, where `NNNNN` is the five-digit `filename_run` from that entry.

The current Submitter has a `TOF_hodo_1st` key that runs `Hodoscope` using the **TOF** run map. Use it when the selected TOF input and output run match the TAG input above and its analyzer configuration produces the TAG histograms. For example, both maps select run 7000 for `RUN=7000`.

```bash
python3 script/Submitter.py "$RUN" TOF_hodo_1st
```

If the maps select different runs, run `Hodoscope` for the TAG calibration run with the appropriate analyzer configuration, and confirm that the resulting file is at the TAG input path before continuing.

### 01. TDC Calibration

Run these commands from the repository root. Each wrapper takes the target run as its only required argument. Both use the same ROOT input.

```bash
python3 script/tag_pl_01_hdprm_tdc.py "$RUN"
python3 script/tag_sf_01_hdprm_tdc.py "$RUN"
```

| Detector | ROOT macro | Output filename stem |
| --- | --- | --- |
| TAG-PL | [`check_tag_pl.C`](check_tag_pl.C) | `runNNNNN_TAG_PL_HDPRM_TDC` |
| TAG-SF | [`check_tag_sf.C`](check_tag_sf.C) | `runNNNNN_TAG_SF_HDPRM_TDC` |

The macros use Gaussian fits around the TDC peaks to extract the offsets. TAG-SF fits the front and back planes separately. Find the `.txt` parameter files under `output/txt/runNNNNN/` and the `.pdf` fit plots under `output/pdf/runNNNNN/`.

Check that the fit plots and text files are complete and that the fits follow the intended peaks. If a histogram is missing or a fit fails, check the analyzer input and the macro output before applying any parameters. The Python wrapper can report elapsed time even when the ROOT macro reports an error.

### 02. Apply and Verify the TDC Parameters

After reviewing the fit results, use the parameter writer to apply the offsets to the existing shared HDPRM file. Pass the mapped `filename_run` as `CALIB_RUN`. The example below is for `RUN=7000`.

```bash
CALIB_RUN=7000
./script/param_writer.sh "$CALIB_RUN" HDPRM TAG_PL
./script/param_writer.sh "$CALIB_RUN" HDPRM TAG_SF
```

These commands update shared calibration parameters. Check the updated entries, then regenerate the Hodoscope ROOT file with the updated analyzer configuration and inspect the TAG timing distributions.

### 03. Optional Photon-Energy Fit

Use [`EGammaCalib_share.cc`](EGammaCalib_share.cc) with `rootfile/runNNNNN/runNNNNN_GammaPKplusLambda.root`. In this step, pass the run number in the ROOT filename directly. The macro fits the reconstructed photon-energy peaks by TAG-SF segment and fits a quadratic curve separately for the front and back planes.

```bash
ENERGY_RUN=7000  # Replace with the run in the GammaPKplusLambda ROOT filename.
(cd param-maker/TAG && root -l "EGammaCalib_share.cc(${ENERGY_RUN})")
```

Inspect the ROOT canvas and record the coefficients printed as `parf` and `parb`. The macro does not write a parameter file or a PDF.
