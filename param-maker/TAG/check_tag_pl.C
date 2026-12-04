#include "../include/path_util.hh"
#include "../include/hyps_constant.hh"

const Int_t NumOfSegTagPL = kNumOfSegTAGPL;
const Int_t TagPLHid = hist_id::kTAGPL;

int check_tag_pl(Int_t runnumber)
{

  std::cout << "..." << std::endl;
  std::cout << ".." << std::endl;
  std::cout << "." << std::endl;
  std::cout << "" << std::endl;
  std::cout << "" << std::endl;

  TFile *file = new TFile(Form("%s/run%05d/run%05d_Hodoscope.root", path_util::rootfile_dir().c_str(), runnumber, runnumber));
  if (file->IsZombie()) {
    std::cerr << "#E Cannot open " << file->GetName() << std::endl;
    return 1;
  }

  TString filename;
  filename.Form("%s/run%05d/run%05d_TAG_PL_HDPRM_TDC.txt", path_util::txt_dir().c_str(), runnumber, runnumber);

  std::cout << "txtfile : " << filename << std::endl;

  std::ofstream outputfile(filename);
  if (!outputfile) {
    std::cerr << "#E Cannot open " << filename << std::endl;
    return 1;
  }

  filename.Form("%s/run%05d/run%05d_TAG_PL_HDPRM_TDC.pdf", path_util::pdf_dir().c_str(), runnumber, runnumber);
  std::cout << "pdffile : " << filename << std::endl;
  std::cout << "" << std::endl;

  TCanvas *c1 = new TCanvas("c1", "c1");
  c1->Divide(4, 3);
  c1->Print(filename + "[", "pdf");

  // h1 : TAGPL
  TH1D *h1[NumOfSegTagPL];
  TF1 *f1[NumOfSegTagPL];
  TString title, hist, cond;
  Double_t max_bin, max;
  Double_t mean[NumOfSegTagPL];
  Int_t num;

  std::cout << "" << std::endl;
  std::cout << "#D START : TAG SFF" << std::endl;
  for(Int_t i=0; i<NumOfSegTagPL; i++){ // TAGPL
    num = i%12 + 1;
    c1->cd(num);

    std::cout << "" << std::endl;
    std::cout << "TAG PL : " << i << std::endl;
    std::cout << "" << std::endl;

    // hist 1st time
    hist.Form("h%d", TagPLHid + 100*(i+1) + 3);
    h1[i] = (TH1D*)gROOT->FindObject(hist);
    if (!h1[i]) {
      std::cerr << "#E Histogram " << hist << " not found" << std::endl;
      return 1;
    }

    max_bin = h1[i]->GetMaximumBin();
    max     = h1[i]->GetBinCenter(max_bin);

    // hist 2nd time
    h1[i]->GetXaxis()->SetRangeUser(max-100, max+100);

    cond.Form("tagplt[%d]", i);
    max_bin = h1[i]->GetMaximumBin();
    max     = h1[i]->GetBinCenter(max_bin);

    // Fit
    h1[i]->Draw();
    h1[i]->Fit("gaus", "Q", "", max-10, max+10);
    f1[i]    = h1[i]->GetFunction("gaus");
    if (!f1[i]) {
      std::cerr << "#E Fit failed for " << hist << std::endl;
      return 1;
    }
    mean[i]  = f1[i]->GetParameter(1);

    if(num == 12 || i == NumOfSegTagPL-1)
      c1->Print(filename, "pdf");
  }

  c1->Print(filename + "]", "pdf");

  std::cout << "" << std::endl;
  std::cout << "#D Write HDPRM" << std::endl;
  std::cout << "" << std::endl;


  Double_t p1 = -module_lsb::kHulLrTdc;
  outputfile << "# HDPRM" << std::endl;
  outputfile << "# Cld" << "\t" << "PlId" << "\t" << "SegId"
	     << "\t" << "AorT" << "\t" << "UorD" << "\t"
	     << "p0" << "\t" << "p1" << std::endl;

  outputfile << "# Tag-PL Tdc" << std::endl;
  for(Int_t i=0; i<NumOfSegTagPL; i++){
    outputfile << 3 << "\t" << 0 << "\t" << i
	       << "\t" << 1 << "\t" << 0 << "\t"
	       << mean[i] << "\t" << p1 << std::endl;
  }
  return 0;
}
