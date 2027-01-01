package loader

import (
	"os"
	"path/filepath"
	"runtime"
	"testing"
)

func TestInspectAllowsExtraFilesAndDetectsOutdated(t *testing.T) {
	root := t.TempDir()
	// Place unrelated files (including Bridge exe and NeoForge installer log) — must not block!
	_ = os.WriteFile(filepath.Join(root, "CTC-Server-Installer-Bridge-Windows-x64.exe"), []byte("x"), 0644)
	_ = os.WriteFile(filepath.Join(root, "eula.txt"), []byte("eula=false\n"), 0644)
	_ = os.WriteFile(filepath.Join(root, "README.txt"), []byte("hi\n"), 0644)
	_ = os.WriteFile(filepath.Join(root, "neoforge-21.1.268-installer.jar.log"), []byte("log\n"), 0644)

	status, ver, err := Inspect(root, "21.1.268")
	if err != nil || status != StatusMissing || ver != "" {
		t.Fatalf("expected missing, got status=%v ver=%q err=%v", status, ver, err)
	}

	script, argsName := "run.sh", "unix_args.txt"
	if runtime.GOOS == "windows" {
		script, argsName = "run.bat", "win_args.txt"
	}
	argsDir := filepath.Join(root, "libraries", "net", "neoforged", "neoforge", "21.1.260")
	_ = os.MkdirAll(argsDir, 0755)
	_ = os.WriteFile(filepath.Join(argsDir, argsName), []byte("--launchTarget forgeserver\n--fml.mcVersion 1.21.1\n--fml.neoForgeVersion 21.1.260\n"), 0644)
	_ = os.WriteFile(filepath.Join(root, script), []byte("java @libraries/net/neoforged/neoforge/21.1.260/"+argsName+" %*\n"), 0644)

	status, ver, err = Inspect(root, "21.1.268")
	if err != nil || status != StatusOutdated || ver != "21.1.260" {
		t.Fatalf("expected outdated 21.1.260, got status=%v ver=%q err=%v", status, ver, err)
	}

	status, ver, err = Inspect(root, "21.1.260")
	if err != nil || status != StatusInstalled || ver != "21.1.260" {
		t.Fatalf("expected installed 21.1.260, got status=%v ver=%q err=%v", status, ver, err)
	}
}

func TestArchiveInstallerLogs(t *testing.T) {
	// Case 1: neoforge-<ver>-installer.jar.log, neoforge-installer.jar.log, and fresh installer.log are archived.
	root := t.TempDir()
	log1 := "neoforge-21.1.268-installer.jar.log"
	log2 := "neoforge-installer.jar.log"
	_ = os.WriteFile(filepath.Join(root, log1), []byte("ok1"), 0644)
	_ = os.WriteFile(filepath.Join(root, log2), []byte("ok2"), 0644)
	_ = os.WriteFile(filepath.Join(root, "installer.log"), []byte("ok3"), 0644)
	archiveInstallerLogs(root, "21.1.268", true)
	for _, gone := range []string{log1, log2, "installer.log"} {
		if _, err := os.Stat(filepath.Join(root, gone)); !os.IsNotExist(err) {
			t.Fatalf("expected %s moved out of root", gone)
		}
	}
	for _, dst := range []string{log1, log2, "neoforge-21.1.268-installer.log"} {
		if _, err := os.Stat(filepath.Join(root, ".ctc", "logs", dst)); err != nil {
			t.Fatalf("expected %s in .ctc/logs/: %v", dst, err)
		}
	}

	// Case 2: pre-existing installer.log is left untouched when movePlainInstallerLog=false.
	root2 := t.TempDir()
	_ = os.WriteFile(filepath.Join(root2, "installer.log"), []byte("existing"), 0644)
	archiveInstallerLogs(root2, "21.1.268", false)
	if _, err := os.Stat(filepath.Join(root2, "installer.log")); err != nil {
		t.Fatal("expected pre-existing installer.log to stay untouched")
	}
}
