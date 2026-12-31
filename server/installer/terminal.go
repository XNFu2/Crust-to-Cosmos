package main

import (
	"bufio"
	"context"
	"fmt"
	"io"
	"runtime"
	"strings"
	"time"
	"unicode"
)

type terminal struct {
	ctx                                        context.Context
	quit                                       bool
	input                                      *bufio.Reader
	out                                        io.Writer
	live, keyboard, color, rgb, errColor, menu bool
	private                                    bool
	width                                      func() int
	markPage                                   func()
	scroll                                     func(compact bool)
	updateNotice                               <-chan string
	available, setupDefault                    string
}

// Each accent has a standard terminal color and a true-color variant. No
// meaning depends on color: status text and keyboard shortcuts always remain.
type ink struct {
	ansi int
	rgb  string
}

var (
	paper     = ink{97, "211;222;238"}
	secondary = ink{37, "157;172;197"}
	aqua      = ink{96, "91;226;212"}
	blue      = ink{94, "147;177;255"}
	peach     = ink{93, "255;186;108"}
	green     = ink{92, "125;228;161"}
	coral     = ink{91, "255;125;134"}
)

func (u *terminal) columns() int {
	if u.width != nil {
		return u.width()
	}
	return 0
}
func (u *terminal) tint(c ink, text string) string {
	if !u.color || text == "" {
		return text
	}
	if u.rgb {
		return "\x1b[38;2;" + c.rgb + "m" + text + "\x1b[0m"
	}
	return fmt.Sprintf("\x1b[%dm%s\x1b[0m", c.ansi, text)
}
func (u *terminal) chip(c ink, text string) string {
	if !u.color {
		return "[" + text + "]"
	}
	if u.rgb {
		return "\x1b[38;2;12;19;34;48;2;" + c.rgb + "m " + text + " \x1b[0m"
	}
	return fmt.Sprintf("\x1b[30;%dm %s \x1b[0m", c.ansi+10, text)
}

// Only formatting generated here can move the cursor or set attributes.
func printable(s string) string {
	return strings.Map(func(r rune) rune {
		if unicode.IsControl(r) || (r >= 0x202a && r <= 0x202e) || (r >= 0x2066 && r <= 0x2069) {
			return '?'
		}
		return r
	}, s)
}
func (u *terminal) line(s string) { fmt.Fprintln(u.out, "   "+s) }
func (u *terminal) gap()          { fmt.Fprintln(u.out) }
func (u *terminal) note(format string, args ...any) {
	u.line(u.tint(secondary, printable(fmt.Sprintf(format, args...))))
}
func (u *terminal) warning(format string, args ...any) {
	u.line(u.tint(peach, "!  "+printable(fmt.Sprintf(format, args...))))
}
func (u *terminal) success(msg string) { u.line(u.tint(green, printable(msg))) }
func (u *terminal) problem(w io.Writer, err error) {
	v := *u
	if w != u.out {
		v.color = u.errColor
	}
	fmt.Fprintln(w, "\n   "+v.chip(coral, "ERROR")+"  "+printable(err.Error()))
}
func (u *terminal) field(key, value string) {
	value = printable(value)
	width := u.columns()
	indent := 15
	if width < 53 {
		indent = 5
	}
	if !u.live || width < 24 {
		u.row(key, u.tint(paper, value))
		return
	}
	for i, s := range wrapValue(value, width-indent-2) {
		if i == 0 {
			u.row(key, u.tint(paper, s))
		} else {
			u.line(strings.Repeat(" ", indent-3) + u.tint(paper, s))
		}
	}
}

// Wrap long paths on directory boundaries. Never elide a file name or split
// a UTF-8 sequence. The common full-width ranges occupy two console cells.
func wrapValue(s string, limit int) []string {
	var rows []string
	for limit > 1 {
		boundary, used, split := 0, 0, 0
		for i, r := range s {
			cells := 1
			switch {
			case unicode.Is(unicode.Mn, r):
				cells = 0
			case r >= 0x2e80 && r <= 0xa4cf || r >= 0xac00 && r <= 0xd7a3 || r >= 0xf900 && r <= 0xfaff || r >= 0xff01 && r <= 0xff60 || r >= 0x1f300:
				cells = 2
			}
			if used+cells > limit {
				split = i
				if boundary >= limit/3 {
					split = boundary
				}
				break
			}
			used += cells
			if r == '/' || r == '\\' {
				boundary = i + 1
			}
		}
		if split == 0 {
			break
		}
		rows = append(rows, s[:split])
		s = s[split:]
	}
	return append(rows, s)
}

