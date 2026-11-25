#!/usr/bin/env python3
"""Finish (or refresh) a Remotion Loaded install. Safe to run again at any time.

    <python> scripts/setup.py            the Claude skill, the project skills, the packages, then a check
    <python> scripts/setup.py --after    the same, quietly (the auto-updater runs this after an update)
    <python> scripts/setup.py --extras   download the pieces that belong to other authors
    <python> scripts/setup.py --check    only check; changes nothing

Run from the installed folder (~/solnest/remotion-loaded), where <python> is bin/py.

What it does:
  skill     copies skill/remotion-loaded/ to ~/.claude/skills/remotion-loaded/
  project   copies project/.agents/skills/<name>/ to project/.claude/skills/<name>/ so
            Claude Code loads them when the project folder is open (real folders, no
            links, so it works on Windows too)
  packages  runs `npm install` in project/ when the packages are missing or the lock
            file changed since the last install
  check     proves the files load and Remotion answers. Read-only.

--extras downloads, straight from their authors and pinned to one reviewed commit, the
pieces this repo does not ship because their repos carry no license file (see
LICENSE-CREDITS.md). Each one is optional: a failed download is reported and setup goes on.

Standard library only. REMOTION_LOADED_EXTRAS_DIR=<folder> reads the extras from that
folder instead of GitHub (offline tests only).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
SKILL = "remotion-loaded"
LOCAL_EXTRAS = "REMOTION_LOADED_EXTRAS_DIR"
UA = {"User-Agent": "solnest-remotion-loaded-setup"}
NODE_MIN = 20
NPM_TIMEOUT = 780            # the auto-updater gives the whole after step 900 seconds
STAMP = ".solnest-lock-hash"  # inside node_modules: the lock file the packages were installed from

# Pieces that belong to other authors and are not in this repo. Pinned to a commit, so a
# member never gets a version nobody here has looked at. To move to a newer one, change
# the commit in a release.
EXTRAS = [
    {"name": "remotion-best-practices",
     "what": "Remotion's own best-practice skill",
     "repo": "remotion-dev/skills",
     "commit": "a3f4098a2afd0e13f6a6f8c8760e275f75457ea9",
     "folder": "skills/remotion-best-practices",
     "dest": "project/.agents/skills/remotion-best-practices",
     "proof": "SKILL.md"},
    {"name": "caption-styles-catalog",
     "what": "extra caption styles and examples",
     "repo": "ali-abassi/remotion-templates",
     "commit": "6430d423c417b360e598b64a852e7cc57ed9afbe",
     # Only the text files: the full repo is over 300 MB of preview videos.
     "files": ["README.md", "SKILL.md", "examples/tiktok-captions.tsx", "examples/text-animations.tsx",
               "examples/transitions.tsx", "examples/audio-visualizer.tsx"],
     "dest": "caption-styles-catalog",
     "proof": "examples/tiktok-captions.tsx"},
]


class SetupError(RuntimeError):
    """Something a member (or Claude) has to act on."""


def say(tag: str, label: str, text: str) -> None:
    print(f"[{tag}] {label:<9} {text}", flush=True)


# ── The Claude skill ───────────────────────────────────────────────────
def install_skill(root: Path = ROOT, home: Path | None = None) -> Path:
    src = root / "skill" / SKILL
    if not (src / "SKILL.md").is_file():
        raise SetupError(f"{src} has no SKILL.md. Run the installer again")
    dest = (home or Path.home()) / ".claude" / "skills" / SKILL
    if dest.is_symlink() or (dest / ".git").exists():
        raise SetupError(f"{dest} is a link or a git checkout (a developer's copy). Nothing was changed")
    if (dest / "SKILL.md").is_file():
        head = (dest / "SKILL.md").read_text(encoding="utf-8", errors="replace")[:600]
        if not re.search(rf"^name:\s*{SKILL}\s*$", head, re.M):
            raise SetupError(f"{dest} holds a different skill. Nothing was changed")
    for path in sorted(src.rglob("*")):
        if path.is_file():
            target = dest / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    return dest


def link_project_skills(root: Path = ROOT) -> list[str]:
    """project/.agents/skills/<name> -> project/.claude/skills/<name>, as real folders."""
    src = root / "project" / ".agents" / "skills"
    dest = root / "project" / ".claude" / "skills"
    names = []
    if not src.is_dir():
        return names
    dest.mkdir(parents=True, exist_ok=True)
    for folder in sorted(p for p in src.iterdir() if (p / "SKILL.md").is_file()):
        target = dest / folder.name
        if target.is_symlink() or target.is_file():      # an old link, or the text file a link became
            target.unlink()
        shutil.copytree(folder, target, dirs_exist_ok=True)
        names.append(folder.name)
    return names


# ── Node and the packages ──────────────────────────────────────────────
def node_major() -> int | None:
    node = shutil.which("node")
    if not node:
        return None
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.match(r"v?(\d+)\.", out.strip())
    return int(m.group(1)) if m else None


def _lock_hash(project: Path) -> str:
    h = hashlib.sha256()
    for name in ("package.json", "package-lock.json"):
        with contextlib.suppress(OSError):
            h.update((project / name).read_bytes())
    return h.hexdigest()


def packages_current(root: Path = ROOT) -> bool:
    project = root / "project"
    try:
        stamp = (project / "node_modules" / STAMP).read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return stamp == _lock_hash(project) and (project / "node_modules" / "remotion" / "package.json").is_file()


def install_packages(root: Path = ROOT) -> str:
    project = root / "project"
    if packages_current(root):
        return "already installed"
    npm = shutil.which("npm")
    if not npm:
        raise SetupError("npm was not found. Install Node.js 20 or newer from https://nodejs.org (pick LTS), "
                         "then run this again")
    try:
        r = subprocess.run([npm, "install", "--no-fund", "--no-audit"], cwd=project, capture_output=True,
                           text=True, timeout=NPM_TIMEOUT, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        raise SetupError("npm install took too long and was stopped. Check the internet connection and "
                         "run this again") from e
    except OSError as e:
        raise SetupError(f"npm could not start ({type(e).__name__})") from e
    if r.returncode != 0:
        tail = "\n".join((r.stderr or r.stdout).strip().splitlines()[-12:])
        raise SetupError(f"npm install failed:\n{tail}")
    (project / "node_modules" / STAMP).write_text(_lock_hash(project) + "\n", encoding="utf-8")
    return "installed"


# ── Check (read-only) ──────────────────────────────────────────────────
def check_files(root: Path = ROOT) -> str:
    """The shipped files load. A release that fails this must not stay installed."""
    try:
        kit = json.loads((root / "kit.json").read_text(encoding="utf-8"))
        version = (root / "VERSION").read_text(encoding="utf-8").strip()
        pkg = json.loads((root / "project" / "package.json").read_text(encoding="utf-8"))
        runbook = (root / "CLAUDE.md").read_text(encoding="utf-8")
        skill = (root / "skill" / SKILL / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        raise SetupError(f"a kit file does not load ({type(e).__name__}: {e})") from e
    if not isinstance(kit, dict) or kit.get("kit") != SKILL:
        raise SetupError("kit.json is not Remotion Loaded's")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SetupError("VERSION is not a version number")
    if "remotion" not in (pkg.get("dependencies") or {}):
        raise SetupError("project/package.json does not list remotion")
    if "## SETUP" not in runbook:
        raise SetupError("CLAUDE.md has no SETUP section")
    if not re.search(rf"^name:\s*{SKILL}\s*$", skill[:600], re.M):
        raise SetupError("skill/remotion-loaded/SKILL.md has no name line")
    if not (root / "project" / "src" / "Root.tsx").is_file():
        raise SetupError("project/src/Root.tsx is missing")
    for py in sorted((root / "scripts").glob("*.py")):
        try:
            compile(py.read_bytes(), str(py), "exec")
        except (SyntaxError, ValueError) as e:
            raise SetupError(f"scripts/{py.name} does not parse ({e})") from e
    return version


def remotion_answers(root: Path = ROOT) -> str:
    """Asks the installed Remotion for its versions. Starts nothing, renders nothing."""
    project = root / "project"
    cli = project / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    node = shutil.which("node")
    if not node or not cli.is_file():
        raise SetupError("Remotion is not installed in project/ yet. Run scripts/setup.py")
    try:
        r = subprocess.run([node, str(cli), "versions"], cwd=project, capture_output=True, text=True,
                           timeout=120, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as e:
        raise SetupError(f"Remotion did not start ({type(e).__name__})") from e
    out = r.stdout + r.stderr
    m = re.search(r"On version:\s*v?(\d+\.\d+\.\d+)", out)
    if r.returncode != 0 or "remotion" not in out:
        raise SetupError("Remotion did not answer:\n" + "\n".join(out.strip().splitlines()[-8:]))
    if m:
        return m.group(1)
    with contextlib.suppress(OSError, ValueError):       # mixed versions: say the main package's
        return str(json.loads((project / "node_modules" / "remotion" / "package.json")
                              .read_text(encoding="utf-8")).get("version"))
    return "unknown"


# ── Extras: other authors' pieces, from their own repos ────────────────
def _get(url: str, timeout: float = 120) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def _extra_files(extra: dict) -> dict[str, bytes]:
    """{path inside dest: bytes} for one extra. Raises OSError/ValueError when it cannot."""
    local = os.environ.get(LOCAL_EXTRAS)
    slug = extra["repo"].replace("/", "__")
    files: dict[str, bytes] = {}
    if "files" in extra:
        for rel in extra["files"]:
            if local:
                files[rel] = (Path(local) / slug / rel).read_bytes()
            else:
                files[rel] = _get(f"https://raw.githubusercontent.com/{extra['repo']}/{extra['commit']}/{rel}")
        return files
    blob = (Path(local) / f"{slug}.tar.gz").read_bytes() if local else \
        _get(f"https://github.com/{extra['repo']}/archive/{extra['commit']}.tar.gz")
    want = PurePosixPath(extra["folder"]).parts
    meta = (tarfile.XGLTYPE, tarfile.XHDTYPE)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for m in tar.getmembers():
            parts = PurePosixPath(m.name).parts
            if m.type in meta or m.isdir():
                continue
            if m.name.startswith(("/", "\\")) or ".." in parts:
                raise ValueError(f"unsafe path in the download ({m.name})")
            if parts[1:1 + len(want)] != want or len(parts) <= 1 + len(want):
                continue
            if not m.isfile():
                continue                      # a link inside someone else's repo: skip it
            files["/".join(parts[1 + len(want):])] = tar.extractfile(m).read()
    return files


def install_extras(root: Path = ROOT, refresh: bool = False) -> list[tuple[str, str, str]]:
    """[(tag, name, message)]. Never raises for a failed download: every extra is optional."""
    results = []
    for extra in EXTRAS:
        dest = root / extra["dest"]
        if (dest / extra["proof"]).is_file() and not refresh:
            results.append(("ok", extra["name"], f"already here ({extra['what']})"))
            continue
        try:
            files = _extra_files(extra)
            if extra["proof"] not in files:
                raise ValueError(f"the download has no {extra['proof']}")
        except (OSError, ValueError, EOFError, tarfile.TarError, urllib.error.URLError) as e:
            results.append(("--", extra["name"], f"could not be downloaded ({type(e).__name__}). Optional: "
                                                 f"everything else works without it"))
            continue
        for rel, data in files.items():
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (dest / "SOURCE.txt").write_text(
            f"Downloaded by Remotion Loaded setup from https://github.com/{extra['repo']}\n"
            f"commit {extra['commit']}\nThis folder belongs to its author. See LICENSE-CREDITS.md.\n",
            encoding="utf-8")
        results.append(("ok", extra["name"], f"{len(files)} file(s) from github.com/{extra['repo']}"))
    return results


# ── Commands ───────────────────────────────────────────────────────────
def run_all(after: bool = False) -> int:
    version = check_files()
    say("ok", "files", f"version {version} loads")
    say("ok", "skill", str(install_skill()))
    names = link_project_skills()
    say("ok", "project", f"{len(names)} project skill(s) ready: {', '.join(names)}")
    major = node_major()
    if major is None or major < NODE_MIN:
        found = "not found" if major is None else f"version {major} is too old"
        if after:
            # A missing Node is this computer's problem, not the release's: do not undo the update.
            say("--", "packages", f"skipped: Node.js {found}. Install Node 20+ from https://nodejs.org")
            return 0
        raise SetupError(f"Node.js {found}. Install Node.js 20 or newer from https://nodejs.org (pick LTS), "
                         f"fully quit and reopen Claude Code, then run this again")
    say("ok", "node", f"version {major}")
    if not after:
        print("     packages  installing (the first time takes 1 to 3 minutes)...", flush=True)
    say("ok", "packages", install_packages())
    say("ok", "remotion", f"answers, version {remotion_answers()}")
    return 0


def run_check() -> int:
    version = check_files()
    say("ok", "files", f"version {version} loads")
    installed = Path.home() / ".claude" / "skills" / SKILL / "SKILL.md"
    say("ok" if installed.is_file() else "--", "skill", str(installed) if installed.is_file()
        else "not installed yet (scripts/setup.py installs it)")
    major = node_major()
    say("ok" if major and major >= NODE_MIN else "!!", "node",
        f"version {major}" if major else "not found. Install Node 20+ from https://nodejs.org")
    rc = 0 if major and major >= NODE_MIN else 1
    try:
        say("ok", "remotion", f"answers, version {remotion_answers()}")
    except SetupError as e:
        say("!!", "remotion", str(e))
        rc = 1
    for extra in EXTRAS:
        here = (ROOT / extra["dest"] / extra["proof"]).is_file()
        say("ok" if here else "--", "extra", f"{extra['name']}: " + ("here" if here else "not downloaded (optional)"))
    return rc


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Finish or refresh a Remotion Loaded install.")
    ap.add_argument("--after", action="store_true", help="refresh quietly after an update")
    ap.add_argument("--extras", action="store_true", help="download the pieces that belong to other authors")
    ap.add_argument("--refresh", action="store_true", help="with --extras: download them again")
    ap.add_argument("--check", action="store_true", help="only check; changes nothing")
    args = ap.parse_args()
    try:
        if args.check:
            return run_check()
        if args.extras:
            for tag, name, message in install_extras(refresh=args.refresh):
                say(tag, "extra", f"{name}: {message}")
            names = link_project_skills()
            say("ok", "project", f"{len(names)} project skill(s) ready: {', '.join(names)}")
            return 0
        return run_all(after=args.after)
    except SetupError as e:
        print(f"[!!] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
