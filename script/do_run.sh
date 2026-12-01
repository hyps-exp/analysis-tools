#!/bin/bash

if [ "$#" -ne 5 ]; then
    echo "$0 <program name> <start run number> <stop run number> <root file directory> <production or others>"
    exit 1
fi
program="$1"
start="$2"
end="$3"
root_dir="$4"
run_type="$5"
file_name="${SUBMITTER_RUNLIST_NAME:-runlist_${program}_${run_type}_${start}_${end}_$$.yml}"

if [ "$run_type" != "production" ] && [ "$run_type" != "others" ]; then
    echo "run type must be production or others"
    exit 1
fi
script_dir=$(cd -- "$(dirname -- "$0")" && pwd) || exit 1
python_bin="${PYTHON_EXECUTABLE:-python3}"

# The analyzer and the parameters are found through two symbolic links
# at the top of this repository (see README.md):
#   hyps-analyzer -> the directory of the analyzer that has bin/ and runmanager/
#   param         -> the directory of the parameters that has conf/
# No path of an analyzer is written in the scripts.
analyzer_link="$script_dir/../hyps-analyzer"
if ! analyzer_dir=$(cd -- "$analyzer_link" 2>/dev/null && pwd -P); then
    echo "error: $analyzer_link is not a directory; make a symbolic link to" \
         "the directory of the analyzer that has bin/ and runmanager/" >&2
    exit 1
fi
runmanager_dir="$analyzer_dir/runmanager"
if [ ! -d "$runmanager_dir/runlist" ]; then
    echo "error: $runmanager_dir/runlist is not a directory" >&2
    exit 1
fi
if ! conf_dir=$(cd -- "$script_dir/../param/conf" 2>/dev/null && pwd -P); then
    echo "error: $script_dir/../param/conf is not a directory; make a symbolic" \
         "link named param to the directory of the parameters" >&2
    exit 1
fi

# Copy the template, writing the real paths in place of @WORKDIR@ and
# @CONF_DIR@. Comment lines are copied as they are. "&" and "\" are
# special in the replacement text of awk, so they are escaped first.
WORKDIR_PATH="$analyzer_dir" CONF_DIR_PATH="$conf_dir" awk '
    BEGIN {
        workdir = ENVIRON["WORKDIR_PATH"]; gsub(/[\\&]/, "\\\\&", workdir)
        confdir = ENVIRON["CONF_DIR_PATH"]; gsub(/[\\&]/, "\\\\&", confdir)
    }
    !/^[[:space:]]*#/ { gsub(/@WORKDIR@/, workdir); gsub(/@CONF_DIR@/, confdir) }
    { print }
' "$script_dir/../runlist_template.yml" > "$runmanager_dir/runlist/$file_name" || exit 1
if grep -v '^[[:space:]]*#' "$runmanager_dir/runlist/$file_name" | grep -q '@[A-Z_]*@'; then
    echo "error: a placeholder is left in $runmanager_dir/runlist/$file_name" >&2
    exit 1
fi
"$python_bin" "$script_dir/make_runlist.py" "$file_name" "$program" "$start" "$end" "$run_type" "$root_dir" || exit 1

cd "$runmanager_dir" || exit 1
"$python_bin" ./run.py "runlist/$file_name" || exit 1

sleep 5
