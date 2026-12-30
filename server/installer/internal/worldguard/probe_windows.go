package worldguard

import (
	"errors"
	"os"
	"syscall"
	"unsafe"
)

var kernel = syscall.NewLazyDLL("kernel32.dll")
var lockFile = kernel.NewProc("LockFileEx")
var unlockFile = kernel.NewProc("UnlockFileEx")

const exclusiveNow = 2 | 1 // LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY

func probe(f *os.File) error {
	var ov syscall.Overlapped
	// Java locks [0, Long.MAX_VALUE).
	if ok, _, err := lockFile.Call(f.Fd(), exclusiveNow, 0, 0xffffffff, 0x7fffffff, uintptr(unsafe.Pointer(&ov))); ok == 0 {
		return err
	}
	if ok, _, err := unlockFile.Call(f.Fd(), 0, 0xffffffff, 0x7fffffff, uintptr(unsafe.Pointer(&ov))); ok == 0 {
		return err
	}
	return nil
}

func singleLink(f *os.File) error {
	var st syscall.ByHandleFileInformation
	if err := syscall.GetFileInformationByHandle(syscall.Handle(f.Fd()), &st); err != nil {
		return err
	}
	if st.NumberOfLinks != 1 {
		return errors.New("unsafe hard link")
	}
	return nil
}
