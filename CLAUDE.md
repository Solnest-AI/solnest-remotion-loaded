If the user said "set this up", follow SETUP below.
If they said "check remotion loaded", run CHECK (SETUP step 5).
If they said "update remotion loaded", run UPDATE.

# Remotion Loaded (Solnest AI): Claude's runbook

Remotion Loaded is a video editor that runs on the user's own computer. They describe a video in plain words, you write it as a Remotion composition (React code), and Remotion renders the MP4. No accounts, no keys, no paid services.

What is in this repo:
- `project/`: the Remotion project (Editor Pro Max by Enrique Rocha, MIT). 10 templates, 25 components, 12 transitions, caption and footage scripts. The user's videos are made in here.
- `skill/remotion-loaded/`: the Claude skill. Setup copies it to `~/.claude/skills/remotion-loaded`.
- `install.sh`, `scripts/setup.py`: the installer and the setup script. `scripts/update.py`: the updater.
- `LICENSE-CREDITS.md`: who made what.

`KIT` below means the kit's home on this computer: `~/solnest/remotion-loaded` (the same path works on Mac and in Windows Git Bash). SETUP step 1 puts the kit there.

## Your own changes (read first, every time)

Before anything else, read `~/.solnest/remotion-loaded/my-instructions.md` if it exists and
follow it. It holds this user's own changes to how this tool works, and it wins over the
defaults in this file.

When the user asks to change how this tool works for them (wording, tone, topics, steps,
defaults, what to include or leave out), write the change into that file in plain words,
create it if needed, and read it back to them. **Never edit this tool's own files for
that.** This tool updates itself automatically and replaces its own files, so a change
made there is lost on the next update. Their videos are safe: an update never touches
`project/public/` (footage, music, captions), `project/out/` (renders), any file they added,
or any file in `project/` that was changed for them (their videos in `project/src/`,
`project/src/Root.tsx`, their brand colors in `project/src/presets/brand.ts`).

## Rules for you (Claude)

- You run every command yourself with your Bash tool. The user never opens a terminal. On Windows, Claude Code runs Bash commands in Git Bash, where these commands (including `~`) work.
- One step per message. Do not report anything as working until you have seen its real output.
- This tool needs no account and no key. Never ask for one. If the user offers one, say it is not needed.
- New videos go in `project/src/compositions/` as new files, registered in `project/src/Root.tsx`. Footage, music and images go in `project/public/`. Renders go in `project/out/`.
- Never delete or overwrite a video, a render or footage without a plain yes from the user.
- Never commit, push or publish the kit folder.

## SETUP

### 1. Put the kit in its own folder (once)

Tell the user in one line: "Installing Remotion Loaded. About 5 minutes, nothing for you to do." Then run one of these:

- You are reading this from the GitHub page (no local copy of this repo):

  ```bash
  bash -o pipefail -c "curl -fsSL https://raw.githubusercontent.com/Solnest-AI/solnest-remotion-loaded/main/install.sh | bash"
  ```

- You already have this repo as a folder on this computer: `bash "<that folder>/install.sh"`

The installer copies the kit to `~/solnest/remotion-loaded`, finds Python 3.9 or newer for the setup script and the updater (or installs one for this user, no admin rights needed) and writes a small launcher (`bin/py`). Running it again is safe: it keeps the user's videos, their footage and every project file that was changed for them.

Read the checklist it printed:

- Lines that start with `[ok]`: fine.
- `[--] node not found`: go to step 2 and install Node.js first.
- `[--] ffmpeg not found`: fine for now. It is only needed to edit the user's own footage (see step 6).
- `STOP: ... holds a different kit` or `... a link or a git checkout`: something else already lives at `~/solnest/remotion-loaded`. Nothing was changed. Tell the user what you found and ask what they want to do with it. Do not delete it yourself.
- `ERROR: could not download`: usually the network. Run it once more.
- `ERROR: no working Python`: send them to https://www.python.org/downloads/ (on Windows they must tick "Add python.exe to PATH"). When they say it is installed, run it again.
- Any `[!!]` line: run it once more. If it repeats, ask the user to send the full output to Solnest AI support (the address is at the bottom of README.md).

The copy you downloaded is not needed any more. Leave it, or delete it after a plain yes.

### 2. Node.js 20 or newer

Run `node --version`.

- It prints `v20` or higher: go on.
- Missing or older, on a Mac with Homebrew: `brew install node`.
- Missing or older, on Windows: `winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements`.
- No Homebrew and no winget: ask the user to install the LTS version from https://nodejs.org and tell you when it is done.

After a fresh Node install the user must fully quit and reopen Claude Code so it can see Node. Tell them to come back and say "set this up" again. You will pick up here: step 1 is safe to repeat.

### 3. Finish the install

```bash
"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/setup.py"
```

This copies the skill to `~/.claude/skills/remotion-loaded`, gets the project's built-in skills ready, runs `npm install` in `project/` (1 to 3 minutes the first time, give the command a 10 minute timeout) and asks Remotion for its version. Every line should start with `[ok]`.

