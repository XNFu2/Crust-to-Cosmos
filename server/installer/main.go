// The CTC server installer is a line-oriented terminal application. It never
// executes install scripts from a release or starts the server.
package main

import (
	"bufio"
	"context"
	"errors"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"path/filepath"
	"runtime"
	"strings"

	"ctc/installer/internal/fetch"
	"ctc/installer/internal/selfupdate"
	"ctc/installer/internal/swap"
	"ctc/installer/internal/txn"
)

const version = selfupdate.Current

func parse(args []string) (options, error) {
	var o options
	f := flag.NewFlagSet("ctc-server", flag.ContinueOnError)
	f.Usage = func() {
		fmt.Fprintln(f.Output(), "CTC server installer "+version+"\nRun without arguments for interactive setup. With arguments, preview is the default.")
		fmt.Fprintln(f.Output(), "Use --check-installer alone for a read-only installer update check.")
		f.PrintDefaults()
	}
	f.StringVar(&o.target, "target", "", "server directory (required without prompts)")
	f.StringVar(&o.source, "source", "", "trusted HTTPS directory, local update folder or Server-Installer.zip")
	f.StringVar(&o.clientZIP, "client-zip", "", "optionally reuse matching third-party mods from a Client-Full ZIP")
	f.BoolVar(&o.save, "save-source", false, "remember this update directory after confirmation")
	f.BoolVar(&o.interactive, "interactive", false, "show prompts and ask before writing")
	f.BoolVar(&o.apply, "apply", false, "apply changes after stopping the server and backing it up")
	f.BoolVar(&o.recover, "recover", false, "inspect an interrupted file update; add --apply to roll it back")
	f.BoolVar(&o.retryLoader, "retry-neoforge", false, "retry only NeoForge for a saved pack, without contacting the pack source")
	f.BoolVar(&o.filesOnly, "files-only", false, "sync pack files without installing NeoForge")
	f.BoolVar(&o.keepLocal, "keep-local", false, "on managed upgrades, keep local differing config/kubejs files instead of replacing them")
	f.StringVar(&o.previous, "previous", "", "path to the previous server-manifest.json for an untracked server")
	f.BoolVar(&o.adopt, "adopt", false, "adopt a reviewed manual installation without removing unknown mods")
	f.StringVar(&o.expect, "expect-version", "", "require this exact pack version")
	f.Func("pack-version", "select a listed pack `version`, e.g. 0.3.0-beta (default: latest)", func(v string) error {
		if !canonicalVersion(v) {
			return errors.New("expected a pack version such as 0.3.0-beta")
		}
		o.pick.Version = v
		return nil
	})
	f.IntVar(&o.threads, "threads", 8, "concurrent mod transfers (1 to 32)")
	f.BoolVar(&o.noColor, "no-color", false, "plain text without color or animated progress")
	f.BoolVar(&o.verbose, "verbose", false, "show each planned file change")
	if err := f.Parse(args); err != nil {
		return o, err
	}
	if len(args) == 0 || (len(args) == 1 && o.noColor) {
		o.interactive = true
	}
	switch {
	case f.NArg() != 0:
		return o, errors.New("unexpected argument; use --help for usage")
	case o.interactive && o.apply:
		return o, errors.New("choose --interactive or --apply")
	case o.threads < 1 || o.threads > 32:
		return o, errors.New("--threads must be between 1 and 32")
	case o.target == "" && !o.interactive:
		return o, errors.New("specify --target or use --interactive")
	case o.adopt && o.previous != "":
		return o, errors.New("use either --adopt or --previous")
	case o.retryLoader && (o.target == "" || o.recover || o.filesOnly || o.previous != "" || o.adopt || o.clientZIP != "" ||
		o.save || o.source != "" || o.pick.Version != "" || o.keepLocal):
		return o, errors.New("use --retry-neoforge with --target and optional --apply or --interactive, without a pack source or version")
	case o.save && o.source == "":
		return o, errors.New("use --save-source with --source DIRECTORY")
	case o.recover && (o.source != "" || o.save || o.previous != "" || o.adopt || o.expect != "" || o.clientZIP != "" || o.pick.Version != "" || o.keepLocal):
		return o, errors.New("recovery is local; specify only --target and --recover with optional --apply")
	}
	return o, nil
}

