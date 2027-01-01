package syncer

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

type Options struct {
	FilesOnly  bool
	KeepLocal  bool
	Adopt      bool
	ClientZIP  string
	JavaPath   string
	TargetMotd string
	Threads    int
	SaveSrc    bool
}

type FileAction int

const (
	ActionAdd FileAction = iota
	ActionReplace
	ActionRemove
)

type FileEdit struct {
	Path       string
	Action     FileAction
	BeforeHash string
	AfterHash  string
	Note       string
}

type LocalOverwrite struct {
	Path   string
	Action string
	Note   string
}

type Plan struct {
	Action          string
	FromVersion     string
	ToVersion       string
	TargetNeoForge  string
	CurrentNeoForge string
	LoaderStatus    loader.Status
	InstallLoader   bool
	NeedsAdopt      bool
	Managed         bool

	Edits           []FileEdit
	Motd            *MotdEdit
	Kept            []string
	LocalOverwrites []LocalOverwrite
	Warnings        []string
	Adds            int
	Replaces        int
	Removes         int
	Matched         int
	PriorModByHash  map[string]string
}

// ValidateTarget checks that dir is a valid server directory path (symlinks/mount points allowed).
func ValidateTarget(dir string) (string, error) {
	if strings.TrimSpace(dir) == "" {
		return "", errors.New("select a server folder")
	}
	abs, err := filepath.Abs(dir)
	if err != nil {
		return "", err
	}
	if filepath.Dir(abs) == abs {
		return "", errors.New("choose a server subfolder, not a drive root")
	}
	// Reject obvious client/dev directories to prevent accidental overwrites.
	for _, marker := range []string{"saves", ".probe", "instance.cfg", "mmc-pack.json", "build.py", "pack/pack.toml", "options.txt", "launcher_profiles.json"} {
		if _, err := os.Stat(filepath.Join(abs, filepath.FromSlash(marker))); err == nil {
			return "", fmt.Errorf("client or development folder detected (%s); select a separate server folder", marker)
		}
	}
	return abs, nil
}

func (p Plan) KeepableOverwrites() int {
	n := 0
	for _, o := range p.LocalOverwrites {
		if !strings.HasPrefix(o.Path, "mods/") {
			n++
		}
	}
	return n
}

func (p Plan) NeedsFiles() bool {
	return len(p.Edits) > 0 || p.Motd != nil || !p.Managed || p.FromVersion != p.ToVersion
}

func (p Plan) NeedsSync() bool {
	return p.NeedsFiles() || p.InstallLoader
}

