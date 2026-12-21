#!/usr/bin/env bash
# Remotion Loaded installer (macOS, Linux, and Windows through Git Bash). No admin rights,
# no PATH edits, nothing to type afterwards. Re-run any time to repair: it keeps your
# videos, your footage and every project file you changed.
#
# Run it from Claude Code's Bash tool, or any terminal:
#   bash -o pipefail -c "curl -fsSL https://raw.githubusercontent.com/Solnest-AI/solnest-remotion-loaded/main/install.sh | bash"
# or, from a copy of the repo:  bash install.sh
#
# What it does: copies the kit into ~/solnest/remotion-loaded, finds a Python 3.9+ for the
# updater and the setup script (or installs one through uv, no admin needed) and writes a
# launcher (bin/py). It does NOT run npm install or touch ~/.claude: scripts/setup.py
# does that next, so Claude can report each part as it happens.
set -u

REPO="Solnest-AI/solnest-remotion-loaded"
BRANCH="${REMOTION_LOADED_BRANCH:-main}"                 # override to test a branch
ARCHIVE="${REMOTION_LOADED_ARCHIVE_URL:-https://github.com/$REPO/archive/refs/heads/$BRANCH.tar.gz}"   # override for offline tests
NAME="remotion-loaded"
DEST="$HOME/solnest/$NAME"
MANIFEST=".remotion-loaded-files.txt"
HERE=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
fi

OS="$(uname -s)"
WIN=0
case "$OS" in MINGW*|MSYS*|CYGWIN*) WIN=1 ;; esac

echo "Remotion Loaded installer ($OS)"

# 0. Never overwrite something that is not ours.
if [ -L "$DEST" ] || [ -e "$DEST/.git" ]; then
  echo "STOP: $DEST is a link or a git checkout (a developer's copy). Nothing was changed."
  exit 3
fi
if [ -f "$DEST/kit.json" ] && ! grep -q '"kit"[[:space:]]*:[[:space:]]*"remotion-loaded"' "$DEST/kit.json"; then
  echo "STOP: $DEST holds a different kit. Nothing was changed. Move it away, then run this again."
  exit 3
fi

# 1. The kit files: this copy of the repo if we are running from one, else a download.
SRC=""
TMP="$(mktemp -d "${TMPDIR:-$HOME}/solnest.XXXXXXXX")" || { echo "ERROR: Could not create the setup folder." >&2; exit 2; }
DEST_REAL=""
[ -d "$DEST" ] && DEST_REAL="$(cd "$DEST" && pwd -P)"
if [ -n "$HERE" ] && [ -n "$DEST_REAL" ] && [ "$HERE" = "$DEST_REAL" ]; then
  SRC=""                                   # running from the installed copy: repair in place
  echo "[ok] folder    $DEST (already here, files left as they are)"
elif [ -n "$HERE" ] && [ -f "$HERE/kit.json" ] && [ -f "$HERE/scripts/update.py" ]; then
  SRC="$HERE"
else
  echo "  downloading the kit..."
  if ! curl -fsSL --retry 3 "$ARCHIVE" -o "$TMP/repo.tar.gz"; then
    echo "ERROR: could not download the kit from GitHub. Check the internet connection and run this again."
    rm -rf "$TMP"; exit 2
  fi
  if ! tar -xzf "$TMP/repo.tar.gz" -C "$TMP"; then
    echo "ERROR: the download could not be unpacked. Run this again."
    rm -rf "$TMP"; exit 2
  fi
  SRC="$(ls -d "$TMP"/*/ 2>/dev/null | head -1)"
  SRC="${SRC%/}"
  if [ -z "$SRC" ] || [ ! -f "$SRC/kit.json" ]; then
    echo "ERROR: the download did not contain the kit."
    rm -rf "$TMP"; exit 2
  fi
fi

