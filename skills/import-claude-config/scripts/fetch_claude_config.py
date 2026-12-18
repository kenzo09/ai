#!/usr/bin/env python3
"""Downloads selected paths from a public GitHub repo (or reuses an existing
local checkout of it) and reports each file as NEW, IDENTICAL, EOL-ONLY (same
content, different line endings) or CONFLICT (exists locally with different
content) versus an installation target directory. Never writes into the target
itself - the caller (agent) decides what to do with conflicts.

Run list_claude_tree.py first to see what's available and let the user
pick which of SELECTED... to import (or the root itself for everything).

Usage: fetch_claude_config.py <owner/repo> [ref] [root_subpath] [target_dir] [selected...] [flags]
  ref          default: repo's default branch
  root_subpath default: .claude - the local target_dir corresponds to this repo path
  target_dir   default: .claude - relative to the current working directory; a path
               resolving outside the cwd is refused (exit 2) unless --external is
               passed. Run from the project root. --external exists for the
               user-global destination (~/.claude) and only when the user chose it.
  selected...  one or more repo paths to import, each equal to root_subpath or nested
               under it (e.g. ".claude/skills", ".claude/agents/reviewer.md",
               ".claude/CLAUDE.md"). Defaults to [root_subpath] - i.e. import everything.

  Flags (anywhere in argv):
  --from-dir DIR  do not download anything; use an existing local directory (e.g. a
                  git clone of the repo, at its root) as the source of files to compare.
  --out DIR       download into DIR instead of a temp staging directory. DIR is the
                  persistent directory the user asked the repo to be saved in; files
                  at the selected paths already there are overwritten with the
                  remote version.
  --external      allow target_dir to resolve outside the current working directory.
"""
import filecmp
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path


def _request(url):
    req = urllib.request.Request(url)
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"token {token}")
    return req


