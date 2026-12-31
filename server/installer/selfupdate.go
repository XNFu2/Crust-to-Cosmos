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

type inspector func(context.Context, selfupdate.Channel, time.Duration) (selfupdate.Manifest, error)

func defaultChannel() selfupdate.Channel {
	if bridgeBundled {
		return selfupdate.Bridge
	}
	return selfupdate.Stable
}

func alternateChannel() selfupdate.Channel {
	if bridgeBundled {
		return selfupdate.Stable
	}
	return selfupdate.Bridge
}

func checkInstaller(parent context.Context, ch selfupdate.Channel, limit time.Duration) (selfupdate.Manifest, error) {
	ctx, cancel := context.WithTimeout(parent, limit)
	defer cancel()
	return selfupdate.CheckChannel(ctx, ch.Source, selfupdate.PublicKey, version, ch)
}

// Only the input loop writes to the terminal. The single buffered result never
// holds up setup or exit, even when the menu has already been dismissed.
func (u *terminal) startInstallerCheck(ctx context.Context, check inspector) {
	ready := make(chan string, 1)
	u.updateNotice = ready
	ch := defaultChannel()
	go func() {
		m, err := check(ctx, ch, startupLimit)
		if err == nil && m.Version != version {
			ready <- m.Version
		}
	}()
}

func (u *terminal) installerOption() {
	select {
	case next := <-u.updateNotice:
		u.available, u.updateNotice = next, nil
	default:
	}
	if u.available != "" {
		u.option("U", "Update installer  "+editionVersion+"  ->  "+defaultChannel().ExpectedVersion(u.available), green)
	} else {
		u.option("U", "Check for installer updates / switch edition", blue)
	}
}

func (u *terminal) announceInstaller(next string) {
	u.available, u.updateNotice = next, nil
	if u.setupDefault == "" {
		return
	}
	msg := "Installer " + printable(defaultChannel().ExpectedVersion(next)) + " available  /  U to review"
	// Use the blank line above the prompt. Never replace an in-progress read.
	if u.live && u.color && u.columns() > len(msg)+4 {
		fmt.Fprint(u.out, "\x1b7\x1b[1A\r   "+u.tint(green, msg)+"\x1b8")
	} else {
		u.gap()
		u.success(msg)
		fmt.Fprintf(u.out, "   Select [%s] > ", u.setupDefault)
	}
}

func (u *terminal) applyUpdate(ctx context.Context, ch selfupdate.Channel, m selfupdate.Manifest, apply func(context.Context, selfupdate.Channel, selfupdate.Manifest) error) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	name := ch.Filename()
	u.note("Downloading %s and verifying SHA-256...", name)
	if err := apply(ctx, ch, m); err != nil {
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

func (u *terminal) updateInstaller(ctx context.Context, check inspector, apply func(context.Context, selfupdate.Channel, selfupdate.Manifest) error) error {
	cur := defaultChannel()
	alt := alternateChannel()
	u.page()
	u.section("INSTALLER", "Updates & edition", blue)
	u.field("Current", editionVersion+" ("+cur.Name+")")
	u.note("Checking the signed %s channel...  (8 s limit)", cur.Name)
	m, err := check(ctx, cur, manualLimit)
	if ctx.Err() != nil {
		return ctx.Err()
	}
	hasUpdate := false
	if err != nil {
		if errors.Is(err, context.DeadlineExceeded) {
			u.warning("Check timed out. You can try U again later or switch editions below.")
		} else {
			u.warning("%v. You can try U again later or switch editions below.", err)
		}
	} else if m.Version == version {
		u.available = ""
		u.success("Your installer is up to date.")
	} else {
		name := cur.Filename()
		if name == "" {
			u.warning("Unsupported installer platform.")
		} else {
			hasUpdate = true
			u.available = m.Version
			u.field("Available", cur.ExpectedVersion(m.Version))
			u.field("Download", fmt.Sprintf("%s  /  %.2f MiB", name, float64(m.Files[name].Size)/(1<<20)))
			for _, change := range m.Changes {
				u.note("- %s", change)
			}
		}
	}
	u.gap()
	u.note("Updates keep a .previous- backup beside this program and restart it.")
	u.note("Server files are unchanged. Unsaved menu choices will reset.")
	allowed := "SBN"
	if hasUpdate {
		u.option("Y", "Update to "+cur.ExpectedVersion(m.Version)+" ("+cur.Name+")", green)
		allowed = "Y" + allowed
	}
	if bridgeBundled {
		u.option("S", "Switch to Standard edition (without Bridge)", blue)
	} else {
		u.option("S", "Switch to Bridge edition (includes MC Dev Bridge Data)", blue)
	}
	u.option("B", "Back to setup", secondary)
	key, err := u.choice("Select", allowed, "B")
	if err != nil {
		return err
	}
	switch key {
	case "Y":
		return u.applyUpdate(ctx, cur, m, apply)
	case "S":
		u.gap()
		u.note("Checking the signed %s channel...  (8 s limit)", alt.Name)
		altM, err := check(ctx, alt, manualLimit)
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if err != nil {
			if errors.Is(err, context.DeadlineExceeded) {
				u.warning("%s channel check timed out. Try again later.", alt.Name)
			} else {
				u.warning("%v. Try again later.", err)
			}
			return nil
		}
		name := alt.Filename()
		if name == "" {
			u.warning("Unsupported installer platform.")
			return nil
		}
		u.field("Target", alt.ExpectedVersion(altM.Version)+" ("+alt.Name+")")
		u.field("Download", fmt.Sprintf("%s  /  %.2f MiB", name, float64(altM.Files[name].Size)/(1<<20)))
		for _, change := range altM.Changes {
			u.note("- %s", change)
		}
		if bridgeBundled {
			u.note("Standard edition excludes MC Dev Bridge Data and follows installer-stable.")
		} else {
			u.note("Bridge edition includes MC Dev Bridge Data 0.3.1 + adapter and follows installer-bridge.")
		}
		u.gap()
		u.option("Y", "Switch edition, verify and restart", green)
		u.option("B", "Back to setup", secondary)
		confirm, err := u.choice("Select", "YBN", "B")
		if err != nil {
			return err
		}
		if confirm != "Y" {
			u.page()
			return nil
		}
		return u.applyUpdate(ctx, alt, altM, apply)
	default:
		u.page()
		return nil
	}
}

func installUpdate(parent context.Context, ch selfupdate.Channel, m selfupdate.Manifest) error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	ctx, cancel := context.WithTimeout(parent, downloadLimit)
	defer cancel()
	staged, err := selfupdate.DownloadChannel(ctx, ch.Source, m, filepath.Dir(exe), ch)
	if err != nil {
		return err
	}
	digest := m.Files[ch.Filename()].SHA256
	if err = parent.Err(); err == nil {
		err = swap.Install(staged, digest, ch.ExpectedVersion(m.Version))
	}
	if err != nil {
		return errors.Join(err, swap.Discard(staged, digest))
	}
	return nil
}
