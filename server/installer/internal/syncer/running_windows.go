//go:build windows

package syncer

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

var (
	k32          = syscall.NewLazyDLL("kernel32.dll")
	procLockEx   = k32.NewProc("LockFileEx")
	procUnlockEx = k32.NewProc("UnlockFileEx")
)

const lockExclusiveNow = 0x2 | 0x1 // LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY

// CheckServerNotRunning performs a lightweight lock check on the configured world's session.lock.
// If server.properties or session.lock does not exist, it returns nil.
func CheckServerNotRunning(root string) error {
	level := readLevelName(root)
	lockPath := filepath.Join(root, level, "session.lock")
	f, err := os.OpenFile(lockPath, os.O_RDWR, 0)
	if err != nil {
		return nil
	}
	defer f.Close()
	var ov syscall.Overlapped
	ok, _, _ := procLockEx.Call(f.Fd(), lockExclusiveNow, 0, 0xffffffff, 0x7fffffff, uintptr(unsafe.Pointer(&ov)))
	if ok == 0 {
		return fmt.Errorf("server appears to be running (%s is locked); stop the server before applying changes", filepath.Join(level, "session.lock"))
	}
	_, _, _ = procUnlockEx.Call(f.Fd(), 0, 0xffffffff, 0x7fffffff, uintptr(unsafe.Pointer(&ov)))
	return nil
}

func readLevelName(root string) string {
	data, err := os.ReadFile(filepath.Join(root, "server.properties"))
	if err != nil {
		return "world"
	}
	name := "world"
	for _, line := range strings.Split(strings.ReplaceAll(string(data), "\r\n", "\n"), "\n") {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "#") || strings.HasPrefix(line, "!") {
			continue
		}
		k, v, ok := strings.Cut(line, "=")
		if !ok {
			continue
		}
		if strings.TrimSpace(k) == "level-name" && strings.TrimSpace(v) != "" {
			name = strings.TrimSpace(v)
		}
	}
	return name
}