func (u *terminal) page() {
	// Never clear a parent shell or emit cursor controls in a log.
	if u.menu && u.private && u.color {
		fmt.Fprint(u.out, "\x1b[2J\x1b[H")
		if u.markPage != nil {
			u.markPage()
		}
		u.title()
	}
}
func (u *terminal) row(key, styled string) {
	if width := u.columns(); width > 0 && width < 53 {
		u.line(u.tint(secondary, key))
		u.line("  " + styled)
		return
	}
	u.line(u.tint(secondary, fmt.Sprintf("%-11s", key)) + " " + styled)
}
func (u *terminal) section(tag, title string, c ink) {
	u.gap()
	u.line(u.chip(c, tag) + "  " + u.tint(paper, title))
	u.gap()
}
func (u *terminal) heading(text string) {
	if u.scroll != nil {
		u.scroll(false)
	}
	switch text {
	case "SYNC":
		u.section("SYNC", "Preparing server files", blue)
	case "RECOVERY":
		u.section("RECOVERY", "Interrupted update", peach)
	case "DONE":
		u.section("DONE", "Server files checked", green)
	default:
		u.section(text, "", aqua)
	}
}

func (u *terminal) title() {
	platform := "Windows x64"
	if runtime.GOOS == "linux" {
		platform = "Linux x64"
	}
	u.gap()
	if !u.color || u.columns() < 58 {
		u.line(u.tint(aqua, "CRUST TO COSMOS"))
		edition := "Server installer  " + version
		if bridgeBundled {
			edition = "Server installer (Bridge)  " + version
		}
		u.line(edition + "  /  " + platform)
		return
	}
	// Negative space forms the mark. Use cells of background color so it
	// works even in CJK consoles where box-drawing glyph widths can vary.
	crust := [4]ink{{93, "255;211;139"}, {93, "255;186;114"}, {93, "255;156;104"}, {93, "245;130;97"}}
	mid := [4]ink{{96, "142;240;211"}, {96, "95;226;209"}, {96, "65;204;206"}, {96, "55;180;205"}}
	sky := [4]ink{{94, "152;194;255"}, {94, "139;172;255"}, {94, "147;153;254"}, {94, "164;132;246"}}
	sub := "Server installer"
	if bridgeBundled {
		sub = "Server installer (Bridge)"
	}
	labels := []string{u.tint(paper, "CRUST TO COSMOS"), "", u.tint(aqua, sub) + "  " + u.tint(paper, "v"+version), u.tint(secondary, platform)}
	for i, label := range labels {
		letter := func(c ink) string {
			if i == 0 || i == 3 {
				return u.chip(c, "     ")
			}
			return u.chip(c, "") + "     "
		}
		t := u.chip(mid[i], "      ")
		if i > 0 {
			t = "   " + u.chip(mid[i], "") + "   "
		}
		u.line(letter(crust[i]) + "  " + t + "  " + letter(sky[i]) + "     " + label)
	}
}

// Only the foreground terminal waits for keyboard input. Cancellation ends
// the command rather than starting another reader or accepting a later line.
func (u *terminal) readLine() (string, error) {
	if !u.keyboard || u.ctx == nil || u.ctx.Done() == nil {
		return u.input.ReadString('\n')
	}
	type input struct {
		text string
		err  error
	}
	line := make(chan input, 1)
	go func() { text, err := u.input.ReadString('\n'); line <- input{text, err} }()
	for {
		select {
		case <-u.ctx.Done():
			return "", u.ctx.Err()
		case next := <-u.updateNotice:
			u.announceInstaller(next)
		case result := <-line:
			return result.text, result.err
		}
	}
}

