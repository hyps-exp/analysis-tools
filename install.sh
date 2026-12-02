#!/bin/bash
# Set up this repository after cloning it.
#
#   ./install.sh
#
# 1. Make the symbolic links hyps-analyzer, param and hyps-geant4 at the
#    top of this repository. Each one points to ~/work/HYPS/<name>/pro.
# 2. Build the programs of CATCH (make in param-maker/CATCH).
#
# A link that already exists is never changed, so the script can be run
# again at any time, and a link to another place is kept. It is reported
# with [INFO] if it is the same as what the script would make, and with
# [WARN] if it is different.
#
# If your directories are not in the default places, make the links by
# yourself, for example:
#   ln -sfn /path/to/hyps-analyzer/pro hyps-analyzer

set -u

top_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd) || exit 1
default_root="$HOME/work/HYPS"
link_names="hyps-analyzer param hyps-geant4"
catch_dir="$top_dir/param-maker/CATCH"

# Bold and colors (ANSI escape sequences). Every message of this script
# is bold, to tell it from the output of make. The label and the
# headings are colored too. The sequences are used only when the output
# is a terminal, so that a log file gets plain text. Set NO_COLOR to
# turn them off.
if [ -t 1 ] && [ -t 2 ] && [ -z "${NO_COLOR:-}" ]; then
    RED=$'\033[1;31m'
    GREEN=$'\033[1;32m'
    YELLOW=$'\033[1;33m'
    CYAN=$'\033[1;36m'
    BOLD=$'\033[1m'
    NC=$'\033[0m'
else
    RED='' GREEN='' YELLOW='' CYAN='' BOLD='' NC=''
fi

# _____________________________________________________________________________
heading() { echo "${CYAN}========== $* ==========${NC}"; }
info()    { echo "${GREEN}[INFO]${NC}  ${BOLD}$*${NC}"; }
warn()    { echo "${YELLOW}[WARN]${NC}  ${BOLD}$*${NC}" >&2; }
error()   { echo "${RED}[ERROR]${NC} ${BOLD}$*${NC}" >&2; }
# What to do about the warning or the error of the line above: no
# label, and the same indent as the text of that line.
hint()    { echo "        ${BOLD}Hint: $*${NC}" >&2; }

# _____________________________________________________________________________
info "Installation started"

# _____________________________________________________________________________
# Symbolic links
heading "Create symbolic links"
not_ready=0
for name in $link_names; do
    link="$top_dir/$name"
    target="$default_root/$name/pro"
    if [ -L "$link" ]; then
        if [ -d "$link" ] && [ -d "$target" ] &&
           [ "$(cd -- "$link" && pwd -P)" = "$(cd -- "$target" && pwd -P)" ]; then
            info "$name already exists (-> $(readlink "$link"))"
        elif [ -d "$link" ]; then
            warn "$name already exists and points to another place (-> $(readlink "$link")); it is not changed"
        else
            warn "$name -> $(readlink "$link"): the target is not a directory"
            not_ready=1
        fi
    elif [ -e "$link" ]; then
        warn "$name already exists and is not a symbolic link; it is not changed"
    elif [ -d "$target" ]; then
        ln -s "$target" "$link" || exit 1
        info "Made the link $name -> $target"
    else
        warn "$name: the default place is not a directory: $target"
        hint "make the link by yourself (ln -s <your directory> $name)"
        not_ready=1
    fi
done

# _____________________________________________________________________________
# Programs of CATCH
heading "Compile programs for CATCH"
if [ ! -f "$catch_dir/Makefile" ]; then
    error "Makefile not found: $catch_dir/Makefile"
    exit 1
fi
info "Start make"
if ! make -C "$catch_dir" -j; then
    error "The build of CATCH failed (make -C $catch_dir)"
    exit 1
fi
info "Make completed successfully"

# _____________________________________________________________________________
if [ "$not_ready" -ne 0 ]; then
    error "A symbolic link is not ready; see the warnings above"
    exit 1
fi
info "Installation finished"
