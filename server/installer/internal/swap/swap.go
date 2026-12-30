// Package swap installs an already authenticated release next to the running installer.
package swap

import (
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

type asset struct {
	path string
	info os.FileInfo
	hash string
}

func regular(path string) (os.FileInfo, error) {
	i, e := os.Lstat(path)
	if e != nil {
		return nil, e
	}
	if !i.Mode().IsRegular() || unsafeFile(i) {
		return nil, fmt.Errorf("unsafe installer file: %s", path)
	}
	return i, nil
}

func inspect(path string) (asset, error) {
	i, e := regular(path)
	if e != nil {
		return asset{}, e
	}
	f, e := os.Open(path)
	if e != nil {
		return asset{}, e
	}
	defer f.Close()
	j, e := f.Stat()
	if e != nil || !os.SameFile(i, j) {
		return asset{}, fmt.Errorf("installer file changed: %s", path)
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return asset{}, e
	}
	return asset{path, i, fmt.Sprintf("%x", h.Sum(nil))}, nil
}

func (a asset) check(path string) error {
	b, e := inspect(path)
	if e != nil {
		return e
	}
	if !os.SameFile(a.info, b.info) || a.hash != b.hash {
		return fmt.Errorf("installer file changed: %s", path)
	}
	return nil
}

// A failed new image can have the wrong hash. Move it aside only when
// its file identity still matches, and only restore an intact old image.
func rollbackReady(old, next asset, backup string) error {
	if err := old.check(backup); err != nil {
		return fmt.Errorf("cannot verify backup %s: %w", backup, err)
	}
	cur, err := regular(old.path)
	if err != nil || !os.SameFile(cur, next.info) {
		return fmt.Errorf("cannot safely roll back an unknown target, backup at %s", backup)
	}
	return nil
}

func (a asset) remove() error {
	if e := a.check(a.path); e != nil {
		return e
	}
	return os.Remove(a.path)
}

// Use a fresh private inode, never chmod the supplied path or its hard links.
func (a asset) copyTo(path string) (asset, error) {
	f, e := os.Open(a.path)
	if e != nil {
		return asset{}, e
	}
	defer f.Close()
	dst, e := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		return asset{}, e
	}
	i, e := dst.Stat()
	h := sha256.New()
	if e == nil {
		_, e = io.Copy(io.MultiWriter(dst, h), f)
	}
	if e == nil && fmt.Sprintf("%x", h.Sum(nil)) != a.hash {
		e = errors.New("installer hash changed while copying")
	}
	if e == nil && runtime.GOOS == "linux" {
		e = dst.Chmod(0700)
	}
	if e == nil {
		e = dst.Sync()
	}
	e = errors.Join(e, dst.Close())
	b := asset{path, i, a.hash}
	if e == nil {
		e = b.check(path)
	}
	if e != nil {
		if cur, err := regular(path); err == nil && i != nil && os.SameFile(cur, i) {
			_ = os.Remove(path)
		}
		return asset{}, e
	}
	return b, nil
}

// Pin the image across verification and launch. Windows denies writes and
// deletion while open. Linux executes the checked inode via /proc/self/fd.
func (a asset) pin() (*os.File, string, error) {
	f, path, e := openImage(a.path)
	if e != nil {
		return nil, "", e
	}
	i, e := f.Stat()
	if e == nil && (!os.SameFile(a.info, i) || unsafeFile(i)) {
		e = errors.New("installer identity changed")
	}
	h := sha256.New()
	if e == nil {
		_, e = io.Copy(h, f)
	}
	if e == nil && fmt.Sprintf("%x", h.Sum(nil)) != a.hash {
		e = errors.New("installer image changed")
	}
	if e != nil {
		f.Close()
		return nil, "", e
	}
	return f, path, nil
}

func (a asset) probe(version string) error {
	image, path, err := a.pin()
	if err != nil {
		return err
	}
	defer image.Close()
	if err := a.check(a.path); err != nil {
		return err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	out, e := exec.CommandContext(ctx, path, "--version").Output()
	if e != nil {
		return fmt.Errorf("installer --version: %w", e)
	}
	want := "CTC Server Installer " + version + " " + runtime.GOOS + " " + runtime.GOARCH
	if strings.TrimSuffix(strings.TrimSuffix(string(out), "\n"), "\r") != want {
		return errors.New("unexpected installer --version output")
	}
	return a.check(a.path)
}

// Discard removes only a matching download after cancellation or a failed handoff.
func Discard(staged, digest string) error {
	if !strings.HasPrefix(filepath.Base(staged), ".ctc-update-") {
		return errors.New("unexpected temporary installer name")
	}
	a, err := inspect(staged)
	if errors.Is(err, os.ErrNotExist) {
		return nil
	}
	if err != nil {
		return err
	}
	if a.hash != digest {
		return errors.New("temporary installer changed, leaving it in place")
	}
	return a.remove()
}

// Install takes ownership of staged on success. Windows callers must then exit
// promptly. On Linux success replaces the process image and never returns.
func Install(staged, sha256Hex, version string) error {
	self, e := os.Executable()
	if e != nil {
		return e
	}
	staged, e = filepath.Abs(staged)
	if e != nil {
		return e
	}
	if filepath.Dir(staged) != filepath.Dir(self) || !strings.HasPrefix(filepath.Base(staged), ".ctc-update-") {
		return errors.New("unexpected update location")
	}
	old, e := inspect(self)
	if e != nil {
		return e
	}
	src, e := inspect(staged)
	if e != nil {
		return e
	}
	if !strings.EqualFold(src.hash, sha256Hex) || os.SameFile(old.info, src.info) {
		return errors.New("invalid staged installer or SHA-256")
	}
	return install(old, src, version)
}
