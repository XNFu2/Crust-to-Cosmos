// Package migrate provides the isolated one-shot migration from v1 .ctc/ layouts to v2.
// No other package reads or understands v1 .ctc/ files.
package migrate

import (
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

const (
	v1Manifest      = "server-manifest.json"
	v1Source        = "source.txt"
	v1Downloads     = "downloads"
	v1Updating      = "updating"
	v1Pending       = "updating/pending.json"
	v1LoaderMarker  = "neoforge-installing.json"
	v1LegacyZipDir  = "legacy-zip-cache"
	v1MetaArchive   = "v1-meta"
	v1BackupPrefix  = "backup-"
	v1StagePrefix   = "stage-"
	v1GoLockSubdir  = "go-installer-v1"
)

type Result struct {
	Migrated    bool
	FromVersion string
	Notes       []string
}

func Needed(root string) bool {
	if _, err := os.Stat(filepath.Join(root, filepath.FromSlash(state.StateFile))); err == nil {
		return false
	}
	_, err := os.Stat(filepath.Join(root, state.Dir, v1Manifest))
	return err == nil
}

func HasInterruptedV1(root string) bool {
	_, err := os.Stat(filepath.Join(root, state.Dir, filepath.FromSlash(v1Pending)))
	return err == nil
}

// PreviewV1 reads a v1 .ctc/ directory without modifying any files on disk.
func PreviewV1(root string) (state.State, bool, error) {
	if !Needed(root) {
		return state.State{}, false, nil
	}
	if HasInterruptedV1(root) {
		return state.State{}, false, errors.New("interrupted v1 update found (.ctc/updating/pending.json); inspect backups before migrating")
	}
	st, err := buildState(root)
	if err != nil {
		return state.State{}, false, err
	}
	return st, true, nil
}

func buildState(root string) (state.State, error) {
	ctcDir := filepath.Join(root, state.Dir)
	raw, err := os.ReadFile(filepath.Join(ctcDir, v1Manifest))
	if err != nil {
		return state.State{}, fmt.Errorf("cannot read v1 %s: %w", v1Manifest, err)
	}
	m, err := manifest.ParseManifest(raw)
	if err != nil {
		return state.State{}, fmt.Errorf("invalid v1 %s: %w", v1Manifest, err)
	}
	st := state.State{
		SchemaVersion: state.SchemaVersion,
		Installed:     state.FromManifest(m),
	}
	if srcRaw, err := os.ReadFile(filepath.Join(ctcDir, v1Source)); err == nil {
		s := strings.TrimSpace(strings.TrimPrefix(string(srcRaw), "\uFEFF"))
		if s != "" {
			st.Source = s
		}
	}
	return st, nil
}

// MigrateIfNeeded converts a v1 .ctc/ directory to v2 in place.
func MigrateIfNeeded(root string) (Result, error) {
	if !Needed(root) {
		return Result{}, nil
	}
	if HasInterruptedV1(root) {
		return Result{}, errors.New("interrupted v1 update found (.ctc/updating/pending.json); inspect backups before migrating")
	}
	st, err := buildState(root)
	if err != nil {
		return Result{}, err
	}
	var res Result
	res.Migrated = true
	if st.Installed != nil {
		res.FromVersion = st.Installed.Version
	}

	ctcDir := filepath.Join(root, state.Dir)
	backupsDir := filepath.Join(root, filepath.FromSlash(state.BackupsDir))
	cacheDir := filepath.Join(root, filepath.FromSlash(state.CacheDir))

	if err := state.Save(root, st); err != nil {
		return Result{}, fmt.Errorf("write v2 state.json: %w", err)
	}

	// Move downloads/ -> cache/
	oldDownloads := filepath.Join(ctcDir, v1Downloads)
	if entries, err := os.ReadDir(oldDownloads); err == nil {
		if err := os.MkdirAll(cacheDir, 0755); err != nil {
			return Result{}, err
		}
		moved := 0
		for _, e := range entries {
			src := filepath.Join(oldDownloads, e.Name())
			dst := filepath.Join(cacheDir, e.Name())
			if err := movePath(src, dst); err != nil {
				res.Notes = append(res.Notes, fmt.Sprintf("Could not move %s to cache: %v", e.Name(), err))
				continue
			}
			moved++
		}
		_ = os.Remove(oldDownloads)
		if moved > 0 {
			res.Notes = append(res.Notes, fmt.Sprintf("Moved %d cached download(s) to .ctc/cache/", moved))
		}
	}

	// Move backup-* -> backups/v1-backup-*
	entries, err := os.ReadDir(ctcDir)
	if err == nil {
		backupCount := 0
		for _, e := range entries {
			name := e.Name()
			full := filepath.Join(ctcDir, name)
			switch {
			case e.IsDir() && strings.HasPrefix(name, v1BackupPrefix):
				if err := os.MkdirAll(backupsDir, 0755); err == nil {
					dst := filepath.Join(backupsDir, "v1-"+name)
					if err := movePath(full, dst); err == nil {
						backupCount++
					}
				}
			case e.IsDir() && strings.HasPrefix(name, v1StagePrefix):
				_ = os.RemoveAll(full)
			case e.IsDir() && name == v1LegacyZipDir:
				if err := os.MkdirAll(backupsDir, 0755); err == nil {
					dst := filepath.Join(backupsDir, v1LegacyZipDir)
					if err := movePath(full, dst); err == nil {
						res.Notes = append(res.Notes, "Moved .ctc/legacy-zip-cache/ to .ctc/backups/legacy-zip-cache/")
					}
				}
			}
		}
		if backupCount > 0 {
			res.Notes = append(res.Notes, fmt.Sprintf("Moved %d v1 backup folder(s) into .ctc/backups/", backupCount))
		}
	}

	// Archive v1 metadata files into .ctc/backups/v1-meta/
	metaDir := filepath.Join(backupsDir, v1MetaArchive)
	for _, name := range []string{v1Manifest, v1Source} {
		src := filepath.Join(ctcDir, name)
		if _, err := os.Stat(src); err == nil {
			if err := os.MkdirAll(metaDir, 0755); err != nil {
				return Result{}, err
			}
			if err := movePath(src, filepath.Join(metaDir, name)); err != nil {
				return Result{}, fmt.Errorf("archive v1 %s: %w", name, err)
			}
		}
	}

	// Clean obsolete v1 marker and empty updating directory.
	_ = os.Remove(filepath.Join(ctcDir, v1LoaderMarker))
	updatingDir := filepath.Join(ctcDir, v1Updating)
	if entries, err := os.ReadDir(updatingDir); err == nil {
		onlyLock := true
		for _, e := range entries {
			if e.Name() != v1GoLockSubdir {
				onlyLock = false
				break
			}
		}
		if onlyLock {
			_ = os.RemoveAll(updatingDir)
		}
	}

	return res, nil
}

func movePath(src, dst string) error {
	if _, err := os.Stat(dst); err == nil {
		return fmt.Errorf("destination already exists: %s", dst)
	}
	if err := os.Rename(src, dst); err == nil {
		return nil
	}
	// Cross-device fallback: copy then remove.
	if err := copyEntry(src, dst); err != nil {
		return err
	}
	return os.RemoveAll(src)
}

func copyEntry(src, dst string) error {
	info, err := os.Stat(src)
	if err != nil {
		return err
	}
	if info.IsDir() {
		if err := os.MkdirAll(dst, info.Mode().Perm()); err != nil {
			return err
		}
		entries, err := os.ReadDir(src)
		if err != nil {
			return err
		}
		for _, e := range entries {
			if err := copyEntry(filepath.Join(src, e.Name()), filepath.Join(dst, e.Name())); err != nil {
				return err
			}
		}
		return nil
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
		return err
	}
	out, err := os.OpenFile(dst, os.O_CREATE|os.O_EXCL|os.O_WRONLY, info.Mode().Perm())
	if err != nil {
		return err
	}
	_, err = io.Copy(out, in)
	if closeErr := out.Close(); err == nil {
		err = closeErr
	}
	return err
}
