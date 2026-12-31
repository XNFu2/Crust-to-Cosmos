package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strings"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/txn"
)

const keepListName = ".ctc/keep.txt"

type localChange struct {
	Path, Action, Note string
}

type options struct {
	pick                                                                    packRelease
	retryLoader                                                             bool
	noColor                                                                 bool
	target, source, previous, expect, clientZIP                             string
	threads                                                                 int
	interactive, apply, recover, filesOnly, adopt, save, verbose, keepLocal bool
}
type plan struct {
	before                           manifest
	stateHash, loader, action        string
	edits                            []txn.Change
	kept, conflicts, warnings        []string
	overwrites                       []localChange
	adds, replaces, removes, checked int
	newRecord, installLoader         bool
}

// Read an optional user-maintained list of config/ or kubejs/ paths to keep
// untouched during managed upgrades.
func readKeepList(root string) (map[string]bool, []string, error) {
	path, err := txn.Safe(root, keepListName)
	if err != nil {
		return nil, nil, err
	}
	raw, err := readFile(path, maxJSON)
	if os.IsNotExist(err) {
		return nil, nil, nil
	}
	if err != nil {
		return nil, nil, err
	}
	keep := map[string]bool{}
	var warnings []string
	for _, rawLine := range strings.Split(string(raw), "\n") {
		line := strings.TrimSpace(rawLine)
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		line = strings.TrimPrefix(strings.ReplaceAll(line, "\\", "/"), "./")
		if !validPath(line) || strings.HasPrefix(line, "mods/") {
			warnings = append(warnings, fmt.Sprintf("Ignoring .ctc/keep.txt entry %q (only config/ and kubejs/ paths are supported)", line))
			continue
		}
		keep[line] = true
	}
	return keep, warnings, nil
}

// Do not create the target or even a lock while previewing a release.
func targetPath(value string) (string, error) {
	if strings.TrimSpace(value) == "" {
		return "", errors.New("select a server folder")
	}
	root, err := filepath.Abs(value)
	if err != nil {
		return "", err
	}
	if filepath.Dir(root) == root {
		return "", errors.New("choose a server folder, not a drive root")
	}
	for dir := root; ; dir = filepath.Dir(dir) {
		fi, e := os.Lstat(dir)
		if e == nil {
			if !fi.IsDir() || fi.Mode()&os.ModeSymlink != 0 {
				return "", fmt.Errorf("not a plain directory: %s", dir)
			}
			resolved, e := filepath.EvalSymlinks(dir)
			if e != nil {
				return "", e
			}
			if !strings.EqualFold(resolved, dir) {
				return "", fmt.Errorf("refusing redirected folder: %s", dir)
			}
			break
		}
		if !os.IsNotExist(e) || filepath.Dir(dir) == dir {
			return "", e
		}
	}
	for _, name := range []string{"saves", ".probe", "instance.cfg", "mmc-pack.json", "build.py", "pack/pack.toml", "options.txt", "launcher_profiles.json"} {
		_, err := os.Lstat(filepath.Join(root, name))
		if err == nil {
			return "", errors.New("client or development folder detected; select a separate server folder")
		}
		if !os.IsNotExist(err) {
			return "", err
		}
	}
	return root, nil
}
func previous(root string, opt options) (manifest, string, error) {
	state, err := txn.Safe(root, stateName)
	if err != nil {
		return manifest{}, "", err
	}
	raw, err := readFile(state, maxJSON)
	before := ""
	if err == nil {
		if opt.previous != "" || opt.adopt {
			return manifest{}, "", errors.New("installation record already exists; omit --previous and --adopt")
		}
		before = digest(raw)
	} else if !os.IsNotExist(err) {
		return manifest{}, "", err
	} else if opt.previous != "" {
		raw, err = readFile(opt.previous, maxJSON)
		if err != nil {
			return manifest{}, "", err
		}
	} else {
		p, err := txn.Safe(root, "mods")
		if err != nil {
			return manifest{}, "", err
		}
		entries, err := os.ReadDir(p)
		if err != nil && !os.IsNotExist(err) {
			return manifest{}, "", err
		}
		for _, e := range entries {
			if strings.HasSuffix(strings.ToLower(e.Name()), ".jar") && !opt.adopt {
				return manifest{}, "", errors.New("mods found without an installation record; supply --previous or review them before --adopt")
			}
		}
		return manifest{}, "", nil
	}
	old, err := parseManifest(raw, false)
	if err != nil {
		return manifest{}, "", fmt.Errorf("invalid previous manifest: %w", err)
	}
	return old, before, nil
}
func inspect(root, version string) (string, error) {
	if _, err := os.Stat(root); os.IsNotExist(err) {
		return "new", nil
	}
	return loader.Inspect(root, version)
}

