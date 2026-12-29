from pathlib import Path
import tempfile
import unittest
import zipfile

import build


class PlainServer(unittest.TestCase):
    def test_beta(self):
        self.assertEqual(build.beta_files("1.0.0", None), {})
        with self.assertRaises(ValueError):
            build.beta_files("1.0.0", Path("kit.zip"))
        with self.assertRaises(ValueError):
            build.beta_files("1.0.0-beta.1", None)
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            kit = Path(root) / "kit.zip"
            with zipfile.ZipFile(kit, "w") as z:
                z.writestr("server/" + build.RECEIVER, b"wrong")
            with self.assertRaises(ValueError):
                build.beta_files("1.0.0-beta.1", kit)

    def test_fml(self):
        original = b'earlyWindowProvider = "drippy_early_window"\nother = true\n'
        expected = original.replace(b"drippy_early_window", b"fmlearlywindow")
        self.assertEqual(build.server_config("config/fml.toml", original), expected)
        self.assertEqual(build.server_config("config/fml.toml", expected), expected)
        self.assertEqual(build.server_config("config/other.toml", original), original)

    def test_shared(self):
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            mc = Path(root)
            common = {"config/servercore/optimizations.yml", "kubejs/server_scripts/a.js",
                      "kubejs/startup_scripts/b.js", "kubejs/config/common.json", "kubejs/data/a.json"}
            for name in common | {"config/servercore/other.yml", "config/fancymenu/test.json",
                                  "kubejs/data/backup.zip", "kubejs/client_scripts/test.js"}:
                path = mc / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            sync = {"configInclude": ["servercore/**", "fancymenu/**"], "configExclude": []}
            found = {p.relative_to(mc).as_posix() for p in build.override_paths(mc, sync)}
            self.assertEqual(found, common)

    def test_zip(self):
        with tempfile.TemporaryDirectory(dir=build.HERE) as root:
            output = Path(root) / "Server.zip"
            files = {"mods/a.jar": b"jar", "config/b.toml": b"b=true"}
            build.write_zip(output, files)
            with self.assertRaises(FileExistsError):
                build.write_zip(output, {})
            with zipfile.ZipFile(output) as z:
                self.assertEqual({n: z.read(n) for n in z.namelist()}, files)


if __name__ == "__main__":
    unittest.main()
