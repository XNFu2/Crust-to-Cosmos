// Package syncer plans, backs up, applies, and rolls back server pack updates.
package syncer

import (
	"archive/zip"
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"net/url"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/netx"
)

// DefaultSource is the public CTC beta update feed (overridable at build time via -ldflags).
const DefaultGitHubSource = "https://raw.githubusercontent.com/XNFu2/Crust-to-Cosmos/server-beta"

var DefaultSource = DefaultGitHubSource

// Source represents either an HTTPS feed directory or a local feed directory.
type Source struct {
	Location string
	Remote   bool
	Base     string // parent channel URL/dir when pinned to versions/<ver>
}

func ParseSource(raw string) (Source, error) {
	v := strings.TrimSpace(raw)
	if v == "" || strings.ContainsAny(v, "\r\n\x00") {
		return Source{}, errors.New("enter a feed directory path or HTTPS URL")
	}
	if strings.Contains(v, "://") {
		u, err := url.Parse(v)
		if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" {
			return Source{}, errors.New("use a public HTTPS feed directory without credentials, query, or fragment")
		}
		return Source{Location: strings.TrimRight(v, "/"), Remote: true}, nil
	}
	abs, err := filepath.Abs(v)
	if err != nil {
		return Source{}, err
	}
	info, err := os.Stat(abs)
	if err != nil {
		return Source{}, err
	}
	if !info.IsDir() {
		return Source{}, errors.New("local source must be a feed directory containing server-manifest.json")
	}
	return Source{Location: abs}, nil
}

func (s Source) ChannelLocation() string {
	if s.Base != "" {
		return s.Base
	}
	return s.Location
}

func (s Source) ReadFile(ctx context.Context, name string, limit int64) ([]byte, error) {
	if s.Remote {
		return netx.Get(ctx, s.Location+"/"+name, limit)
	}
	path := filepath.Join(s.Location, filepath.FromSlash(name))
	info, err := os.Stat(path)
	if err != nil {
		return nil, err
	}
	if !info.Mode().IsRegular() || info.Size() > limit {
		return nil, fmt.Errorf("invalid or oversized file %s", name)
	}
	return os.ReadFile(path)
}

func (s Source) ListVersions(ctx context.Context) ([]manifest.ReleaseEntry, error) {
	raw, err := s.ReadFile(ctx, manifest.VersionsFile, 1<<20)
	if err != nil {
		return nil, fmt.Errorf("cannot read %s: %w", manifest.VersionsFile, err)
	}
	return manifest.ParseVersions(raw)
}

func (s Source) ForVersion(ctx context.Context, pick manifest.ReleaseEntry) (Source, manifest.ReleaseEntry, error) {
	if !manifest.CanonicalVersion(pick.Version) {
		return Source{}, manifest.ReleaseEntry{}, fmt.Errorf("invalid pack version %q", pick.Version)
	}
	if pick.SHA256 == "" {
		list, err := s.ListVersions(ctx)
		if err != nil {
			return Source{}, manifest.ReleaseEntry{}, err
		}
		found := false
		for _, item := range list {
			if item.Version == pick.Version {
				pick = item
				found = true
				break
			}
		}
		if !found {
			return Source{}, manifest.ReleaseEntry{}, fmt.Errorf("version %s is not listed by this source", pick.Version)
		}
	}
	sub := "versions/" + pick.Version
	out := Source{
		Remote: s.Remote,
		Base:   s.ChannelLocation(),
	}
	if s.Remote {
		out.Location = s.ChannelLocation() + "/" + sub
	} else {
		out.Location = filepath.Join(s.ChannelLocation(), filepath.FromSlash(sub))
	}
	return out, pick, nil
}

