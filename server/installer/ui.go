package main

import (
	"bufio"
	"context"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"time"
	"unicode"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/manifest"
	"ctc/installer/internal/migrate"
	"ctc/installer/internal/selfupdate"
	"ctc/installer/internal/state"
	"ctc/installer/internal/syncer"
)

type terminal struct {
	input        *bufio.Reader
	out          io.Writer
	live         bool
	keyboard     bool
	color        bool
	rgb          bool
	errColor     bool
	pauseOnExit  bool
	quit         bool
	width        func() int
	updateNotice <-chan string
	available    string
}

// Geology-to-cosmos palette: 16-color ANSI fallback + 24-bit RGB truecolor.
type tone struct {
	ansi int
	rgb  string
}

var (
	tonePaper = tone{97, "226;234;246"}
	toneMuted = tone{90, "140;155;181"}
	toneAqua  = tone{96, "91;226;212"}
	toneAmber = tone{93, "255;186;108"}
	toneSky   = tone{94, "139;178;255"}
	toneMint  = tone{92, "125;228;161"}
	toneCoral = tone{91, "255;125;134"}
	toneRule  = tone{90, "74;89;117"}
)

func (u *terminal) columns() int {
	if u.width != nil {
		return u.width()
	}
	return 0
}

func (u *terminal) paint(t tone, s string) string {
	if !u.color || s == "" {
		return s
	}
	if u.rgb {
		return "\x1b[38;2;" + t.rgb + "m" + s + "\x1b[0m"
	}
	return fmt.Sprintf("\x1b[%dm%s\x1b[0m", t.ansi, s)
}

func (u *terminal) bold(t tone, s string) string {
	if !u.color || s == "" {
		return s
	}
	if u.rgb {
		return "\x1b[1;38;2;" + t.rgb + "m" + s + "\x1b[0m"
	}
	return fmt.Sprintf("\x1b[1;%dm%s\x1b[0m", t.ansi, s)
}

func (u *terminal) pill(t tone, text string) string {
	if !u.color {
		return "[" + text + "]"
	}
	if u.rgb {
		return "\x1b[1;38;2;13;20;33;48;2;" + t.rgb + "m " + text + " \x1b[0m"
	}
	return fmt.Sprintf("\x1b[1;30;%dm %s \x1b[0m", t.ansi+10, text)
}

func (u *terminal) keyBadge(t tone, key string, primary bool) string {
	if !u.color {
		return "[" + key + "]"
	}
	if primary {
		return u.pill(t, key)
	}
	return u.paint(t, "[") + u.bold(t, key) + u.paint(t, "]")
}

func (u *terminal) divider(width int) string {
	if !u.color {
		return strings.Repeat("-", min(max(width, 24), 56))
	}
	return u.paint(toneRule, strings.Repeat("─", min(max(width, 24), 60)))
}

func sanitize(s string) string {
	return strings.Map(func(r rune) rune {
		if unicode.IsControl(r) && r != '\t' {
			return '?'
		}
		return r
	}, s)
}

func (u *terminal) line(s string) { fmt.Fprintln(u.out, "  "+s) }
func (u *terminal) gap()          { fmt.Fprintln(u.out) }
func (u *terminal) note(format string, args ...any) {
	u.line(u.paint(toneMuted, sanitize(fmt.Sprintf(format, args...))))
}
func (u *terminal) warn(format string, args ...any) {
	u.line(u.bold(toneAmber, "!") + " " + u.paint(toneAmber, sanitize(fmt.Sprintf(format, args...))))
}
func (u *terminal) ok(msg string) {
	u.line(u.bold(toneMint, "✓") + " " + u.paint(toneMint, sanitize(msg)))
}
func (u *terminal) field(key, val string) {
	u.line(u.paint(toneMuted, fmt.Sprintf("%-12s", key)) + " " + u.paint(tonePaper, sanitize(val)))
}
func (u *terminal) fieldStyled(key, styledVal string) {
	u.line(u.paint(toneMuted, fmt.Sprintf("%-12s", key)) + " " + styledVal)
}

func (u *terminal) sectionTag(tag, title string, t tone) {
	u.gap()
	if title != "" {
		u.line(u.pill(t, tag) + "  " + u.bold(tonePaper, sanitize(title)))
	} else {
		u.line(u.pill(t, tag))
	}
	ruleWidth := 56
	if w := u.columns(); w > 12 && w-6 < ruleWidth {
		ruleWidth = w - 6
	}
	u.line(u.divider(ruleWidth))
}

