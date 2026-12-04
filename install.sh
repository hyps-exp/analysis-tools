#!/bin/bash
# Set up this repository after cloning it.
#
#   ./install.sh [--overwrite-config]
#
# 1. Make the symbolic links hyps-analyzer, param and hyps-geant4 at the
#    top of this repository. Each one points to ~/work/HYPS/<name>/pro.
# 2. Copy the settings of the macros from param-maker/config/template/
#    to param-maker/config/. The copies are the files that the macros
#    read and that you edit; git does not track them.
# 3. Build the programs of CATCH (make in param-maker/CATCH).
#
# A link or a file that already exists is never changed, so the script
# can be run again at any time, and a link to another place and an
# edited file are kept. It is reported with [INFO] if it is the same as
# what the script would make, and with [WARN] if it is different.
#
# --overwrite-config is the one exception: it replaces your files in
# param-maker/config/ with the templates, for example after the form of
# a template was changed. A file that differs from its template is
# moved to param-maker/config/backup/ first, under the same path, as
# <name>.bak.<date>_<time>, so your values are not lost. The links are
# not changed.
#
# The last line gives the numbers of the errors and the warnings of this
# script, because the output of make pushes them out of the screen.
# The warnings and the errors of make itself are not counted.
#
# If your directories are not in the default places, make the links by
# yourself, for example:
#   ln -sfn /path/to/hyps-analyzer/pro hyps-analyzer

set -u

usage() {
    echo "Usage: $0 [--overwrite-config]"
    echo "Options:"
    echo "  --overwrite-config  replace your files in param-maker/config/ with the"
    echo "                      templates. A file that differs from its template"
    echo "                      is moved to param-maker/config/backup/ first,"
    echo "                      as <name>.bak.<date>_<time>."
    echo "  -h, --help          show this message"
}

overwrite_config=0
for arg in "$@"; do
    case "$arg" in
        --overwrite-config) overwrite_config=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
    esac
done

top_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd) || exit 1
default_root="$HOME/work/HYPS"
link_names="hyps-analyzer param hyps-geant4"
config_dir="$top_dir/param-maker/config"
template_dir="$config_dir/template"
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
# The warnings and the errors are counted, to show the numbers at the end.
n_warn=0
n_error=0

heading() { echo "${CYAN}========== $* ==========${NC}"; }
info()    { echo "${GREEN}[INFO]${NC}  ${BOLD}$*${NC}"; }
warn()    { n_warn=$((n_warn + 1));   echo "${YELLOW}[WARN]${NC}  ${BOLD}$*${NC}" >&2; }
error()   { n_error=$((n_error + 1)); echo "${RED}[ERROR]${NC} ${BOLD}$*${NC}" >&2; }
# What to do about the warning or the error of the line above: no
# label, and the same indent as the text of that line.
hint()    { echo "        ${BOLD}Hint: $*${NC}" >&2; }

# "1 error", "2 errors"
count()   { if [ "$1" -eq 1 ]; then echo "$1 $2"; else echo "$1 $2s"; fi; }

# Shown whenever the script ends, also when it stops in the middle.
summary() {
    local status=$?
    local counts
    counts="$(count "$n_error" error), $(count "$n_warn" warning)"
    if [ "$status" -eq 0 ]; then
        info "Installation finished ($counts)"
    else
        echo "${RED}[ERROR]${NC} ${BOLD}Installation failed ($counts)${NC}" >&2
    fi
}
trap summary EXIT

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
# Config files for the macros
heading "Copy config files for macros"
if [ ! -d "$template_dir" ]; then
    error "Directory not found: $template_dir"
    exit 1
fi
# With --overwrite-config, a file that differs from its template is
# moved to this directory before the template is copied. Its name gets
# the date and the time at the end, so that an older backup is never
# overwritten.
backup_dir="$config_dir/backup"
backup_suffix=".bak.$(date +%Y%m%d_%H%M%S)"
n_overwritten=0
while IFS= read -r src; do
    rel="${src#"$template_dir"/}"
    dst="$config_dir/$rel"
    shown="param-maker/config/$rel"
    if [ -e "$dst" ]; then
        if cmp -s "$src" "$dst"; then
            info "$shown already exists (same as the template)"
        elif [ "$overwrite_config" -eq 1 ]; then
            # The template is copied to a temporary name first, so that
            # your file is moved only when the copy is ready. A backup
            # that already exists is not replaced.
            backup="$backup_dir/$rel$backup_suffix"
            tmp="$dst.new.$$"
            [ ! -e "$backup" ] && [ ! -L "$backup" ] && cp "$src" "$tmp" &&
                mkdir -p "$(dirname "$backup")" &&
                mv "$dst" "$backup" && mv "$tmp" "$dst" ||
                { rm -f "$tmp"; error "Cannot overwrite $shown"; exit 1; }
            warn "Overwrote $shown with the template; your file is kept as param-maker/config/backup/$rel$backup_suffix"
            n_overwritten=$((n_overwritten + 1))
        else
            warn "$shown already exists and differs from the template; it is not copied"
        fi
    else
        mkdir -p "$(dirname "$dst")" && cp "$src" "$dst" || exit 1
        info "Copied the template to $shown"
    fi
done < <(find "$template_dir" -type f | sort)
if [ "$n_overwritten" -ne 0 ]; then
    hint "the new files have the values of the templates; write your values again in them"
fi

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
