package worldguard

import (
	"os"
	"syscall"
	"testing"
	"unsafe"
)

func TestBusyWindows(t *testing.T) {
	root := t.TempDir()
	put(t, root, "world/session.lock", "☃")
	p := put(t, root, "saves/other/session.lock", "☃")
	f, err := os.OpenFile(p, os.O_RDWR, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	var ov syscall.Overlapped
	if ok, _, err := lockFile.Call(f.Fd(), exclusiveNow, 0, 0xffffffff, 0x7fffffff, uintptr(unsafe.Pointer(&ov))); ok == 0 {
		t.Fatal(err)
	}
	if Stopped(root) == nil {
		t.Fatal("accepted locked world")
	}
	if err = f.Close(); err != nil {
		t.Fatal(err)
	}
	if err = Stopped(root); err != nil {
		t.Fatal(err)
	}
}
