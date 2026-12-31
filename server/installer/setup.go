package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/txn"
)

var errBack = errors.New("return to setup")

// A first install may have cached downloads before it has a server record.
// A bare .ctc directory or a link is not enough to claim the folder.
func interruptedInstall(root string) bool {
	lock, err := txn.Safe(root, ".ctc/installer.lock")
	if err != nil {
		return false
	}
	info, err := os.Lstat(lock)
	if err != nil || !info.Mode().IsRegular() {
		return false
	}
	cache, err := txn.Safe(root, ".ctc/downloads")
	if err != nil {
		return false
	}
	info, err = os.Lstat(cache)
	return err == nil && info.IsDir()
}

// Prefer an existing installation. In a dedicated folder the executable
// itself is harmless. Keep unrelated files out of the proposed new server.
func suggestedTarget(dir string) string {
	child := filepath.Join(dir, "CTC-Server")
	for _, base := range []string{dir, child} {
		if hasRecord(base) {
			return base
		}
	}
	if filepath.Dir(dir) == dir {
		return child
	}
	if _, e := targetPath(dir); e != nil {
		return dir
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		return child
	}
	mixed := false
	for _, e := range entries {
		if e.Name() == ".ctc" && interruptedInstall(dir) {
			continue
		}
		switch strings.ToLower(e.Name()) {
		case "mods", "server.properties", "run.bat", "run.sh", "kubejs":
			// Let the existing checks validate apparent servers. A nested
			// fresh installation would hide an untracked server or conflict.
			return dir
		}
		if !loader.InstallerFile(e) {
			mixed = true
		}
	}
	if mixed {
		return child
	}
	return dir
}

// An adjacent feed is a separate, visible preview option. It never replaces
// the configured source or silently supersedes an existing server's channel.
func nearbyFeed(exe string) string {
	if exe == "" {
		return ""
	}
	dir := filepath.Join(filepath.Dir(exe), "feed")
	if fi, e := os.Lstat(dir); e != nil || !fi.IsDir() || fi.Mode()&os.ModeSymlink != 0 {
		return ""
	}
	for _, file := range []string{manifestName, overridesName} {
		if fi, e := os.Lstat(filepath.Join(dir, file)); e != nil || !fi.Mode().IsRegular() {
			return ""
		}
	}
	raw, err := readFile(filepath.Join(dir, manifestName), maxJSON)
	if err != nil {
		return ""
	}
	m, err := parseManifest(raw, true)
	if err != nil {
		return ""
	}
	if m.needsCompanion() {
		if fi, e := os.Lstat(filepath.Join(dir, companionName)); e != nil || !fi.Mode().IsRegular() {
			return ""
		}
	}
	return dir
}

func (u *terminal) option(key, label string, accent ink) {
	u.line(u.chip(accent, key) + "  " + u.tint(paper, label))
	if u.private && u.color {
		u.gap()
	}
}

func (u *terminal) choice(label, allowed, def string) (string, error) {
	for {
		v, e := u.prompt(label, def)
		if e != nil {
			return "", e
		}
		v = strings.ToUpper(v)
		if len(v) == 1 && strings.Contains(allowed, v) {
			return v, nil
		}
		u.warning("Use one of the letters shown, then press Enter.")
	}
}

func (u *terminal) selectSource(current, standard string) (string, error) {
	u.page()
	u.section("SOURCE", "Update source", aqua)
	u.field("Current", current)
	u.gap()
	label := "CTC Beta on GitHub"
	if defaultSource != githubSource {
		label = "Default update source"
	}
	u.option("G", label, aqua)
	u.option("P", "Local feed folder or installer ZIP", blue)
	u.option("U", "Custom HTTPS address", blue)
	allowed := "GPUB"
	if standard != "" && standard != defaultSource && standard != current {
		u.option("D", "Use this server's saved source", blue)
		allowed += "D"
	}
	u.option("B", "Back", secondary)
	for {
		key, e := u.choice("Select", allowed, "B")
		if e != nil {
			return "", e
		}
		switch key {
		case "B":
			return "", nil
		case "G":
			return defaultSource, nil
		case "D":
			return standard, nil
		}
		label := "Folder or ZIP path"
		if key == "U" {
			label = "HTTPS address"
		}
		v, e := u.prompt(label+" (Enter to go back)", "")
		if e != nil {
			return "", e
		}
		if v == "" {
			return "", nil
		}
		s, e := parseSource(v)
		if e != nil {
			u.warning("%v", e)
			continue
		}
		if s.remote != (key == "U") {
			u.warning("Choose P for a path or U for an HTTPS address.")
			continue
		}
		return s.location, nil
	}
}

