// Paths of the directories that the macros and the programs read and write.
//
//   #include "../include/path_util.hh"      (path from the file that includes it)
//
//   path_util::top_dir()        <top>
//   path_util::rootfile_dir()   <top>/rootfile
//   path_util::txt_dir()        <top>/output/txt
//   path_util::pdf_dir()        <top>/output/pdf
//   path_util::config_dir()     <top>/param-maker/config
//   path_util::param_dir()      <top>/param
//
//   Form("%s/run%05d/run%05d_CFT.root", path_util::rootfile_dir().c_str(), run, run)
//   std::string dir = path_util::txt_dir();     (keep the string, not the pointer from .c_str())
//
// The functions return std::string. A TString can be made from it
// (TString s = path_util::txt_dir();), and .c_str() gives the
// const char* for Form() and for the ROOT functions that take a file
// name. Do not join it to a TString with +: in a macro that is an error
// (ambiguous operator+). Join it to "..." or use Form().
//
// <top> is the top directory of analysis-tools. It is searched from the
// current directory upwards, so start the macro or the program in any
// directory inside analysis-tools (the scripts do). The directories
// behind the links output/, rootfile/ and param/ are outside
// analysis-tools, so it does not work when started there. Nothing has
// to be set, and nothing is stored when a program is built: a copy of
// analysis-tools in another place works without building it again.

#ifndef PATH_UTIL_HH_
#define PATH_UTIL_HH_

#include <filesystem>
#include <stdexcept>
#include <string>

namespace path_util {

// The marker of the top directory: the path of this file from the top.
// Change it when this file is moved.
inline constexpr const char* kMarker = "param-maker/include/path_util.hh";

// The first directory, from the current directory upwards, that has kMarker.
inline std::string top_dir()
{
  namespace fs = std::filesystem;
  const fs::path current_dir = fs::current_path();
  fs::path dir = current_dir;
  while (!fs::exists(dir / kMarker)) {
    if (dir == dir.parent_path())  // "/" is reached
      throw std::runtime_error("path_util.hh: the current directory " + current_dir.string() +
                               " is not inside analysis-tools. Run it inside analysis-tools.");
    dir = dir.parent_path();  // one directory up
  }
  return dir.string();
}

inline std::string rootfile_dir() { return top_dir() + "/rootfile"; }
inline std::string txt_dir()      { return top_dir() + "/output/txt"; }
inline std::string pdf_dir()      { return top_dir() + "/output/pdf"; }
inline std::string config_dir()   { return top_dir() + "/param-maker/config"; }
inline std::string param_dir()    { return top_dir() + "/param"; }

} // namespace path_util

#endif // PATH_UTIL_HH_
