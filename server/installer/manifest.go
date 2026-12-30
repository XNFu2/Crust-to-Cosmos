package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
)

const (
	manifestName  = "server-manifest.json"
	stateName     = ".ctc/" + manifestName
	overridesName = "server-overrides.zip"
	companionName = "ctc-companion.jar"
	receiver      = "mods/mc_dev_bridge_data-0.3.1.jar"
	adapter       = "kubejs/server_scripts/mcdb_recipes.js"
	maxJSON       = 8 << 20
	maxAsset      = 512 << 20
)

type spec struct {
	Size      int64  `json:"size"`
	SHA256    string `json:"sha256"`
	SHA1      string `json:"sha1,omitempty"`
	Archive   bool   `json:"archive,omitempty"`
	Companion bool   `json:"companion,omitempty"`
	Curse     *struct {
		Project int64 `json:"project"`
		File    int64 `json:"file"`
	} `json:"curseforge,omitempty"`
}
type manifest struct {
	Format    int             `json:"format"`
	Pack      string          `json:"pack"`
	Version   string          `json:"version"`
	Minecraft string          `json:"minecraft"`
	NeoForge  string          `json:"neoforge"`
	Overrides spec            `json:"overrides"`
	Files     map[string]spec `json:"files"`
}

var (
	shaRE      = regexp.MustCompile(`^[a-f0-9]{64}$`)
	sha1RE     = regexp.MustCompile(`^[a-f0-9]{40}$`)
	neoRE      = regexp.MustCompile(`^21\.1\.[0-9]+$`)
	versionRE  = regexp.MustCompile(`^([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})(?:-beta(?:\.([0-9]{1,9}))?)?$`)
	unsafePart = regexp.MustCompile(`(?i)^(con|nul|aux|prn|com[0-9]|lpt[0-9])(\..*)?$|[<>:"\\|?*\x00-\x1f\x7f]`)
)

func digest(data []byte) string { return fmt.Sprintf("%x", sha256.Sum256(data)) }
func (s spec) valid() bool      { return s.Size >= 0 && s.Size <= maxAsset && shaRE.MatchString(s.SHA256) }
func (s spec) check(data []byte) error {
	if int64(len(data)) != s.Size || digest(data) != s.SHA256 {
		return errors.New("file size or SHA-256 mismatch")
	}
	return nil
}
func readLimited(r io.Reader, max int64) ([]byte, error) {
	b, err := io.ReadAll(io.LimitReader(r, max+1))
	if err == nil && int64(len(b)) > max {
		return nil, errors.New("file exceeds size limit")
	}
	return b, err
}
func readFile(name string, max int64) ([]byte, error) {
	info, err := os.Lstat(name)
	if err != nil {
		return nil, err
	}
	if !info.Mode().IsRegular() {
		return nil, fmt.Errorf("expected a regular file: %s", name)
	}
	f, err := os.Open(name)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return readLimited(f, max)
}
func validPath(name string) bool {
	parts := strings.Split(name, "/")
	if len(parts) < 2 || !filepath.IsLocal(filepath.FromSlash(name)) {
		return false
	}
	switch parts[0] {
	case "mods":
		if len(parts) != 2 || !strings.HasSuffix(name, ".jar") {
			return false
		}
	case "config", "kubejs":
	default:
		return false
	}
	for _, p := range parts {
		if p == "" || p[0] == '.' || strings.HasSuffix(p, ".") || strings.HasSuffix(p, " ") || unsafePart.MatchString(p) {
			return false
		}
	}
	return true
}

