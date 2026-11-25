"""scripts/setup.py: copies the skill to <home>/.claude/skills without clobbering someone
else's, turns the project skills into real folders, only runs npm when the packages are
stale, and downloads the other authors' pieces safely. Offline: no npm, no network."""
import io
import os
import pathlib
import shutil
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import setup  # noqa: E402


def kit_copy(dest: pathlib.Path) -> pathlib.Path:
    skip = {".git", "node_modules", "bin", ".update-backup", ".pytest_cache", "__pycache__", "tests"}
    shutil.copytree(REPO, dest, ignore=lambda d, names: [n for n in names if n in skip])
    shutil.rmtree(dest / "project" / ".claude" / "skills", ignore_errors=True)
    shutil.rmtree(dest / "caption-styles-catalog", ignore_errors=True)
    shutil.rmtree(dest / "project" / ".agents" / "skills" / "remotion-best-practices", ignore_errors=True)
    return dest


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = pathlib.Path(self.tmp.name)
        self.home = base / "home"
        self.home.mkdir()
        self.root = kit_copy(base / "kit")
        self.skill = self.home / ".claude" / "skills" / "remotion-loaded"

    def test_the_real_kit_files_load(self):
        self.assertRegex(setup.check_files(REPO), r"^\d+\.\d+\.\d+$")

    def test_broken_files_fail_the_check(self):
        (self.root / "kit.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(setup.SetupError):
            setup.check_files(self.root)
        shutil.copyfile(REPO / "kit.json", self.root / "kit.json")
        (self.root / "scripts" / "update.py").write_text("def broken(:\n", encoding="utf-8")
        with self.assertRaises(setup.SetupError):
            setup.check_files(self.root)
        shutil.copyfile(REPO / "scripts" / "update.py", self.root / "scripts" / "update.py")
        (self.root / "project" / "src" / "Root.tsx").unlink()
        with self.assertRaises(setup.SetupError):
            setup.check_files(self.root)

    def test_skill_is_copied_and_an_older_copy_is_replaced(self):
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: remotion-loaded\n---\nold copy\n", encoding="utf-8")
        (self.skill / "my-own-note.md").write_text("mine\n", encoding="utf-8")
        dest = setup.install_skill(self.root, self.home)
        self.assertEqual(dest, self.skill)
        self.assertEqual((self.skill / "SKILL.md").read_bytes(),
                         (self.root / "skill" / "remotion-loaded" / "SKILL.md").read_bytes())
        self.assertEqual((self.skill / "my-own-note.md").read_text(), "mine\n")

    def test_someone_elses_skill_and_a_dev_checkout_are_refused(self):
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: something-else\n---\n", encoding="utf-8")
        with self.assertRaises(setup.SetupError):
            setup.install_skill(self.root, self.home)
        self.assertIn("something-else", (self.skill / "SKILL.md").read_text())
        (self.skill / "SKILL.md").unlink()
        (self.skill / ".git").mkdir()
        with self.assertRaises(setup.SetupError):
            setup.install_skill(self.root, self.home)
        self.assertFalse((self.skill / "SKILL.md").exists())

    def test_project_skills_become_real_folders(self):
        stub = self.root / "project" / ".claude" / "skills"
        stub.mkdir(parents=True)
        (stub / "ffmpeg").write_text("../../.agents/skills/ffmpeg", encoding="utf-8")   # what a link became
        names = setup.link_project_skills(self.root)
        self.assertEqual(names, ["animated-component-libraries", "awwwards-animations", "ffmpeg", "motion-designer"])
        for name in names:
            self.assertTrue((stub / name / "SKILL.md").is_file(), name)
            self.assertFalse((stub / name).is_symlink())
        self.assertEqual(setup.link_project_skills(self.root), names)                  # again: no error

    def test_npm_only_runs_when_the_packages_are_stale(self):
        project = self.root / "project"
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            (project / "node_modules" / "remotion").mkdir(parents=True, exist_ok=True)
            (project / "node_modules" / "remotion" / "package.json").write_text("{}", encoding="utf-8")
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(setup.shutil, "which", return_value="/fake/npm"), \
                mock.patch.object(setup.subprocess, "run", side_effect=fake_run):
            self.assertEqual(setup.install_packages(self.root), "installed")
            self.assertEqual(setup.install_packages(self.root), "already installed")
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][1:], ["install", "--no-fund", "--no-audit"])
            with open(project / "package-lock.json", "a", encoding="utf-8") as f:
                f.write("\n")                                                           # a release changed it
            self.assertEqual(setup.install_packages(self.root), "installed")
            self.assertEqual(len(calls), 2)

    def test_a_failed_npm_install_is_an_error_with_its_last_lines(self):
        with mock.patch.object(setup.shutil, "which", return_value="/fake/npm"), \
                mock.patch.object(setup.subprocess, "run",
                                  return_value=mock.Mock(returncode=1, stdout="", stderr="npm ERR! boom")):
            with self.assertRaises(setup.SetupError) as cm:
                setup.install_packages(self.root)
        self.assertIn("boom", str(cm.exception))
        self.assertFalse(setup.packages_current(self.root))

    def test_after_does_not_fail_an_update_because_node_is_missing(self):
        with mock.patch.object(setup, "ROOT", self.root), \
                mock.patch.object(setup.Path, "home", return_value=self.home), \
                mock.patch.object(setup, "node_major", return_value=None):
            self.assertEqual(setup.run_all(after=True), 0)
            with self.assertRaises(setup.SetupError):
                setup.run_all(after=False)
        self.assertTrue((self.skill / "SKILL.md").is_file())


class ExtrasTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = pathlib.Path(self.tmp.name)
        self.root = kit_copy(base / "kit")
        self.src = base / "extras"
        self.src.mkdir()
        env = mock.patch.dict(os.environ, {setup.LOCAL_EXTRAS: str(self.src)})
        env.start()
        self.addCleanup(env.stop)

    def _tarball(self, members):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name, data in members.items():
                if data is None:
                    info = tarfile.TarInfo(name)
                    info.type = tarfile.SYMTYPE
                    info.linkname = "/etc/passwd"
                    tar.addfile(info)
                else:
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
        (self.src / "remotion-dev__skills.tar.gz").write_bytes(buf.getvalue())

    def _catalog(self):
        folder = self.src / "ali-abassi__remotion-templates"
        for rel in setup.EXTRAS[1]["files"]:
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_text(f"fake {rel}\n", encoding="utf-8")

    def test_extras_land_in_their_folders_and_only_the_named_folder_is_taken(self):
        top = "skills-abc123"
        self._tarball({f"{top}/skills/remotion-best-practices/SKILL.md": b"best practices\n",
                       f"{top}/skills/remotion-best-practices/rules/a.md": b"rule a\n",
                       f"{top}/skills/remotion-best-practices/a-link": None,
                       f"{top}/skills/other-skill/SKILL.md": b"not wanted\n",
                       f"{top}/README.md": b"not wanted\n"})
        self._catalog()
        results = setup.install_extras(self.root)
        self.assertEqual([r[0] for r in results], ["ok", "ok"], results)
        skill = self.root / "project" / ".agents" / "skills" / "remotion-best-practices"
        self.assertEqual((skill / "SKILL.md").read_text(), "best practices\n")
        self.assertEqual((skill / "rules" / "a.md").read_text(), "rule a\n")
        self.assertFalse((skill / "a-link").exists())
        self.assertFalse((skill.parent / "other-skill").exists())
        self.assertIn("remotion-dev/skills", (skill / "SOURCE.txt").read_text())
        catalog = self.root / "caption-styles-catalog"
        self.assertTrue((catalog / "examples" / "tiktok-captions.tsx").is_file())
        self.assertTrue((catalog / "SKILL.md").is_file())
        # a second run downloads nothing
        shutil.rmtree(self.src)
        self.assertEqual([r[2][:12] for r in setup.install_extras(self.root)], ["already here"] * 2)
        # and setup then offers it to Claude Code beside the shipped ones
        self.assertIn("remotion-best-practices", setup.link_project_skills(self.root))

    def test_a_failed_download_is_reported_and_nothing_is_written(self):
        results = setup.install_extras(self.root)                 # the folder is empty
        self.assertEqual([r[0] for r in results], ["--", "--"])
        self.assertFalse((self.root / "caption-styles-catalog").exists())
        self.assertFalse((self.root / "project" / ".agents" / "skills" / "remotion-best-practices").exists())

    def test_an_unsafe_download_is_refused(self):
        self._tarball({"top/skills/remotion-best-practices/SKILL.md": b"x\n", "top/../../evil": b"x"})
        self._catalog()
        results = dict((r[1], r[0]) for r in setup.install_extras(self.root))
        self.assertEqual(results["remotion-best-practices"], "--")
        self.assertFalse((self.root.parent / "evil").exists())

    def test_every_extra_is_pinned_and_protected_from_updates(self):
        import update
        for extra in setup.EXTRAS:
            self.assertRegex(extra["commit"], r"^[0-9a-f]{40}$")
            self.assertTrue(update._protected(f"{extra['dest']}/{extra['proof']}"), extra["dest"])


if __name__ == "__main__":
    unittest.main()