func run(ctx context.Context, ui *terminal, o options) error {
	ui.ctx = ctx
	ui.title()
	if o.interactive && (o.target == "" || (!o.recover && !o.retryLoader && o.source == "")) {
		cwd, err := os.Getwd()
		if err != nil {
			return err
		}
		if ui.keyboard && !o.recover {
			exe, _ := os.Executable()
			return setup(ctx, ui, o, cwd, nearbyFeed(exe))
		}
		folder := filepath.Join(cwd, "CTC-Server")
		if hasRecord(cwd) || (interruptedInstall(cwd) && suggestedTarget(cwd) == cwd) {
			folder = cwd
		}
		if err := readSetupStream(ui, &o, folder); err != nil {
			return err
		}
	}
	return review(ctx, ui, o)
}

func hasRecord(dir string) bool {
	for _, name := range []string{stateName, ".ctc/updating/pending.json", ".ctc/neoforge-installing.json"} {
		if _, e := os.Lstat(filepath.Join(dir, name)); e == nil {
			return true
		}
	}
	return false
}

func review(ctx context.Context, ui *terminal, o options) error {
	root, err := targetPath(o.target)
	if err != nil {
		return err
	}
	if !ui.menu {
		ui.field("Target", root)
	}
	pending, err := txn.Pending(root)
	if err != nil {
		return err
	}
	if pending || o.recover {
		ui.page()
		if ui.menu {
			ui.field("Target", root)
		}
		ui.heading("RECOVERY")
		if !pending {
			ui.note("No interrupted file update found.")
			return nil
		}
		ui.note("An interrupted file update was found. Keep the server stopped.")
		if !o.recover && (!o.interactive || !ui.keyboard) {
			return errors.New("update interrupted; use --recover to inspect it, then --recover --apply to roll back")
		}
		if !o.apply {
			if !o.interactive {
				ui.note("Preview only. Add --apply to restore managed files.")
				return nil
			}
			yes, err := ui.reviewChoice("Restore the previous managed files?")
			if err != nil {
				return err
			}
			if !yes {
				ui.note("Cancelled.")
				return nil
			}
		}
		if err := ctx.Err(); err != nil {
			return err
		}
		if err := recoverFiles(root); err != nil {
			return err
		}
		ui.success("Recovery complete. Run the installer again to check for updates.")
		return nil
	}
	if o.retryLoader {
		if !hasLoaderMarker(root) {
			return ui.preflight(errors.New("no pending NeoForge setup in this folder"))
		}
		if _, err := txn.Safe(root, stateName); err != nil {
			return ui.preflight(err)
		}
		o.source = filepath.Join(root, ".ctc")
	} else if o.source == "" {
		o.source, err = existingSource(root)
		if err != nil {
			return ui.preflight(err)
		}
	}
	src, err := parseSource(o.source)
	if err != nil {
		return ui.preflight(err)
	}
	if o.save {
		if _, err := sourceToSave(root, src); err != nil {
			return ui.preflight(err)
		}
	}
	if o.pick.Version != "" {
		src, err = src.forVersion(ctx, &o.pick)
		if err != nil {
			return ui.preflight(err)
		}
	}
	if !ui.menu {
		ui.field("Source", src.location)
	}
	raw, err := src.read(ctx, manifestName, maxJSON)
	if err != nil {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if ui.menu {
			ui.warning("Could not read the version from the selected source.")
			return ui.preflight(err)
		}
		return fmt.Errorf("cannot load %s: %w. Check the source or select a local installer ZIP", manifestName, err)
	}
	if o.pick.Version != "" && digest(raw) != o.pick.SHA256 {
		return ui.preflight(fmt.Errorf("manifest checksum mismatch for %s. Refresh the version list and retry", o.pick.Version))
	}
	m, err := parseManifest(raw, true)
	if err != nil {
		return ui.preflight(err)
	}
	if o.pick.Version != "" && m.Version != o.pick.Version {
		return ui.preflight(fmt.Errorf("selected %s, found %s", o.pick.Version, m.Version))
	}
	m, raw, err = applyEmbeddedBridge(m, raw)
	if err != nil {
		return ui.preflight(err)
	}
	p, err := makePlan(root, o, m)
	if err != nil {
		return ui.preflight(err)
	}
	if ui.menu {
		ui.page()
		ui.gap()
		ui.field("Target", root)
		ui.field("Source", src.location)
	}
	ui.preview(p, m, o)
	if o.clientZIP != "" {
		ui.field("Client ZIP", o.clientZIP+" (optional mod source)")
	}
	if len(p.conflicts) > 0 {
		return ui.preflight(errors.New("local changes conflict with this release; back up and review the listed files before retrying"))
	}
	if !p.needsSync() && !o.save {
		ui.success("Already up to date. No changes needed.")
		return ui.finish(root, m, "", 0)
	}
	if !o.apply && !o.interactive {
		ui.note("Preview only. Use --interactive to confirm or --apply to proceed.")
		return nil
	}
	if p.loader == "manual" {
		ui.warning("Custom or incomplete NeoForge detected. Only managed pack files will be updated.")
	}
	if o.save {
		ui.note("Remember the selected update folder in .ctc/source.txt.")
	}
	if o.interactive {
		prompt := "Install the selected version?"
		if p.installLoader && !p.needsFiles() {
			prompt = "Server stopped. Finish NeoForge setup for this pack?"
		} else if p.action != "Install" || p.loader == "manual" {
			ui.warning("Backups here cover changed managed files only, never worlds.")
			prompt = "Server stopped and fully backed up. Proceed?"
		}
		if p.stateHash != "" && !o.keepLocal && p.keepableOverwrites() > 0 {
			keepable := p.keepableOverwrites()
			choice, err := ui.reviewUpdateChoice(prompt, keepable)
			if err != nil {
				return err
			}
			if choice == "N" {
				ui.note("Cancelled. No changes made.")
				return nil
			}
			if choice == "K" {
				o.keepLocal = true
				p, err = makePlan(root, o, m)
				if err != nil {
					return ui.preflight(err)
				}
				if len(p.conflicts) > 0 {
					return ui.preflight(errors.New("target changed after preview; check the folder and retry"))
				}
				ui.note("Keeping %d local differing config/kubejs file(s); syncing remaining updates.", keepable)
			}
		} else {
			yes, err := ui.reviewChoice(prompt)
			if err != nil {
				return err
			}
			if !yes {
				ui.note("Cancelled. No changes made.")
				return nil
			}
		}
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	ui.page()
	ui.heading("SYNC")
	if ui.menu {
		ui.field("Target", root)
		ui.field("Version", m.Version)
	}
	backup, err := p.execute(ctx, ui, root, src, m, raw, o)
	if err != nil {
		return err
	}
	return ui.finish(root, m, backup, len(p.overwrites))
}

func entry() int {
	if handled, code := swap.Helper(); handled {
		return code
	}
	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--version" {
		fmt.Println("CTC Server Installer " + editionVersion + " " + runtime.GOOS + " " + runtime.GOARCH)
		return 0
	}
	if len(args) == 1 && args[0] == "--check-installer" {
		ch := defaultChannel()
		fetch.ConfigureNetwork()
		m, err := checkInstaller(context.Background(), ch, manualLimit)
		if err != nil {
			fmt.Fprintln(os.Stderr, "Installer check:", err)
			return 1
		}
		fmt.Printf("CTC Server Installer %s / Signed %s version %s\n", editionVersion, ch.Name, ch.ExpectedVersion(m.Version))
		if version != m.Version {
			fmt.Println("Open the installer and select U to review this update.")
		}
		return 0
	}
	o, err := parse(args)
	if errors.Is(err, flag.ErrHelp) {
		return 0
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "Error:", err)
		return 2
	}
	fetch.ConfigureNetwork()
	ui := &terminal{input: bufio.NewReader(os.Stdin), out: os.Stdout}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt)
	defer cancel()
	_, disabled := os.LookupEnv("NO_COLOR")
	restore := configureConsole(ui, len(args) == 0, !disabled && !o.noColor && !strings.EqualFold(os.Getenv("TERM"), "dumb"))
	defer restore()
	if o.interactive && ui.keyboard && !o.recover && !o.retryLoader && (o.target == "" || o.source == "") {
		ui.startInstallerCheck(ctx, checkInstaller)
	}
	err = run(ctx, ui, o)
	code := 0
	if err != nil {
		ui.problem(os.Stderr, err)
		code = 1
	}
	if !ui.quit && ctx.Err() == nil && len(args) == 0 && runtime.GOOS == "windows" && ui.private {
		ui.prompt("Press Enter to close", "")
	}
	return code
}
func main() { os.Exit(entry()) }
