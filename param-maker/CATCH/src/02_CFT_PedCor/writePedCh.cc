// Author : Miyu Yoshida
#include <cstdio>
#include <cstdlib>
#include <math.h>
#include <string.h>
#include <vector>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <sstream>

#include <TROOT.h>
#include <TString.h>
#include <TFile.h>
#include <TH1.h>
#include <TH2.h>
#include <TProfile.h>
#include <TNtuple.h>
#include <TRandom.h>
#include <TTree.h>
#include <TBranch.h>
#include <TChain.h>
#include <TChainElement.h>
#include <TGraph.h>
#include <TGraphErrors.h>
#include <TF1.h>
#include <TCanvas.h>
#include <TAxis.h>

#include "path_util.hh"
#include "hyps_constant.hh"

int main(int argc, char **argv)
{
  if (argc != 2) {
    std::cerr << "Usage : " << argv[0] << " <runnumber>" << std::endl;
    return 1;
  }

  int runnumber = atoi(argv[1]);

  TString filename = Form("%s/run%05d/run%05d_CFT.root", path_util::rootfile_dir().c_str(), runnumber, runnumber);

  TChain *chain = new TChain("tree");
  if (chain->Add(filename, 0) == 0) {
    std::cerr << "#E cannot read tree from : " << filename << std::endl;
    return 1;
  }

  filename.Form("%s/param-maker/CATCH/src/02_CFT_PedCor/pedestal_channel_%05d.txt", path_util::top_dir().c_str(), runnumber);
  std::ofstream outputfile(filename);
  if (!outputfile) {
    std::cerr << "#E cannot open output file : " << filename << std::endl;
    return 1;
  }

  std::cout << "#D start" << std::endl;

  char buf1[100], buf2[100];
  for (int i=0; i<kNumOfLayersCFT; i++) {
    for (int j=0; j<kNumOfSegCFT[i]; j++) {
      std::cout << "#D check channel" << std::endl;
      std::cout << i << " " << j << std::endl;

      TH1F *htmp = new TH1F("htmp","", 4000, 0, 4000);
      sprintf(buf1,"cftadc_h[%d][%d]", i, j);
      sprintf(buf2,"cftadc_h[%d][%d]>=100 && cftadc_h[%d][%d]<700", i, j, i, j);

      double n = chain->Project("htmp", buf1, buf2);
      if (n>0) {
	std::cout << i << " " << j << std::endl;
	outputfile << i << " " << j << std::endl;
      }
      delete htmp;
    }

  }
  outputfile.close();

}
