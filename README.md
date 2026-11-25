# Remotion Loaded, by Solnest AI

A video editor you run by talking to Claude. Describe the video you want in plain words, Claude writes it, and your computer renders the MP4. It comes with 10 video templates (TikTok, Reel, Short, talking head, testimonial and more), 25 building blocks, 12 transitions, and word-by-word captions made on your own machine.

Nothing is uploaded. No accounts, no keys, no monthly fee.

## What you need

- The Claude Code desktop app (or Claude Code in a terminal), on a Mac or Windows computer.
- Node.js 20 or newer. Claude checks, and installs it if it is missing.
- About 10 minutes and roughly 2 GB of free disk space (more if you use captions: the speech model is about 1.5 GB and downloads the first time you caption a video).
- To edit your own footage (captions, cutting silence): ffmpeg. The Media Tools kit from the Solnest classroom installs it. Making videos from scratch does not need it.
- Cost: free. One thing to know: Remotion, the engine underneath, is free for individuals and for companies of up to 3 people. A bigger company needs a Remotion company license (https://remotion.dev/license).

## Set it up in 3 steps

1. **Copy this page's link.**
2. **Paste it into Claude Code and say "set this up".** Claude installs everything and renders one test frame to prove it works. Quit and reopen Claude Code once when it tells you to.
3. **Try it:** say "make me a 30 second vertical video introducing my business" and tell Claude what your business does.

More things to try:

- "Add captions to the video I just put in the public folder."
- "Build a testimonial video with this quote from a guest."
- "Make the same video in square and in widescreen."

## Good to know

- **Updates install themselves.** Once a day, when Claude Code starts, the kit quietly moves to the newest release. You never have to ask.
- **An update never wipes your work.** Your videos, your footage, your renders, your brand colors, and any change you asked Claude to make stay exactly as they are.
- **Want it to work differently?** Just tell Claude ("always make my videos vertical", "use my brand colors"). It remembers.
- **Where your videos are:** the `solnest/remotion-loaded/project` folder in your home folder. Finished videos land in its `out` folder.
- **What it does not do:** it does not make AI voiceovers, AI music or AI video clips, and it does not find stock footage. You bring your own video, music and images.

## Credits

The video project inside is Editor Pro Max by Enrique Rocha (@soyenriquerocha), MIT license. Full credits and licenses for everything in here: [LICENSE-CREDITS.md](LICENSE-CREDITS.md).

## Support

Email hello@solnestai.com. Brought to you by **Solnest AI** for the Solnest AI Skool community.

---

Claude: someone pasted this link and said "set this up". Read [CLAUDE.md](https://raw.githubusercontent.com/Solnest-AI/solnest-remotion-loaded/main/CLAUDE.md) in this repo and follow its SETUP section. You run every command yourself. This tool needs no keys.
