package main

import (
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"math/big"
	"path/filepath"
	"strings"
	"time"

	"ctc/installer/internal/legacyzip"
	"ctc/installer/internal/txn"
)

func cleanupRecord(root string) (string, error) {
	pending, err := txn.Pending(root)
	if err != nil {
		return "", err
	}
	if pending || hasLoaderMarker(root) {
		return "", errors.New("finish recovery or NeoForge setup first")
	}
	old, hash, err := previous(root, options{})
	if err != nil {
		return "", err
	}
	if old.Version == "" || hash == "" {
		return "", errors.New("a managed server installation is required")
	}
	return hash, nil
}

func cleanupCode() (string, error) {
	n, err := rand.Int(rand.Reader, big.NewInt(1000000))
	if err != nil {
		return "", err
	}
	return fmt.Sprintf("%06d", n.Int64()), nil
}

// Unlike a path prompt, keep spaces and quotes literal and require Enter.
func (u *terminal) cleanupInput(label string) (string, error) {
	fmt.Fprintf(u.out, "\n   %s %s ", u.tint(paper, printable(label)), u.tint(aqua, ">"))
	if u.scroll != nil {
		u.scroll(u.color)
	}
	s, err := u.readLine()
	if err != nil {
		return "", fmt.Errorf("input ended: %w", err)
	}
	return strings.TrimSuffix(strings.TrimSuffix(s, "\n"), "\r"), nil
}

func (u *terminal) confirmCleanup(root string, p legacyzip.Plan, code func() (string, error)) (string, error) {
	if !u.keyboard || len(p.Files) == 0 {
		return "", nil
	}
	u.note("Press Enter without typing or give a wrong answer to cancel.")
	allowed := "M"
	if p.Cached {
		allowed = "R"
		u.option("R", "Restore listed files to the server folder", blue)
		if p.CanPurge {
			allowed += "P"
			u.option("P", "Permanently delete listed cached files (cannot undo)", coral)
		}
	} else {
		u.option("M", "Move listed files to the cache", blue)
	}
	key, err := u.cleanupInput("1/3  Type the action letter")
	key = strings.ToUpper(key)
	if err != nil || len(key) != 1 || !strings.Contains(allowed, key) {
		return "", err
	}
	name := filepath.Base(root)
	answer, err := u.cleanupInput("2/3  Type the folder name exactly: " + name)
	if err != nil || answer != name || answer == "" {
		return "", err
	}
	digits, err := code()
	if err != nil {
		return "", err
	}
	action := map[string]string{"P": "PERMANENTLY DELETE", "M": "MOVE TO CACHE", "R": "RESTORE"}[key]
	answer, err = u.cleanupInput("3/3  " + action + " - type " + digits + " to confirm")
	if err != nil || answer != digits || answer == "" {
		return "", err
	}
	return key, nil
}

func (u *terminal) cleanup(ctx context.Context, root string) error {
	u.page()
	u.section("CLEANUP", "Files extracted from an old server ZIP", aqua)
	u.field("Server", root)
	u.field("Cache", filepath.Join(root, legacyzip.Cache))
	u.warning("Stop the server before making changes. Keep it stopped until finished.")
	u.note("Cached files can be restored. Permanent deletion requires at least 30 days.")
	u.note("Nothing expires automatically. Return here to delete files manually.")
	before, err := cleanupRecord(root)
	if err != nil {
		u.problem(u.out, err)
		return nil
	}
	p, err := legacyzip.Preview(root)
	if err != nil {
		u.problem(u.out, err)
		return nil
	}
	if p.Version != "" {
		u.field("Old ZIP", p.Version)
	}
	if p.Cached {
		u.field("Purge after", p.PurgeAfter.Local().Format(time.RFC3339))
	}
	if p.Purging {
		u.warning("Interrupted purge. Only the remaining listed files are available.")
	}
	for _, file := range p.Files {
		u.field("File", file)
	}
	for _, file := range p.Skipped {
		u.field("Skipped", file)
	}
	if len(p.Files) == 0 {
		u.note("No eligible files. Returning to setup.")
		return nil
	}
	key, err := u.confirmCleanup(root, p, cleanupCode)
	if err != nil {
		return err
	}
	if key == "" {
		u.note("Cleanup cancelled. Returning to setup.")
		return nil
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	after, err := cleanupRecord(root)
	if err == nil && before != after {
		err = errors.New("installation record changed during review")
	}
	if err == nil {
		err = legacyzip.Apply(root, p, key)
	}
	if err != nil {
		u.problem(u.out, err)
		u.warning("Cleanup failed. Check the files before trying again.")
		return nil
	}
	switch key {
	case "M":
		u.success("Files moved to cache. Choose C to restore them.")
	case "R":
		u.success("Files restored to the server folder.")
	case "P":
		u.success("Cached files permanently deleted.")
	}
	return nil
}