func (u *terminal) section(title string) {
	switch title {
	case "RECOVERY":
		u.sectionTag("RECOVERY", "Interrupted update", toneAmber)
	case "APPLYING":
		u.sectionTag("APPLYING", "Updating server files", toneSky)
	case "DONE":
		u.sectionTag("DONE", "Complete", toneMint)
	case "UPDATE SOURCE":
		u.sectionTag("SOURCE", "Choose update source", toneSky)
	case "VERSIONS":
		u.sectionTag("VERSIONS", "Select a pack version", toneAqua)
	case "INSTALLER UPDATE":
		u.sectionTag("INSTALLER", "Updates & edition", toneSky)
	default:
		u.sectionTag(title, "", toneAqua)
	}
}

func (u *terminal) problem(w io.Writer, err error) {
	v := *u
	if w != u.out {
		v.color = u.errColor
		v.rgb = u.rgb && u.errColor
	}
	fmt.Fprintln(w, "\n  "+v.pill(toneCoral, "ERROR")+"  "+v.paint(toneCoral, sanitize(err.Error())))
}

func (u *terminal) header() {
	u.gap()
	editionText := "STANDARD"
	editionTone := toneAqua
	editionPlain := "Standard"
	if bridgeBundled {
		editionText = "BRIDGE"
		editionTone = toneAmber
		editionPlain = "Bridge"
	}
	plat := runtime.GOOS + "/" + runtime.GOARCH
	w := u.columns()
	if !u.color || (w > 0 && w < 58) {
		u.line(u.bold(toneAqua, fmt.Sprintf("Crust to Cosmos Server Installer v%s [%s] (%s)", version, editionPlain, plat)))
		return
	}

	const inner = 54
	titlePlain := "CRUST TO COSMOS"
	subPlain := "Server Installer v" + version
	badgePlain := " " + editionText + " "
	line1Pad := max(0, inner-len(titlePlain)-len(badgePlain)-4)
	line2Right := plat
	line2Pad := max(0, inner-len(subPlain)-len(line2Right)-4)

	top := u.paint(toneRule, "╭"+strings.Repeat("─", inner)+"╮")
	bot := u.paint(toneRule, "╰"+strings.Repeat("─", inner)+"╯")
	side := u.paint(toneRule, "│")

	row1 := side + "  " + u.bold(toneAmber, "CRUST ") + u.bold(toneAqua, "TO ") + u.bold(toneSky, "COSMOS") +
		strings.Repeat(" ", line1Pad) + u.pill(editionTone, editionText) + "  " + side
	row2 := side + "  " + u.paint(tonePaper, subPlain) +
		strings.Repeat(" ", line2Pad) + u.paint(toneMuted, line2Right) + "  " + side

	u.line(top)
	u.line(row1)
	u.line(row2)
	u.line(bot)
}

func (u *terminal) optionPrimary(key, label string) {
	u.line(u.keyBadge(toneAqua, key, true) + "  " + u.bold(tonePaper, label))
}
func (u *terminal) optionHighlight(key, label string) {
	u.line(u.keyBadge(toneMint, key, true) + "  " + u.bold(toneMint, label))
}
func (u *terminal) option(key, label string) {
	u.line(u.keyBadge(toneSky, key, false) + "  " + u.paint(tonePaper, label))
}
func (u *terminal) optionMuted(key, label string) {
	u.line(u.keyBadge(toneMuted, key, false) + "  " + u.paint(toneMuted, label))
}

func (u *terminal) prompt(label, def string) (string, error) {
	promptText := u.paint(tonePaper, sanitize(label))
	if def != "" {
		promptText += " " + u.paint(toneMuted, "["+def+"]")
	}
	chevron := ">"
	if u.color {
		chevron = u.bold(toneAqua, "›")
	}
	fmt.Fprintf(u.out, "\n  %s %s ", promptText, chevron)
	raw, err := u.input.ReadString('\n')
	if err != nil && len(raw) == 0 {
		return "", fmt.Errorf("input ended: %w", err)
	}
	ans := strings.TrimSpace(raw)
	if ans == "" {
		return def, nil
	}
	if len(ans) >= 2 && (ans[0] == '"' || ans[0] == '\'') && ans[len(ans)-1] == ans[0] {
		ans = ans[1 : len(ans)-1]
	}
	return ans, nil
}

