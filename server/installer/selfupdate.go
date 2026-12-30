package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"time"

	"ctc/installer/internal/selfupdate"
	"ctc/installer/internal/swap"
)

const (
	startupLimit  = 2 * time.Second
	manualLimit   = 8 * time.Second
	downloadLimit = 3 * time.Minute
)

type inspector func(context.Context, time.Duration) (selfupdate.Manifest, error)

func checkInstaller(parent context.Context, limit time.Duration) (selfupdate.Manifest, error) {
	ctx, cancel := context.WithTimeout(parent, limit)
	defer cancel()
	return selfupdate.Check(ctx, selfupdate.Source, selfupdate.PublicKey, version)
}

// Only the input loop writes to the terminal. The single buffered result never
// holds up setup or exit, even when the menu has already been dismissed.
func (u *terminal) startInstallerCheck(ctx context.Context, check inspector) {
	ready := make(chan string, 1)
	u.updateNotice = ready
	go func() {
		m, err := check(ctx, startupLimit)
		if err == nil && m.Version != version {
			ready <- m.Version
		}
	}()
}

func (u *terminal) installerOption() {
	if bridgeBundled {
		return
	}
	select {
	case next := <-u.updateNotice:
		u.available, u.updateNotice = next, nil
	default:
	}
	if u.available != "" {
		u.option("U", "Update installer  "+version+"  ->  "+u.available, green)
	} else {
		u.option("U", "Check for installer updates", blue)
	}
}

func (u *terminal) announceInstaller(next string) {
	u.available, u.updateNotice = next, nil
	if u.setupDefault == "" {
		return
	}
	msg := "Installer " + printable(next) + " available  /  U to review"
	// Use the blank line above the prompt. Never replace an in-progress read.
	if u.live && u.color && u.columns() > len(msg)+4 {
		fmt.Fprint(u.out, "\x1b7\x1b[1A\r   "+u.tint(green, msg)+"\x1b8")
	} else {
		u.gap()
		u.success(msg)
		fmt.Fprintf(u.out, "   Select [%s] > ", u.setupDefault)
	}
}

func (u *terminal) updateInstaller(ctx context.Context, check inspector, apply func(context.Context, selfupdate.Manifest) error) error {
	if bridgeBundled {
		u.page()
		u.section("INSTALLER", "Bridge edition", blue)
		u.field("Current", version+"-bridge")
		u.note("The Bridge edition is distributed separately and will not overwrite itself from installer-stable.")
		return nil
	}
	u.page()
	u.section("INSTALLER", "Check for updates", blue)
	u.field("Current", version)
	u.note("Checking the signed stable channel...  (8 s limit)")
	m, err := check(ctx, manualLimit)
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if err != nil {
		if errors.Is(err, context.DeadlineExceeded) {
			u.warning("Check timed out. Try U again later.")
		} else {
			u.warning("%v. Try U again later.", err)
		}
		return nil
	}
	u.available = ""
	if m.Version == version {
		u.success("Your installer is up to date.")
		return nil
	}
	name := selfupdate.Filename()
	if name == "" {
		u.warning("Unsupported installer platform.")
		return nil
	}
	u.available = m.Version
	u.field("Available", m.Version)
	u.field("Download", fmt.Sprintf("%s  /  %.2f MiB", name, float64(m.Files[name].Size)/(1<<20)))
	for _, change := range m.Changes {
		u.note("- %s", change)
	}
	u.gap()
	u.note("Keeps a .previous- backup beside this program and restarts it.")
	u.note("Server files are unchanged. Unsaved menu choices will reset.")
	u.option("Y", "Download, verify and restart", green)
	u.option("B", "Back to setup", secondary)
	key, err := u.choice("Select", "YBN", "B")
	if err != nil {
		return err
	}
	if key != "Y" {
		u.page()
		return nil
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	u.note("Downloading %s and verifying SHA-256...", name)
	if err := apply(ctx, m); err != nil {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		u.warning("Installer update failed: %v", err)
		return nil
	}
	// Windows has acknowledged the handoff and is waiting for the parent
	// process to exit. On Linux a successful exec never returns here.
	u.quit = true
	u.success("Verified. Restarting the installer...")
	return nil
}

func installUpdate(parent context.Context, m selfupdate.Manifest) error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	ctx, cancel := context.WithTimeout(parent, downloadLimit)
	defer cancel()
	staged, err := selfupdate.Download(ctx, selfupdate.Source, m, filepath.Dir(exe))
	if err != nil {
		return err
	}
	digest := m.Files[selfupdate.Filename()].SHA256
	if err = parent.Err(); err == nil {
		err = swap.Install(staged, digest, m.Version)
	}
	if err != nil {
		return errors.Join(err, swap.Discard(staged, digest))
	}
	return nil
}
