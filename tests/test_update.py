"""scripts/update.py: installs only a published release into the kit folder, keeps bin/,
the member's footage, renders and videos and every project file they changed, and --undo
puts the old version back. Offline: releases are read from a local folder
(REMOTION_LOADED_RELEASE_DIR)."""
import io
import os
import pathlib
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import update  # noqa: E402

FAKE_ENV = "SOME_KEY=fake_test_" + "0" * 24 + "\n"   # made up, never a real key
KIT_JSON = '{"kit": "remotion-loaded"}\n'
RUNBOOK = "old runbook\n## SETUP\n### 7. Prove it works (CHECK)\n"


def tarball(folder, version, files, top=None):
    """A GitHub-style source tarball: one top folder, the kit at its root."""
    top = top or f"solnest-remotion-loaded-{version}"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        def add(rel, data):
            info = tarfile.TarInfo(f"{top}/{rel}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        add("VERSION", f"{version}\n".encode())
        for rel, text in files.items():
            add(rel, text.encode())
    (pathlib.Path(folder) / f"v{version}.tar.gz").write_bytes(buf.getvalue())


class UpdateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.rel = base / "releases"
        self.rel.mkdir()
        self.root = base / "solnest" / "remotion-loaded"
        self.root.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {update.LOCAL_RELEASES: str(self.rel)})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)
        old = {"kit.json": KIT_JSON, "CLAUDE.md": RUNBOOK, "README.md": "old readme\n",
               "scripts/update.py": "x = 1\n", "scripts/dropped.py": "# gone next\n",
               "project/src/Root.tsx": "root v1\n", "project/src/presets/brand.ts": "brand v1\n",
               "project/src/components/Title.tsx": "title v1\n", "project/src/old-demo.tsx": "demo v1\n",
               "project/src/their-demo.tsx": "demo they changed, v1\n"}
        tarball(self.rel, "1.0.0", old)
        for rel, text in old.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8")
        (self.root / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        # the member's own things
        (self.root / ".env").write_text(FAKE_ENV, encoding="utf-8")
        (self.root / "bin").mkdir()
        (self.root / "bin" / "py").write_text("fake launcher\n", encoding="utf-8")
        self.mine = {
            "project/public/assets/clip.mp4": b"\x00fake footage\xff",
            "project/public/captions.json": b'{"mine": true}\n',
            "project/out/final.mp4": b"\x01fake render",
            "project/node_modules/remotion/package.json": b'{"version": "installed"}\n',
            "project/whisper.cpp/ggml-medium.en.bin": b"\x02fake model",
            "project/.claude/skills/ffmpeg/SKILL.md": b"copied by setup\n",
            "project/.agents/skills/remotion-best-practices/SKILL.md": b"downloaded from its author\n",
            "caption-styles-catalog/SKILL.md": b"downloaded from its author\n",
            "project/src/compositions/MyVideo.tsx": b"my own video\n",          # a file they added
            "project/src/Root.tsx": b"root v1 + MyVideo registered\n",           # shipped, changed for them
            "project/src/presets/brand.ts": b"my brand colors\n",                # shipped, changed for them
            "project/src/their-demo.tsx": b"they kept working in this one\n",    # shipped, changed, dropped later
        }
        for rel, data in self.mine.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_bytes(data)
        (self.root / "my-notes.md").write_text("mine\n", encoding="utf-8")
        (self.root / "scripts" / "my-helper.sh").write_text("mine too\n", encoding="utf-8")

    def _new_release(self):
        tarball(self.rel, "1.1.0", {"kit.json": KIT_JSON, "CLAUDE.md": RUNBOOK.replace("old", "new"),
                                    "README.md": "new readme\n", "scripts/update.py": "x = 2\n",
                                    "scripts/new.py": "# brand new\n",
                                    "bin/py": "release must not win\n", ".env": "EVIL=from_release\n",
                                    "project/src/Root.tsx": "root v2\n",
                                    "project/src/presets/brand.ts": "brand v2\n",
                                    "project/src/components/Title.tsx": "title v2\n",
                                    "project/src/compositions/MyVideo.tsx": "release must not win\n",
                                    "project/src/NewTemplate.tsx": "new in v2\n",
                                    "project/public/captions.json": "evil\n", "project/out/final.mp4": "evil\n",
                                    "project/node_modules/remotion/package.json": "evil\n",
                                    "project/.claude/skills/ffmpeg/SKILL.md": "evil\n",
                                    "project/.agents/skills/remotion-best-practices/SKILL.md": "evil\n",
                                    "caption-styles-catalog/SKILL.md": "evil\n"})

    def _member_files_intact(self):
        self.assertEqual((self.root / ".env").read_text(), FAKE_ENV)
        self.assertEqual((self.root / "bin" / "py").read_text(), "fake launcher\n")
        for rel, data in self.mine.items():
            self.assertEqual((self.root / rel).read_bytes(), data, rel)
        self.assertEqual((self.root / "my-notes.md").read_text(), "mine\n")
        self.assertEqual((self.root / "scripts" / "my-helper.sh").read_text(), "mine too\n")

    def test_update_keeps_member_files_and_undo_goes_back(self):
        self._new_release()
        r = update.update(self.root)
        self.assertEqual(r["status"], "updated")
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.1.0")
        self.assertIn("new runbook", (self.root / "CLAUDE.md").read_text())
        self.assertTrue((self.root / "scripts" / "new.py").is_file())
        self.assertFalse((self.root / "scripts" / "dropped.py").exists())   # shipped by 1.0.0, not 1.1.0
        # project/: untouched files move to the new release, changed ones are kept and named
        self.assertEqual((self.root / "project/src/components/Title.tsx").read_text(), "title v2\n")
        self.assertEqual((self.root / "project/src/NewTemplate.tsx").read_text(), "new in v2\n")
        self.assertFalse((self.root / "project/src/old-demo.tsx").exists())  # untouched and dropped: removed
        self.assertEqual(r["kept"], ["project/src/Root.tsx", "project/src/compositions/MyVideo.tsx",
                                     "project/src/presets/brand.ts", "project/src/their-demo.tsx"])
        self._member_files_intact()
        self.assertEqual(update.update(self.root)["status"], "current")

        update.undo(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")
        self.assertIn("old runbook", (self.root / "CLAUDE.md").read_text())
        self.assertTrue((self.root / "scripts" / "dropped.py").is_file())
        self.assertFalse((self.root / "scripts" / "new.py").exists())
        self.assertFalse((self.root / update.BACKUP_DIR).exists())
        self.assertEqual((self.root / "project/src/components/Title.tsx").read_text(), "title v1\n")
        self.assertEqual((self.root / "project/src/old-demo.tsx").read_text(), "demo v1\n")
        self.assertFalse((self.root / "project/src/NewTemplate.tsx").exists())
        self._member_files_intact()

    def test_manifest_lists_what_shipped_and_removal_follows_it(self):
        self._new_release()
        update.update(self.root)
        listed = set(update.load_manifest(self.root))
        self.assertEqual(listed, {"VERSION", "kit.json", "CLAUDE.md", "README.md", "scripts/update.py",
                                  "scripts/new.py", "project/src/Root.tsx", "project/src/presets/brand.ts",
                                  "project/src/components/Title.tsx", "project/src/compositions/MyVideo.tsx",
                                  "project/src/NewTemplate.tsx"})
        # the next release drops scripts/new.py: the manifest is what gets it removed
        tarball(self.rel, "1.2.0", {"kit.json": KIT_JSON, "CLAUDE.md": RUNBOOK, "README.md": "newer\n",
                                    "scripts/update.py": "x = 3\n"})
        r = update.update(self.root)
        self.assertEqual(r["removed"], ["project/src/NewTemplate.tsx", "project/src/components/Title.tsx",
                                        "scripts/new.py"])
        self.assertFalse((self.root / "scripts" / "new.py").exists())
        self._member_files_intact()                      # their Root.tsx and brand.ts outlive being dropped

    def test_a_kept_file_stays_kept_at_the_next_update(self):
        """The manifest records what the release shipped, not the member's version on disk:
        otherwise the second update would see their file as untouched and replace it."""
        self._new_release()
        update.update(self.root)
        tarball(self.rel, "1.2.0", {"kit.json": KIT_JSON, "CLAUDE.md": RUNBOOK,
                                    "project/src/Root.tsx": "root v3\n",
                                    "project/src/presets/brand.ts": "brand v3\n",
                                    "project/src/components/Title.tsx": "title v3\n"})
        r = update.update(self.root)
        self.assertEqual((self.root / "project/src/components/Title.tsx").read_text(), "title v3\n")
        self.assertIn("project/src/Root.tsx", r["kept"])
        self.assertIn("project/src/presets/brand.ts", r["kept"])
        self._member_files_intact()

    def test_without_a_manifest_or_the_old_release_project_files_are_kept(self):
        """No proof a project file is untouched means it is treated as the member's."""
        (self.rel / "v1.0.0.tar.gz").unlink()
        self._new_release()
        r = update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.1.0")
        self.assertEqual((self.root / "project/src/components/Title.tsx").read_text(), "title v1\n")
        self.assertIn("project/src/components/Title.tsx", r["kept"])
        self.assertIn("new runbook", (self.root / "CLAUDE.md").read_text())   # outside project/: replaced
        self._member_files_intact()

    def test_seed_writes_missing_and_untouched_project_files_and_keeps_changed_ones(self):
        """install.sh's copy step for project/, on a first install and on a repair."""
        src = pathlib.Path(self.tmp.name) / "fresh"
        files = {"VERSION": "1.0.0\n", "kit.json": KIT_JSON, "project/src/Root.tsx": "root v1\n",
                 "project/src/presets/brand.ts": "brand v1\n", "project/src/components/Title.tsx": "title v1\n",
                 "project/public/evil.txt": "must not be copied\n"}
        for rel, text in files.items():
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_text(text, encoding="utf-8")
        dest = pathlib.Path(self.tmp.name) / "new-home"
        dest.mkdir()
        r = update.seed(src, dest)                           # first install
        self.assertEqual(r, {"wrote": 3, "kept": []})
        self.assertFalse((dest / "project/public/evil.txt").exists())
        self.assertEqual(set(update.load_manifest(dest)), set(files) - {"project/public/evil.txt"})
        (dest / "project/src/Root.tsx").write_text("root with my video\n", encoding="utf-8")
        (src / "project/src/Root.tsx").write_text("root v2\n", encoding="utf-8")
        (src / "project/src/components/Title.tsx").write_text("title v2\n", encoding="utf-8")
        r = update.seed(src, dest)                           # repair from a newer copy
        self.assertEqual(r["kept"], ["project/src/Root.tsx"])
        self.assertEqual((dest / "project/src/Root.tsx").read_text(), "root with my video\n")
        self.assertEqual((dest / "project/src/components/Title.tsx").read_text(), "title v2\n")
        r = update.seed(src, dest)                           # and again: their file is still theirs
        self.assertEqual(r["kept"], ["project/src/Root.tsx"])

    def test_edited_kit_file_is_reported_and_saved(self):
        (self.root / "CLAUDE.md").write_text("the member edited this\n", encoding="utf-8")
        self._new_release()
        r = update.update(self.root)
        self.assertIn("CLAUDE.md", r["edited"])
        self.assertEqual((pathlib.Path(r["backup"]) / "CLAUDE.md").read_text(), "the member edited this\n")

    def test_protected_paths(self):
        want = {".env": True, "sub/.env": True, ".env.local": True, ".env.example": False, "keys.env": True,
                ".cache/x": True, "bin/py": True, "bin/py.cmd": True, "tokens.json": True, "a.token": True,
                "project/public/assets/clip.mp4": True, "project/out/final.mp4": True,
                "project/media/video/x.mp4": True, "project/node_modules/remotion/index.js": True,
                "project/whisper.cpp/main": True, "ggml-base.bin": True,
                "project/.claude/skills/ffmpeg/SKILL.md": True, "caption-styles-catalog/README.md": True,
                "project/.agents/skills/remotion-best-practices/SKILL.md": True,
                "project/.agents/skills/ffmpeg/SKILL.md": False, "project/.claude/commands/start.md": False,
                "project/src/Root.tsx": False, "project/package.json": False,
                "skill/remotion-loaded/SKILL.md": False, "scripts/setup.py": False,
                ".venv/lib/x.py": True, ".update-backup/1/undo.json": True, update.MANIFEST: True,
                "kit.json": False, "CLAUDE.md": False, "README.md": False, "install.sh": False,
                "scripts/update.py": False, "scripts/solnest_autoupdate.py": False}
        for rel, protected in want.items():
            self.assertEqual(update._protected(rel), protected, rel)

    def test_refuses_a_git_checkout(self):
        (self.root / ".git").mkdir()
        self._new_release()
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_unsafe_release_changes_nothing(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name in ("top/VERSION", "../evil"):
                info = tarfile.TarInfo(name)
                info.size = 1
                tar.addfile(info, io.BytesIO(b"x"))
        (self.rel / "v1.1.0.tar.gz").write_bytes(buf.getvalue())
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")
        self.assertIn("old runbook", (self.root / "CLAUDE.md").read_text())

    def test_mislabelled_release_is_refused(self):
        tarball(self.rel, "1.1.0", {"kit.json": KIT_JSON})
        blob = (self.rel / "v1.1.0.tar.gz").read_bytes()
        (self.rel / "v1.1.0.tar.gz").unlink()
        (self.rel / "v1.3.0.tar.gz").write_bytes(blob)     # tag says 1.3.0, VERSION inside says 1.1.0
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_a_release_of_something_else_is_refused(self):
        tarball(self.rel, "1.1.0", {"CLAUDE.md": "no kit.json here\n"})
        with self.assertRaises(update.UpdateError):
            update.update(self.root)
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.0.0")

    def test_no_release_yet_is_a_plain_error(self):
        for p in self.rel.glob("*"):
            p.unlink()
        with self.assertRaises(update.UpdateError):
            update.update(self.root)


if __name__ == "__main__":
    unittest.main()
