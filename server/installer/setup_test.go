package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"
	"unicode/utf8"
)

func menuInput(t *testing.T, root, feed, lines string, o options) string {
	t.Helper()
	var buf bytes.Buffer
	ui := &terminal{input: bufio.NewReader(strings.NewReader(lines)), out: &buf, keyboard: true}
	o.interactive = true
	o.threads = 2
	if err := setup(t.Context(), ui, o, root, feed); err != nil {
		t.Fatalf("%v\n%s", err, buf.String())
	}
	return buf.String()
}

func requireText(t *testing.T, out string, need ...string) {
	t.Helper()
	for _, s := range need {
		if !strings.Contains(out, s) {
			t.Fatalf("missing %q\n%s", s, out)
		}
	}
}

func TestSuggestedFolder(t *testing.T) {
	root := t.TempDir()
	if suggestedTarget(root) != root {
		t.Fatal("empty directory")
	}
	set(t, root, "CTC-Server-Installer-Windows-x64.exe", nil)
	if suggestedTarget(root) != root {
		t.Fatal("dedicated directory")
	}
	set(t, root, "unrelated.txt", nil)
	child := filepath.Join(root, "CTC-Server")
	if suggestedTarget(root) != child {
		t.Fatal("mixed directory")
	}
	set(t, root, "mods/user.jar", []byte("manual server"))
	if suggestedTarget(root) != root {
		t.Fatal("untracked server hidden by a nested install")
	}
	set(t, child, stateName, nil)
	if suggestedTarget(root) != child {
		t.Fatal("previous version's default")
	}
	set(t, root, ".ctc/updating/pending.json", nil)
	if suggestedTarget(root) != root {
		t.Fatal("recovery has priority")
	}
}

func TestLocalShortcutBackAndCancel(t *testing.T) {
	dir := t.TempDir()
	root := t.TempDir()
	feed := filepath.Join(dir, "feed")
	fixture(t, feed, "0.2.0-beta.2")
	if nearbyFeed(filepath.Join(dir, "ctc.exe")) != feed {
		t.Fatal("adjacent feed")
	}
	out := menuInput(t, root, feed, "\n\n", options{})
	requireText(t, out, "Select [L]", "Select [N]", "Cancelled.")
	out = menuInput(t, root, feed, "s\ng\nq\n", options{})
	requireText(t, out, "Select [L]", "Select [R]", "Closed.")
	out = menuInput(t, root, feed, "x\nl\nb\nL\ninvalid\n\n", options{})
	requireText(t, out, "Use one of the letters", "Review local version  0.2.0-beta.2", "Choose Y", "Cancelled")
	if strings.Count(out, "Review changes") != 2 || strings.Contains(out, "\x1b") {
		t.Fatal(out)
	}
	files, err := os.ReadDir(root)
	must(t, err)
	if len(files) > 0 {
		t.Fatal("preview wrote to selected folder")
	}
	must(t, os.Remove(filepath.Join(feed, manifestName)))
	if nearbyFeed(filepath.Join(dir, "ctc.exe")) != "" {
		t.Fatal("incomplete feed offered")
	}
}

func TestMenuEditSourceFolderAndCheck(t *testing.T) {
	dir := t.TempDir()
	root := filepath.Join(dir, "新 服务器")
	feed := filepath.Join(dir, "local feed")
	fixture(t, feed, "0.2.0-beta.2")
	opts := options{filesOnly: true}
	path := "f\n\"" + root + "\"\ns\np\n\"" + feed + "\"\n"
	out := menuInput(t, dir, "", "s\nb\n"+path+"r\nY\n", opts)
	requireText(t, out, "New server", "INSTALL", "DONE", root)
	if _, err := os.Stat(filepath.Join(root, sourceFile)); !os.IsNotExist(err) {
		t.Fatal("one-time choice persisted")
	}
	set(t, root, sourceFile, []byte(feed))
	out = menuInput(t, root, "", "\n", opts)
	requireText(t, out, "Installed  0.2.0-beta.2", "Check for updates", "VERIFY", "Already up to date")
	if strings.Contains(out, "Confirm") {
		t.Fatal("no-op requested approval")
	}
	fixture(t, feed, "0.2.0-beta.3")
	out = menuInput(t, root, "", "\nB\nQ\n", opts)
	requireText(t, out, "UPDATE", "0.2.0-beta.2  ->  0.2.0-beta.3", "fully backed up", "Closed.")
	old, _, err := previous(root, opts)
	must(t, err)
	if old.Version != "0.2.0-beta.2" {
		t.Fatal("back applied an update")
	}
	fixture(t, feed, "0.2.0-beta.2")
	must(t, os.Remove(filepath.Join(root, adapter)))
	out = menuInput(t, root, "", "r\nn\n", opts)
	requireText(t, out, "REPAIR", "Cancelled.")
	if _, e := os.Stat(filepath.Join(root, adapter)); !os.IsNotExist(e) {
		t.Fatal("cancel repaired files")
	}
}