func (u *terminal) choice(label, allowed, def string) (string, error) {
	for {
		v, err := u.prompt(label, def)
		if err != nil {
			return "", err
		}
		v = strings.ToUpper(v)
		if len(v) == 1 && strings.Contains(allowed, v) {
			return v, nil
		}
		u.warn("Enter one of: %s", strings.Join(strings.Split(allowed, ""), ", "))
	}
}

func (u *terminal) confirm(question string) (bool, error) {
	v, err := u.prompt(question+" [y/N]", "")
	if err != nil {
		return false, err
	}
	switch strings.ToLower(v) {
	case "y", "yes":
		return true, nil
	default:
		return false, nil
	}
}

func (u *terminal) pollUpdateNotice() {
	if u.updateNotice == nil {
		return
	}
	select {
	case next := <-u.updateNotice:
		u.available = next
		u.updateNotice = nil
	default:
	}
}

func (u *terminal) progress() func(int, int, int, int64) {
	start := time.Now()
	var last time.Time
	dynamic := false
	return func(done, total, fetched int, fetchedBytes int64) {
		if total <= 0 {
			return
		}
		repaint := u.live && u.color
		wait := 3 * time.Second
		if repaint {
			wait = 150 * time.Millisecond
		}
		if done < total && time.Since(last) < wait {
			return
		}
		last = time.Now()
		pct := done * 100 / total
		mib := float64(fetchedBytes) / (1 << 20)
		speed := mib / max(time.Since(start).Seconds(), 0.1)
		const barWidth = 20
		filled := barWidth * done / total
		var msg string
		if u.color {
			bar := u.paint(toneAqua, strings.Repeat("█", filled)) + u.paint(toneRule, strings.Repeat("░", barWidth-filled))
			meta := u.paint(toneMuted, fmt.Sprintf("%d/%d · %d fetched · %.1f MiB · %.1f MiB/s", done, total, fetched, mib, speed))
			msg = fmt.Sprintf("  %s  %s  %s  %s", u.paint(tonePaper, "Mods"), bar, u.bold(toneAqua, fmt.Sprintf("%3d%%", pct)), meta)
		} else {
			bar := "[" + strings.Repeat("#", filled) + strings.Repeat("-", barWidth-filled) + "]"
			msg = fmt.Sprintf("  Mods %s %3d%% (%d/%d, %d fetched, %.1f MiB, %.1f MiB/s)", bar, pct, done, total, fetched, mib, speed)
		}
		if dynamic {
			fmt.Fprint(u.out, "\r\x1b[2K")
		}
		fmt.Fprint(u.out, msg)
		dynamic = repaint && done < total
		if !dynamic {
			u.gap()
		}
	}
}

func (u *terminal) slow(name string, elapsed time.Duration) {
	if u.live && u.color {
		fmt.Fprint(u.out, "\r\x1b[2K")
	}
	u.note("Still downloading %s (%s elapsed)...", name, elapsed.Truncate(time.Second))
}

