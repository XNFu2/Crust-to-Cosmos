// Package manifest parses and validates CTC server pack manifests and version indexes.
package manifest

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

const (
	ManifestFile  = "server-manifest.json"
	OverridesFile = "server-overrides.zip"
	CompanionFile = "ctc-companion.jar"
	VersionsFile  = "server-versions.json"

	MaxJSONSize  = 8 << 20
	MaxAssetSize = 512 << 20
)

type CurseRef struct {
	Project int64 `json:"project"`
	File    int64 `json:"file"`
}

type FileSpec struct {
	Size      int64     `json:"size"`
	SHA256    string    `json:"sha256"`
	SHA1      string    `json:"sha1,omitempty"`
	Archive   bool      `json:"archive,omitempty"`
	Companion bool      `json:"companion,omitempty"`
	Curse     *CurseRef `json:"curseforge,omitempty"`
}

type Manifest struct {
	Format    int                 `json:"format"`
	Pack      string              `json:"pack"`
	Version   string              `json:"version"`
	Minecraft string              `json:"minecraft"`
	NeoForge  string              `json:"neoforge"`
	Overrides FileSpec            `json:"overrides"`
	Files     map[string]FileSpec `json:"files"`
}

type ReleaseEntry struct {
	Version string `json:"version"`
	SHA256  string `json:"sha256"`
}

type VersionIndex struct {
	Format   int            `json:"format"`
	Versions []ReleaseEntry `json:"versions"`
}

var (
	sha256RE  = regexp.MustCompile(`^[a-f0-9]{64}$`)
	sha1RE    = regexp.MustCompile(`^[a-f0-9]{40}$`)
	neoRE     = regexp.MustCompile(`^21\.1\.[0-9]+$`)
	versionRE = regexp.MustCompile(`^([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})(?:-beta(?:\.([0-9]{1,9}))?)?$`)
)

