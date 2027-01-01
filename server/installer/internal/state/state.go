// Package state manages the v2 .ctc/ directory layout, state.json, keep.txt, and installer lock.
package state

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/manifest"
)

const (
	Dir           = ".ctc"
	StateFile     = ".ctc/state.json"
	KeepFile      = ".ctc/keep.txt"
	CacheDir      = ".ctc/cache"
	ImportsDir    = ".ctc/imports"
	BackupsDir    = ".ctc/backups"
	LogsDir       = ".ctc/logs"
	LockFile      = ".ctc/installer.lock"
	SchemaVersion = 2
)

type State struct {
	SchemaVersion int            `json:"schema_version"`
	Source        string         `json:"source,omitempty"`
	PendingBackup string         `json:"pending_backup,omitempty"`
	Installed     *InstalledPack `json:"installed,omitempty"`
}

type InstalledPack struct {
	Pack      string                   `json:"pack"`
	Version   string                   `json:"version"`
	Minecraft string                   `json:"minecraft"`
	NeoForge  string                   `json:"neoforge"`
	Files     map[string]InstalledFile `json:"files"`
}

type InstalledFile struct {
	Size   int64  `json:"size"`
	SHA256 string `json:"sha256"`
	SHA1   string `json:"sha1,omitempty"`
}

func FromManifest(m manifest.Manifest) *InstalledPack {
	files := make(map[string]InstalledFile, len(m.Files))
	for name, spec := range m.Files {
		files[name] = InstalledFile{
			Size:   spec.Size,
			SHA256: spec.SHA256,
			SHA1:   spec.SHA1,
		}
	}
	return &InstalledPack{
		Pack:      m.Pack,
		Version:   m.Version,
		Minecraft: m.Minecraft,
		NeoForge:  m.NeoForge,
		Files:     files,
	}
}

func Load(root string) (State, bool, error) {
	path := filepath.Join(root, filepath.FromSlash(StateFile))
	raw, err := os.ReadFile(path)
	if os.IsNotExist(err) {
		return State{}, false, nil
	}
	if err != nil {
		return State{}, false, err
	}
	var st State
	if err := json.Unmarshal(raw, &st); err != nil {
		return State{}, false, fmt.Errorf("invalid %s: %w", StateFile, err)
	}
	if st.SchemaVersion != SchemaVersion {
		return State{}, false, fmt.Errorf("unsupported %s schema version %d (expected %d)", StateFile, st.SchemaVersion, SchemaVersion)
	}
	if st.Installed != nil && st.Installed.Files == nil {
		st.Installed.Files = map[string]InstalledFile{}
	}
	return st, true, nil
}

func Save(root string, st State) error {
	st.SchemaVersion = SchemaVersion
	ctcDir := filepath.Join(root, Dir)
	if err := os.MkdirAll(ctcDir, 0755); err != nil {
		return err
	}
	data, err := json.MarshalIndent(st, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')
	dest := filepath.Join(root, filepath.FromSlash(StateFile))
	return WriteAtomic(dest, data, 0644)
}

func WriteAtomic(dest string, data []byte, perm os.FileMode) error {
	dir := filepath.Dir(dest)
	if err := os.MkdirAll(dir, 0755); err != nil {
		return err
	}
	f, err := os.CreateTemp(dir, ".ctc-tmp-*")
	if err != nil {
		return err
	}
	tmp := f.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmp)
		}
	}()
	if _, err := f.Write(data); err != nil {
		_ = f.Close()
		return err
	}
	if err := f.Chmod(perm); err != nil {
		_ = f.Close()
		return err
	}
	if err := f.Sync(); err != nil {
		_ = f.Close()
		return err
	}
	if err := f.Close(); err != nil {
		return err
	}
	if err := os.Rename(tmp, dest); err != nil {
		return err
	}
	cleanup = false
	return nil
}

// ReadKeepList loads user-defined config/ and kubejs/ paths or directory prefixes (ending with /)
// that should not be overwritten during updates.
func ReadKeepList(root string) ([]string, []string, error) {
	path := filepath.Join(root, filepath.FromSlash(KeepFile))
	raw, err := os.ReadFile(path)
	if os.IsNotExist(err) {
		return nil, nil, nil
	}
	if err != nil {
		return nil, nil, err
	}
	var rules []string
	var warnings []string
	for _, rawLine := range strings.Split(string(raw), "\n") {
		line := strings.TrimSpace(strings.TrimPrefix(rawLine, "\uFEFF"))
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		line = strings.TrimPrefix(strings.ReplaceAll(line, "\\", "/"), "./")
		if strings.HasSuffix(line, "/") {
			probe := line + "placeholder.txt"
			if !manifest.ValidatePath(probe) || strings.HasPrefix(line, "mods/") {
				warnings = append(warnings, fmt.Sprintf("Ignoring %s entry %q (only config/ and kubejs/ paths are supported)", KeepFile, line))
				continue
			}
			rules = append(rules, line)
			continue
		}
		if !manifest.ValidatePath(line) || strings.HasPrefix(line, "mods/") {
			warnings = append(warnings, fmt.Sprintf("Ignoring %s entry %q (only config/ and kubejs/ paths are supported)", KeepFile, line))
			continue
		}
		rules = append(rules, line)
	}
	return rules, warnings, nil
}

func MatchesKeep(rel string, rules []string) bool {
	relLower := strings.ToLower(rel)
	for _, rule := range rules {
		r := strings.ToLower(rule)
		if strings.HasSuffix(r, "/") {
			if strings.HasPrefix(relLower, r) {
				return true
			}
		} else if relLower == r {
			return true
		}
	}
	return false
}

type Lock struct {
	file *os.File
}

func AcquireLock(root string) (*Lock, error) {
	path := filepath.Join(root, filepath.FromSlash(LockFile))
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
		return nil, err
	}
	f, err := acquireOSLock(path)
	if err != nil {
		return nil, fmt.Errorf("another installer instance may be using this folder: %w", err)
	}
	return &Lock{file: f}, nil
}

func (l *Lock) Close() error {
	if l == nil || l.file == nil {
		return nil
	}
	err := l.file.Close()
	l.file = nil
	return err
}

func HashFile(path string) (string, error) {
	data, err := os.ReadFile(path)
	if os.IsNotExist(err) {
		return "", nil
	}
	if err != nil {
		return "", err
	}
	return manifest.SHA256Hex(data), nil
}

func EnsureDir(root, rel string) (string, error) {
	p := filepath.Join(root, filepath.FromSlash(rel))
	if err := os.MkdirAll(p, 0755); err != nil {
		return "", err
	}
	return p, nil
}

var ErrLocked = errors.New("installer lock busy")
