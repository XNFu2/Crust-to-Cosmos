package selfupdate

import (
	"context"
	"crypto/ed25519"
	"errors"
	"fmt"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"time"

	"ctc/installer/internal/netx"
)

func joinSourceURL(base, name string) (string, error) {
	u, err := url.Parse(base)
	if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil {
		return "", errors.New("invalid installer update source URL")
	}
	return u.JoinPath(name).String(), nil
}

func CheckChannel(ctx context.Context, base, keyHex, current string, ch Channel) (Manifest, error) {
	cur, err := parseVersion(current)
	if err != nil {
		return Manifest{}, err
	}
	if !isHex64(keyHex) {
		return Manifest{}, errors.New("invalid release public key")
	}
	manifestURL, err := joinSourceURL(base, "latest.json")
	if err != nil {
		return Manifest{}, err
	}
	sigURL, err := joinSourceURL(base, "latest.json.sig")
	if err != nil {
		return Manifest{}, err
	}
	raw, err := netx.Get(ctx, manifestURL, maxManifest)
	if err != nil {
		return Manifest{}, err
	}
	sig, err := netx.Get(ctx, sigURL, ed25519.SignatureSize)
	if err != nil {
		return Manifest{}, err
	}
	m, err := VerifyChannel(raw, sig, keyHex, ch)
	if err != nil {
		return Manifest{}, err
	}
	next, _ := parseVersion(m.Version)
	if slices.Compare(next[:], cur[:]) < 0 {
		return Manifest{}, errors.New("installer downgrade rejected")
	}
	return m, nil
}

func DownloadChannel(ctx context.Context, base string, m Manifest, dir string, ch Channel) (string, error) {
	if err := m.validateFor(ch); err != nil {
		return "", err
	}
	name := ch.Filename()
	if name == "" {
		return "", errors.New("unsupported installer platform")
	}
	asset := m.Files[name]
	dlURL, err := joinSourceURL(base, name)
	if err != nil {
		return "", err
	}
	dest := filepath.Join(dir, ".ctc-update.tmp")
	_ = os.Remove(dest)
	if err := netx.DownloadToFile(ctx, dlURL, dest, asset.Size, asset.SHA256); err != nil {
		_ = os.Remove(dest)
		return "", err
	}
	return dest, nil
}

func verifyBinaryVersion(path, expectedVersion string) error {
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	out, err := exec.CommandContext(ctx, path, "--version").Output()
	if err != nil {
		return fmt.Errorf("failed to run downloaded installer --version: %w", err)
	}
	want := "CTC Server Installer " + expectedVersion + " " + runtime.GOOS + " " + runtime.GOARCH
	got := strings.TrimSpace(string(out))
	if got != want {
		return fmt.Errorf("unexpected --version output (got %q, want %q)", got, want)
	}
	return nil
}

// InstallAndRestart verifies staged, replaces the current executable, and restarts it.
// On Linux, success calls syscall.Exec and does not return.
// On Windows, success starts the new executable and returns nil so the caller exits immediately.
func InstallAndRestart(staged, expectedVersion string) error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	if err := replaceBinary(exe, staged, expectedVersion); err != nil {
		_ = os.Remove(staged)
		return err
	}
	return nil
}

// CleanupStaleBackup removes leftover .old executable created by a previous Windows self-update.
func CleanupStaleBackup() {
	exe, err := os.Executable()
	if err != nil {
		return
	}
	_ = os.Remove(exe + ".old")
}
