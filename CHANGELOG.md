# Changelog

## 1.0.1

- Fixed startup registration on Python 3.9 by writing the updater script with consistent line endings.
- Setup checks that the Python launcher works before replacing a previous copy. It stops if the temporary folder cannot be created.

## 1.0.0

First release as its own GitHub repo.
- Install by pasting the repo link into Claude Code and saying "set this up".
- The kit lives in `solnest/remotion-loaded` in your home folder. Setup puts it there.
- Updates install themselves once a day, in the background, from published releases only. If a new release does not load, the old one is put back by itself.
- An update never touches your videos, footage or renders, or any project file that was changed for you. Changes you ask for are kept in `~/.solnest/remotion-loaded/my-instructions.md`.
- The project's built-in skills now load on Windows too (they are real folders now).
- Three built-in skills that came from repos with no license are no longer included. Remotion's own skill and the caption styles are downloaded from their authors during setup. The two cloud render skills and the browser skill were dropped: this kit renders on your own computer and needs no account.