// Refuse ambiguous records even when two object keys are byte-for-byte identical.
func uniqueJSON(data []byte) error {
	dec := json.NewDecoder(bytes.NewReader(data))
	var walk func(int) error
	walk = func(depth int) error {
		if depth > 16 {
			return errors.New("manifest nesting exceeds limit")
		}
		t, err := dec.Token()
		if err != nil {
			return err
		}
		if t != json.Delim('{') && t != json.Delim('[') {
			return nil
		}
		seen := map[string]bool{}
		for dec.More() {
			if t == json.Delim('{') {
				key, err := dec.Token()
				if err != nil {
					return err
				}
				k := strings.ToLower(key.(string))
				if seen[k] {
					return fmt.Errorf("duplicate key %q", k)
				}
				seen[k] = true
			}
			if err := walk(depth + 1); err != nil {
				return err
			}
		}
		_, err = dec.Token()
		return err
	}
	return walk(0)
}
func parseManifest(data []byte, target bool) (manifest, error) {
	var m manifest
	if err := uniqueJSON(data); err != nil {
		return m, err
	}
	if err := json.Unmarshal(data, &m); err != nil {
		return m, err
	}
	if m.Format != 1 || m.Pack != "crust_to_cosmos" || m.Minecraft != "1.21.1" || !neoRE.MatchString(m.NeoForge) ||
		!canonicalVersion(m.Version) || !m.Overrides.valid() || len(m.Files) == 0 {
		return m, errors.New("unsupported CTC server manifest")
	}
	ctcMods := 0
	bundledCompanions := 0
	for name, s := range m.Files {
		if !validPath(name) || !s.valid() {
			return m, fmt.Errorf("invalid file entry %q", name)
		}
		if strings.HasPrefix(name, "mods/") {
			if !sha1RE.MatchString(s.SHA1) || s.Size == 0 || (s.Curse != nil && (s.Curse.Project <= 0 || s.Curse.File <= 0)) {
				return m, fmt.Errorf("invalid mod metadata for %s", name)
			}
		} else if s.Curse != nil || s.Companion || s.Archive {
			return m, fmt.Errorf("invalid source for %s", name)
		}
		if s.Archive && (name != receiver || s.Companion || s.Curse != nil) {
			return m, errors.New("unexpected archived mod")
		}
		if strings.HasPrefix(name, "mods/crust_to_cosmos-") {
			ctcMods++
		}
		if s.Companion {
			if !strings.HasPrefix(name, "mods/crust_to_cosmos-") || s.Curse != nil || s.Archive {
				return m, errors.New("unexpected companion mod")
			}
			bundledCompanions++
		}
	}
	if bundledCompanions > 1 {
		return m, errors.New("unexpected companion mod")
	}
	if target && ctcMods != 1 {
		return m, errors.New("expected one CTC companion")
	}
	r, hasR := m.Files[receiver]
	_, hasA := m.Files[adapter]
	beta := isBeta(m.Version)
	// Bridge Data and its adapter are optional in beta releases, but must appear together.
	if (hasR || hasA) && (!r.Archive || !hasA || !beta) {
		return m, errors.New("beta Data and adapter must be present together, only in beta releases")
	}
	return m, nil
}
func (m manifest) needsCompanion() bool {
	for _, s := range m.Files {
		if s.Companion {
			return true
		}
	}
	return false
}
func isBeta(v string) bool {
	return versionRE.MatchString(v) && strings.Contains(v, "-beta")
}

func versionOrder(v string) [4]int {
	parts := versionRE.FindStringSubmatch(v)
	var number [4]int
	for i, s := range parts[1:4] {
		number[i], _ = strconv.Atoi(s)
	}
	// For one core version: beta < beta.0 < beta.1 < ... < stable.
	switch {
	case parts[4] != "":
		number[3], _ = strconv.Atoi(parts[4])
	case isBeta(v):
		number[3] = -1
	default:
		number[3] = 1_000_000_000
	}
	return number
}
func older(a, b string) bool {
	x, y := versionOrder(a), versionOrder(b)
	for i := range x {
		if x[i] != y[i] {
			return x[i] < y[i]
		}
	}
	return false
}

// Only the author's build can approve a quest write-back. Never trust a downloaded script.
var reviewData string

type reviews map[[3]string]bool

func readReviews() (reviews, error) {
	result := reviews{}
	if reviewData == "" {
		return result, nil
	}
	b, err := base64.StdEncoding.DecodeString(reviewData)
	if err != nil {
		return nil, err
	}
	var table struct {
		Format  int
		Entries [][]string
	}
	if json.Unmarshal(b, &table) != nil || table.Format != 1 {
		return nil, errors.New("invalid embedded quest reviews")
	}
	for _, e := range table.Entries {
		if len(e) != 3 || !validPath(e[0]) || !strings.HasPrefix(e[0], "config/ftbquests/quests/") ||
			!strings.HasSuffix(e[0], ".snbt") || !shaRE.MatchString(e[1]) || !shaRE.MatchString(e[2]) || e[1] == e[2] {
			return nil, errors.New("invalid quest review")
		}
		result[[3]string{e[0], e[1], e[2]}] = true
	}
	return result, nil
}
