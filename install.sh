#!/bin/bash
# Set up this repository after cloning it.
#
#   ./install.sh
#
# 1. Make the symbolic links hyps-analyzer, param and hyps-geant4 at the
#    top of this repository. Each one points to ~/work/HYPS/<name>/pro.
#    A link that already exists is kept as it is, so a link that you
#    made to another place is not changed.
# 2. Build the programs of CATCH (make in param-maker/CATCH).
#
# If your directories are not in the default places, make the links by
# yourself, for example:
#   ln -sfn /path/to/hyps-analyzer/pro hyps-analyzer
#
# The script can be run again at any time.

set -u

top_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd) || exit 1
default_root="$HOME/work/HYPS"
catch_dir="$top_dir/param-maker/CATCH"
link_names="hyps-analyzer param hyps-geant4"

# Bold colors (ANSI escape sequences). They are used only when the output is
# a terminal, so that a log file gets plain text. Set NO_COLOR to turn
# them off.
if [ -t 1 ] && [ -t 2 ] && [ -z "${NO_COLOR:-}" ]; then
    RED=$'\033[1;31m'
    GREEN=$'\033[1;32m'
    YELLOW=$'\033[1;33m'
    CYAN=$'\033[1;36m'
    NC=$'\033[0m'
else
    RED='' GREEN='' YELLOW='' CYAN='' NC=''
fi

# _____________________________________________________________________________
heading() { echo "${CYAN}========== $* ==========${NC}"; }
made()    { echo "${GREEN}[MADE]${NC}  $*"; }
kept()    { echo "${GREEN}[KEPT]${NC}  $*"; }
info()    { echo "${GREEN}[INFO]${NC}  $*"; }
warn()    { echo "${YELLOW}[WARN]${NC}  $*" >&2; }
error()   { echo "${RED}[ERROR]${NC} $*" >&2; }

# _____________________________________________________________________________
# Symbolic links
heading "Symbolic links"
not_ready=0
for name in $link_names; do
    link="$top_dir/$name"
    target="$default_root/$name/pro"
    if [ -L "$link" ]; then
        if [ -d "$link" ]; then
            kept "$name -> $(readlink "$link")"
        else
            warn "$name -> $(readlink "$link"): the target is not a directory"
            not_ready=1
        fi
    elif [ -e "$link" ]; then
        kept "$name is not a symbolic link; it is left as it is"
    elif [ -d "$target" ]; then
        ln -s "$target" "$link" || exit 1
        made "$name -> $target"
    else
        warn "$name: the default place is not a directory: $target"
        warn "  Make the link by yourself: ln -s <your directory> $name"
        not_ready=1
    fi
done

# _____________________________________________________________________________
# Programs of CATCH
heading "Programs of CATCH"
if [ ! -f "$catch_dir/Makefile" ]; then
    error "Makefile not found: $catch_dir/Makefile"
    exit 1
fi
info "Start make"
if ! make -C "$catch_dir" -j; then
    error "the build of CATCH failed (make -C $catch_dir)"
    exit 1
fi
info "make completed successfully"

# _____________________________________________________________________________
if [ "$not_ready" -ne 0 ]; then
    error "a symbolic link is not ready; see the warnings above"
    exit 1
fi
heading "Installation is finished"
