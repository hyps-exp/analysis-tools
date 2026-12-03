# CATCH Calibration

This guide covers the numbered CATCH calibration scripts in [`script/`](../../script/). The C++ sources, Makefile, and compiled executables are in this directory. Each Python script starts the corresponding executables from `param-maker/CATCH/bin/`.

## Generated Parameters

- CFT, BGO, and PiID TDC parameters (HDPRM)
- CFT pedestal, position, and pulse-height corrections
- CATCH particle identification curves and CFT LowGain MIP corrections
- BGO and CFT energy calibration parameters

## Required Inputs

- ROOT with `root-config` and `hadd`, a C++17 compiler, and Make
- Python 3 with `tomllib` or the `tomli` fallback used by the run-map loader
- ROOT files generated with the appropriate `hyps-analyzer` configuration for each step
- A target run covered by [`calib-run-map/CATCH.toml`](../../calib-run-map/CATCH.toml)
- A ROOT display and an interactive terminal for manual MIP fitting in step 06
- A configured `hyps-geant4` simulation and analyzer for steps 07 and 08

## Procedure

0. [Prepare ROOT files and build the programs](#0-prepare-root-files-and-build-the-programs)
1. [Calibrate TDCs](#01-tdc-calibration)
2. [Correct CFT pedestals](#02-cft-pedestal-correction)
3. [Correct PHI positions](#03-01-phi-position-correction) and [UV positions](#03-02-uv-position-correction)
4. [Correct CFT pulse heights](#04-cft-pulse-height-correction)
5. [Generate CATCH particle identification curves](#05-catch-particle-identification)
6. [Fit and review CFT MIP peaks](#06-cft-mip-correction)
7. [Calibrate BGO energy](#07-bgo-energy-calibration)
8. [Calibrate CFT energy](#08-cft-energy-calibration)
9. [Apply and verify the calibration parameters](#09-apply-and-verify-the-calibration-parameters)

## How to Use

### 0. Prepare ROOT files and build the programs

From the repository root, run the installer to set up the links, copy the calibration configuration templates, and build the CATCH programs.

```bash
cd ~/work/HYPS/analysis-tools
./install.sh
RUN=7035
```

Generate the ROOT inputs with `script/Submitter.py` before running the corresponding calibration script. For example, to prepare the inputs for step 01, run:

```bash
python3 script/Submitter.py "$RUN" CATCH_hodo
```

Pass the key for the step you are about to run:

| Step | Submitter key |
| --- | --- |
| 01 TDC calibration | `CATCH_hodo` |
| 02 CFT pedestal correction | `CFT_ped` |
| 03-01 and 03-02 CFT position correction | `CFT_pos` |
| 04 CFT pulse-height correction | `CFT_phc` |
| 05 CATCH particle identification | `CATCH_pid` |
| 06 CFT MIP correction | `CFT_mip` |
| 08 CFT energy calibration | `CATCH_ene` |

For step 07, prepare the `GammaCATCHCFT` ROOT files separately. The current `CATCH_ene` key submits `GammaCATCHHypsTracking`, which is the input for step 08. Run the `catch_*.py` commands below from the repository root.

Replace `7035` with the run to which the calibration will apply. The script selects an entry by `valid_runs` under its run-map key. It uses that entry's `filename_run` for file and directory names. Steps 07 and 08 also use the inclusive range in `input_runs`. For example, target run 7035 maps to file run 7035 for `HDPRM` and `HDPHC`, 7404 for `CFTPED`, and 7029 for `CFTPOS`.

In the examples, `NNNNN` is the five-digit, zero-padded `filename_run`. Look under `rootfile/runNNNNN/` for ROOT files, `output/pdf/runNNNNN/` for diagnostic plots, and `output/txt/runNNNNN/` for parameter files. Check standard error and confirm that the expected output was produced. Some wrappers continue after a child program fails. When a later step needs updated parameters, inspect the plots, select the new parameters in the analyzer configuration, and regenerate the relevant ROOT files.

### 01. TDC Calibration

```bash
python3 script/catch_01_hdprm_tdc.py "$RUN"
```

Run-map key: `HDPRM`. Prepare `runNNNNN_CFT.root` and `runNNNNN_BGO.root`. The script runs `cft_hdprm_tdc` for all eight CFT layers, then runs `bgo_hdprm_tdc` and `piid_hdprm_tdc`. The PiID program reads the CFT ROOT file. Review the layer and detector PDFs and the corresponding parameter files.

### 02. CFT Pedestal Correction

```bash
python3 script/catch_02_cft_pedcor.py "$RUN"
```

Run-map key: `CFTPED`. Prepare `runNNNNN_CFT.root`. The script runs `makePedestalCorrection` and `makePedestalCorrection2` for all eight layers, then combines the eight layer files in layer order into `output/txt/runNNNNN/CFTPedParam_hyps_common_runNNNNN`. Check the layer fits and confirm that the combined file was generated.

### 03-01. PHI Position Correction

```bash
python3 script/catch_03_01_phi_cft_poscor.py "$RUN" 0
```

Run-map key: `CFTPOS`. Prepare `runNNNNN_CFTTrackingCosmic.root`. The script runs `calPhiResidual_16layer` followed by `MergePhiPosCor`. The required second argument is the correction pass. Use `0` for the initial pass. For the follow-up pass, apply the PHI and UV corrections, regenerate the cosmic ROOT file, and run the command with `1`. Inspect the residual PDFs after each pass.

### 03-02. UV Position Correction

```bash
python3 script/catch_03_02_uv_cft_poscor.py "$RUN"
```

Run-map key: `CFTPOS`. Use the cosmic ROOT file and the PHI correction from step 03-01 for the same `filename_run`. The script runs `calPosUV_lin`, `calPosUV_res`, `calPosUV_res2` (passes `1` and `2`), and `calPosUV_point`. Review the UV residual plots. The script combines these files from `output/txt/runNNNNN/` in the following order:

1. `catch_calPhiResidual_16layer_phi_pos_corr_phicor_NNNNN.txt`
2. `catch_calPosUV_res3_NNNNN_u_pos_pol5.txt`
3. `catch_calPosUV_point_NNNNN_u_pos.txt`

The combined output is `CftPosParam_hyps_common_runNNNNN_phiuvcor` in the same directory. The merge overwrites this output, so confirm the input files are present before rerunning the step.

### 04. CFT Pulse-Height Correction

```bash
python3 script/catch_04_hdphc_cft.py "$RUN"
```

Run-map key: `HDPHC`. Prepare `runNNNNN_CFTTracking.root`. The script runs `makePHC`. Review `runNNNNN_CATCH_HDPHC.pdf` and the pulse-height correction parameters.

### 05. CATCH Particle Identification

```bash
python3 script/catch_05_catchpid.py "$RUN" 0
```

Run-map key used by this script: `HDPRM`. Prepare `runNNNNN_CATCH.root`. The script runs `makePid`. The required second argument, `count`, appears in the output name `CATCHPid_hyps_common_runNNNNN_<count>`. Review the identification curves in the corresponding PDF. If the curves do not fit the data, edit [`param-maker/config/CATCH/makePid_dE_fit_range.txt`](../config/CATCH/makePid_dE_fit_range.txt) to adjust the fit ranges, rerun `catch_05_catchpid.py`, and check the new PDF.

### 06. CFT MIP Correction

```bash
python3 script/catch_06_cftmip_auto.py "$RUN"
# Inspect the automatic fit PDF, then run the interactive step.
python3 script/catch_06_cftmip_hand.py "$RUN"
```

Both scripts use `HDPRM`. Place the ROOT files whose names contain `MIPCFT` in `rootfile/runNNNNN/`. The automatic step merges them with `hadd -f` into `cft_proton_mip_NNNNN.root` and runs `cft_lowmip_load`. The manual step runs `cft_lowmip_hand` to adjust fit ranges and review fits, then runs `cft_lowmip_combine` to combine the results.

### 07. BGO Energy Calibration

```bash
python3 script/catch_07_bgo_enecalib.py "$RUN"
```

Run-map key used by this script: `HDPRM`. Prepare the `runXXXXX_GammaCATCHCFT.root` files for the range selected by `input_runs`. The intended sequence is `makeCalibtxt` in mode `0`, Geant4 simulation, Geant4 analyzer, then `bgo_calib` to compare measured and simulated data. The simulation run number is `filename_run + 100000`. Review the BGO calibration PDF and parameters after the comparison.

For both energy calibration steps, the setup updates the event count in `hyps-geant4/simulation/run.analysis-tools.mac` and recreates `hyps-geant4/simulation/lambda_decay_info.txt` as a symlink to `output/txt/runNNNNN/catch_makeCalibtxt.txt.NNNNN.<mode>`. Mode `0` is used for BGO and mode `1` for CFT. The simulation and analyzer submitters run through LSF. Run the energy calibration steps one at a time when they share this Geant4 checkout.

### 08. CFT Energy Calibration

```bash
python3 script/catch_08_cft_enecalib.py "$RUN"
```

Run-map key used by this script: `HDPRM`. Place the input `GammaCATCHHypsTracking` ROOT files under `rootfile/runNNNNN/`. The script uses `hadd_root()` to merge them into `GammaCATCHHypsTracking_<first-run-5-digits>_<last-run-5-digits>.root`, run `makeCalibtxt` in mode `1`, run the Geant4 simulation and analyzer, and then run `makeCalibroot` and `cft_calib`. Confirm that the simulated `run<simulation-run>_ana.root` is in the mapped run directory before running the comparison.

### 09. Apply and Verify the Calibration Parameters

After reviewing the fit PDFs and text outputs, use [`script/param_writer.py`](../../script/param_writer.py) to update the shared `param/` checkout. The shell wrapper accepts the same arguments:

```bash
./script/param_writer.sh <filename_run> <param_type> <detector> [input_run]
```

Pass the destination parameter file's run number as `filename_run`. The optional `input_run` selects the run number in the source filename. The writer defaults to the first `input_runs` entry in the matching run map, or to `filename_run` when no input range is defined. If the calibration output is named for a different run within that range, pass the actual source run explicitly. For example, to apply the combined PHI and UV correction for the CFTPOS file run 7029:

```bash
./script/param_writer.sh 7029 CFTPOS CFT_Pos_2 7029
```

| Calibration | Parameter type | Detector argument |
| --- | --- | --- |
| CATCH TDC offsets | `HDPRM` | `CATCH_TDC` |
| CFT pedestal correction | `CFTPED` | `CFT_Ped` |
| CFT position correction | `CFTPOS` | `CFT_Pos_1` for PHI, `CFT_Pos_2` for PHI and UV, `CFT_Pos_3` for the unsuffixed parameter file |
| CFT pulse-height correction | `HDPHC` | `CFT_PHC` |
| CATCH particle identification | `CATCHPID` | `CATCH_PID` |
| CFT LowGain MIP correction | `HDPRM` | `CFT_LG` |
| BGO energy calibration | `BGOCALIB` | `BGO_Calib` |
| CFT energy calibration | `HDPRM` | `CFT_Calib` |

> [!IMPORTANT]
> The writer updates shared files and invokes `gitpush.py` to commit and push the updated parameter file. Confirm the source, destination, and detector argument before running it.

Check the following source conventions in the writer before applying a calibration:

- `CATCH_TDC`, `CFT_PHC`, `CFT_LG`, and `CFT_Calib` read from `output/analysis-tools_output/` using the filenames configured in `SOURCES`. The macros above write under `output/txt/runNNNNN/` with different names. Stage the reviewed files under the configured names before running the writer. For `CATCH_TDC`, the writer expects a single CFT file containing all eight layers, plus one file each for BGO and PiID.
- `CATCH_PID` reads from `output/txt/runNNNNN/` and selects the file with the highest numeric `count` suffix. Check that this is the fit you reviewed.
- The current `BGO_Calib` entry selects a `catch_makeCalibtxt.txt.*` simulation input, while step 07 writes the fitted parameters to `BGOEnergyCalib_hyps_common_runNNNNN`. Correct the source mapping before using this entry to publish the fitted BGO parameters.

After applying the reviewed parameters, regenerate the relevant analyzer ROOT files with the updated configuration and compare the diagnostic plots with the original results.