func (u *terminal) prompt(label, def string) (string, error) {
	if def != "" {
		label += " [" + def + "]"
	}
	fmt.Fprintf(u.out, "\n   %s %s ", u.tint(paper, printable(label)), u.tint(aqua, ">"))
	if u.scroll != nil {
		u.scroll(u.color)
	}
	raw, err := u.readLine()
	if !u.keyboard {
		u.gap()
	}
	if err != nil && len(raw) == 0 {
		return "", fmt.Errorf("input ended: %w", err)
	}
	answer := strings.TrimSpace(raw)
	if answer == "" {
		return def, nil
	}
	if len(answer) >= 2 && (answer[0] == '"' || answer[0] == '\'') && answer[len(answer)-1] == answer[0] {
		answer = answer[1 : len(answer)-1]
	}
	return answer, nil
}
func (u *terminal) confirm(label string) (bool, error) {
	for {
		v, err := u.prompt(label+" [y/N]", "")
		if err != nil {
			return false, err
		}
		switch strings.ToLower(v) {
		case "y", "yes":
			return true, nil
		case "", "n", "no", "q":
			return false, nil
		default:
			if !u.keyboard {
				return false, nil
			}
			u.warning("Type Y to confirm or N to cancel.")
		}
	}
}

func (u *terminal) preview(p plan, m manifest, o options) {
	u.section(strings.ToUpper(p.action), "Review changes", blue)
	old := p.before.Version
	if old == "" {
		old = "not installed"
	}
	u.row("Pack", u.tint(secondary, old+"  ->  ")+u.tint(aqua, m.Version))
	u.field("Minecraft", m.Minecraft)
	status, mark := p.loader, green
	switch {
	case p.loader == "finalize":
		status, mark = "finish interrupted install", peach
	case p.installLoader && !p.needsFiles():
		status, mark = "retry only / no mod downloads", peach
	case p.installLoader:
		status, mark = "will use Java from PATH", secondary
	case p.loader != "installed":
		status, mark = "not verified / files only", peach
	}
	u.row("NeoForge", u.tint(paper, m.NeoForge+"  ")+u.tint(mark, "("+status+")"))
	count := func(n int, label string, c ink) string {
		if n == 0 {
			c = secondary
		}
		if n == 1 {
			label = strings.TrimSuffix(strings.Replace(label, "edits kept", "edit kept", 1), "s")
		}
		return u.tint(c, fmt.Sprintf("%d %s", n, label))
	}
	add, replace, remove := "add", "replace", "remove"
	if u.menu {
		add, replace, remove = "to add", "to replace", "to remove"
	}
	u.row("Files", count(p.adds, add, green)+"   "+count(p.replaces, replace, peach)+"   "+count(p.removes, remove, coral))
	if u.menu {
		var mods int
		var bytes int64
		for _, change := range p.edits {
			s := m.Files[change.Path]
			if change.After != "" && strings.HasPrefix(change.Path, "mods/") && !s.Companion && !s.Archive {
				mods++
				bytes += s.Size
			}
		}
		if mods > 0 {
			u.field("Mod data", fmt.Sprintf("%d online mods  /  up to %.2f MiB", mods, float64(bytes)/(1<<20)))
		}
		if bridgeBundled && isBeta(m.Version) {
			u.field("Embedded", "MC Dev Bridge Data 0.3.1 + adapter (included in this installer)")
		}
	}
	checks := count(p.checked, "matched", green) + "   " + count(len(p.kept), "local edits kept", peach)
	if len(p.overwrites) > 0 {
		label := "local changes to back up & update"
		if len(p.overwrites) == 1 {
			label = "local change to back up & update"
		}
		checks += "   " + u.tint(peach, fmt.Sprintf("%d %s", len(p.overwrites), label))
	}
	if len(p.conflicts) > 0 || len(p.overwrites) == 0 {
		checks += "   " + count(len(p.conflicts), "conflicts", coral)
	}
	u.row("Checks", checks)
	for _, w := range p.warnings {
		u.warning("%s", w)
	}
	if o.verbose {
		for _, e := range p.edits {
			mark, c := "~", peach
			if e.After == "" {
				mark, c = "-", coral
			} else if e.Before == "" {
				mark, c = "+", green
			}
			u.line(u.tint(c, mark+"  "+printable(e.Path)))
		}
		for _, s := range p.kept {
			u.note("=  %s (local edit)", s)
		}
	}
	if len(p.overwrites) > 0 {
		for _, c := range p.overwrites {
			label := "backup & " + c.Action
			if c.Note != "" {
				label += " - " + c.Note
			}
			u.line(u.tint(peach, "!  "+printable(c.Path)+" ("+label+")"))
		}
		u.note("Local files above will be backed up to .ctc/backup-* before updating. List config/kubejs paths in .ctc/keep.txt to skip them.")
	}
	for _, s := range p.conflicts {
		u.line(u.tint(coral, "!  "+printable(s)))
	}
}