def api_get(url):
    try:
        with urllib.request.urlopen(_request(url), timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        print(f"GitHub API error {e.code} for {url}: {e.read().decode(errors='replace')}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"Network error for {url}: {e.reason}", file=sys.stderr)
        sys.exit(1)


def download(url, dest: Path):
    with urllib.request.urlopen(_request(url), timeout=30) as resp:
        dest.write_bytes(resp.read())


def same_but_eol(a: Path, b: Path):
    """True when two files differ only in line endings - a constant false-positive
    source on Windows, where a CRLF checkout diffs against LF raw GitHub content."""
    norm = lambda p: p.read_bytes().replace(b"\r\n", b"\n")
    return norm(a) == norm(b)


def under(path, sel):
    # "." (or empty) as root/selected means "everything", e.g. repo-root layouts.
    if sel in (".", ""):
        return True
    sel = sel.rstrip("/")
    return path == sel or path.startswith(sel + "/")


def _expand(p: str) -> str:
    return os.path.expandvars(os.path.expanduser(p))


def _extract_flags(args):
    external = False
    from_dir = None
    out_dir = None
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--external":
            external = True
            i += 1
        elif a in ("--from-dir", "--out"):
            if i + 1 >= len(args):
                print(f"{a} requires a directory argument", file=sys.stderr)
                sys.exit(1)
            if a == "--from-dir":
                from_dir = args[i + 1]
            else:
                out_dir = args[i + 1]
            i += 2
        else:
            rest.append(a)
            i += 1
    if from_dir and out_dir:
        print("--from-dir and --out are mutually exclusive", file=sys.stderr)
        sys.exit(1)
    return rest, from_dir, out_dir, external


def main():
    args = _extract_flags(sys.argv[1:])
    args, from_dir, out_dir, external = args
    if not args:
        print(
            "usage: fetch_claude_config.py <owner/repo> [ref] [root_subpath] [target_dir] "
            "[selected...] [--from-dir DIR | --out DIR] [--external]",
            file=sys.stderr,
        )
        sys.exit(1)

    repo = args[0]
    ref = args[1] if len(args) > 1 and args[1] else ""
    root = (args[2] if len(args) > 2 and args[2] else ".claude").rstrip("/")
    target_dir = args[3] if len(args) > 3 and args[3] else ".claude"
    selected = args[4:] if len(args) > 4 else []
    if not selected:
        selected = [root]

    # target_dir is resolved against the current project. Writing into a global
    # config dir (~/.claude) is allowed only with an explicit --external, which
    # the agent passes only when the user chose the user-global destination.
    project = Path.cwd().resolve()
    target_path = (project / _expand(target_dir)).resolve()
    if target_path != project and project not in target_path.parents:
        if not external:
            print(
                "REFUSED: target_dir must stay inside the current project, unless --external is passed.\n"
                f"  project (cwd): {project}\n"
                f"  target_dir:    {target_path}\n"
                "Run this script from the project root and pass a RELATIVE target_dir such as\n"
                "'.claude' or '.claude/skills'. The one legitimate external target is the\n"
                "user-global destination (~/.claude), and only when the user chose it - then\n"
                "pass --external explicitly.",
                file=sys.stderr,
            )
            sys.exit(2)

    is_temp = False

    if from_dir:
        source = Path(_expand(from_dir)).resolve()
        if not source.is_dir():
            print(f"REFUSED: --from-dir is not a directory: {source}", file=sys.stderr)
            sys.exit(1)
        # Local source (e.g. a git clone): walk it instead of hitting the API.
        paths = []
        for p in sorted(source.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(source).as_posix()
            if rel == ".git" or rel.startswith(".git/"):
                continue
            if under(rel, root) and any(under(rel, sel) for sel in selected):
                paths.append(rel)
        if not paths:
            print(f"No files found under the selected path(s) in {source}: {' '.join(selected)}", file=sys.stderr)
            sys.exit(1)
        print(f"Comparing {len(paths)} file(s) from local {source} (selected: {' '.join(selected)})")
    else:
        if not ref:
            info = api_get(f"https://api.github.com/repos/{repo}")
            ref = info.get("default_branch", "")
            if not ref:
                print(f"Could not resolve default branch for {repo} (repo missing/private/rate-limited?)", file=sys.stderr)
                sys.exit(1)

        if out_dir:
            source = Path(_expand(out_dir)).resolve()
            source.mkdir(parents=True, exist_ok=True)
        else:
            source = Path(tempfile.mkdtemp())
            is_temp = True

        tree = api_get(f"https://api.github.com/repos/{repo}/git/trees/{ref}?recursive=1")

        if tree.get("truncated"):
            print("WARNING: repo tree was truncated by the GitHub API (very large repo) - some files may be missing", file=sys.stderr)

        blobs = [
            entry
            for entry in tree.get("tree", [])
            if entry.get("type") == "blob"
            and under(entry.get("path", ""), root)
            and any(under(entry["path"], sel) for sel in selected)
        ]
        paths = [entry["path"] for entry in blobs]

        if not paths:
            print(f"No files found under the selected path(s) in {repo}@{ref}: {' '.join(selected)}", file=sys.stderr)
            if is_temp:
                shutil.rmtree(source, ignore_errors=True)
            sys.exit(1)

        for entry in blobs:
            p = entry["path"]
            dest = source / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            raw_url = f"https://raw.githubusercontent.com/{repo}/{ref}/{p}"
            download(raw_url, dest)
            # GitHub marks executables as mode 100755. write_bytes() creates 0644, which
            # silently breaks an imported hook script on Linux/macOS. No-op on Windows,
            # which has no exec bit - copy the file with shutil.copy (not copyfile) to keep it.
            if entry.get("mode") == "100755" and os.name != "nt":
                dest.chmod(dest.stat().st_mode | 0o111)

        print(f"Downloaded {len(paths)} file(s) from {repo}@{ref} (selected: {' '.join(selected)}) into {source}")

    print()
    print(f"=== STATUS vs {target_path} ===")
    root_prefix = root + "/"
    for p in paths:
        rel = p[len(root_prefix):] if p.startswith(root_prefix) else p
        local_file = target_path / rel
        staged_file = source / p
        if not local_file.exists():
            print(f"NEW      {rel}")
        elif filecmp.cmp(local_file, staged_file, shallow=False):
            print(f"IDENTICAL {rel}")
        elif same_but_eol(local_file, staged_file):
            print(f"EOL-ONLY {rel}")
        else:
            print(f"CONFLICT {rel}")

    print()
    print(f"SOURCE_DIR={source}")
    if is_temp:
        # Backward-compatible alias: temp staging directories are disposable.
        print(f"STAGING_DIR={source}")
    print(f"(source files live under SOURCE_DIR/... - copy or link from there, never edit in place)")


if __name__ == "__main__":
    main()
