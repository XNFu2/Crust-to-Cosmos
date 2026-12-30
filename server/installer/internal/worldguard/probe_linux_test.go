package worldguard

import (
	"os"
	"os/exec"
	"syscall"
	"testing"
)

func TestBusyLinux(t *testing.T) {
	if os.Getenv("CTC_GUARD_TEST_CHILD") == "1" {
		if Stopped(".") == nil {
			t.Fatal("accepted locked world")
		}
		return
	}
	root := t.TempDir()
	put(t, root, "world/session.lock", "☃")
	p := put(t, root, "saves/other/session.lock", "☃")
	f, err := os.OpenFile(p, os.O_RDWR, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	lk := syscall.Flock_t{Type: syscall.F_WRLCK}
	if err = syscall.FcntlFlock(f.Fd(), syscall.F_SETLK, &lk); err != nil {
		t.Fatal(err)
	}
	exe, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	cmd := exec.Command(exe, "-test.run=^TestBusyLinux$")
	cmd.Env = append(os.Environ(), "CTC_GUARD_TEST_CHILD=1")
	cmd.Dir = root
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v: %s", err, out)
	}
	if err = f.Close(); err != nil {
		t.Fatal(err)
	}
	if err = Stopped(root); err != nil {
		t.Fatal(err)
	}
}
