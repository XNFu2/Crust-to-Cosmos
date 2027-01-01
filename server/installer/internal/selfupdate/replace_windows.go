//go:build windows

package selfupdate

import (
	"fmt"
	"os"
	"os/exec"
)

func replaceBinary(exe, staged, expectedVersion string) error {
	// Windows requires .exe extension to launch a PE binary cleanly during verification.
	probePath := staged
	if len(staged) < 4 || staged[len(staged)-4:] != ".exe" {
		probePath = staged + ".exe"
		_ = os.Remove(probePath)
		if err := os.Rename(staged, probePath); err != nil {
			return err
		}
		defer os.Remove(probePath)
	}
	if err := verifyBinaryVersion(probePath, expectedVersion); err != nil {
		return err
	}

	oldPath := exe + ".old"
	_ = os.Remove(oldPath)
	// Windows allows renaming a running executable out of the way.
	if err := os.Rename(exe, oldPath); err != nil {
		return fmt.Errorf("cannot move current executable aside: %w", err)
	}
	if err := os.Rename(probePath, exe); err != nil {
		_ = os.Rename(oldPath, exe)
		return fmt.Errorf("cannot place new executable: %w", err)
	}

	cmd := exec.Command(exe)
	cmd.Stdin = os.Stdin
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	if err := cmd.Start(); err != nil {
		_ = os.Rename(exe, probePath)
		_ = os.Rename(oldPath, exe)
		return fmt.Errorf("failed to start updated installer: %w", err)
	}
	_ = cmd.Process.Release()
	return nil
}
