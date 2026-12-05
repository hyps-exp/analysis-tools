#!/usr/bin/env python3

from pathlib import Path
import subprocess
import sys


# _____________________________________________________________________________
def get_arg(i, default=None, cast=str):
    try:
        return cast(sys.argv[i])
    except (IndexError, ValueError):
        return default


path = get_arg(1)
comment = get_arg(2)
# Files to commit, as paths from <path>. Without them, every change
# under <path> is committed.
files = sys.argv[3:]

# Put at the head of the subject of every commit made by this script,
# to tell it from a commit written by hand:
#   git log --grep='^\[auto\]'
AUTO_TAG = "[auto]"


# _____________________________________________________________________________
def auto_message(comment):
    """Return comment with AUTO_TAG at the head of its subject line.

    The first line of comment is the subject. A body can follow after
    an empty line. AUTO_TAG is not added twice.
    """
    text = comment.strip()
    if text.startswith(AUTO_TAG):
        return text
    return f"{AUTO_TAG} {text}"


# _____________________________________________________________________________
def run_git(directory, *args, check=True):
    return subprocess.run(["git", *args], cwd=directory, check=check)


# _____________________________________________________________________________
def main():
    if path is None or comment is None or not comment.strip():
        print('usage: python3 gitpush.py <path> "<comment>" [file ...]')
        print('  With files, only these files are committed.')
        print('  Without files, every change under <path> is committed.')
        return 1

    directory = Path(path).expanduser().resolve()
    if not directory.is_dir():
        print(f"error: no such directory: {directory}")
        return 1

    # With files, only they are added and committed: other changes
    # under <path>, staged or not, are left as they are.
    targets = files or ["."]

    committed = False
    try:
        run_git(directory, "pull", "--ff-only")
        if files:
            run_git(directory, "add", "--", *targets)
        else:
            run_git(directory, "add", "-A", "--", *targets)

        result = run_git(directory, "diff", "--cached", "--quiet", "--",
                         *targets, check=False)
        if result.returncode == 0:
            return 0
        if result.returncode != 1:
            raise subprocess.CalledProcessError(result.returncode, result.args)

        run_git(directory, "commit", "--only", "-m", auto_message(comment),
                "--", *targets)
        committed = True
        run_git(directory, "push")
    except (subprocess.CalledProcessError, OSError) as error:
        print(f"error: git failed: {error}", file=sys.stderr)
        if committed:
            message = (
                "[ERROR] The commit succeeded, but git push failed.\n"
                "Run git push again from the ../param directory."
            )
            if sys.stderr.isatty():
                message = f"\033[1;31m{message}\033[0m"
            print(message, file=sys.stderr)        
        return 1

    return 0


# _____________________________________________________________________________
if __name__ == "__main__":
    sys.exit(main())
