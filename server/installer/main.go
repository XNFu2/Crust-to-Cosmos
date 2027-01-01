// CTC Server Installer v2.0.1: clean, pragmatic server installer and updater for Crust to Cosmos.
package main

import (
	"bufio"
	"context"
	"errors"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"runtime"
	"strings"
	"time"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/migrate"
	"ctc/installer/internal/netx"
	"ctc/installer/internal/selfupdate"
	"ctc/installer/internal/state"
	"ctc/installer/internal/syncer"
)

const (
	version               = selfupdate.Current
	defaultThreads        = 8
	startupCheckTimeout   = 5 * time.Second
	manualCheckTimeout    = 15 * time.Second
	updateDownloadTimeout = 5 * time.Minute
)

type options struct {
	target     string
	source     string
	pick       manifest.ReleaseEntry
	clientZIP  string
	javaPath   string
	apply      bool
	filesOnly  bool
	keepLocal  bool
	recover    bool
	saveSource bool // internal: set only by interactive menu when user picks a custom source
}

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

func parseArgs(args []string) (options, error) {
	var o options
	f := flag.NewFlagSet("ctc-server-installer", flag.ContinueOnError)
	f.Usage = func() {
		fmt.Fprintf(f.Output(), "CTC Server Installer %s\n", editionVersion)
		fmt.Fprintln(f.Output(), "Run with no arguments for interactive mode. With arguments, preview is the default.")
		f.PrintDefaults()
	}
	f.StringVar(&o.target, "target", "", "server directory")
	f.BoolVar(&o.apply, "apply", false, "apply changes (without this flag, preview only)")
	f.StringVar(&o.source, "source", "", "HTTPS feed URL or local feed directory")
	f.Func("pack-version", "select a listed pack version (e.g. 0.3.2-beta)", func(v string) error {
		if !manifest.CanonicalVersion(v) {
			return errors.New("expected a pack version such as 0.3.2-beta")
		}
		o.pick.Version = v
		return nil
	})
	f.BoolVar(&o.filesOnly, "files-only", false, "sync pack files without installing/upgrading NeoForge")
	f.StringVar(&o.javaPath, "java", "", "path to a 64-bit Java 21+ executable")
	f.StringVar(&o.clientZIP, "client-zip", "", "reuse matching mods from a Client-Full or Prism-Full ZIP")
	f.BoolVar(&o.keepLocal, "keep-local", false, "keep local differing config/kubejs files on update")
	f.BoolVar(&o.recover, "recover", false, "roll back an interrupted update (add --apply to execute)")

	if err := f.Parse(args); err != nil {
		return o, err
	}
	if f.NArg() != 0 {
		return o, errors.New("unexpected positional argument; see --help")
	}
	if len(args) > 0 && o.target == "" {
		return o, errors.New("specify --target or run without arguments for interactive mode")
	}
	return o, nil
}

