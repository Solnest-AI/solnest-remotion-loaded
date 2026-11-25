---
name: remotion-loaded
description: Make videos with Remotion using the Remotion Loaded kit, 10 templates (TikTok, IG Reel, YT Short, Talking Head, etc.), 25 components, 12 transitions, 17 caption styles, and local Whisper transcription. Use when the user wants to create a video, edit a video, add captions to footage, build a TikTok/Reel/Short, or do anything video-production related with Remotion. No paid APIs needed.
---

# Remotion Loaded

Skill for the Remotion Loaded kit, a self-contained video editor that runs 100% on the user's machine, no API keys required.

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

Good things to keep in that file: their usual video size, their caption look, their brand
voice, where they like finished videos saved.

## Where the kit lives

Setup puts everything in one folder that stays put: `~/solnest/remotion-loaded` (the same
path works on Mac and in Windows Git Bash). Call it `KIT`.

```
KIT/
├── project/                  the Remotion project. The user's videos live here.
├── caption-styles-catalog/   extra caption styles and examples (downloaded at setup, optional)
├── skill/remotion-loaded/    this skill (setup copies it to ~/.claude/skills/)
└── CLAUDE.md                 setup, update, repair
```

If `KIT/project/node_modules/` is missing, setup has not finished. Do not send the user
anywhere: run it yourself with `"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/setup.py"`.
If the whole folder is missing, follow SETUP in the kit's `CLAUDE.md` on its GitHub page
(https://github.com/Solnest-AI/solnest-remotion-loaded).

Someone who used an older copy of this kit may have videos in another folder. Ask where,
and work there if they want to keep going in it.

## How to use this kit

### Step 1: Open the project in Claude Code

`cd` into `~/solnest/remotion-loaded/project/` and read the project's own `CLAUDE.md`. It has the full reference for every component, template, transition, hook, preset, and pipeline script.

**Don't re-derive what `project/CLAUDE.md` already documents.** Read it first.

### Step 2: Pick a template or write a composition

The kit ships 10 templates in `project/src/templates/`:

| Template | Aspect | When to use |
|---|---|---|
| `TikTokVideo` | 9:16 | TikTok, Reels, Shorts |
| `InstagramReel` | 9:16 | Branded Instagram content |
| `YouTubeShort` | 9:16 | YouTube Shorts |
| `Presentation` | 16:9 | Slides / educational content |
| `Testimonial` | 16:9 | Customer quote videos |
| `Announcement` | 16:9 | Product launches, announcements |
| `BeforeAfter` | 16:9 | Before/after comparisons |
| `TalkingHeadEdit` | 16:9 | Edit existing talking-head footage with captions, music, jump cuts |
| `PodcastClip` | 16:9 | Extract clips from longer podcast/video content |
| `Showcase` | varies | General-purpose |

Either use a template directly, or compose a new video by importing components from `project/src/components/`.

### Step 3: Captions

Two ways:

1. **From existing video/audio**, run the local Whisper pipeline:
   ```bash
   npx tsx scripts/extract-audio.ts public/assets/video.mp4
   npx tsx scripts/transcribe.ts
   ```
   Outputs `public/captions.json`. Then use the `<CaptionOverlay>` component pointing at it.

2. **From scratch (no audio)**, hand-write the words array and pass it to `<WordByWordCaption>`.

Whisper installs automatically on first run (1.5 GB, ~5 min). User does NOT need an API key.

### Step 4: Caption styles

`project/src/components/text/CaptionOverlay.tsx` ships **5 built-in presets**: `classic`, `bold`, `outline`, `glow`, `box`.

If the user wants a different look (`Bounce`, `Fire`, `Glitch`, `Neon`, `3D`, `Lightning`, `Typewriter`, `Explosive`, etc.):
1. Open `caption-styles-catalog/SKILL.md` (in the kit folder, beside `project/`) and find the style they want. If that folder is missing, run `"$HOME/solnest/remotion-loaded/bin/py" "$HOME/solnest/remotion-loaded/scripts/setup.py" --extras`, or just write the style yourself.
2. Look at `caption-styles-catalog/examples/tiktok-captions.tsx` for code patterns.
3. Write the CSS/JSX yourself and add it as a new preset in `CaptionOverlay.tsx`, OR generate a new component file in `project/src/components/text/captions/`.

For any caption look the user describes ("Hormozi style," "neon karaoke," "1980s VHS," etc.), just write the CSS on the fly. Don't make the user install anything.

### Step 5: Preview and render

```bash
npm run dev                                                   # Studio at localhost:3000
npx remotion render <CompositionId> out/video.mp4             # Render to MP4
npx remotion render TikTokVideo out/tiktok.mp4 --width=1080 --height=1920  # Override dimensions
```

## The project's built-in skills

When Claude Code is opened in `project/`, these load from `project/.claude/skills/`. From any other folder, read them at `project/.agents/skills/<name>/SKILL.md`:

- **remotion-best-practices**, correct Remotion API usage (always relevant). Downloaded from Remotion at setup.
- **motion-designer**, scene composition, timing, pacing
- **awwwards-animations**, premium GSAP/Framer/Anime patterns
- **animated-component-libraries**, Magic UI + React Bits references
- **ffmpeg**, video/audio processing

When the user says things like "make it look like Apple's product videos" or pastes a URL, look at the reference with whatever browser tool this session has, then apply that style. If there is no browser tool, ask them for a screenshot.

Render on this computer with `npx remotion render`. Do not send the user to a cloud render service.

## Pipeline scripts (for editing existing footage)

| Script | What it does |
|---|---|
| `scripts/analyze-video.ts <video>` | Extract duration, fps, dimensions → `public/video-metadata.json` |
| `scripts/extract-audio.ts <video>` | Extract 16kHz WAV for Whisper → `public/assets/audio.wav` |
| `scripts/transcribe.ts` | Word-level transcription via Whisper → `public/captions.json` |
| `scripts/detect-silence.ts <video>` | Find speech/silence segments → `public/silence.json` |
| `scripts/remove-bg.ts <image>` | AI background removal → `<image>-nobg.png` |

## What this kit does NOT do

If the user asks for something this kit can't handle, be honest:

- ❌ AI voiceover generation → kit doesn't include TTS. They bring their own audio, OR you can write a script and they record it.
- ❌ AI music generation → bring your own music track.
- ❌ Stock footage search → bring your own footage, or manually grab from Pexels/Unsplash.
- ❌ AI video generation (text-to-video) → not included.
- ❌ AI video review/feedback loop → not included.

For any of those, they'd need additional tools (ElevenLabs, Suno, Pexels API, Replicate, TwelveLabs), but those require paid accounts and aren't part of this kit.

## Don't

- Don't ask the user to install API keys.
- Don't ask them to sign up for accounts.
- Don't suggest paid services unless they explicitly ask.
- Don't assume they know what Remotion is, explain when relevant.
- Don't re-derive what `project/CLAUDE.md` documents, read that file when in the project.

## Updates

The kit keeps itself up to date: once a day, in the background when Claude Code starts, it installs the newest published release. Nobody has to ask. If the user asks "is it up to date" or wants to update now, follow UPDATE in `~/solnest/remotion-loaded/CLAUDE.md`.