func (u *terminal) reviewChoice(question string) (bool, error) {
	if !u.menu {
		return u.confirm(question)
	}
	u.gap()
	u.line(u.tint(paper, question))
	u.gap()
	u.line(u.chip(green, "Y") + "  Confirm    " + u.chip(blue, "B") + "  Back    " + u.chip(secondary, "N") + "  Cancel")
	for {
		v, err := u.prompt("Select", "N")
		if err != nil {
			return false, err
		}
		switch strings.ToLower(v) {
		case "yes", "y":
			return true, nil
		case "n", "no", "q":
			return false, nil
		case "b":
			u.page()
			return false, errBack
		}
		u.warning("Choose Y, B or N.")
	}
}

func (u *terminal) reviewUpdateChoice(question string, keepable int) (string, error) {
	if !u.menu {
		u.note("Y = update & backup local  |  K = keep %d local differing config/kubejs file(s)  |  N = cancel", keepable)
		for {
			v, err := u.prompt(question+" [y/k/N]", "")
			if err != nil {
				return "", err
			}
			switch strings.ToLower(v) {
			case "y", "yes":
				return "Y", nil
			case "k", "keep":
				return "K", nil
			case "", "n", "no", "q":
				return "N", nil
			default:
				if !u.keyboard {
					return "N", nil
				}
				u.warning("Type Y, K or N.")
			}
		}
	}
	u.gap()
	u.line(u.tint(paper, question))
	u.gap()
	u.line(u.chip(green, "Y") + "  Confirm (update & backup local)")
	u.line(u.chip(aqua, "K") + fmt.Sprintf("  Confirm & keep local differing configs (%d)", keepable))
	u.line(u.chip(blue, "B") + "  Back    " + u.chip(secondary, "N") + "  Cancel")
	for {
		v, err := u.prompt("Select", "N")
		if err != nil {
			return "", err
		}
		switch strings.ToLower(v) {
		case "y", "yes":
			return "Y", nil
		case "k", "keep":
			return "K", nil
		case "n", "no", "q":
			return "N", nil
		case "b":
			u.page()
			return "", errBack
		default:
			if !u.keyboard {
				return "N", nil
			}
			u.warning("Choose Y, K, B or N.")
		}
	}
}

// Return to the menu on a preflight error only. Never retry a transaction or
// a recovery after the user has authorized writing to the selected folder.
func (u *terminal) preflight(err error) error {
	if !u.menu {
		return err
	}
	u.problem(u.out, err)
	return errBack
}