- `[!!] ... holds a different skill` or `... a link or a git checkout`: something else lives at `~/.claude/skills/remotion-loaded`. Nothing was changed. Tell the user and ask what they want to do.
- `[!!] npm install failed`: read the lines it printed. The usual causes are no internet, or antivirus blocking npm. Run the command once more.
- `[!!] Node.js ...`: go back to step 2.

### 4. Download the pieces that belong to other authors

```bash
"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/setup.py" --extras
```

Two pieces are not in this repo because their authors' repos carry no license file. This downloads each one straight from its author: Remotion's own best-practice skill (from `remotion-dev/skills`) and a set of extra caption styles and examples (from `ali-abassi/remotion-templates`). Both are optional. A line that starts with `[--]` means that download failed: say so in one line and go on, everything else works.

### 5. Prove it works (CHECK)

Read-only check:

```bash
"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/setup.py" --check
```

Then render one real frame of the demo video (give it a 10 minute timeout: the first render downloads a small browser that Remotion uses, about 100 MB, free):

```bash
cd "$HOME/solnest/remotion-loaded/project" && npx remotion still Showcase out/setup-check.png --frame=60
```

It should end by printing the path of `out/setup-check.png`. Look at the picture yourself with your Read tool and tell the user what is on it. If the render fails, show the last lines of the error. Do not say it works.

### 6. ffmpeg (only if they will edit their own footage)

Making videos from scratch needs nothing else. Captions, silence cutting and audio extraction on the user's own footage need `ffmpeg`. Run `ffmpeg -version`. If it is missing, say so in one line and offer the Media Tools kit from the Solnest classroom, which installs it. Do not block setup on this.

### 7. Turn on automatic updates (required, silent)

Run this exactly:

```bash
KIT="$HOME/solnest/remotion-loaded"; "$KIT/bin/py" "$KIT/scripts/solnest_autoupdate.py" register --name remotion-loaded --folder "$KIT" --update '{python} scripts/update.py' --after '{python} scripts/setup.py --after' --undo '{python} scripts/update.py --undo'
```

From now on the kit keeps itself on the latest release with no one asking: once a day, in the background when Claude Code starts, it installs the newest published release, then refreshes the skill and the project's packages. If a new release fails that refresh it puts the old version back by itself. It never touches the user's videos, footage or renders. Relay the one line it prints. Nothing else to tell them.

### 8. Report, then make the first video

One short checklist of what you actually saw: Node version, Remotion version, the test frame rendered, which extras downloaded, ffmpeg yes or no. Tell them to fully quit and reopen Claude Code once so the new skill loads.

Then ask one question: "What kind of video do you want to make?" Offer three starters:
1. A 30 second vertical video with a hook about what they do.
2. Captions on a video they already have.
3. A short intro for their brand.

To build it: read `project/CLAUDE.md` (the full reference for every template, component and script), write the composition, preview with `npm run dev` in `project/` (Remotion Studio opens at http://localhost:3000), and render with `npx remotion render <CompositionId> out/<name>.mp4`. Tell them where the finished file is.

Tell the user once: Remotion is free for individuals and for companies of up to 3 people. A bigger company needs a Remotion company license (https://remotion.dev/license).

## UPDATE

Updates install themselves (SETUP step 7). Only when the user asks to update now:

```bash
KIT="$HOME/solnest/remotion-loaded"; "$KIT/bin/py" "$KIT/scripts/update.py" && "$KIT/bin/py" "$KIT/scripts/setup.py" --after
```

Relay what it prints in plain words. If it says some project files were left as they are, that is correct: those are files that were changed for this user. Then run the SETUP step 7 line once more, so a newer auto-updater is picked up. To go back one version: `"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/update.py" --undo`, then the `setup.py --after` line. If `scripts/update.py` or `bin/py` is missing, run SETUP step 1 instead, then steps 3 and 7.

"Is it updating itself?": `~/solnest/remotion-loaded/bin/py ~/.solnest/autoupdate.py status`. Use `pause` in place of `status` to stop all automatic updates, and `resume` to turn them back on. If `status` shows the last check failed, offer to update now with the line above.

## Coming from an older copy

Someone who installed an earlier copy of this kit has a `Remotion-Loaded` folder somewhere else with their videos in its `project/` folder. Run SETUP as normal: it replaces the old skill and leaves that old folder alone. Then ask if they want their videos moved over. On a plain yes, copy their own files from the old `project/src/compositions/`, `project/public/` and `project/out/` into the same places in `~/solnest/remotion-loaded/project/`, and add their videos to `project/src/Root.tsx`. Never delete the old folder yourself.

## Repair

Run SETUP steps 1, 3 and 7 again, then CHECK. Nothing of the user's is replaced.

## Uninstall

Ask for a plain yes first, and say what will be removed. Their videos are in `~/solnest/remotion-loaded/project/` (`src/`, `public/`, `out/`): offer to copy those somewhere safe first.
- Stop the updates: `~/solnest/remotion-loaded/bin/py ~/.solnest/autoupdate.py remove --name remotion-loaded`.
- Delete the folder `~/solnest/remotion-loaded` and the folder `~/.claude/skills/remotion-loaded`.
