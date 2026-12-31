package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"ctc/installer/internal/fetch"
	"ctc/installer/internal/loader"
	"ctc/installer/internal/txn"
)

func (p plan) stage(ctx context.Context, ui *terminal, root, stage string, src source, m manifest, o options) ([]fetch.Mod, error) {
	prior := map[string]string{}
	for name, s := range p.before.Files {
		if strings.HasPrefix(name, "mods/") {
			prior[s.SHA256] = name
		}
	}
	var mods []fetch.Mod
	needed := map[string]bool{}
	for _, change := range p.edits {
		if change.After == "" {
			continue
		}
		name := change.Path
		s := m.Files[name]
		switch {
		case s.Companion:
			b, err := src.read(ctx, companionName, s.Size)
			if err != nil {
				return nil, err
			}
			if err = s.check(b); err != nil {
				return nil, fmt.Errorf("CTC companion: %w", err)
			}
			if err = put(stage, name, b); err != nil {
				return nil, err
			}
		case s.Archive || !strings.HasPrefix(name, "mods/"):
			if b, ok := embeddedBridgeFile(name); ok && s.check(b) == nil {
				if err := put(stage, name, b); err != nil {
					return nil, err
				}
				continue
			}
			needed[name] = true
		default:
			mod := fetch.Mod{Path: name, Prior: prior[s.SHA256], SHA256: s.SHA256, SHA1: s.SHA1, Size: s.Size}
			if s.Curse != nil {
				mod.FileID = s.Curse.File
			}
			mods = append(mods, mod)
		}
	}
	if err := src.overrides(ctx, stage, m, needed); err != nil {
		return nil, err
	}
	if o.clientZIP != "" && len(mods) > 0 {
		ui.note("Checking the local mod archive...")
		remaining, bytes, err := reuseClient(ctx, stage, o.clientZIP, mods)
		if err != nil {
			return nil, err
		}
		ui.note("Client ZIP: %d of %d mods verified (%.2f MiB).", len(mods)-len(remaining), len(mods), float64(bytes)/(1<<20))
		mods = remaining
	}
	if err := fetch.StageWithStatus(ctx, root, stage, mods, o.threads, ui.progress(), ui.waiting); err != nil {
		return nil, err
	}
	return mods, nil
}

func recoverFiles(root string) (err error) {
	lock, err := txn.Acquire(root)
	if err != nil {
		return err
	}
	defer func() { err = errors.Join(err, lock.Close()) }()
	return lock.Recover()
}

func (p plan) execute(ctx context.Context, ui *terminal, root string, src source, m manifest, raw []byte, o options) (backup string, err error) {
	if err = os.MkdirAll(root, 0755); err != nil {
		return "", err
	}
	lock, err := txn.Acquire(root)
	if err != nil {
		return "", err
	}
	defer func() { err = errors.Join(err, lock.Close()) }()
	if active, e := txn.Pending(root); e != nil {
		return "", e
	} else if active {
		return "", errors.New("interrupted update detected; run --recover")
	}
	if err = p.recheck(root, o, m); err != nil {
		return "", err
	}
	var stage string
	if p.needsSync() {
		// Create a private stage on the same volume. Only verified files enter the transaction.
		stage, err = os.MkdirTemp(filepath.Join(root, ".ctc"), "stage-")
		if err != nil {
			return "", err
		}
		defer os.RemoveAll(stage)
	}
	stateHash := p.stateHash
	if p.needsFiles() {
		ui.note("Preparing verified files...")
		mods, e := p.stage(ctx, ui, root, stage, src, m, o)
		if e != nil {
			return "", e
		}
		if e = put(stage, stateName, raw); e != nil {
			return "", e
		}
		changes := p.edits
		if p.installLoader && p.loader == "new" {
			marker := loader.PendingRecord(root, m.NeoForge)
			if e = put(stage, loader.Pending, marker); e != nil {
				return "", e
			}
			changes = append(changes, txn.Change{Path: loader.Pending, After: digest(marker)})
		}
		if err = p.recheck(root, o, m); err != nil {
			return "", err
		}
		if err = ctx.Err(); err != nil {
			return "", err
		}
		stateHash = digest(raw)
		changes = append(changes, txn.Change{Path: stateName, Before: p.stateHash, After: stateHash})
		ui.note("Applying changes. Keep this window open.")
		backup, e = lock.Apply(stage, changes)
		if e != nil {
			return backup, e
		}
		if p.stateHash != "" || p.replaces+p.removes > 0 {
			ui.field("File backup", backup)
		}
		// A failed or cancelled preparation keeps completed downloads for the next run.
		for _, mod := range mods {
			path, e := txn.Safe(root, ".ctc/downloads/"+mod.SHA256)
			if e == nil {
				if actual, e := txn.Hash(path); e == nil && actual == mod.SHA256 {
					_ = os.Remove(path)
				}
			}
		}
	}
	if o.save {
		if e := saveSource(root, src); e != nil {
			return backup, fmt.Errorf("files are in sync but the source could not be saved: %w", e)
		}
		ui.note("Saved update directory in .ctc/source.txt.")
	}
	if p.installLoader {
		ui.success("Pack files saved. No mod downloads needed for NeoForge setup.")
		if p.loader == "finalize" {
			ui.note("Finishing NeoForge setup...")
		} else {
			ui.note("Installing NeoForge %s from maven.neoforged.net with java from PATH...", m.NeoForge)
		}
		verify := func() error { return verifyCommitted(root, m, stateHash) }
		if e := loader.Install(ctx, root, stage, m.NeoForge, fetch.Get, verify); e != nil {
			ui.warning("NeoForge setup is incomplete. Your pack files and installation record are still here.")
			ui.field("Folder", root)
			ui.note("Fix the cause, then reopen this folder and choose N to retry NeoForge only.")
			ui.note("Command line: --target <server-folder> --retry-neoforge --apply")
			return backup, fmt.Errorf("NeoForge %s: %w", m.NeoForge, e)
		}
	}
	return backup, nil
}
