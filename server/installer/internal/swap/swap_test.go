package swap

import (
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

// Run only isolated copies inside t.TempDir. The outer test waits for the
// restarted menu to close its inherited output, including through the helper.
func TestMain(m *testing.M) {
	if os.Getenv("CTC_SWAP_TEST_FIXTURE") == "1" {
		if handled, code := Helper(); handled {
			os.Exit(code)
		}
		switch {
		case len(os.Args) == 1:
			fmt.Println("restarted menu")
		case os.Args[1] == "--version":
			fmt.Println("CTC Server Installer 1.3.1", runtime.GOOS, runtime.GOARCH)
		default:
			if e := Install(os.Args[2], os.Args[3], os.Args[1]); e != nil {
				fmt.Println(e)
				os.Exit(1)
			}
		}
		return
	}
	os.Exit(m.Run())
}

func TestIsolatedInstall(t *testing.T) {
	exe, e := os.Executable()
	if e != nil {
		t.Fatal(e)
	}
	src, e := inspect(exe)
	if e != nil {
		t.Fatal(e)
	}
	dir := t.TempDir()
	old, e := src.copyTo(filepath.Join(dir, "installer 安装.exe"))
	if e != nil {
		t.Fatal(e)
	}
	staged, e := src.copyTo(filepath.Join(dir, ".ctc-update-data"))
	if e != nil {
		t.Fatal(e)
	}
	for _, tc := range []struct {
		version, hash string
		success       bool
	}{
		{"1.3.1", strings.Repeat("0", 64), false},
		{"1.3.2", src.hash, false},
		{"1.3.1", src.hash, true},
	} {
		c := exec.Command(old.path, tc.version, staged.path, tc.hash)
		c.Env = append(os.Environ(), "CTC_SWAP_TEST_FIXTURE=1")
		c.Dir = dir
		out, e := c.CombinedOutput()
		if tc.success {
			if e != nil || strings.TrimSpace(string(out)) != "restarted menu" {
				t.Fatalf("restart: %v, %s", e, out)
			}
		} else if e == nil || old.check(old.path) != nil || staged.check(staged.path) != nil {
			t.Fatalf("bad rejection: %v %s", e, out)
		}
	}
	files, e := os.ReadDir(dir)
	if e != nil || len(files) != 2 {
		t.Fatalf("leftovers %v %v", files, e)
	}
	for _, f := range files {
		path := filepath.Join(dir, f.Name())
		got, e := inspect(path)
		if e != nil || got.hash != old.hash {
			t.Fatalf("invalid file %v %v", path, e)
		}
		if path == old.path {
			if os.SameFile(got.info, old.info) {
				t.Error("did not switch files")
			}
		} else if !strings.HasPrefix(path, old.path+".previous-") {
			t.Errorf("unexpected backup %s", path)
		}
	}
}

func fixture(t *testing.T, name, data string) asset {
	t.Helper()
	if e := os.WriteFile(name, []byte(data), 0600); e != nil {
		t.Fatal(e)
	}
	a, e := inspect(name)
	if e != nil {
		t.Fatal(e)
	}
	return a
}

func TestRollbackAndRace(t *testing.T) {
	dir := t.TempDir()
	old := fixture(t, filepath.Join(dir, "old"), "first")
	next := fixture(t, filepath.Join(dir, "new"), "second")
	fail := errors.New("failed launch")
	if e := switchFiles(old, next, func() error { return fail }); !errors.Is(e, fail) || old.check(old.path) != nil || next.check(next.path) != nil {
		t.Fatalf("rollback: %v", e)
	}
	other := fixture(t, old.path, "changed")
	if e := switchFiles(old, next, func() error { t.Fatal("ran despite changed target"); return nil }); e == nil || other.check(other.path) != nil {
		t.Fatalf("concurrent edit: %v", e)
	}
	if _, e := next.copyTo(old.path); e == nil || other.check(other.path) != nil {
		t.Fatal("copy overwrote existing file")
	}
}

func TestRollbackAfterDamagedImage(t *testing.T) {
	dir := t.TempDir()
	old := fixture(t, filepath.Join(dir, "old"), "before")
	next := fixture(t, filepath.Join(dir, "new"), "after")
	failed := errors.New("invalid new image")
	err := switchFiles(old, next, func() error {
		fixture(t, old.path, "corrupted")
		return failed
	})
	if !errors.Is(err, failed) || old.check(old.path) != nil {
		t.Fatalf("restore after damage: %v", err)
	}
}

func TestLeaveUnexpectedReplacementAlone(t *testing.T) {
	dir := t.TempDir()
	old := fixture(t, filepath.Join(dir, "old"), "before")
	next := fixture(t, filepath.Join(dir, "new"), "after")
	replacement := fixture(t, filepath.Join(dir, "other"), "unrelated")
	err := switchFiles(old, next, func() error {
		if err := os.Rename(old.path, filepath.Join(dir, "aside")); err != nil {
			t.Fatal(err)
		}
		if err := os.Rename(replacement.path, old.path); err != nil {
			t.Fatal(err)
		}
		return errors.New("target changed")
	})
	if err == nil || !strings.Contains(err.Error(), "backup at") || replacement.check(old.path) != nil {
		t.Fatalf("unknown target: %v", err)
	}
}

func TestSymlink(t *testing.T) {
	dir := t.TempDir()
	src := fixture(t, filepath.Join(dir, "orig"), "unchanged")
	link := filepath.Join(dir, "link")
	if err := os.Symlink(src.path, link); err != nil {
		t.Skip(err)
	}
	if _, e := inspect(link); e == nil {
		t.Error("accepted symlink")
	}
}