if [ -n "$SRC" ]; then
  # Stage a clean copy first: no git link, no keys, no caches, nothing that belongs to
  # one computer. Everything outside project/ is copied over the home folder now, where
  # your own files are left alone. project/ is your workspace, so it is copied further
  # down by scripts/update.py --seed, which never replaces a project file you changed.
  STAGE="$TMP/stage"
  mkdir -p "$STAGE"
  cp -R "$SRC/." "$STAGE/"
  rm -rf "$STAGE/.git" "$STAGE/.cache" "$STAGE/node_modules" "$STAGE/bin" "$STAGE/.update-backup" \
         "$STAGE/.pytest_cache" "$STAGE/.venv" "$STAGE/$MANIFEST" "$STAGE/stage" "$STAGE/.cursor" \
         "$STAGE/project/node_modules" "$STAGE/project/out" "$STAGE/project/public" \
         "$STAGE/project/whisper.cpp" "$STAGE/project/.claude/skills" "$STAGE/caption-styles-catalog" \
         "$STAGE/project/.agents/skills/remotion-best-practices"
  for f in "$STAGE"/.env "$STAGE"/.env.*; do
    [ -e "$f" ] || continue
    case "$(basename "$f")" in .env.example) ;; *) rm -f "$f" ;; esac
  done
  find "$STAGE" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
  find "$STAGE" -name .DS_Store -type f -exec rm -f {} + 2>/dev/null
  mkdir -p "$DEST" "$TMP/seed"
  mv "$STAGE/project" "$TMP/seed/project"
  cp -R "$STAGE/." "$DEST/"
  cp -R "$STAGE/." "$TMP/seed/"          # the seed step needs the whole list to write the manifest
  echo "[ok] folder    $DEST"
fi

# 2. A Python that works here (3.9 or newer), for the updater only. On a Mac without the
#    Xcode command line tools, /usr/bin/python3 is a stub that pops up a dialog, so it is
#    skipped. On Windows the Microsoft Store alias (WindowsApps) is tried last: on a fresh
#    machine it is a stub.
python_ok() { "$@" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; }
real_path() { "$@" -c 'import sys; print(sys.executable)' 2>/dev/null | tr -d '\r' | tr '\\' '/'; }
PY=""
LATER=""
for c in python3 python; do
  p="$(command -v "$c" 2>/dev/null)" || continue
  if [ "$OS" = "Darwin" ] && { [ "$p" = "/usr/bin/python3" ] || [ "$p" = "/usr/bin/python" ]; }; then
    xcode-select -p >/dev/null 2>&1 || continue
  fi
  case "$p" in *WindowsApps*) LATER="$LATER $c"; continue ;; esac
  python_ok "$p" && { PY="$(real_path "$p")"; break; }
done
if [ -z "$PY" ] && command -v py >/dev/null 2>&1 && python_ok py -3; then
  PY="$(real_path py -3)"
fi
find_uv_python() {
  for u in uv "$HOME/.local/bin/uv" "$HOME/.local/bin/uv.exe"; do
    command -v "$u" >/dev/null 2>&1 || continue
    p="$("$u" python find 3.13 2>/dev/null | tr -d '\r' | tr '\\' '/')"
    [ -n "$p" ] && python_ok "$p" && { PY="$p"; return 0; }
    "$u" python install 3.13 >/dev/null 2>&1
    p="$("$u" python find 3.13 2>/dev/null | tr -d '\r' | tr '\\' '/')"
    [ -n "$p" ] && python_ok "$p" && { PY="$p"; return 0; }
  done
  return 1
}
if [ "$WIN" = 1 ] && [ -z "${UV_PYTHON_INSTALL_DIR:-}" ]; then
  # The Claude desktop app on Windows redirects AppData writes; keep uv's Python under the profile.
  export UV_PYTHON_INSTALL_DIR="$(cygpath -w "$HOME/.uv/python" 2>/dev/null || echo "$HOME/.uv/python")"
fi
[ -z "$PY" ] && find_uv_python
if [ -z "$PY" ]; then
  for c in $LATER; do
    p="$(command -v "$c" 2>/dev/null)" || continue
    python_ok "$p" && { PY="$(echo "$p" | tr '\\' '/')"; break; }
  done
fi
if [ -z "$PY" ]; then
  echo "  installing Python (through uv, no admin needed)..."
  if [ "$WIN" = 1 ]; then
    powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >/dev/null 2>&1
  else
    curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
  fi
  find_uv_python
