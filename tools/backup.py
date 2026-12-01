"""Backs up what the public repo leaves out to a private git repo: every theme's art
(themes/<name>/src/), the superseded art (data/history/) and the signing keys
(data/tools/*.jks and *.jks.pass). Its git folder is data/private.git, its work tree the repo
root. Only the paths in BACKUP are ever added, by force: the public .gitignore that keeps them out
of the public repo would otherwise keep them out of this one too (an in-tree .gitignore outranks
info/exclude).
  python -I tools/backup.py --remote <private repo URL>   first time: clone or start it, then back up
  python -I tools/backup.py                               commit new and changed files, push
  python -I tools/backup.py restore                       put back the missing files, overwrite nothing
A backup never records a deletion: a clone without the art backs up nothing rather than
erasing it. To drop a file from the backup, git rm it there by hand."""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT_DIR = os.path.join(ROOT, "data", "private.git")
BACKUP = ["themes/*/src/**", "data/history/**", "data/tools/*.jks", "data/tools/*.jks.pass"]


def git(*a, check=True, out=False):
    r = subprocess.run(["git", "--git-dir=" + GIT_DIR, "--work-tree=" + ROOT] + list(a),
                       check=check, text=True, capture_output=out, cwd=ROOT)   # pathspecs are root-relative
    return r.stdout if out else r.returncode


def setup(remote):
    if os.path.isdir(GIT_DIR):
        if remote:
            git("remote", "set-url", "origin", remote)
    else:
        if not remote:
            sys.exit("no data/private.git yet: run once with --remote <private repo URL>")
        if subprocess.run(["git", "ls-remote", "--exit-code", remote, "HEAD"], capture_output=True).returncode == 0:
            subprocess.run(["git", "clone", "-q", "--bare", remote, GIT_DIR], check=True)
            git("config", "core.bare", "false")
            git("reset", "-q")   # the index from HEAD; the work tree is left as it is
        else:   # an empty or new repo
            subprocess.run(["git", "init", "-q", "--bare", "-b", "main", GIT_DIR], check=True)
            git("config", "core.bare", "false")
            git("remote", "add", "origin", remote)


def backup():
    import glob
    have = [p for p in BACKUP if glob.glob(os.path.join(ROOT, p), recursive=True)]   # git refuses a pathspec that matches nothing
    if have:
        git("add", "--force", "--ignore-removal", "--", *[":(glob)" + p for p in have])
    if git("diff", "--cached", "--quiet", check=False) == 0:
        print("nothing new to back up")
    else:
        git("commit", "-q", "-m", "Back up art and keys")
        print(git("show", "--stat", "--format=%h %s", "HEAD", out=True))
    git("push", "-q", "-u", "origin", "HEAD:main")
    print("pushed")


def restore():
    missing = [f for f in git("ls-files", "--deleted", out=True).splitlines() if f]
    if missing:
        git("checkout", "--", *missing)
    print("restored %d file(s)" % len(missing))


def main(argv):
    remote = argv[argv.index("--remote") + 1] if "--remote" in argv else None
    setup(remote)
    restore() if "restore" in argv else backup()


if __name__ == "__main__":
    main(sys.argv)