func TestMenuErrorDoesNotExitOrApply(t *testing.T) {
	root, feed := t.TempDir(), t.TempDir()
	opts := options{filesOnly: true}
	bad := "s\nu\nhttp://invalid.example\nb\ns\np\n" + feed + "\nr\nq\n"
	out := menuInput(t, root, "", bad, opts)
	requireText(t, out, "public HTTPS", "Could not read", "Closed.")
	fixture(t, feed, "0.2.0-beta.2")
	set(t, root, "config/managed.toml", []byte("owner"))
	opts.target = root
	out = menuInput(t, root, feed, "l\ny\nq\n", opts)
	requireText(t, out, "1 conflict", "config/managed.toml", "local changes conflict", "Closed.")
	data, e := os.ReadFile(filepath.Join(root, "config", "managed.toml"))
	must(t, e)
	if string(data) != "owner" {
		t.Fatal("conflict overwritten")
	}
}

func TestMenuRecoveryAndRedirectedInput(t *testing.T) {
	root := t.TempDir()
	set(t, root, ".ctc/updating/pending.json", []byte("incomplete"))
	out := menuInput(t, root, "", "R\nB\nQ\n", options{})
	requireText(t, out, "Review recovery", "Restore", "Closed.")
	if strings.Contains(out, "GitHub") {
		t.Fatal("recovery must be local")
	}
	call(t, options{interactive: true}, root+"\n"+t.TempDir()+"\nY\n", "--recover")
	if _, err := os.Stat(filepath.Join(root, ".ctc/installer.lock")); !os.IsNotExist(err) {
		t.Fatal("piped line was used to authorize recovery")
	}
	ui := terminal{input: bufio.NewReader(strings.NewReader("not-an-answer\ny\n")), out: &bytes.Buffer{}}
	if yes, err := ui.confirm("Proceed?"); err != nil || yes {
		t.Fatal("unexpected approval")
	}
}

func TestCancelledPlanDoesNotCreateTarget(t *testing.T) {
	ctx, cancel := context.WithCancel(t.Context())
	cancel()
	root := filepath.Join(t.TempDir(), "never created")
	feed := t.TempDir()
	fixture(t, feed, "0.2.0-beta.2")
	ui := terminal{input: bufio.NewReader(strings.NewReader("y\n")), out: &bytes.Buffer{}}
	if e := run(ctx, &ui, options{target: root, source: feed, filesOnly: true, interactive: true}); !errors.Is(e, context.Canceled) {
		t.Fatalf("got %v", e)
	}
	if _, e := os.Stat(root); !os.IsNotExist(e) {
		t.Fatal("created after cancellation")
	}
}

func TestTerminalModesAndWidth(t *testing.T) {
	if o, e := parse([]string{"--no-color"}); e != nil || !o.interactive || !o.noColor {
		t.Fatalf("no color: %v", e)
	}
	// Only our own style escapes reach the screen.
	sgr := regexp.MustCompile("\x1b\\[[0-9;]*m")
	for _, styled := range []bool{false, true} {
		var buf bytes.Buffer
		width := 80
		u := terminal{out: &buf, color: styled, rgb: styled, live: true, width: func() int { return width }}
		u.title()
		u.field("Folder", "中文\033[2Jpath\nfoo")
		requireText(t, buf.String(), "CRUST TO COSMOS", "中文?[2Jpath?foo")
		if strings.Contains(buf.String(), "\x1b") != styled {
			t.Fatal("color mode")
		}
		for width = 20; width < 125; width++ {
			bar := u.meter(333, 333, 210, 678900000, 10, width)
			visible := sgr.ReplaceAllString(bar, "")
			if len(visible) >= width || !strings.Contains(visible, "100%") {
				t.Fatalf("%d: %q", width, visible)
			}
		}
		if !styled {
			cb := u.progress()
			cb(1, 333, 1, 2048)
			cb(333, 333, 4, 10240)
			if strings.ContainsAny(buf.String(), "\x1b\r") {
				t.Fatal("unexpected cursor control")
			}
		}
	}
	path := "D:\\Servers\\一号服务器\\Folder with spaces\\" + strings.Repeat("地图", 32)
	rows := wrapValue(path, 24)
	if strings.Join(rows, "") != path || len(rows) < 3 {
		t.Fatal("lost path")
	}
	for _, r := range rows {
		if !utf8.ValidString(r) {
			t.Fatal("split Unicode")
		}
	}
}