fi
if [ -z "$PY" ]; then
  echo "ERROR: no working Python 3.9+ was found and the automatic install failed."
  echo "       Install Python from https://www.python.org/downloads/ (Windows: tick 'Add python.exe to PATH'), then run this again."
  rm -rf "$TMP"
  exit 2
fi
echo "[ok] Python    $PY"

# 3. The launcher: the updater always runs through bin/py, so it never depends on PATH.
mkdir -p "$DEST/bin"
# Keep the old launcher until a new one actually executes Python.
candidate="$(mktemp "$DEST/bin/.py.XXXXXXXX")" || exit 2
quoted="$(MSYS2_ARG_CONV_EXCL='*' "$PY" -c 'import shlex,sys;print(shlex.quote(sys.argv[1]))' "$PY" | tr -d '\r')" || exit 2
if [ -z "$quoted" ] || ! printf '%s\n' '#!/bin/sh
# Python launcher for Remotion Loaded, written by install.sh.
# Runs the Python found at install time; falls back to whatever works if it moved.' "P=$quoted" 'if [ -x "$P" ]; then exec "$P" "$@"; fi
for c in python3 python; do
  q="$(command -v "$c" 2>/dev/null)" || continue
  case "$q" in
    *WindowsApps*) continue ;;
    /usr/bin/python3) xcode-select -p >/dev/null 2>&1 || continue ;;
  esac
  "$q" -c '"'"'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)'"'"' >/dev/null 2>&1 && exec "$q" "$@"
done
if command -v py >/dev/null 2>&1; then exec py -3 "$@"; fi
echo "ERROR: no Python found. Run the Remotion Loaded installer again." >&2
exit 1' > "$candidate" ||
   ! chmod +x "$candidate" ||
   [ "$("$candidate" -c 'print(3291)' | tr -d '\r')" != 3291 ] ||
   ! mv -f "$candidate" "$DEST/bin/py"; then
  rm -f "$candidate"
  echo "ERROR: launcher verification failed. Check folder permissions and free space." >&2
  exit 2
fi
if [ "$WIN" = 1 ]; then
  WPY="$(cygpath -w "$PY" 2>/dev/null || echo "$PY")"
  printf '@echo off\r\nrem Python launcher for Remotion Loaded (PowerShell / cmd), written by install.sh.\r\n"%s" %%*\r\nexit /b %%errorlevel%%\r\n' "$WPY" > "$DEST/bin/py.cmd"
fi
echo "[ok] launcher  $DEST/bin/py"

# 4. Your workspace: project/. A file is written when it is missing or still exactly what
#    the kit shipped; one you changed is kept as it is.
rc=0
if [ -n "$SRC" ]; then
  if out="$("$DEST/bin/py" "$DEST/scripts/update.py" --seed "$TMP/seed" 2>&1)"; then
    echo "[ok] project   ${out#\[install\] project: }"
  else
    echo "[!!] project   the project files could not be copied: $out"
    rc=1
  fi
fi

# 5. Say what is here (read-only: nothing is installed in this step).
if [ -f "$DEST/project/package.json" ] && [ -f "$DEST/skill/remotion-loaded/SKILL.md" ]; then
  echo "[ok] files     the kit, the skill and the project are in place"
else
  echo "[!!] files     the kit is not complete. Run this installer again."
  rc=1
fi
if command -v node >/dev/null 2>&1; then
  echo "[ok] node      $(node --version 2>/dev/null | tr -d '\r') (setup needs 20 or newer)"
else
  echo "[--] node      not found. Setup needs Node.js 20 or newer from https://nodejs.org"
fi
if command -v ffmpeg >/dev/null 2>&1 || command -v ffmpeg.exe >/dev/null 2>&1; then
  echo "[ok] ffmpeg    found"
else
  echo "[--] ffmpeg    not found (only needed to edit your own footage)"
fi
echo "[ok] version   $(tr -d '[:space:]' < "$DEST/VERSION" 2>/dev/null || echo unknown)"
echo "Next: \"$DEST/bin/py\" \"$DEST/scripts/setup.py\""

rm -rf "$TMP"
exit $rc
