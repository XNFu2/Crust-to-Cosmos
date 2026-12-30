package swap

import (
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

const marker = "--ctc-swap-helper"

func unsafeFile(i os.FileInfo) bool {
	return i.Sys().(*syscall.Win32FileAttributeData).FileAttributes&syscall.FILE_ATTRIBUTE_REPARSE_POINT != 0
}

func openImage(path string) (*os.File, string, error) {
	p, e := syscall.UTF16PtrFromString(path)
	if e != nil {
		return nil, "", e
	}
	h, e := syscall.CreateFile(p, syscall.GENERIC_READ, syscall.FILE_SHARE_READ, nil, syscall.OPEN_EXISTING, syscall.FILE_FLAG_OPEN_REPARSE_POINT, 0)
	if e != nil {
		return nil, "", e
	}
	return os.NewFile(uintptr(h), path), path, nil
}

func install(old, src asset, version string) error {
	name := old.path + ".previous-" + rand.Text() + ".exe"
	next, e := src.copyTo(name + ".next.exe")
	if e != nil {
		return e
	}
	if e = next.probe(version); e != nil {
		next.remove()
		return e
	}
	backup, e := old.copyTo(name)
	if e != nil {
		next.remove()
		return e
	}
	if e = handoff(backup, next); e != nil {
		next.remove()
		backup.remove()
		return e
	}
	if e = src.remove(); e != nil {
		fmt.Fprintln(os.Stderr, "Staged cleanup:", e)
	}
	return nil
}

// The helper receives no path arguments. Its only target is the running parent
// image, pinned by a real process handle instead of a recyclable PID.
func handoff(backup, next asset) error {
	parent, e := syscall.OpenProcess(syscall.SYNCHRONIZE|0x1000, true, uint32(os.Getpid()))
	if e != nil {
		return e
	}
	defer syscall.CloseHandle(parent)
	r, w, e := os.Pipe()
	if e != nil {
		return e
	}
	defer r.Close()
	defer w.Close()
	ack := syscall.Handle(w.Fd())
	if e = syscall.SetHandleInformation(ack, syscall.HANDLE_FLAG_INHERIT, syscall.HANDLE_FLAG_INHERIT); e != nil {
		return e
	}
	image, path, e := backup.pin()
	if e != nil {
		return e
	}
	defer image.Close()
	cmd := exec.Command(path, marker, fmt.Sprint(uintptr(parent)), fmt.Sprint(uintptr(ack)), next.hash)
	cmd.SysProcAttr = &syscall.SysProcAttr{AdditionalInheritedHandles: []syscall.Handle{parent, ack}}
	cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
	if e = backup.check(backup.path); e != nil {
		return e
	}
	if e = cmd.Start(); e != nil {
		return e
	}
	w.Close()
	ready := make(chan bool, 1)
	go func() { var b [1]byte; _, err := io.ReadFull(r, b[:]); ready <- err == nil && b[0] == 1 }()
	select {
	case ok := <-ready:
		if ok {
			cmd.Process.Release()
			return nil
		}
	case <-time.After(30 * time.Second):
	}
	_ = cmd.Process.Kill()
	_ = cmd.Wait()
	return errors.New("installer helper did not confirm readiness")
}

func Helper() (bool, int) {
	if len(os.Args) < 2 || os.Args[1] != marker {
		return false, 0
	}
	if err := runHelper(os.Args[2:]); err != nil {
		fmt.Fprintln(os.Stderr, "Installer update:", err)
		return true, 1
	}
	return true, 0
}

func runHelper(args []string) error {
	invalid := errors.New("invalid installer handoff")
	if len(args) != 3 {
		return invalid
	}
	p, e := strconv.ParseUint(args[0], 10, 64)
	if e != nil {
		return invalid
	}
	ack, e := strconv.ParseUint(args[1], 10, 64)
	if e != nil {
		return invalid
	}
	k := syscall.NewLazyDLL("kernel32.dll")
	pid, _, _ := k.NewProc("GetProcessId").Call(uintptr(p))
	if pid == 0 || int(pid) != os.Getppid() {
		return invalid
	}
	var path [32768]uint16
	n := uint32(len(path))
	ok, _, _ := k.NewProc("QueryFullProcessImageNameW").Call(uintptr(p), 0, uintptr(unsafe.Pointer(&path[0])), uintptr(unsafe.Pointer(&n)))
	if ok == 0 {
		return invalid
	}
	target := syscall.UTF16ToString(path[:n])
	self, e := os.Executable()
	if e != nil || !strings.HasPrefix(self, target+".previous-") || !strings.HasSuffix(self, ".exe") {
		return invalid
	}
	old, e := inspect(target)
	if e != nil {
		return e
	}
	helper, e := inspect(self)
	if e != nil || old.hash != helper.hash || os.SameFile(old.info, helper.info) {
		return invalid
	}
	next, e := inspect(self + ".next.exe")
	if e != nil || next.hash != args[2] {
		return invalid
	}
	pipe := syscall.Handle(ack)
	if t, e := syscall.GetFileType(pipe); e != nil || t != syscall.FILE_TYPE_PIPE {
		return invalid
	}
	var written uint32
	if e = syscall.WriteFile(pipe, []byte{1}, &written, nil); e != nil || written != 1 {
		return invalid
	}
	syscall.CloseHandle(pipe)
	status, e := syscall.WaitForSingleObject(syscall.Handle(p), 60000)
	if e != nil || status != syscall.WAIT_OBJECT_0 {
		return errors.New("parent did not exit; installer unchanged")
	}
	syscall.CloseHandle(syscall.Handle(p))
	return switchFiles(old, next, func() error {
		next.path = target
		image, path, e := next.pin()
		if e != nil {
			return e
		}
		defer image.Close()
		cmd := exec.Command(path)
		cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
		if err := cmd.Start(); err != nil {
			return err
		}
		cmd.Process.Release()
		return nil
	})
}

// MoveNew moves a local file without replacing an existing directory entry.
func MoveNew(from, to string) error { return move(from, to) }

// MoveFile, unlike os.Rename on Windows, cannot overwrite an existing entry.
func move(from, to string) error {
	a, e := syscall.UTF16PtrFromString(from)
	if e != nil {
		return e
	}
	b, e := syscall.UTF16PtrFromString(to)
	if e != nil {
		return e
	}
	return syscall.MoveFile(a, b)
}

func switchFiles(old, next asset, start func() error) error {
	if e := next.check(next.path); e != nil {
		return e
	}
	if e := old.check(old.path); e != nil {
		return e
	}
	parked := next.path + ".old"
	if e := move(old.path, parked); e != nil {
		return e
	}
	restore := func(reason error) error {
		if e := move(parked, old.path); e != nil {
			return errors.Join(reason, fmt.Errorf("cannot restore %s: %w", parked, e))
		}
		return errors.Join(reason, old.check(old.path))
	}
	if e := old.check(parked); e != nil {
		return restore(e)
	}
	if e := move(next.path, old.path); e != nil {
		return restore(e)
	}
	rollback := func(reason error) error {
		if err := rollbackReady(old, next, parked); err != nil {
			return errors.Join(reason, err)
		}
		if err := move(old.path, next.path); err != nil {
			return errors.Join(reason, fmt.Errorf("cannot restore %s: %w", parked, err))
		}
		return restore(reason)
	}
	if e := next.check(old.path); e != nil {
		return rollback(e)
	}
	if e := start(); e != nil {
		return rollback(e)
	}
	old.path = parked
	if e := old.remove(); e != nil {
		fmt.Fprintln(os.Stderr, "Backup cleanup:", e)
	}
	return nil
}
