//go:build linux && amd64

package swap

import (
	"crypto/rand"
	"errors"
	"fmt"
	"os"
	"syscall"
	"unsafe"
)

func Helper() (bool, int)           { return false, 0 }
func unsafeFile(i os.FileInfo) bool { return i.Sys().(*syscall.Stat_t).Nlink != 1 }

// Linux amd64 renameat2(AT_FDCWD, a, AT_FDCWD, b, RENAME_EXCHANGE).
// Both entries survive the atomic switch, including a concurrent replacement.
func exchange(a, b string) error {
	return renameAt(a, b, 2) // RENAME_EXCHANGE
}

// MoveNew moves a local file without replacing an existing directory entry.
func MoveNew(a, b string) error {
	return renameAt(a, b, 1) // RENAME_NOREPLACE
}

func renameAt(a, b string, flags uintptr) error {
	p, e := syscall.BytePtrFromString(a)
	if e != nil {
		return e
	}
	q, e := syscall.BytePtrFromString(b)
	if e != nil {
		return e
	}
	const cwd = ^uintptr(99)
	_, _, errno := syscall.Syscall6(316, cwd, uintptr(unsafe.Pointer(p)), cwd, uintptr(unsafe.Pointer(q)), flags, 0)
	if errno != 0 {
		return errno
	}
	return nil
}

func openImage(path string) (*os.File, string, error) {
	f, e := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
	if e != nil {
		return nil, "", e
	}
	return f, fmt.Sprintf("/proc/self/fd/%d", f.Fd()), nil
}

func install(old, src asset, version string) error {
	running, e := os.Stat("/proc/self/exe")
	if e != nil || !os.SameFile(old.info, running) {
		return errors.New("running installer no longer matches its path")
	}
	next, e := src.copyTo(old.path + ".previous-" + rand.Text())
	if e != nil {
		return e
	}
	defer next.remove()
	if e = next.probe(version); e != nil {
		return e
	}
	return switchFiles(old, next, func() error {
		if err := src.remove(); err != nil {
			return err
		}
		next.path = old.path
		image, path, e := next.pin()
		if e != nil {
			return e
		}
		defer image.Close()
		return syscall.Exec(path, []string{old.path}, os.Environ())
	})
}

func switchFiles(old, next asset, start func() error) error {
	if e := next.check(next.path); e != nil {
		return e
	}
	if e := old.check(old.path); e != nil {
		return e
	}
	if e := exchange(old.path, next.path); e != nil {
		return e
	}
	rollback := func(reason error) error {
		if e := rollbackReady(old, next, next.path); e != nil {
			return errors.Join(reason, e)
		}
		if e := exchange(old.path, next.path); e != nil {
			return errors.Join(reason, fmt.Errorf("rollback from %s: %w", next.path, e))
		}
		return errors.Join(reason, old.check(old.path))
	}
	if e := old.check(next.path); e != nil {
		return rollback(e)
	}
	if e := next.check(old.path); e != nil {
		return rollback(e)
	}
	if e := start(); e != nil {
		return rollback(e)
	}
	return nil
}