func (u *terminal) preview(p syncer.Plan, m manifest.Manifest, willMigrate bool) {
	tag := strings.ToUpper(p.Action)
	tagTone := toneSky
	switch p.Action {
	case "Install":
		tagTone = toneAqua
	case "Update", "Repair":
		tagTone = toneSky
	case "Adopt":
		tagTone = toneAmber
	case "Verify":
		tagTone = toneMint
	}
	u.sectionTag(tag, "Review changes", tagTone)

	from := p.FromVersion
	if from == "" {
		from = "not installed"
	}
	u.fieldStyled("Pack", u.paint(toneMuted, from+"  ->  ")+u.bold(toneAqua, m.Version))
	u.field("Minecraft", m.Minecraft)

	loaderDesc, loaderTone := "installed", toneMint
	switch {
	case p.LoaderStatus == loader.StatusInstalled:
		loaderDesc, loaderTone = "installed", toneMint
	case p.InstallLoader && p.LoaderStatus == loader.StatusOutdated:
		loaderDesc, loaderTone = fmt.Sprintf("will upgrade %s -> %s", p.CurrentNeoForge, m.NeoForge), toneAmber
	case p.InstallLoader:
		loaderDesc, loaderTone = "will install", toneAqua
	case p.LoaderStatus == loader.StatusOutdated:
		loaderDesc, loaderTone = fmt.Sprintf("outdated %s, --files-only", p.CurrentNeoForge), toneAmber
	default:
		loaderDesc, loaderTone = "not installed, --files-only", toneMuted
	}
	u.fieldStyled("NeoForge", u.paint(tonePaper, m.NeoForge)+"  "+u.paint(loaderTone, "("+loaderDesc+")"))

	countStyled := func(prefix string, n int, label string, t tone) string {
		if n == 0 {
			return u.paint(toneMuted, fmt.Sprintf("%s%d %s", prefix, n, label))
		}
		return u.paint(t, fmt.Sprintf("%s%d %s", prefix, n, label))
	}
	filesLine := strings.Join([]string{
		countStyled("+", p.Adds, "add", toneMint),
		countStyled("~", p.Replaces, "replace", toneAmber),
		countStyled("-", p.Removes, "remove", toneCoral),
		countStyled("", p.Matched, "matched", toneMint),
	}, u.paint(toneMuted, "  ·  "))
	if !u.color {
		filesLine = fmt.Sprintf("+%d add, ~%d replace, -%d remove, %d matched", p.Adds, p.Replaces, p.Removes, p.Matched)
	}
	u.fieldStyled("Files", filesLine)

	var modCount int
	var modBytes int64
	for _, edit := range p.Edits {
		if edit.Action == syncer.ActionRemove {
			continue
		}
		spec := m.Files[edit.Path]
		if strings.HasPrefix(edit.Path, "mods/") && !spec.Companion && !spec.Archive {
			modCount++
			modBytes += spec.Size
		}
	}
	if modCount > 0 {
		u.fieldStyled("Downloads", u.paint(tonePaper, fmt.Sprintf("%d online mod(s)", modCount))+u.paint(toneMuted, fmt.Sprintf("  ·  up to %.2f MiB", float64(modBytes)/(1<<20))))
	}
	if bridgeBundled && manifest.IsBeta(m.Version) {
		u.fieldStyled("Embedded", u.paint(toneAmber, "MC Dev Bridge Data 0.3.1 + adapter"))
	}
	if len(p.Kept) > 0 {
		u.fieldStyled("Kept local", u.paint(toneMint, fmt.Sprintf("%d file(s)", len(p.Kept))))
	}
	if len(p.LocalOverwrites) > 0 {
		u.fieldStyled("Overwrite", u.paint(toneAmber, fmt.Sprintf("%d local change(s) (backed up first)", len(p.LocalOverwrites))))
	}
	if p.Motd != nil {
		u.fieldStyled("MOTD", u.paint(toneMuted, "server.properties  ->  ")+u.paint(toneAqua, p.Motd.Target))
	}
	if willMigrate {
		u.note("Legacy v1 .ctc/ layout detected; it will be migrated to v2 when applied.")
	}
	for _, w := range p.Warnings {
		u.warn("%s", w)
	}
	if len(p.LocalOverwrites) > 0 {
		u.gap()
		u.warn("Local files differing from the previous manifest (backed up to %s/ before update):", state.BackupsDir)
		limit := min(len(p.LocalOverwrites), 12)
		for _, item := range p.LocalOverwrites[:limit] {
			note := item.Action
			if item.Note != "" {
				note += " - " + item.Note
			}
			u.note("  ! %s (%s)", item.Path, note)
		}
		if limit < len(p.LocalOverwrites) {
			u.note("  ... and %d more", len(p.LocalOverwrites)-limit)
		}
		u.note("Tip: list config/ or kubejs/ paths in %s to always keep them.", state.KeepFile)
	}
}

func (u *terminal) finish(root string, m manifest.Manifest, backup string) {
	status, _, _ := loader.Inspect(root, m.NeoForge)
	u.section("DONE")
	u.fieldStyled("Version", u.bold(toneMint, m.Version))
	if backup != "" {
		u.field("Backup", backup)
	}
	if status == loader.StatusInstalled {
		cmd := "sh run.sh"
		if runtime.GOOS == "windows" {
			cmd = "run.bat"
		}
		u.fieldStyled("Start", u.bold(toneAqua, cmd)+u.paint(toneMuted, "  (from the server folder)"))
		u.note("Review eula.txt before starting the server.")
	} else {
		u.warn("Pack files are updated, but NeoForge %s is not installed yet.", m.NeoForge)
	}
}

