# Credits and licenses

Remotion Loaded is put together by **Solnest AI** for the Solnest AI Skool community. Most of it is other people's work. Thank you to every author below.

Solnest AI's own files in this repo (the installer, the setup and update scripts, the runbook and the `remotion-loaded` skill) are free to use and change. If you pass this kit on, keep this file and the license files in place.

## In this repo

| Part | Author | Source | License |
|---|---|---|---|
| `project/` (the video editor: components, templates, scripts) | Enrique Rocha (@soyenriquerocha) | https://github.com/Hainrixz/editor-pro-max | MIT. License text: `project/LICENSE` |
| `project/.agents/skills/animated-component-libraries/` | Claude Skills Project (freshtechbro) | https://github.com/freshtechbro/claudedesignskills | MIT. License text in that folder |
| `project/.agents/skills/ffmpeg/` | Digital Samba | https://github.com/digitalsamba/claude-code-video-toolkit | MIT. License text in that folder |
| `project/.agents/skills/awwwards-animations/` | devmartinese | https://github.com/devmartinese/awwwards-animations-skill | MIT, as stated in the README in that folder |
| `project/.agents/skills/motion-designer/` | ncklrs | https://github.com/ncklrs/startup-os-skills | MIT, as stated in that repo's README |

## Not in this repo: downloaded from the author during setup

These repos carry no license file, so nothing from them is copied here. Setup downloads them straight from the author to your computer. All rights stay with the authors: use them for your own videos, and check with the author before you reuse their work somewhere else.

| Part | Author | Source |
|---|---|---|
| `project/.agents/skills/remotion-best-practices/` | Remotion | https://github.com/remotion-dev/skills |
| `caption-styles-catalog/` (caption styles and examples, text files only) | Ali Abassi (@ali-abassi) | https://github.com/ali-abassi/remotion-templates |

## Installed by npm during setup

`npm install` downloads the project's packages from the npm registry. Two of them have terms you should know about:

- **Remotion** (https://github.com/remotion-dev/remotion): free for individuals and for companies of up to 3 people. **A company with more than 3 people needs a Remotion company license.** Details: https://remotion.dev/license
- **@imgly/background-removal-node** (used only by `project/scripts/remove-bg.ts`): AGPL-3.0. A commercial license is sold by IMG.LY.

## Downloaded the first time you make captions

- **whisper.cpp** by Georgi Gerganov and contributors (https://github.com/ggerganov/whisper.cpp), MIT. It turns speech into text on your own computer.
