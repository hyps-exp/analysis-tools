#include "../../include/sdc_common.hh"
/**
 * @file    show_hist_sdcin.C
 * @brief   Draw hist of SdcInTracking result
 * @author  Akari Haratani
 * @date    2026-10-31
 *
 * Change history:
 *   2026-10-31  Akari Haratani First version
 */
#include <ctime>

void show_hist_sdcin(TString FileName={"run03962_In"}, int run=3962){
  FileName=sdc::stem(FileName);
  sdc::outputDirectory(run);
  gROOT->SetBatch(kTRUE); //not open canvas
  TLatex latex;
  latex.SetTextSize(0.08);
  latex.SetTextAlign(22);

  const int NumOfFile = 1;
  // TString FileName[NumOfFile] = {"01530_In", "01543_In"};//write xx of file name "runxx.root"
  int residual =1; //if you want to draw redidual, set to 1
  const int NumOfHist = 9;
  int NameOfHist[NumOfHist] = {3, 4, 12, 15, 16, 19, 20, 22, 30}; //for tracking check
  // int NameOfHist[NumOfHist] = {1, 2, 5, 6, 7, 11, 40};
  
  TFile *file[NumOfFile];
  TCanvas *c0;
  TCanvas *c1[NumOfFile];
  TCanvas *h1[NumOfFile][NumOfHist];
  TCanvas *c2[NumOfFile];
  TCanvas *c3[NumOfFile];
  TCanvas *plane[kNumOfLayersSDCIn][NumOfFile];
  TCanvas *plane_track[kNumOfLayersSDCIn][NumOfFile];
  TH1* hist;

  for(int i=0; i<NumOfFile; i++){
    TString PDFName = Form("%s/run%05d/%s.pdf", path_util::pdf_dir().c_str(), run, FileName.Data());
    c0 = new TCanvas("titleCanvas", "Title Page", 800, 600);
    c0->cd();
    c0->Print(PDFName + "[", "pdf");
    TString filename = Form("%s/run%05d/run%s.root", path_util::rootfile_dir().c_str(), run, FileName.Data());
    file[i] = sdc::open(filename);
    if(residual==1){
      TString c1name = Form("c1_%s", FileName.Data());
      c1[i] = new TCanvas(c1name, c1name, 1000, 750);
      c1[i]->Divide(4,3);
      c1[i]->cd(1);
      hist=sdc::get<TH1>(file[i], "h10");
      hist->Draw();
      c1[i]->cd(2);
      hist=sdc::get<TH1>(file[i], "h12");
      hist->Draw();
      for(int j=0; j<kNumOfLayersSDCIn; j++){
	c1[i]->cd(j+3);
	TString histname = Form("h%d",100*(j+1)+15);
	hist=sdc::get<TH1>(file[i], histname);
	hist->Draw();
      }
      c1[i]->Print(PDFName, "pdf");
    }
    for(int k=0; k<NumOfHist; k++){
      int hnum = NameOfHist[k];
      TString hname = Form("hist_%s_%d", FileName.Data(),hnum);
      h1[i][k] = new TCanvas(hname, hname, 1000, 750);
      h1[i][k]->Divide(4,3);
      for(int j=0; j<kNumOfLayersSDCIn; j++){
	h1[i][k]->cd(j+1);
	TString histname = Form("h%d",100*(j+1)+hnum);
	hist=sdc::get<TH1>(file[i], histname);
	hist->Draw();
        if(hnum==15){
          double mean, sigma;
          hist->Fit("gaus", "Q","", -0.5, 0.5);
          if(!hist->GetFunction("gaus")) continue;
          mean = hist->GetFunction("gaus")->GetParameter(1);
          sigma = hist->GetFunction("gaus")->GetParameter(2);
          TString text1 = Form("mean = %f", mean);
          TString text2 = Form("sigma = %f", sigma);
          int max = hist->GetMaximum();
          latex.DrawLatex(1.0, max*0.8, text1.Data());
          latex.DrawLatex(1.0, max*0.7, text2.Data());
        }
      }      
      h1[i][k]->Print(PDFName, "pdf");
    }
    c0->Print(PDFName + "]", "pdf");
  }
}