var errBack = errors.New("back")

func (u *terminal) runInteractiveMenu(ctx context.Context, o options, cwd, localFeed string) error {
	folder := o.target
	if folder == "" {
		folder = suggestTarget(cwd)
	}
	sourceOverride := o.source

	var localVersion string
	if localFeed != "" {
		if raw, err := os.ReadFile(filepath.Join(localFeed, manifest.ManifestFile)); err == nil {
			if m, err := manifest.ParseManifest(raw); err == nil {
				localVersion = m.Version
			}
		}
	}

	for {
		if err := ctx.Err(); err != nil {
			return err
		}
		u.pollUpdateNotice()

		root, folderErr := syncer.ValidateTarget(folder)
		if folderErr == nil {
			folder = root
		}

		var st state.State
		var v1Pending bool
		statusTitle := "New server"
		statusTone := toneAqua
		if folderErr == nil {
			var loaded bool
			var err error
			if st, loaded, err = state.Load(root); err != nil {
				folderErr = err
			} else if !loaded && migrate.Needed(root) {
				v1Pending = true
				st, _, folderErr = migrate.PreviewV1(root)
			}
		}

		src := sourceOverride
		if src == "" {
			if st.Source != "" {
				src = st.Source
			} else {
				src = syncer.DefaultSource
			}
		}

		switch {
		case folderErr != nil:
			statusTitle, statusTone = "Invalid folder", toneCoral
		case st.PendingBackup != "":
			statusTitle, statusTone = "Recovery needed", toneAmber
		case st.Installed != nil && st.Installed.Version != "":
			statusTitle, statusTone = "Installed "+st.Installed.Version, toneMint
			if v1Pending {
				statusTitle += " (legacy v1 - will migrate on apply)"
				statusTone = toneAmber
			}
		}

		u.sectionTag("SETUP", statusTitle, statusTone)
		u.field("Folder", folder)
		u.field("Source", src)
		if u.available != "" {
			u.ok("Installer update available: v" + defaultChannel().ExpectedVersion(u.available) + " (press U to review)")
		}
		if folderErr != nil {
			u.warn("%v", folderErr)
		}
		u.gap()

		allowed := "RFSUQ"
		def := "R"
		if folderErr != nil {
			def = "F"
		}
		if st.PendingBackup != "" {
			u.optionPrimary("R", "Recover interrupted update")
		} else {
			u.optionPrimary("R", "Review / install / update")
		}
		if localFeed != "" && localVersion != "" && folderErr == nil && st.PendingBackup == "" {
			u.option("L", "Review local feed ("+localVersion+")")
			allowed += "L"
		}
		if folderErr == nil && st.PendingBackup == "" {
			u.option("V", "Choose pack version")
			allowed += "V"
		}
		u.option("F", "Change server folder")
		u.option("S", "Change update source")
		if u.available != "" {
			u.optionHighlight("U", "Update installer -> v"+defaultChannel().ExpectedVersion(u.available))
		} else {
			u.option("U", "Check installer updates / switch edition")
		}
		u.optionMuted("Q", "Quit")

		key, err := u.choice("Select", allowed, def)
		if err != nil {
			return err
		}

		req := o
		switch key {
		case "Q":
			u.quit = true
			u.note("Closed.")
			return nil
		case "F":
			v, err := u.prompt("Server folder (Enter to keep current)", "")
			if err != nil {
				return err
			}
			if v != "" {
				folder = v
				sourceOverride = o.source
			}
			continue
		case "S":
			v, err := u.selectSource(src, st.Source)
			if err != nil {
				return err
			}
			if v != "" {
				sourceOverride = v
			}
			continue
		case "U":
			u.updateNotice = nil
			if err := u.handleSelfUpdate(ctx); err != nil || u.quit {
				return err
			}
			continue
		case "L":
			src = localFeed
		case "V":
			installedVer := ""
			if st.Installed != nil {
				installedVer = st.Installed.Version
			}
			pick, err := u.chooseVersion(ctx, src, installedVer)
			if err != nil {
				return err
			}
			if pick.Version == "" {
				continue
			}
			req.pick = pick
		}

		if folderErr != nil {
			continue
		}
		req.target = root
		req.source = src
		req.saveSource = sourceOverride != "" && sourceOverride != st.Source && key != "L"
		err = executeReview(ctx, u, req, true)
		if errors.Is(err, errBack) {
			continue
		}
		return err
	}
}

