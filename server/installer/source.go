package main

import (
	"archive/zip"
	"bytes"
	"context"
	"errors"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/fetch"
	"ctc/installer/internal/txn"
)

// The three root files always supply the default release. A separate
// version index is consulted only for explicit version selection.
// Operators may override this default at build time or choose another trusted source.
const githubSource = "https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/server-beta"

var defaultSource = githubSource

const sourceFile = ".ctc/source.txt"

type source struct {
	channel         string // original update directory when reading a version archive
	location        string
	remote, archive bool
}

func parseSource(value string) (source, error) {
	value = strings.TrimSpace(value)
	if value == "" || strings.ContainsAny(value, "\r\n\x00") {
		return source{}, errors.New("enter a release folder, installer ZIP or HTTPS address")
	}
	if strings.Contains(value, "://") {
		u, err := url.Parse(value)
		if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.ForceQuery {
			return source{}, errors.New("use a public HTTPS directory without credentials, a query or a fragment")
		}
		return source{location: strings.TrimRight(value, "/"), remote: true}, nil
	}
	p, err := filepath.Abs(value)
	if err != nil {
		return source{}, err
	}
	info, err := os.Lstat(p)
	if err != nil {
		return source{}, err
	}
	isZip := info.Mode().IsRegular() && strings.EqualFold(filepath.Ext(p), ".zip")
	if !info.IsDir() && !isZip {
		return source{}, errors.New("choose an update directory or a Server-Installer.zip")
	}
	return source{location: p, archive: isZip}, nil
}
func existingSource(root string) (string, error) {
	path, err := txn.Safe(root, sourceFile)
	if err != nil {
		return "", err
	}
	raw, err := readFile(path, 4096)
	if os.IsNotExist(err) {
		return defaultSource, nil
	}
	if err != nil {
		return "", err
	}
	s := strings.TrimSpace(strings.TrimPrefix(string(raw), "\uFEFF"))
	if !filepath.IsAbs(s) && !strings.HasPrefix(s, "https://") {
		return "", errors.New("invalid .ctc/source.txt; specify --source explicitly")
	}
	return s, nil
}

// Check before preview, then again under the install lock before saving.
func sourceToSave(root string, s source) ([]byte, error) {
	if s.archive {
		return nil, errors.New("cannot save a version-specific ZIP as an update directory")
	}
	if s.channel != "" {
		s.location = s.channel
	}
	path, err := txn.Safe(root, sourceFile)
	if err != nil {
		return nil, err
	}
	b := []byte(s.location + "\n")
	if len(b) > 4096 {
		return nil, errors.New("update directory is too long to save")
	}
	if prior, err := readFile(path, 4096); err == nil {
		if bytes.Equal(prior, b) {
			return nil, nil
		}
		return nil, errors.New("existing .ctc/source.txt differs; edit it manually to switch the saved source")
	} else if !os.IsNotExist(err) {
		return nil, err
	}
	return b, nil
}
func saveSource(root string, s source) error {
	b, err := sourceToSave(root, s)
	if err != nil || b == nil {
		return err
	}
	return put(root, sourceFile, b)
}
func readEntry(z *zip.File, limit int64) ([]byte, error) {
	if !z.Mode().IsRegular() || z.UncompressedSize64 > uint64(limit) {
		return nil, fmt.Errorf("invalid entry: %q", z.Name)
	}
	f, err := z.Open()
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return readLimited(f, limit)
}
func (s source) read(ctx context.Context, name string, limit int64) ([]byte, error) {
	if s.remote {
		return fetch.Get(ctx, s.location+"/"+name, limit)
	}
	if !s.archive {
		return readFile(filepath.Join(s.location, name), limit)
	}
	z, err := zip.OpenReader(s.location)
	if err != nil {
		return nil, err
	}
	defer z.Close()
	var entry *zip.File
	for _, f := range z.File {
		if f.Name == name {
			if entry != nil {
				return nil, fmt.Errorf("duplicate installer asset %s", name)
			}
			entry = f
		}
	}
	if entry == nil {
		return nil, fmt.Errorf("missing %s; select the lightweight Server-Installer.zip", name)
	}
	return readEntry(entry, limit)
}
func put(root, rel string, data []byte) error {
	dest, err := txn.Safe(root, rel)
	if err != nil {
		return err
	}
	if err = os.MkdirAll(filepath.Dir(dest), 0755); err != nil {
		return err
	}
	f, err := os.OpenFile(dest, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0644)
	if err != nil {
		return err
	}
	_, err = f.Write(data)
	return errors.Join(err, f.Close())
}
func (s source) overrides(ctx context.Context, stage string, m manifest, needed map[string]bool) error {
	if len(needed) == 0 {
		return nil
	}
	data, err := s.read(ctx, overridesName, m.Overrides.Size)
	if err != nil {
		return err
	}
	if err = m.Overrides.check(data); err != nil {
		return fmt.Errorf("%s: %w; retry when the source is in sync", overridesName, err)
	}
	z, err := zip.NewReader(bytes.NewReader(data), int64(len(data)))
	if err != nil {
		return err
	}
	seen := map[string]bool{}
	for _, f := range z.File {
		if err := ctx.Err(); err != nil {
			return err
		}
		entry, ok := m.Files[f.Name]
		if !ok || seen[f.Name] || strings.HasPrefix(f.Name, "mods/") && !entry.Archive {
			return fmt.Errorf("unexpected or duplicate override %q", f.Name)
		}
		seen[f.Name] = true
		if !needed[f.Name] {
			continue
		}
		b, err := readEntry(f, entry.Size)
		if err != nil {
			return err
		}
		if err = entry.check(b); err != nil {
			return fmt.Errorf("%s: %w", f.Name, err)
		}
		if err = put(stage, f.Name, b); err != nil {
			return err
		}
		delete(needed, f.Name)
	}
	if len(needed) != 0 {
		return fmt.Errorf("overrides archive is missing %d required files", len(needed))
	}
	return nil
}
