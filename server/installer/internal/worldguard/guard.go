// Package worldguard checks Minecraft's world locks on local filesystems.
package worldguard

import (
	"bytes"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"unicode/utf8"

	"ctc/installer/internal/txn"
)

// SingleLink rejects aliases before moving or deleting a verified local file.
func SingleLink(f *os.File) error { return singleLink(f) }

// Stopped takes a snapshot only. Callers must prevent concurrent startup
// and filesystem changes throughout maintenance.
func Stopped(root string) error {
	name, err := levelName(root)
	if err != nil {
		return fmt.Errorf("cannot determine server world: %w", err)
	}
	primary, err := txn.Safe(root, name+"/session.lock")
	if err != nil {
		return err
	}
	info, err := os.Lstat(primary)
	if err != nil {
		return fmt.Errorf("cannot verify server shutdown: missing configured world lock: %w", err)
	}
	if err = check(primary, info); err != nil {
		return fmt.Errorf("stop the server before cleanup; cannot verify %q: %w", primary, err)
	}
	// A launch argument can select a nested world while an old world is idle.
	// Never follow linked directories. Refuse uncertain or unreadable trees.
	return filepath.WalkDir(root, func(path string, entry os.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if path == root {
			return nil
		}
		if entry.Type()&os.ModeSymlink != 0 {
			return fmt.Errorf("cannot check a linked server path: %s", path)
		}
		if !entry.IsDir() && !strings.EqualFold(entry.Name(), "session.lock") {
			return nil
		}
		rel, e := filepath.Rel(root, path)
		if e != nil {
			return e
		}
		safe, e := txn.Safe(root, filepath.ToSlash(rel))
		if e != nil {
			return e
		}
		if entry.IsDir() || safe == primary {
			return nil
		}
		i, e := os.Lstat(safe)
		if e != nil {
			return e
		}
		if e = check(safe, i); e != nil {
			return fmt.Errorf("stop the server before cleanup; cannot verify %q: %w", safe, e)
		}
		return nil
	})
}

func check(path string, info os.FileInfo) error {
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close()
	actual, err := f.Stat()
	if err != nil {
		return err
	}
	if !actual.Mode().IsRegular() || !os.SameFile(info, actual) || actual.Size() != 3 {
		return errors.New("invalid or replaced world lock")
	}
	if err = singleLink(f); err != nil {
		return err
	}
	if err = probe(f); err != nil {
		return err
	}
	var b [3]byte
	if _, err = f.ReadAt(b[:], 0); err != nil {
		return err
	}
	if string(b[:]) != "☃" {
		return errors.New("invalid Minecraft lock marker")
	}
	return nil
}

// Accept Java properties separators and comments. Reject ambiguous keys,
// continued lines and escaped paths instead of guessing the world location.
func levelName(root string) (string, error) {
	path, err := txn.Safe(root, "server.properties")
	if err != nil {
		return "", err
	}
	f, err := os.Open(path)
	if errors.Is(err, os.ErrNotExist) {
		return "world", nil
	}
	if err != nil {
		return "", err
	}
	defer f.Close()
	if err = singleLink(f); err != nil {
		return "", err
	}
	data, err := io.ReadAll(f)
	if err != nil {
		return "", err
	}
	if !utf8.Valid(data) || bytes.HasPrefix(data, []byte("\ufeff")) {
		return "", errors.New("unsupported server.properties encoding")
	}
	const space = " \t\f"
	name := "world"
	for _, line := range strings.Split(strings.ReplaceAll(string(data), "\r", "\n"), "\n") {
		line = strings.TrimLeft(line, space)
		if line == "" || line[0] == '!' || line[0] == '#' {
			continue
		}
		if (len(line)-len(strings.TrimRight(line, "\\")))%2 != 0 {
			return "", errors.New("continued property lines are unsupported")
		}
		i := strings.IndexAny(line, space+"=:")
		if i < 0 {
			i = len(line)
		}
		if strings.Contains(line[:i], "\\") {
			return "", errors.New("escaped property keys are unsupported")
		}
		if line[:i] != "level-name" {
			continue
		}
		value := strings.TrimLeft(line[i:], space)
		if len(value) > 0 && (value[0] == '=' || value[0] == ':') {
			value = strings.TrimLeft(value[1:], space)
		}
		if _, err = txn.Safe(root, value+"/session.lock"); err != nil {
			return "", err
		}
		name = value
	}
	return name, nil
}