func (u *terminal) selectSource(current, saved string) (string, error) {
	u.section("UPDATE SOURCE")
	u.field("Current", current)
	u.gap()
	u.optionPrimary("G", "Default CTC Beta (GitHub)")
	u.option("P", "Local feed directory")
	u.option("U", "Custom HTTPS feed URL")
	allowed := "GPUB"
	if saved != "" && saved != syncer.DefaultSource && saved != current {
		u.option("D", "Saved source ("+saved+")")
		allowed += "D"
	}
	u.optionMuted("B", "Back")

	key, err := u.choice("Select", allowed, "B")
	if err != nil {
		return "", err
	}
	switch key {
	case "B":
		return "", nil
	case "G":
		return syncer.DefaultSource, nil
	case "D":
		return saved, nil
	}
	label := "Local feed directory path"
	if key == "U" {
		label = "HTTPS feed URL"
	}
	v, err := u.prompt(label+" (Enter to cancel)", "")
	if err != nil || v == "" {
		return "", err
	}
	parsed, err := syncer.ParseSource(v)
	if err != nil {
		u.warn("%v", err)
		return "", nil
	}
	return parsed.Location, nil
}

func (u *terminal) chooseVersion(ctx context.Context, location, installed string) (manifest.ReleaseEntry, error) {
	src, err := syncer.ParseSource(location)
	if err != nil {
		u.warn("%v", err)
		return manifest.ReleaseEntry{}, nil
	}
	u.note("Loading version list...")
	list, err := src.ListVersions(ctx)
	if err != nil {
		u.warn("Version list unavailable: %v", err)
		return manifest.ReleaseEntry{}, nil
	}
	const pageSize = 8
	for start := 0; ; {
		u.section("VERSIONS")
		if installed != "" {
			u.field("Installed", installed)
		}
		u.gap()
		end := min(start+pageSize, len(list))
		for i := start; i < end; i++ {
			item := list[i]
			label := item.Version
			if i == 0 {
				label += " " + u.paint(toneAqua, "(latest)")
			}
			keyStr := strconv.Itoa(i + 1)
			if installed != "" {
				switch {
				case manifest.Older(item.Version, installed) || manifest.IsBeta(item.Version) != manifest.IsBeta(installed):
					u.optionMuted(keyStr, label+" [blocked]")
				case item.Version == installed:
					u.option(keyStr, label+" "+u.paint(toneMint, "[repair]"))
				default:
					u.optionPrimary(keyStr, label+" [update]")
				}
			} else if i == 0 {
				u.optionPrimary(keyStr, item.Version+" (latest)")
			} else {
				u.option(keyStr, item.Version)
			}
		}
		if end < len(list) {
			u.option("N", "Next page")
		}
		if start > 0 {
			u.option("P", "Previous page")
		}
		u.optionMuted("B", "Back")

		ans, err := u.prompt("Version number", "B")
		if err != nil {
			return manifest.ReleaseEntry{}, err
		}
		switch strings.ToUpper(ans) {
		case "B":
			return manifest.ReleaseEntry{}, nil
		case "N":
			if end < len(list) {
				start = end
			}
			continue
		case "P":
			if start > 0 {
				start -= pageSize
			}
			continue
		}
		idx, err := strconv.Atoi(ans)
		if err != nil || idx <= start || idx > end {
			u.warn("Enter a number on this page or B to go back.")
			continue
		}
		pick := list[idx-1]
		if installed != "" && (manifest.Older(pick.Version, installed) || manifest.IsBeta(pick.Version) != manifest.IsBeta(installed)) {
			u.warn("Downgrades and channel switches are blocked.")
			continue
		}
		return pick, nil
	}
}