// BuildPlan performs a single pass over managed files to compute all changes needed.
func BuildPlan(root string, st state.State, m manifest.Manifest, opt Options) (Plan, error) {
	p := Plan{
		ToVersion:      m.Version,
		TargetNeoForge: m.NeoForge,
		Managed:        st.Installed != nil && st.Installed.Version != "",
		PriorModByHash: map[string]string{},
	}

	var oldFiles map[string]state.InstalledFile
	if p.Managed {
		p.FromVersion = st.Installed.Version
		oldFiles = st.Installed.Files
		if manifest.Older(m.Version, p.FromVersion) {
			return p, fmt.Errorf("downgrade blocked: %s -> %s", p.FromVersion, m.Version)
		}
		if manifest.IsBeta(p.FromVersion) != manifest.IsBeta(m.Version) {
			return p, fmt.Errorf("cannot switch between beta and stable channels (%s -> %s)", p.FromVersion, m.Version)
		}
		for name, f := range oldFiles {
			if strings.HasPrefix(name, "mods/") && f.SHA256 != "" {
				p.PriorModByHash[f.SHA256] = name
			}
		}
	}

	lStatus, lVer, err := loader.Inspect(root, m.NeoForge)
	if err != nil {
		return p, err
	}
	p.LoaderStatus = lStatus
	p.CurrentNeoForge = lVer
	if !opt.FilesOnly && lStatus != loader.StatusInstalled {
		p.InstallLoader = true
	}

	// Detect unmanaged server directory (has existing mods/*.jar without state.json).
	if !p.Managed {
		if entries, err := os.ReadDir(filepath.Join(root, "mods")); err == nil {
			for _, e := range entries {
				if !e.IsDir() && strings.HasSuffix(strings.ToLower(e.Name()), ".jar") {
					p.NeedsAdopt = true
					p.Warnings = append(p.Warnings, "Existing unmanaged mods found; unknown third-party mods will be kept and conflicting files backed up.")
					break
				}
			}
		}
	}

	var keepRules []string
	if p.Managed {
		var keepWarnings []string
		keepRules, keepWarnings, err = state.ReadKeepList(root)
		if err != nil {
			return p, err
		}
		p.Warnings = append(p.Warnings, keepWarnings...)
	}

	// Build unified set of tracked paths (case-insensitive dedup).
	seen := make(map[string]string, len(oldFiles)+len(m.Files))
	for name := range oldFiles {
		seen[strings.ToLower(name)] = name
	}
	for name := range m.Files {
		key := strings.ToLower(name)
		if prev, ok := seen[key]; ok && prev != name {
			delete(seen, key)
		}
		seen[key] = name
	}

	// Detect untracked duplicate CTC companion or Bridge JARs so we never leave two copies installed.
	if entries, err := os.ReadDir(filepath.Join(root, "mods")); err == nil {
		for _, e := range entries {
			if e.IsDir() {
				continue
			}
			lower := strings.ToLower(e.Name())
			if !strings.HasSuffix(lower, ".jar") {
				continue
			}
			if !strings.HasPrefix(lower, "crust_to_cosmos-") && !strings.HasPrefix(lower, "mc_dev_bridge") {
				continue
			}
			rel := "mods/" + e.Name()
			if _, tracked := seen[strings.ToLower(rel)]; tracked {
				continue
			}
			actual, err := state.HashFile(filepath.Join(root, "mods", e.Name()))
			if err != nil {
				return p, err
			}
			if actual != "" {
				p.Removes++
				p.Edits = append(p.Edits, FileEdit{
					Path:       rel,
					Action:     ActionRemove,
					BeforeHash: actual,
					Note:       "untracked CTC or Bridge mod",
				})
				p.LocalOverwrites = append(p.LocalOverwrites, LocalOverwrite{
					Path:   rel,
					Action: "remove",
					Note:   "untracked CTC or Bridge mod",
				})
			}
		}
	}

	names := make([]string, 0, len(seen))
	for _, n := range seen {
		names = append(names, n)
	}
	sort.Strings(names)

	for _, name := range names {
		isMod := strings.HasPrefix(name, "mods/")
		localPath := filepath.Join(root, filepath.FromSlash(name))
		actual, err := state.HashFile(localPath)
		if err != nil {
			return p, err
		}
		before := oldFiles[name].SHA256
		after := m.Files[name].SHA256

		if actual == after {
			if after != "" {
				p.Matched++
			}
			continue
		}

		if p.Managed && !isMod && actual != "" && state.MatchesKeep(name, keepRules) {
			p.Kept = append(p.Kept, name)
			continue
		}

		if actual != "" && actual != before {
			// Local file differs from previous manifest (user edit or runtime writeback).
			if !isMod && before == after {
				p.Kept = append(p.Kept, name)
				continue
			}
			if !isMod && opt.KeepLocal {
				p.Kept = append(p.Kept, name)
				continue
			}
			act := "replace"
			if after == "" {
				act = "remove"
			}
			p.LocalOverwrites = append(p.LocalOverwrites, LocalOverwrite{
				Path:   name,
				Action: act,
			})
		}

		switch {
		case after == "":
			p.Removes++
			p.Edits = append(p.Edits, FileEdit{Path: name, Action: ActionRemove, BeforeHash: actual})
		case actual == "":
			p.Adds++
			p.Edits = append(p.Edits, FileEdit{Path: name, Action: ActionAdd, AfterHash: after})
		default:
			p.Replaces++
			p.Edits = append(p.Edits, FileEdit{Path: name, Action: ActionReplace, BeforeHash: actual, AfterHash: after})
		}
	}

	if p.Managed {
		targetMotd := opt.TargetMotd
		if targetMotd == "" {
			if _, hasDefault := m.Files[DefaultServerPropsPath]; !hasDefault {
				targetMotd = MotdValue(m.Version)
			}
		}
		p.Motd, err = PlanMotd(root, targetMotd)
		if err != nil {
			return p, err
		}
	}

	switch {
	case !p.Managed && p.NeedsAdopt:
		p.Action = "Adopt"
	case !p.Managed:
		p.Action = "Install"
	case p.FromVersion != p.ToVersion:
		p.Action = "Update"
	case p.NeedsFiles():
		p.Action = "Repair"
	case p.InstallLoader:
		p.Action = "Install NeoForge"
	default:
		p.Action = "Verify"
	}
	return p, nil
}