func (p plan) keepableOverwrites() int {
	n := 0
	for _, c := range p.overwrites {
		if !strings.HasPrefix(c.Path, "mods/") {
			n++
		}
	}
	return n
}

func makePlan(root string, opt options, m manifest) (plan, error) {
	var p plan
	var err error
	p.before, p.stateHash, err = previous(root, opt)
	if err != nil {
		return p, err
	}
	old := p.before
	if opt.expect != "" && opt.expect != m.Version {
		return p, fmt.Errorf("expected %s, found %s", opt.expect, m.Version)
	}
	if old.Version != "" {
		if older(m.Version, old.Version) {
			return p, fmt.Errorf("downgrade blocked: %s to %s", old.Version, m.Version)
		}
		if m.NeoForge != old.NeoForge {
			return p, errors.New("NeoForge changed; migrate to a new server directory")
		}
		if isBeta(old.Version) != isBeta(m.Version) {
			return p, errors.New("changing release channels requires a new server directory")
		}
	}
	p.loader, err = inspect(root, m.NeoForge)
	if err != nil {
		return p, err
	}
	fresh := p.loader == "new" || p.loader == "retry" || p.loader == "finalize"
	if (p.loader == "retry" || p.loader == "finalize") && opt.filesOnly {
		return p, errors.New("incomplete NeoForge installation; retry without --files-only")
	}
	resuming := p.loader == "retry" || p.loader == "finalize"
	if p.loader == "manual" && hasLoaderMarker(root) {
		return p, errors.New("incomplete NeoForge setup with unexpected files. Keep the folder and inspect the launch scripts, libraries and server files before retrying")
	}
	if opt.retryLoader && (!resuming || p.stateHash == "") {
		return p, errors.New("no matching NeoForge retry is pending in this folder")
	}
	if fresh && old.Version != "" && !opt.filesOnly && (!resuming || p.stateHash == "") {
		return p, errors.New("cannot install NeoForge over a managed server")
	}
	if p.loader == "manual" && old.Version == "" && !opt.adopt && !opt.filesOnly {
		return p, errors.New("unrecognized files or incomplete NeoForge; choose an empty folder or inspect it before using --files-only")
	}
	p.installLoader = fresh && !opt.filesOnly
	approved, err := readReviews()
	if err != nil {
		return p, err
	}
	seen := map[string]string{}
	for name := range old.Files {
		seen[strings.ToLower(name)] = name
	}
	for name := range m.Files {
		k := strings.ToLower(name)
		if other, ok := seen[k]; ok && other != name {
			return p, fmt.Errorf("case-only path change %q to %q", other, name)
		}
		seen[k] = name
	}
	names := make([]string, 0, len(seen))
	// A previous manifest may not know about a manually installed companion.
	// Never add a second copy or silently delete an untracked JAR.
	modDir, err := txn.Safe(root, "mods")
	if err != nil {
		return p, err
	}
	entries, err := os.ReadDir(modDir)
	if err != nil && !os.IsNotExist(err) {
		return p, err
	}
	managed := p.stateHash != ""
	var keepSet map[string]bool
	if managed {
		var keepWarnings []string
		keepSet, keepWarnings, err = readKeepList(root)
		if err != nil {
			return p, err
		}
		p.warnings = append(p.warnings, keepWarnings...)
	}
	for _, entry := range entries {
		if entry.IsDir() {
			continue
		}
		key := strings.ToLower(entry.Name())
		if !strings.HasSuffix(key, ".jar") || (!strings.HasPrefix(key, "crust_to_cosmos-") && !strings.HasPrefix(key, "mc_dev_bridge")) {
			continue
		}
		rel := "mods/" + entry.Name()
		if tracked, ok := seen["mods/"+key]; ok {
			if tracked != rel {
				return p, fmt.Errorf("case-only path conflict %q and %q", tracked, rel)
			}
			continue
		}
		if managed {
			local, err := txn.Safe(root, rel)
			if err != nil {
				return p, err
			}
			actual, err := txn.Hash(local)
			if err != nil {
				return p, err
			}
			if actual != "" {
				p.removes++
				p.edits = append(p.edits, txn.Change{Path: rel, Before: actual, After: ""})
				p.overwrites = append(p.overwrites, localChange{Path: rel, Action: "remove", Note: "untracked CTC or Bridge mod"})
			}
		} else {
			p.conflicts = append(p.conflicts, rel+" (untracked CTC or Bridge mod)")
		}
	}
	for _, n := range seen {
		names = append(names, n)
	}
	sort.Strings(names)
	for _, name := range names {
		local, err := txn.Safe(root, name)
		if err != nil {
			return p, err
		}
		actual, err := txn.Hash(local)
		if err != nil {
			return p, err
		}
		before, after := old.Files[name].SHA256, m.Files[name].SHA256
		if actual == after {
			if after != "" {
				p.checked++
			}
			continue
		}
		if managed && keepSet[name] && actual != "" && !strings.HasPrefix(name, "mods/") {
			p.kept = append(p.kept, name)
			continue
		}
		if actual != "" && actual != before {
			reviewed := approved[[3]string{name, before, actual}]
			if before == after && !strings.HasPrefix(name, "mods/") {
				p.kept = append(p.kept, name)
				continue
			}
			if !reviewed {
				if managed {
					if opt.keepLocal && !strings.HasPrefix(name, "mods/") {
						p.kept = append(p.kept, name)
						continue
					}
					action := "replace"
					if after == "" {
						action = "remove"
					}
					p.overwrites = append(p.overwrites, localChange{Path: name, Action: action})
				} else {
					p.conflicts = append(p.conflicts, name)
					continue
				}
			}
		}
		switch {
		case after == "":
			p.removes++
		case actual == "":
			p.adds++
		default:
			p.replaces++
		}
		p.edits = append(p.edits, txn.Change{Path: name, Before: actual, After: after})
	}
	p.newRecord = p.stateHash == "" || !reflect.DeepEqual(old, m)
	if resuming && p.stateHash != "" {
		if p.newRecord {
			return p, errors.New("finish the pending NeoForge setup for " + old.Version + " first. Select N or use --retry-neoforge")
		}
		if len(p.edits)+len(p.conflicts)+len(p.kept) > 0 {
			return p, errors.New("pack files have changed since installation. Check the files before retrying NeoForge")
		}
		if err = verifyTree(root, m); err != nil {
			return p, err
		}
	}
	switch {
	case resuming && p.stateHash != "":
		p.action = "Resume NeoForge"
	case p.stateHash == "" && (opt.adopt || opt.previous != ""):
		p.action = "Adopt existing files"
	case p.stateHash == "":
		p.action = "Install"
	case old.Version != m.Version:
		p.action = "Update"
	case p.newRecord || len(p.edits)+len(p.conflicts) > 0:
		p.action = "Repair"
	default:
		p.action = "Verify"
	}
	return p, nil
}
func hasLoaderMarker(root string) bool {
	_, err := os.Lstat(filepath.Join(root, loader.Pending))
	return err == nil
}

