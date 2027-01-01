//go:build !windows

package selfupdate

import (
	"fmt"
	"io"
	"os"
	"syscall"
)

func replaceBinary(exe, staged, expectedVersion string) error {
	if err := os.Chmod(staged, 0755); err != nil {
		return err
	}
	if err := verifyBinaryVersion(staged, expectedVersion); err != nil {
		return err
	}
	// Best-effort backup alongside the executable.
	_ = copyBestEffort(exe, exe+".previous")
	if err := os.Rename(staged, exe); err != nil {
		return fmt.Errorf("cannot replace executable: %w", err)
	}
	return syscall.Exec(exe, []string{exe}, os.Environ())
}

func copyBestEffort(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.OpenFile(dst, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0755)
	if err != nil {
		return err
	}
	_, err = io.Copy(out, in)
	if closeErr := out.Close(); err == nil {
		err = closeErr
	}
	return err
}