func setup(ctx context.Context, u *terminal, o options, cwd, feed string) error {
	u.menu = true
	defer func() { u.menu = false }()
	folder := o.target
	if folder == "" {
		folder = suggestedTarget(cwd)
	}
	sourceOverride := o.source
	visitedCleanup := false
	localVersion := ""
	if feed != "" {
		if raw, err := readFile(filepath.Join(feed, manifestName), maxJSON); err == nil {
			if m, e := parseManifest(raw, true); e == nil {
				localVersion = m.Version
			}
		}
	}
	for {
		if err := ctx.Err(); err != nil {
			return err
		}
		root, folderErr := targetPath(folder)
		if folderErr == nil {
			folder = root
		}
		var old manifest
		var pending bool
		var standard string
		var sourceErr error
		if folderErr == nil {
			pending, folderErr = txn.Pending(root)
			if folderErr == nil && !pending {
				old, _, folderErr = previous(root, o)
				standard, sourceErr = existingSource(root)
			}
		}
		src := sourceOverride
		if src == "" {
			src = standard
		}
		title, action := "New server", "Review installation"
		retry := folderErr == nil && !pending && old.Version != "" && hasLoaderMarker(root) &&
			!o.filesOnly && !o.save && o.pick.Version == "" && o.previous == ""
		resuming := false
		if src == githubSource {
			action = "Review online version"
		}
		switch {
		case folderErr != nil:
			title, action = "Choose a server folder", "Check folder again"
		case pending:
			title, action = "Update interrupted", "Review recovery"
		case retry:
			title = "Pack saved  " + old.Version + "  /  NeoForge incomplete"
		case old.Version != "":
			title, action = "Installed  "+old.Version, "Check for updates and repairs"
		case o.adopt:
			title, action = "Manual installation", "Review existing files"
		case interruptedInstall(root):
			resuming = true
			title = "Resume installation"
		}
		u.section("SETUP", title, aqua)
		u.field("Folder", folder)
		localOption := localVersion != "" && !pending && folderErr == nil && o.source == "" && feed != src && !o.save && o.pick.Version == ""
		// In a fresh author bundle, Enter opens a useful offline preview.
		// A standalone binary or an existing server reviews its channel.
		localFirst := localOption && old.Version == "" && src == githubSource && sourceOverride == "" && !o.adopt && !hasRecord(root)
		if !pending && folderErr == nil {
			label := src
			if src == defaultSource && src == githubSource {
				label = "CTC Beta  /  GitHub"
			}
			if sourceErr != nil && sourceOverride == "" {
				label = "Select a source with S"
			}
			if localFirst {
				u.field("Online", label)
			} else {
				u.field("Source", label)
			}
			if o.pick.Version != "" {
				u.field("Version", o.pick.Version)
				action = "Review selected version"
			}
			if resuming {
				u.note("Check the pack version. Matching cached mods will be reused.")
			}
		}
		if folderErr != nil {
			u.warning("%v", folderErr)
		}
		if sourceErr != nil && sourceOverride == "" {
			u.warning("%v", sourceErr)
		}
		u.gap()
		allowed := "RFQU"
		recommended := "R"
		if retry {
			allowed += "N"
			recommended = "N"
			u.option("N", "Finish NeoForge only  /  keep installed pack", aqua)
		}
		if localOption {
			allowed += "L"
		}
		localLabel := "Review local version  " + localVersion
		if localFirst {
			recommended = "L"
			u.option("L", localLabel, aqua)
			u.option("R", action, blue)
		} else {
			u.option("R", action, aqua)
			if localOption {
				u.option("L", localLabel, blue)
			}
		}
		if !pending && folderErr == nil && src != "" && o.pick.Version == "" {
			if base, err := parseSource(src); err == nil && !base.archive {
				allowed += "V"
				u.option("V", "Choose pack version", blue)
			}
		}
		u.option("F", "Change server folder", blue)
		if !pending && folderErr == nil && o.source == "" {
			allowed += "S"
			u.option("S", "Change update source", blue)
		}
		if u.keyboard && o.interactive && !pending && folderErr == nil && old.Version != "" &&
			o.previous == "" && !hasLoaderMarker(root) {
			allowed += "C"
			u.option("C", "Manage files extracted from an old server ZIP", blue)
		}
		u.installerOption()
		u.option("Q", "Quit", secondary)
		if folderErr != nil {
			recommended = "F"
		} else if !pending && src == "" && !retry {
			recommended = "S"
		}
		u.setupDefault = recommended
		key, err := u.choice("Select", allowed, recommended)
		u.setupDefault = ""
		if err != nil {
			return err
		}
		request := o
		switch key {
		case "C":
			visitedCleanup = true
			if err := u.cleanup(ctx, root); err != nil {
				return err
			}
			continue
		case "U":
			// Discard late startup notices. A manual check always refreshes metadata.
			u.updateNotice = nil
			if e := u.updateInstaller(ctx, checkInstaller, installUpdate); e != nil || u.quit {
				return e
			}
			continue
		case "N":
			request.retryLoader = true
			src = ""
		case "V":
			pick, e := u.chooseVersion(ctx, src, old.Version)
			if e != nil {
				return e
			}
			if pick.Version == "" {
				continue
			}
			request.pick = pick
		case "Q":
			u.quit = true
			if visitedCleanup {
				u.note("Closed.")
			} else {
				u.note("Closed. No changes made.")
			}
			return nil
		case "F":
			v, e := u.prompt("Server folder (Enter to keep current)", "")
			if e != nil {
				return e
			}
			if v != "" {
				dir, e := targetPath(v)
				if e != nil {
					u.warning("%v", e)
					continue
				}
				if dir != folder {
					folder, sourceOverride = dir, o.source
				}
			}
			u.page()
			continue
		case "S":
			v, e := u.selectSource(src, standard)
			if e != nil {
				return e
			}
			if v != "" {
				sourceOverride = v
			}
			u.page()
			continue
		case "L":
			src = feed
		}
		if folderErr != nil || (!pending && src == "" && !request.retryLoader) {
			continue
		}
		request.target, request.source = root, src
		if !pending {
			u.note("Reading the version and checking files...")
		}
		err = review(ctx, u, request)
		if errors.Is(err, errBack) {
			continue
		}
		return err
	}
}

// Keep the original two-line input contract for redirected setup scripts.
func readSetupStream(u *terminal, o *options, dir string) error {
	var err error
	if o.target == "" {
		o.target, err = u.prompt("Server folder", dir)
		if err != nil {
			return err
		}
	}
	root, err := targetPath(o.target)
	if err != nil {
		return err
	}
	pending, err := txn.Pending(root)
	if err != nil {
		return err
	}
	if !pending && !o.recover && o.source == "" {
		def, e := existingSource(root)
		if e != nil {
			return e
		}
		o.source, err = u.prompt("Update source", def)
	}
	return err
}