func (u *terminal) handleSelfUpdate(ctx context.Context) error {
	cur := defaultChannel()
	alt := alternateChannel()
	u.section("INSTALLER UPDATE")
	u.field("Current", editionVersion+" ("+cur.Name+")")
	u.note("Checking signed %s channel...", cur.Name)

	m, err := checkInstaller(ctx, cur, manualCheckTimeout)
	if ctx.Err() != nil {
		return ctx.Err()
	}
	canUpdate := false
	if err != nil {
		u.warn("Update check failed: %v", err)
	} else if m.Version == version {
		u.available = ""
		u.ok("Your installer is up to date.")
	} else if cur.Filename() == "" {
		u.warn("Unsupported platform for self-update.")
	} else {
		canUpdate = true
		u.available = m.Version
		u.fieldStyled("Available", u.bold(toneMint, cur.ExpectedVersion(m.Version)))
		for _, c := range m.Changes {
			u.note("  - %s", c)
		}
	}
	u.gap()
	allowed := "SB"
	if canUpdate {
		u.optionHighlight("Y", "Update to v"+cur.ExpectedVersion(m.Version))
		allowed = "Y" + allowed
	}
	if bridgeBundled {
		u.option("S", "Switch to Standard edition (without Bridge)")
	} else {
		u.option("S", "Switch to Bridge edition (includes MC Dev Bridge Data)")
	}
	u.optionMuted("B", "Back")

	key, err := u.choice("Select", allowed, "B")
	if err != nil || key == "B" {
		return err
	}
	if key == "Y" {
		return u.applySelfUpdate(ctx, cur, m)
	}

	u.note("Checking signed %s channel...", alt.Name)
	altM, err := checkInstaller(ctx, alt, manualCheckTimeout)
	if err != nil {
		u.warn("%s channel check failed: %v", alt.Name, err)
		return nil
	}
	if alt.Filename() == "" {
		u.warn("Unsupported platform for self-update.")
		return nil
	}
	u.fieldStyled("Target", u.bold(toneAqua, alt.ExpectedVersion(altM.Version)+" ("+alt.Name+")"))
	for _, c := range altM.Changes {
		u.note("  - %s", c)
	}
	if ok, err := u.confirm("Switch edition and restart?"); err != nil || !ok {
		return err
	}
	return u.applySelfUpdate(ctx, alt, altM)
}

func (u *terminal) applySelfUpdate(ctx context.Context, ch selfupdate.Channel, m selfupdate.Manifest) error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	dlCtx, cancel := context.WithTimeout(ctx, updateDownloadTimeout)
	defer cancel()
	u.note("Downloading %s...", ch.Filename())
	staged, err := selfupdate.DownloadChannel(dlCtx, ch.Source, m, filepath.Dir(exe), ch)
	if err != nil {
		u.warn("Download failed: %v", err)
		return nil
	}
	u.note("Verifying and restarting...")
	if err := selfupdate.InstallAndRestart(staged, ch.ExpectedVersion(m.Version)); err != nil {
		u.warn("Update failed: %v", err)
		return nil
	}
	u.quit = true
	u.ok("Updated. Restarting installer...")
	return nil
}

func suggestTarget(cwd string) string {
	for _, candidate := range []string{cwd, filepath.Join(cwd, "CTC-Server")} {
		if _, err := os.Stat(filepath.Join(candidate, filepath.FromSlash(state.StateFile))); err == nil {
			return candidate
		}
		if migrate.Needed(candidate) {
			return candidate
		}
	}
	if _, err := syncer.ValidateTarget(cwd); err != nil {
		return filepath.Join(cwd, "CTC-Server")
	}
	entries, err := os.ReadDir(cwd)
	if err != nil {
		return filepath.Join(cwd, "CTC-Server")
	}
	exe, _ := os.Executable()
	exeBase := strings.ToLower(filepath.Base(exe))
	mixed := false
	for _, e := range entries {
		name := strings.ToLower(e.Name())
		switch name {
		case "mods", "server.properties", "run.bat", "run.sh", "kubejs", ".ctc":
			return cwd
		}
		if name == exeBase || strings.HasPrefix(name, "ctc-server-installer") || name == "feed" {
			continue
		}
		mixed = true
	}
	if mixed {
		return filepath.Join(cwd, "CTC-Server")
	}
	return cwd
}

func nearbyFeed() string {
	exe, err := os.Executable()
	if err != nil {
		return ""
	}
	dir := filepath.Join(filepath.Dir(exe), "feed")
	if info, err := os.Stat(filepath.Join(dir, manifest.ManifestFile)); err == nil && info.Mode().IsRegular() {
		return dir
	}
	return ""
}
