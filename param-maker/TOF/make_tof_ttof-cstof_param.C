/**
 * @file    make_tof_ttof-cstof_param.c
 * @brief   Analysis TOF absolute timing calibration after PHC (cstof - tTofCalc)
 * @author  Akao Ryogo
 * @date    2026-10-29
 *
 * Change history:
 *   2026-10-29  Akao Ryogo  First version
 * 
 * Fit cstof - tTofCalc[idx]
 *   ct = t - p0/sqrt(|de-p1|) + p2 (cstof is the mean of U/D-corrected times)
 *   For mean m: p2_new = p2_old - m (same shift for U and D)
 *
 * [Cuts]
 *   vtz in (vtz_lo, vtz_hi)
 *   beam veto: NOT (utgt in (utgt_lo, utgt_hi) AND vtgt in (vtgt_lo, vtgt_hi))
 * tof_calc_idx: 0=e, 1=pi, 2=K, 3=p
 */

#include <TFile.h>
#include <TTree.h>
#include <TChain.h>
#include <TH1D.h>
#include <TF1.h>
#include <TCanvas.h>
#include <TPad.h>
#include <TPaveText.h>
#include <TStyle.h>
#include <TLine.h>
#include <TFitResult.h>
#include <TMath.h>
#include <TSystem.h>
#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <iomanip>
#include <cmath>

#include "../include/path_util.hh"
#include "../include/hyps_constant.hh"

static const int RUN = 7013;