func executeReview(ctx context.Context, u *terminal, o options, fromMenu bool) error {
	root, err := syncer.ValidateTarget(o.target)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}
	if !fromMenu {
		u.field("Target", root)
	}

	// Read-only state loading (never mutates a v1 directory during preview).
	var st state.State
	var willMigrate bool
	var loaded bool
	st, loaded, err = state.Load(root)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}
	if !loaded && migrate.Needed(root) {
		st, willMigrate, err = migrate.PreviewV1(root)
		if err != nil {
			return maybeBack(u, fromMenu, err)
		}
	}

	// Recovery flow for interrupted v2 update.
	if st.PendingBackup != "" || o.recover {
		u.section("RECOVERY")
		if st.PendingBackup == "" {
			u.ok("No interrupted update found.")
			return nil
		}
		u.warn("Interrupted update found (backup: %s).", st.PendingBackup)
		if !o.apply && !fromMenu {
			u.note("Preview only. Re-run with --recover --apply to roll back.")
			return nil
		}
		if fromMenu {
			yes, err := u.confirm("Roll back to the backed-up files now?")
			if err != nil {
				return err
			}
			if !yes {
				return errBack
			}
		}
		if err := syncer.Rollback(root); err != nil {
			return err
		}
		u.ok("Rollback complete.")
		return nil
	}

	sourceStr := o.source
	if sourceStr == "" {
		if st.Source != "" {
			sourceStr = st.Source
		} else {
			sourceStr = syncer.DefaultSource
		}
	}
	src, err := syncer.ParseSource(sourceStr)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}
	if o.pick.Version != "" {
		var resolved manifest.ReleaseEntry
		src, resolved, err = src.ForVersion(ctx, o.pick)
		if err != nil {
			return maybeBack(u, fromMenu, err)
		}
		o.pick = resolved
	}
	if !fromMenu {
		u.field("Source", src.Location)
	}

	rawManifest, err := src.ReadFile(ctx, manifest.ManifestFile, manifest.MaxJSONSize)
	if err != nil {
		return maybeBack(u, fromMenu, fmt.Errorf("cannot load %s: %w", manifest.ManifestFile, err))
	}
	if o.pick.SHA256 != "" && manifest.SHA256Hex(rawManifest) != o.pick.SHA256 {
		return maybeBack(u, fromMenu, fmt.Errorf("manifest SHA-256 mismatch for %s; refresh version list and retry", o.pick.Version))
	}
	m, err := manifest.ParseManifest(rawManifest)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}
	if o.pick.Version != "" && m.Version != o.pick.Version {
		return maybeBack(u, fromMenu, fmt.Errorf("selected version %s, got %s", o.pick.Version, m.Version))
	}
	m, err = applyEmbeddedBridge(m, rawManifest)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}

	sopt := syncer.Options{
		FilesOnly: o.filesOnly,
		KeepLocal: o.keepLocal,
		Adopt:     true,
		ClientZIP: o.clientZIP,
		JavaPath:  o.javaPath,
		Threads:   defaultThreads,
		SaveSrc:   o.saveSource,
	}
	if st.Installed != nil && st.Installed.Version != "" {
		targetMotd, err := syncer.ResolveTargetMotd(ctx, root, src, m)
		if err != nil {
			return maybeBack(u, fromMenu, err)
		}
		sopt.TargetMotd = targetMotd
	}
	p, err := syncer.BuildPlan(root, st, m, sopt)
	if err != nil {
		return maybeBack(u, fromMenu, err)
	}

	u.preview(p, m, willMigrate)

	if !p.NeedsSync() && !o.saveSource && !willMigrate {
		u.ok("Already up to date.")
		u.finish(root, m, "")
		return nil
	}

	if !o.apply && !fromMenu {
		u.note("Preview only. Add --apply to proceed (stop the server and back up your world first).")
		return nil
	}

	if fromMenu {
		keepable := p.KeepableOverwrites()
		if p.Managed && !sopt.KeepLocal && keepable > 0 {
			u.gap()
			u.optionHighlight("Y", "Confirm (back up local changes and update)")
			u.option("K", fmt.Sprintf("Confirm and keep %d local differing config/kubejs file(s)", keepable))
			u.optionMuted("B", "Back")
			u.optionMuted("N", "Cancel")
			ans, err := u.choice("Select", "YKBN", "N")
			if err != nil {
				return err
			}
			switch ans {
			case "N":
				u.note("Cancelled.")
				return nil
			case "B":
				return errBack
			case "K":
				sopt.KeepLocal = true
				p, err = syncer.BuildPlan(root, st, m, sopt)
				if err != nil {
					return maybeBack(u, fromMenu, err)
				}
			}
		} else {
			u.gap()
			u.optionHighlight("Y", "Confirm (make sure the server is stopped and backed up)")
			u.optionMuted("B", "Back")
			u.optionMuted("N", "Cancel")
			ans, err := u.choice("Select", "YBN", "N")
			if err != nil {
				return err
			}
			if ans == "B" {
				return errBack
			}
			if ans != "Y" {
				u.note("Cancelled.")
				return nil
			}
		}
	}

	// Perform one-shot v1 -> v2 migration only after confirmation / --apply.
	if willMigrate {
		u.note("Migrating legacy v1 .ctc/ layout to v2...")
		res, err := migrate.MigrateIfNeeded(root)
		if err != nil {
			return err
		}
		for _, note := range res.Notes {
			u.note("  - %s", note)
		}
		st, _, err = state.Load(root)
		if err != nil {
			return err
		}
	}

	u.section("APPLYING")
	hooks := syncer.Hooks{
		Note:     u.note,
		Warn:     u.warn,
		Progress: u.progress(),
		Slow:     u.slow,
		Out:      u.out,
		Embedded: embeddedBridgeFile,
	}
	backup, err := p.Apply(ctx, root, st, src, m, sopt, hooks)
	if err != nil {
		return err
	}
	u.finish(root, m, backup)
	return nil
}

func maybeBack(u *terminal, fromMenu bool, err error) error {
	if fromMenu {
		u.problem(u.out, err)
		return errBack
	}
	return err
}

func entry() int {
	selfupdate.CleanupStaleBackup()

	args := os.Args[1:]
	if len(args) == 1 && args[0] == "--version" {
		fmt.Println("CTC Server Installer " + editionVersion + " " + runtime.GOOS + " " + runtime.GOARCH)
		return 0
	}

	o, err := parseArgs(args)
	if errors.Is(err, flag.ErrHelp) {
		return 0
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "Error:", err)
		return 2
	}

	netx.ConfigureNetwork()
	ui := &terminal{input: bufio.NewReader(os.Stdin), out: os.Stdout}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt)
	defer cancel()

	_, noColorEnv := os.LookupEnv("NO_COLOR")
	allowColor := !noColorEnv && !strings.EqualFold(os.Getenv("TERM"), "dumb")
	restore := configureConsole(ui, len(args) == 0, allowColor)
	defer restore()

	ui.header()

	if len(args) == 0 && ui.keyboard {
		ready := make(chan string, 1)
		ui.updateNotice = ready
		ch := defaultChannel()
		go func() {
			m, err := checkInstaller(ctx, ch, startupCheckTimeout)
			if err == nil && m.Version != version {
				ready <- m.Version
			}
		}()
		cwd, err := os.Getwd()
		if err != nil {
			ui.problem(os.Stderr, err)
			return 1
		}
		err = ui.runInteractiveMenu(ctx, o, cwd, nearbyFeed())
		if err != nil {
			ui.problem(os.Stderr, err)
			pauseIfNeeded(ui, ctx)
			return 1
		}
		pauseIfNeeded(ui, ctx)
		return 0
	}

	if len(args) == 0 {
		cwd, err := os.Getwd()
		if err != nil {
			ui.problem(os.Stderr, err)
			return 1
		}
		o.target, err = ui.prompt("Server folder", suggestTarget(cwd))
		if err != nil {
			ui.problem(os.Stderr, err)
			return 1
		}
	}

	err = executeReview(ctx, ui, o, false)
	if err != nil {
		ui.problem(os.Stderr, err)
		pauseIfNeeded(ui, ctx)
		return 1
	}
	pauseIfNeeded(ui, ctx)
	return 0
}

func pauseIfNeeded(ui *terminal, ctx context.Context) {
	if ui.pauseOnExit && !ui.quit && ctx.Err() == nil {
		_, _ = ui.prompt("Press Enter to exit", "")
	}
}

func main() { os.Exit(entry()) }