func (s Source) ExtractOverrides(ctx context.Context, stageDir string, m manifest.Manifest, needed map[string]bool) error {
	if len(needed) == 0 {
		return nil
	}
	data, err := s.ReadFile(ctx, manifest.OverridesFile, m.Overrides.Size)
	if err != nil {
		return fmt.Errorf("cannot read %s: %w", manifest.OverridesFile, err)
	}
	if err := manifest.CheckBytes(m.Overrides, data); err != nil {
		return fmt.Errorf("%s: %w", manifest.OverridesFile, err)
	}
	z, err := zip.NewReader(bytes.NewReader(data), int64(len(data)))
	if err != nil {
		return fmt.Errorf("invalid %s: %w", manifest.OverridesFile, err)
	}
	for _, f := range z.File {
		if err := ctx.Err(); err != nil {
			return err
		}
		if !needed[f.Name] {
			continue
		}
		spec, ok := m.Files[f.Name]
		if !ok {
			continue
		}
		r, err := f.Open()
		if err != nil {
			return err
		}
		b, err := io.ReadAll(io.LimitReader(r, spec.Size+1))
		_ = r.Close()
		if err != nil {
			return err
		}
		if err := manifest.CheckBytes(spec, b); err != nil {
			return fmt.Errorf("%s: %w", f.Name, err)
		}
		dest := filepath.Join(stageDir, filepath.FromSlash(f.Name))
		if err := os.MkdirAll(filepath.Dir(dest), 0755); err != nil {
			return err
		}
		if err := os.WriteFile(dest, b, 0644); err != nil {
			return err
		}
		delete(needed, f.Name)
	}
	if len(needed) > 0 {
		return fmt.Errorf("%s is missing %d required file(s)", manifest.OverridesFile, len(needed))
	}
	return nil
}

// ReadOverrideFile extracts and verifies a single file from server-overrides.zip.
func (s Source) ReadOverrideFile(ctx context.Context, m manifest.Manifest, name string) ([]byte, error) {
	spec, ok := m.Files[name]
	if !ok {
		return nil, fmt.Errorf("file %s is not in manifest", name)
	}
	data, err := s.ReadFile(ctx, manifest.OverridesFile, m.Overrides.Size)
	if err != nil {
		return nil, fmt.Errorf("cannot read %s: %w", manifest.OverridesFile, err)
	}
	if err := manifest.CheckBytes(m.Overrides, data); err != nil {
		return nil, fmt.Errorf("%s: %w", manifest.OverridesFile, err)
	}
	z, err := zip.NewReader(bytes.NewReader(data), int64(len(data)))
	if err != nil {
		return nil, fmt.Errorf("invalid %s: %w", manifest.OverridesFile, err)
	}
	for _, f := range z.File {
		if f.Name != name {
			continue
		}
		r, err := f.Open()
		if err != nil {
			return nil, err
		}
		b, err := io.ReadAll(io.LimitReader(r, spec.Size+1))
		_ = r.Close()
		if err != nil {
			return nil, err
		}
		if err := manifest.CheckBytes(spec, b); err != nil {
			return nil, fmt.Errorf("%s: %w", name, err)
		}
		return b, nil
	}
	return nil, fmt.Errorf("%s is missing %s", manifest.OverridesFile, name)
}

// ResolveTargetMotd reads the target MOTD from configureddefaults/server.properties
// (using the local file if already up to date, otherwise extracting from server-overrides.zip).
// For older feeds without configureddefaults/server.properties, it falls back to MotdValue(version).
func ResolveTargetMotd(ctx context.Context, root string, src Source, m manifest.Manifest) (string, error) {
	spec, ok := m.Files[DefaultServerPropsPath]
	if !ok {
		return MotdValue(m.Version), nil
	}
	var data []byte
	localPath := filepath.Join(root, filepath.FromSlash(DefaultServerPropsPath))
	if local, err := os.ReadFile(localPath); err == nil && manifest.CheckBytes(spec, local) == nil {
		data = local
	} else {
		extracted, err := src.ReadOverrideFile(ctx, m, DefaultServerPropsPath)
		if err != nil {
			return "", err
		}
		data = extracted
	}
	motd, found := ExtractMotd(data)
	if !found || motd == "" {
		return "", nil
	}
	return motd, nil
}
