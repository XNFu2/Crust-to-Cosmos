package worldguard

import (
	"errors"
	"os"
	"syscall"
)

// Java FileChannel uses POSIX record locks, independent of BSD flock.
func probe(f *os.File) error {
	lk := syscall.Flock_t{Type: syscall.F_WRLCK}
	if err := syscall.FcntlFlock(f.Fd(), syscall.F_GETLK, &lk); err != nil {
		return err
	}
	if lk.Type != syscall.F_UNLCK {
		return errors.New("world is locked")
	}
	return nil
}

func singleLink(f *os.File) error {
	var st syscall.Stat_t
	if err := syscall.Fstat(int(f.Fd()), &st); err != nil {
		return err
	}
	if st.Nlink != 1 {
		return errors.New("unsafe hard link")
	}
	return nil
}
