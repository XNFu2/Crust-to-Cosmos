// Package txn commits managed server files on local NTFS/Linux filesystems.
// Callers must stop the game server and exclude other writers during updates.
package txn

import (
	"crypto/sha256"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
)

var reserved = regexp.MustCompile("(?i)^(con|nul|aux|prn|conin\\$|conout\\$|com[0-9¹²³]|lpt[0-9¹²³]) *(\\.|$)")

func Safe(root, name string) (string, error) {
	if !fs.ValidPath(name) || name == "." || !filepath.IsLocal(name) || strings.ContainsAny(name, "<>:\"\\|?*") {
		return "", fmt.Errorf("unsafe path %q", name)
	}
	for _, c := range name {
		if c < 32 {
			return "", fmt.Errorf("invalid control character in %q", name)
		}
	}
	p, e := filepath.Abs(root)
	if e != nil {
		return "", e
	}
	i, e := os.Lstat(p)
	if e != nil && !os.IsNotExist(e) {
		return "", e
	}
	if i != nil && (linked(i) || !i.IsDir()) {
		return "", fmt.Errorf("unsafe root %s", p)
	}
	parts := strings.Split(name, "/")
	for j, s := range parts {
		if strings.TrimRight(s, " .") != s || reserved.MatchString(s) {
			return "", fmt.Errorf("invalid component %q", s)
		}
		p = filepath.Join(p, s)
		i, e = os.Lstat(p)
		if os.IsNotExist(e) {
			continue
		}
		if e != nil {
			return "", e
		}
		if linked(i) || (!i.IsDir() && (j < len(parts)-1 || !i.Mode().IsRegular())) {
			return "", fmt.Errorf("unsafe file or link %s", p)
		}
	}
	return p, nil
}

func Hash(p string) (string, error) {
	i, e := os.Lstat(p)
	if os.IsNotExist(e) {
		return "", nil
	}
	if e != nil {
		return "", e
	}
	if linked(i) || !i.Mode().IsRegular() {
		return "", fmt.Errorf("expected regular file %s", p)
	}
	f, e := os.Open(p)
	if e != nil {
		return "", e
	}
	defer f.Close()
	actual, e := f.Stat()
	if e != nil {
		return "", e
	}
	if !os.SameFile(i, actual) {
		return "", fmt.Errorf("file changed: %s", p)
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return "", e
	}
	return fmt.Sprintf("%x", h.Sum(nil)), nil
}

const updating = ".ctc/updating"
const owner = updating + "/go-installer-v1"
const pending = updating + "/pending.json"

type Lock struct {
	mu   sync.Mutex
	root string
	file *os.File
}

func Pending(root string) (bool, error) {
	p, e := Safe(root, pending)
	if e != nil {
		return false, e
	}
	_, e = os.Lstat(p)
	if os.IsNotExist(e) {
		return false, nil
	}
	return e == nil, e
}

func Acquire(root string) (*Lock, error) {
	root, e := filepath.Abs(root)
	if e != nil {
		return nil, e
	}
	p, e := Safe(root, ".ctc/installer.lock")
	if e != nil {
		return nil, e
	}
	dir := filepath.Dir(p)
	if e = os.Mkdir(dir, 0700); e != nil && !os.IsExist(e) {
		return nil, e
	}
	f, e := guard(p)
	if e != nil {
		return nil, fmt.Errorf("installer lock unavailable: %w", e)
	}
	l := &Lock{root: root, file: f}
	if e = l.claim(dir); e != nil {
		f.Close()
		return nil, e
	}
	return l, nil
}

// Publish a populated directory in one rename. Never adopt an empty Python lock.
func (l *Lock) claim(dir string) error {
	marker, e := Safe(l.root, owner)
	if e != nil {
		return e
	}
	dest := filepath.Dir(marker)
	if _, e = os.Lstat(dest); os.IsNotExist(e) {
		tmp, e := os.MkdirTemp(dir, "claim-")
		if e != nil {
			return e
		}
		defer os.RemoveAll(tmp)
		if e = os.Mkdir(filepath.Join(tmp, filepath.Base(marker)), 0700); e != nil {
			return e
		}
		return os.Rename(tmp, dest)
	}
	i, e := os.Lstat(marker)
	if e != nil || !i.IsDir() {
		return fmt.Errorf("unknown update lock at %s; check for a running or interrupted Python update", dest)
	}
	return nil
}

func (l *Lock) Close() error {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.file == nil {
		return nil
	}
	e := l.release()
	e = errors.Join(e, l.file.Close())
	l.file = nil
	return e
}

func (l *Lock) release() error {
	if active, e := Pending(l.root); active || e != nil {
		return e
	}
	marker, e := Safe(l.root, owner)
	if e != nil {
		return e
	}
	dir := filepath.Dir(marker)
	tmp, e := os.MkdirTemp(filepath.Dir(dir), "release-")
	if e != nil {
		return e
	}
	defer os.Remove(tmp)
	dest := filepath.Join(tmp, "lock")
	if e = os.Rename(dir, dest); e != nil {
		return e
	}
	if e = os.Remove(filepath.Join(dest, filepath.Base(marker))); e != nil {
		return e
	}
	return os.Remove(dest)
}
