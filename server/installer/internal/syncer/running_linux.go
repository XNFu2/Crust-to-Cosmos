//go:build !windows

package syncer

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"syscall"
)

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
	lk := syscall.Flock_t{Type: syscall.F_WRLCK}
	if err := syscall.FcntlFlock(f.Fd(), syscall.F_GETLK, &lk); err != nil {
		return nil
	}
	if lk.Type != syscall.F_UNLCK {
		return fmt.Errorf("server appears to be running (%s is locked); stop the server before applying changes", filepath.Join(level, "session.lock"))
	}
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