int make_tof_ttof_cstof_param(
    const char* root_file    = nullptr,
    const char* input_param  = nullptr,   
                                    
    const char* param_out    = nullptr,
    int    tof_calc_idx      = 1,       // tTofCalc[idx]: 0=e, 1=π, 2=K, 3=p
    double vtz_lo            = -200.0,  
    double vtz_hi            =  150.0,
    double utgt_lo           = -0.08,   
    double utgt_hi           =  0.08,
    double vtgt_lo           = -0.05,
    double vtgt_hi           =  0.05,
    double hist_lo           = -5.0,    
    double hist_hi           = 15.0,    
    double rms_half          =  1.5,    
    double fit_nsig          =  2.0,    
    double fit_half_min      =  0.2     
) {
    const int    N_SEG    = kNumOfSegTOF;
    const int    MAX_HITS = 64;
    const int    TCALC_N  = 4;
    const int    MIN_ENT  = 30;
    const double RMS_HALF     = rms_half;
    const double FIT_NSIG     = fit_nsig;
    const double FIT_HALF_MIN = fit_half_min;
    const double HIST_LO  = hist_lo;
    const double HIST_HI  = hist_hi;
    const int    HIST_BIN = (int)((hist_hi - hist_lo) / 0.05 + 0.5);  // 0.05 ns/bin

    // Optional per-segment limits, in ns on cstof - tTofCalc.
    std::map<int, std::pair<double, double>> fit_ranges;
    const std::string range_path = path_util::config_dir() + "/TOF/tof_cstof_fit_range.txt";
    std::ifstream ranges(range_path);
    if (!ranges) {
        printf("[INFO] No fit range file: %s; using automatic ranges\n", range_path.c_str());
    } else {
        std::string row;
        int line_no = 0;
        while (std::getline(ranges, row)) {
            ++line_no;
            row = row.substr(0, row.find('#'));
            if (row.find_first_not_of(" \t\r") == std::string::npos) continue;
            std::istringstream fields(row);
            int seg; double lo, hi; std::string extra;
            if (!(fields >> seg >> lo >> hi) || (fields >> extra)
                || seg < 0 || seg >= N_SEG || !std::isfinite(lo) || !std::isfinite(hi)
                || !(lo < hi) || lo < HIST_LO || hi > HIST_HI
                || hi - lo < 0.1 || fit_ranges.count(seg)) {
                fprintf(stderr, "[ERROR] Invalid/duplicate fit range: %s:%d\n", range_path.c_str(), line_no);
                return 1;
            }
            fit_ranges[seg] = {lo, hi};
        }
        printf("[INFO] Fit range file: %s (%zu overrides)\n", range_path.c_str(), fit_ranges.size());
    }

    TString rf = root_file ? TString(root_file)
                           : TString::Format("%s/run%05d/run%05d_HypsTracking.root", path_util::rootfile_dir().c_str(), RUN, RUN);

    TChain* tree = new TChain("hyps");
    std::vector<TString> added_files;
    {
        std::string tok;
        std::istringstream ss(rf.Data());
        while (std::getline(ss, tok, ',')) {
            TString fn = TString(tok.c_str()).Strip(TString::kBoth);
            if (fn.IsNull()) continue;
            if (!gSystem->AccessPathName(fn)) {
                tree->Add(fn);
                added_files.push_back(fn);
            } else {
                fprintf(stderr, "[WARN] File not found (skipped): %s\n", fn.Data());
            }
        }
    }
    if (added_files.empty()) {
        fprintf(stderr, "[ERROR] No valid ROOT files loaded\n");
        delete tree; return 1;
    }

    int run_num = RUN;
    {
        TString bn = gSystem->BaseName(added_files.front());
        Ssiz_t idx = bn.Index("run");
        if (idx != kNPOS) sscanf(bn.Data() + idx, "run%d", &run_num);
    }
    TString ip = input_param ? TString(input_param)
      // : TString::Format("%s/HDPHC/HodoPHCParam_hyps_common_run%05d", path_util::param_dir().c_str(), run_num);
                             : TString::Format("%s/run%05d/run%05d_TOF_HDPHC.txt", path_util::txt_dir().c_str(), run_num, run_num);
    TString po = param_out ? TString(param_out)
                           : TString::Format("%s/run%05d/run%05d_TOF_HDPHC_ttof-cstof.txt", path_util::txt_dir().c_str(), run_num, run_num);
    TString pdf = TString::Format("%s/run%05d/tof_fit_cstof_run%05d.pdf", path_util::pdf_dir().c_str(), run_num, run_num);

    // gSystem->mkdir(gSystem->DirName(po), kTRUE);
    // gSystem->mkdir(gSystem->DirName(pdf), kTRUE);

    printf("=== make_tof_ttof-cstof_param  run %05d ===\n", run_num);
    printf("ROOT file   : %s\n", rf.Data());
    printf("Input param : %s\n", ip.Data());
    printf("Output param: %s\n", po.Data());
    printf("tTofCalc idx: %d\n", tof_calc_idx);
    printf("vtz  cut    : [%.1f, %.1f] mm\n", vtz_lo, vtz_hi);
    printf("beam veto   : utgt [%.3f, %.3f]  vtgt [%.3f, %.3f]  (outside)\n",
           utgt_lo, utgt_hi, vtgt_lo, vtgt_hi);
    printf("\n");

    // input param file: read HDPHC TOF PHC params (p0, p1, p2) 
    struct PhcParam { int plid, type, np; double p0, p1, p2; };
    std::map<int, PhcParam> phc_up, phc_dn;

    std::ifstream fin(ip.Data());
    if (!fin.is_open()) {
        std::cerr << "[ERROR] Cannot open " << ip.Data() << std::endl;
        return 1;
    }
    std::string line;
    while (std::getline(fin, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::istringstream ss(line);
        int cid, plid, seg, ud, type, np;
        double p0v, p1v, p2v;
        if (!(ss >> cid >> plid >> seg >> ud >> type >> np >> p0v >> p1v >> p2v)) continue;
        if (cid != det_id::kTOF) continue;
        if (ud == 0) phc_up[seg] = {plid, type, np, p0v, p1v, p2v};
        if (ud == 1) phc_dn[seg] = {plid, type, np, p0v, p1v, p2v};
    }
    fin.close();
    printf("[INFO] Loaded %zu UP + %zu DOWN TOF PHC params (HDPHC)\n",
           phc_up.size(), phc_dn.size());


    TTree* tr = tree;

    Int_t    ntHyps;
    Double_t tofsegHyps[MAX_HITS];
    Double_t cstof[MAX_HITS];
    Double_t tTofCalc[TCALC_N];
    Double_t vtz_Hyps[MAX_HITS];
    Double_t utgtHyps[MAX_HITS];
    Double_t vtgtHyps[MAX_HITS];

    tr->SetBranchStatus("*", 0);
    tr->SetBranchStatus("ntHyps",     1);  tr->SetBranchAddress("ntHyps",     &ntHyps);
    tr->SetBranchStatus("tofsegHyps", 1);  tr->SetBranchAddress("tofsegHyps",  tofsegHyps);
    tr->SetBranchStatus("cstof",      1);  tr->SetBranchAddress("cstof",        cstof);
    tr->SetBranchStatus("tTofCalc",   1);  tr->SetBranchAddress("tTofCalc",     tTofCalc);
    tr->SetBranchStatus("vtz_Hyps",   1);  tr->SetBranchAddress("vtz_Hyps",     vtz_Hyps);
    tr->SetBranchStatus("utgtHyps",   1);  tr->SetBranchAddress("utgtHyps",     utgtHyps);
    tr->SetBranchStatus("vtgtHyps",   1);  tr->SetBranchAddress("vtgtHyps",     vtgtHyps);

    int calc_idx = tof_calc_idx;

    TH1D* h[N_SEG];
    for (int seg = 0; seg < N_SEG; seg++) {
        h[seg] = new TH1D(Form("h_abs_seg%d", seg),
                          Form("TOF abs seg%d;cstof-tTofCalc[%d] [ns];Counts", seg, calc_idx),
                          HIST_BIN, HIST_LO, HIST_HI);
    }

    Long64_t nev = tr->GetEntries();
    printf("[INFO] Reading %lld events ...\n", nev);
    for (Long64_t ev = 0; ev < nev; ev++) {
        tr->GetEntry(ev);
        if (calc_idx < 0 || calc_idx >= TCALC_N) continue;
        double t_calc = tTofCalc[calc_idx];
        if (!TMath::Finite(t_calc)) continue;

        for (int j = 0; j < ntHyps; j++) {
            if (TMath::IsNaN(cstof[j]) || TMath::IsNaN(vtz_Hyps[j])
                || TMath::IsNaN(utgtHyps[j]) || TMath::IsNaN(vtgtHyps[j])) continue;

            bool vtx_ok    = (vtz_Hyps[j] > vtz_lo && vtz_Hyps[j] < vtz_hi);
            bool beam_veto = (utgtHyps[j] > utgt_lo && utgtHyps[j] < utgt_hi
                           && vtgtHyps[j] > vtgt_lo && vtgtHyps[j] < vtgt_hi);
            if (!vtx_ok || beam_veto) continue;

            int seg = (int)tofsegHyps[j] - 1;  // 1-indexed → 0-indexed
            if (seg < 0 || seg >= N_SEG) continue;
            double diff = cstof[j] - t_calc;
            if (diff > HIST_LO && diff < HIST_HI) h[seg]->Fill(diff);
        }
    }


    gStyle->SetOptFit(111);
    gStyle->SetOptStat(1000010);

    TCanvas* c = new TCanvas("c_abs", "TOF Abs Timing Fit (cstof)", 1800, 2500);

   
    TPad* pad_hdr = new TPad("pad_hdr", "", 0.0, 0.96, 1.0, 1.0);
    pad_hdr->SetMargin(0.01, 0.01, 0.05, 0.05);
    pad_hdr->Draw();
    pad_hdr->cd();
    TPaveText* pt = new TPaveText(0.0, 0.0, 1.0, 1.0, "NDC");
    pt->SetFillColor(kWhite);
    pt->SetBorderSize(1);
    pt->SetTextAlign(12);
    pt->SetTextSize(0.45);
    pt->AddText(Form("run%05d  |  cstof-tTofCalc[%d]  |  "
                     "vtz [%.0f, %.0f] mm  |  "
                     "beam veto: utgt [%.3f, %.3f]  vtgt [%.3f, %.3f]",
                     run_num, tof_calc_idx,
                     vtz_lo, vtz_hi,
                     utgt_lo, utgt_hi, vtgt_lo, vtgt_hi));
    pt->Draw();

    
    c->cd();
    TPad* pad_main = new TPad("pad_main", "", 0.0, 0.0, 1.0, 0.96);
    pad_main->Draw();
    pad_main->cd();
    pad_main->Divide(6, 8);

    double t_peak[N_SEG] = {};
    bool   ok[N_SEG]     = {};

    printf("\n--- TOF absolute timing fits (cstof) ---\n");
    for (int seg = 0; seg < N_SEG; seg++) {
        pad_main->cd(seg + 1);
        h[seg]->Draw();

        if (h[seg]->GetEntries() < MIN_ENT) {
            printf("[WARN] Seg %2d: entries=%.0f < %d -> max-bin\n",
                   seg, h[seg]->GetEntries(), MIN_ENT);
            t_peak[seg] = h[seg]->GetBinCenter(h[seg]->GetMaximumBin());
            ok[seg] = false;
            continue;
        }

        const auto custom = fit_ranges.find(seg);
        if (custom != fit_ranges.end())
            h[seg]->SetAxisRange(custom->second.first, custom->second.second);

        int    mbin = h[seg]->GetMaximumBin();
        double mpx  = h[seg]->GetBinCenter(mbin);

        
        h[seg]->SetAxisRange(mpx - RMS_HALF, mpx + RMS_HALF);
        double sigma_est = TMath::Max(h[seg]->GetRMS(), FIT_HALF_MIN / FIT_NSIG);
        h[seg]->SetAxisRange(HIST_LO, HIST_HI);

        double fit_half = TMath::Max(FIT_NSIG * sigma_est, FIT_HALF_MIN);
        double flo  = TMath::Max(mpx - fit_half, HIST_LO + 0.1);
        double fhi  = TMath::Min(mpx + fit_half, HIST_HI - 0.1);

        if (custom != fit_ranges.end()) {
            flo = custom->second.first;
            fhi = custom->second.second;
            printf("[INFO] Seg %2d: manual fit range [%.3f, %.3f] ns\n", seg, flo, fhi);
        }

        TF1* gf = new TF1(Form("gf_abs_seg%d", seg), "gaus", flo, fhi);
        gf->SetParameter(0, h[seg]->GetMaximum());
        gf->SetParameter(1, mpx);
        gf->SetParameter(2, sigma_est);
        TFitResultPtr r = h[seg]->Fit(gf, "RSQ");

        bool fit_ok = (r.Get() != nullptr) && r->IsValid() && (r->Status() == 0)
                   && (gf->GetParameter(2) > 0.05) && (gf->GetParameter(2) < 2.0)
                   && (TMath::Abs(gf->GetParameter(1) - mpx) < fit_half);

        if (fit_ok) {
            t_peak[seg] = gf->GetParameter(1);
            ok[seg] = true;
            printf("[OK  ] Seg %2d: mean=%+7.3f ns  sigma=%.3f ns  (fit_half=%.2f ns)\n",
                   seg, gf->GetParameter(1), gf->GetParameter(2), fit_half);
        } else {
            t_peak[seg] = mpx;
            ok[seg] = false;
            printf("[WARN] Seg %2d: fit failed -> max-bin=%.3f ns  (sigma_est=%.3f fit_half=%.2f)\n",
                   seg, mpx, sigma_est, fit_half);
        }

        TLine* zero = new TLine(0, 0, 0, h[seg]->GetMaximum() * 0.3);
        zero->SetLineColor(kBlue); zero->SetLineStyle(2);
        zero->Draw("same");
    }

    c->SaveAs(pdf.Data());
    printf("\n[INFO] Plot saved: %s\n", pdf.Data());

   
    printf("\n%-4s %-10s  %-13s %-13s  %-13s %-13s  %s\n",
           "seg", "mean[ns]",
           "p2_U_old", "p2_U_new",
           "p2_D_old", "p2_D_new", "src");
    printf("%s\n", std::string(90, '-').c_str());

    std::map<int, double> p2u_new, p2d_new;
    for (int seg = 0; seg < N_SEG; seg++) {
        if (!phc_up.count(seg) || !phc_dn.count(seg)) continue;
        p2u_new[seg] = phc_up[seg].p2 - t_peak[seg];
        p2d_new[seg] = phc_dn[seg].p2 - t_peak[seg];
        printf("%3d  %+9.3f   %11.6f->%11.6f   %11.6f->%11.6f  [%s]\n",
               seg, t_peak[seg],
               phc_up[seg].p2, p2u_new[seg],
               phc_dn[seg].p2, p2d_new[seg],
               ok[seg] ? "fit" : "est");
    }

    po.ReplaceAll("//", "/");
    std::ofstream fout(po.Data());
    if (!fout.is_open()) {
        std::cerr << "[ERROR] Cannot write " << po.Data() << std::endl;
        delete tree;
        return 1;
    }

    fout << "# TOF PHC Up/Down (CId=14): absolute timing shift (cstof-tTofCalc[" << calc_idx << "])\n";
    for (int seg = 0; seg < N_SEG; seg++) {
        if (!p2u_new.count(seg)) continue;
        const auto& pu = phc_up[seg];
        fout << Form("14\t%d\t%d\t0\t%d\t%d\t%.6f\t%.6f\t%.6f\n",
                     pu.plid, seg, pu.type, pu.np, pu.p0, pu.p1, p2u_new[seg]);
    }
    for (int seg = 0; seg < N_SEG; seg++) {
        if (!p2d_new.count(seg)) continue;
        const auto& pd = phc_dn[seg];
        fout << Form("14\t%d\t%d\t1\t%d\t%d\t%.6f\t%.6f\t%.6f\n",
                     pd.plid, seg, pd.type, pd.np, pd.p0, pd.p1, p2d_new[seg]);
    }
    fout.close();

    printf("\n[INFO] -> Output param: %s\n", po.Data());
    delete tree;
    printf("\n=== Done ===\n");
    return 0;
}