func (u *terminal) meter(done, total, downloads int, n int64, seconds float64, width int) string {
	pct := done * 100 / total
	mib := float64(n) / (1 << 20)
	prefix := "   Mods  "
	suffix := fmt.Sprintf("  %3d%%   %d/%d", pct, done, total)
	for _, part := range []string{fmt.Sprintf("   %d fetched", downloads), fmt.Sprintf("   %.1f MiB", mib), fmt.Sprintf("   %.1f MiB/s", mib/max(seconds, 0.1))} {
		if len(prefix)+len(suffix)+len(part)+10 >= width {
			break
		}
		suffix += part
	}
	columns := min(28, width-3-len(prefix)-len(suffix))
	if columns < 5 {
		return fmt.Sprintf("   Mods %d%%", pct)
	}
	filled := columns * done / total
	bar := "[" + strings.Repeat("#", filled) + strings.Repeat("-", columns-filled) + "]"
	if u.color {
		block := func(n int, tone ink) string {
			if n < 2 {
				return strings.Repeat(" ", n)
			}
			return u.chip(tone, strings.Repeat(" ", n-2))
		}
		bar = block(filled, aqua) + block(columns-filled, ink{90, "53;67;90"})
	}
	return u.tint(paper, prefix) + bar + u.tint(secondary, suffix)
}
func (u *terminal) waiting(name string, elapsed time.Duration) {
	if u.live && u.color && u.columns() >= 20 {
		fmt.Fprint(u.out, "\r\x1b[2K")
	}
	u.note("Still working on %s  (%s elapsed)", name, elapsed.Truncate(time.Second))
}

func (u *terminal) progress() func(int, int, int, int64) {
	start := time.Now()
	var last time.Time
	dynamic := false
	return func(done, total, downloads int, n int64) {
		if total <= 0 {
			return
		}
		width := u.columns()
		repaint := u.live && u.color && width >= 20
		wait := 5 * time.Second
		if repaint {
			wait = 130 * time.Millisecond
		}
		if done < total && time.Since(last) < wait {
			return
		}
		last = time.Now()
		if dynamic {
			fmt.Fprint(u.out, "\r\x1b[2K")
		}
		if width <= 0 {
			width = 94
		}
		fmt.Fprint(u.out, u.meter(done, total, downloads, n, time.Since(start).Seconds(), width))
		dynamic = repaint && done < total
		if !dynamic {
			u.gap()
		}
	}
}
func (u *terminal) finish(root string, m manifest, backup string, overwritten int) error {
	status, err := inspect(root, m.NeoForge)
	if err != nil {
		return err
	}
	u.heading("DONE")
	u.field("Version", m.Version)
	if overwritten > 0 && backup != "" {
		u.field("Local backup", backup)
		u.note("Backed up %d modified local file(s). Review the backup if you made custom edits.", overwritten)
	}
	if status == "installed" {
		cmd := "sh run.sh"
		if runtime.GOOS == "windows" {
			cmd = "run.bat"
		}
		u.field("Start with", cmd+"  (from the server folder)")
		u.note("Review the Minecraft EULA before accepting it.")
	} else {
		u.warning("Pack files only. Check NeoForge %s before starting.", m.NeoForge)
	}
	return nil
}