// A retry must not treat an existing customized server as a fresh directory.
func verifyTree(root string, m manifest) error {
	dirs := make(map[string]bool)
	for name := range m.Files {
		for dir := filepath.Dir(name); dir != "."; dir = filepath.Dir(dir) {
			dirs[dir] = true
		}
	}
	for _, base := range []string{"mods", "config", "kubejs"} {
		parent := filepath.Join(root, base)
		if _, err := os.Lstat(parent); os.IsNotExist(err) {
			continue
		}
		err := filepath.WalkDir(parent, func(path string, item fs.DirEntry, err error) error {
			if err != nil {
				return err
			}
			name, err := filepath.Rel(root, path)
			if err != nil {
				return err
			}
			if item.IsDir() && dirs[name] {
				return nil
			}
			if _, ok := m.Files[filepath.ToSlash(name)]; !ok || !item.Type().IsRegular() {
				return fmt.Errorf("unexpected file or directory during NeoForge setup: %s", name)
			}
			return nil
		})
		if err != nil {
			return err
		}
	}
	return nil
}

func verifyCommitted(root string, m manifest, stateHash string) error {
	check := func(name, want string) error {
		path, err := txn.Safe(root, name)
		if err != nil {
			return err
		}
		actual, err := txn.Hash(path)
		if err != nil {
			return err
		}
		if actual != want {
			return fmt.Errorf("file changed before NeoForge setup: %s", name)
		}
		return nil
	}
	if err := check(stateName, stateHash); err != nil {
		return err
	}
	if err := verifyTree(root, m); err != nil {
		return err
	}
	for name, s := range m.Files {
		if err := check(name, s.SHA256); err != nil {
			return err
		}
	}
	return nil
}

func (p plan) needsFiles() bool { return p.newRecord || len(p.edits) > 0 }
func (p plan) needsSync() bool  { return p.needsFiles() || p.installLoader }
func (p plan) recheck(root string, o options, m manifest) error {
	if _, err := targetPath(root); err != nil {
		return err
	}
	current, err := makePlan(root, o, m)
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(p, current) {
		return errors.New("target changed after preview; check the folder and retry")
	}
	return nil
}