func SHA256Hex(data []byte) string {
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

func IsSHA256(s string) bool { return sha256RE.MatchString(s) }
func IsSHA1(s string) bool   { return sha1RE.MatchString(s) }

func (s FileSpec) Valid() bool {
	return s.Size >= 0 && s.Size <= MaxAssetSize && sha256RE.MatchString(s.SHA256)
}

func CheckBytes(spec FileSpec, data []byte) error {
	if int64(len(data)) != spec.Size || SHA256Hex(data) != spec.SHA256 {
		return errors.New("file size or SHA-256 mismatch")
	}
	return nil
}

// ValidatePath verifies that rel is a safe relative managed path under mods/, config/, kubejs/,
// or configureddefaults/server.properties.
func ValidatePath(rel string) bool {
	if rel == "" || strings.ContainsAny(rel, "\\<>:\"|?*") {
		return false
	}
	for _, r := range rel {
		if r < 0x20 || r == 0x7f {
			return false
		}
	}
	if !filepath.IsLocal(filepath.FromSlash(rel)) {
		return false
	}
	if rel == "configureddefaults/server.properties" {
		return true
	}
	parts := strings.Split(rel, "/")
	if len(parts) < 2 {
		return false
	}
	switch parts[0] {
	case "mods":
		if len(parts) != 2 || !strings.HasSuffix(strings.ToLower(parts[1]), ".jar") {
			return false
		}
	case "config", "kubejs":
	default:
		return false
	}
	for _, p := range parts {
		if p == "" || p == "." || p == ".." || strings.HasSuffix(p, " ") || strings.HasSuffix(p, ".") {
			return false
		}
	}
	return true
}

func CanonicalVersion(v string) bool {
	parts := versionRE.FindStringSubmatch(v)
	if parts == nil {
		return false
	}
	for _, p := range parts[1:] {
		if len(p) > 1 && p[0] == '0' {
			return false
		}
	}
	return true
}

func IsBeta(v string) bool {
	return versionRE.MatchString(v) && strings.Contains(v, "-beta")
}

func versionOrder(v string) [4]int {
	parts := versionRE.FindStringSubmatch(v)
	var out [4]int
	if parts == nil {
		return out
	}
	for i := range 3 {
		out[i], _ = strconv.Atoi(parts[i+1])
	}
	// For the same core version: X.Y.Z-beta < X.Y.Z-beta.0 < X.Y.Z-beta.1 < ... < X.Y.Z.
	switch {
	case parts[4] != "":
		out[3], _ = strconv.Atoi(parts[4])
	case IsBeta(v):
		out[3] = -1
	default:
		out[3] = 1_000_000_000
	}
	return out
}

// CompareVersion compares two canonical CTC versions (-1, 0, +1).
func CompareVersion(a, b string) int {
	x, y := versionOrder(a), versionOrder(b)
	for i := range x {
		if x[i] < y[i] {
			return -1
		}
		if x[i] > y[i] {
			return 1
		}
	}
	return 0
}

func Older(a, b string) bool { return CompareVersion(a, b) < 0 }

func ParseManifest(raw []byte) (Manifest, error) {
	var m Manifest
	if err := json.Unmarshal(raw, &m); err != nil {
		return m, fmt.Errorf("invalid manifest JSON: %w", err)
	}
	if m.Format != 1 || m.Pack != "crust_to_cosmos" || m.Minecraft != "1.21.1" ||
		!neoRE.MatchString(m.NeoForge) || !CanonicalVersion(m.Version) ||
		!m.Overrides.Valid() || len(m.Files) == 0 {
		return m, errors.New("unsupported CTC server manifest")
	}
	seen := make(map[string]string, len(m.Files))
	companions := 0
	for name, spec := range m.Files {
		if !ValidatePath(name) || !spec.Valid() {
			return m, fmt.Errorf("invalid file entry %q", name)
		}
		key := strings.ToLower(name)
		if prev, dup := seen[key]; dup {
			return m, fmt.Errorf("duplicate path %q and %q", prev, name)
		}
		seen[key] = name
		if strings.HasPrefix(name, "mods/") {
			if spec.Size == 0 || !sha1RE.MatchString(spec.SHA1) {
				return m, fmt.Errorf("invalid mod metadata for %s", name)
			}
			if spec.Curse != nil && (spec.Curse.Project <= 0 || spec.Curse.File <= 0) {
				return m, fmt.Errorf("invalid CurseForge metadata for %s", name)
			}
		} else if spec.Curse != nil || spec.Companion || spec.Archive {
			return m, fmt.Errorf("invalid source flags for %s", name)
		}
		if spec.Companion {
			companions++
		}
	}
	if companions > 1 {
		return m, errors.New("manifest lists more than one bundled companion mod")
	}
	return m, nil
}

func (m Manifest) NeedsCompanion() bool {
	for _, s := range m.Files {
		if s.Companion {
			return true
		}
	}
	return false
}

// ParseVersions parses server-versions.json and returns releases sorted newest first.
func ParseVersions(raw []byte) ([]ReleaseEntry, error) {
	var idx VersionIndex
	if err := json.Unmarshal(raw, &idx); err != nil {
		return nil, fmt.Errorf("invalid version index JSON: %w", err)
	}
	if idx.Format != 1 || len(idx.Versions) == 0 || len(idx.Versions) > 512 {
		return nil, errors.New("unsupported or empty version index")
	}
	beta := IsBeta(idx.Versions[0].Version)
	seen := make(map[string]bool, len(idx.Versions))
	list := make([]ReleaseEntry, len(idx.Versions))
	copy(list, idx.Versions)
	for _, item := range list {
		if !CanonicalVersion(item.Version) || !IsSHA256(item.SHA256) {
			return nil, fmt.Errorf("invalid version entry %q", item.Version)
		}
		if seen[item.Version] {
			return nil, fmt.Errorf("duplicate version %q", item.Version)
		}
		if IsBeta(item.Version) != beta {
			return nil, errors.New("mixed beta and stable releases in version index")
		}
		seen[item.Version] = true
	}
	sort.Slice(list, func(i, j int) bool { return CompareVersion(list[i].Version, list[j].Version) > 0 })
	return list, nil
}
