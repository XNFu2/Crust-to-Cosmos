package main

import (
	"bufio"
	"encoding/json"
	"io"
	"path/filepath"
	"regexp"
	"strings"
	"testing"

	"ctc/installer/internal/legacyzip"
	"ctc/installer/internal/loader"
)

func TestCleanupConfirm(t *testing.T) {
	move := legacyzip.Plan{Files: []string{"README.md"}}
	restore := move
	restore.Cached = true
	purge := restore
	purge.CanPurge = true
	for _, tc := range []struct {
		p           legacyzip.Plan
		input, want string
	}{
		{move, "m\r\nMy Server\r\n012345\r\n", "M"},
		{restore, "R\nMy Server\n012345\n", "R"},
		{purge, "P\nMy Server\n012345\n", "P"},
		{purge, "R\nMy Server\n012345\n", "R"},
		{restore, "P\n", ""},
		{move, "R\n", ""},
		{purge, "M\n", ""},
		{move, "\n", ""},
		{move, "M\n\n", ""},
		{move, "M\nmy server\n", ""},
		{move, "M\nMy Server \n", ""},
		{move, "M\n\"My Server\"\n", ""},
		{move, "M\nMy Server\n\n", ""},
		{move, "M\nMy Server\n12345\n", ""},
		{move, "M\nMy Server\n012345 \n", ""},
		{move, "M\nMy Server\n012346\n", ""},
	} {
		ui := terminal{keyboard: true, out: io.Discard, input: bufio.NewReader(strings.NewReader(tc.input))}
		got, err := ui.confirmCleanup("My Server", tc.p, func() (string, error) { return "012345", nil })
		if err != nil || got != tc.want {
			t.Errorf("%q: got %q, %v; want %q", tc.input, got, err, tc.want)
		}
	}
	ui := terminal{keyboard: true, out: io.Discard, input: bufio.NewReader(strings.NewReader("M\nMy Server\n012345"))}
	if got, err := ui.confirmCleanup("My Server", move, func() (string, error) { return "012345", nil }); err == nil || got != "" {
		t.Fatal("accepted incomplete input")
	}
	ui.keyboard = false
	if got, err := ui.confirmCleanup("My Server", move, nil); err != nil || got != "" {
		t.Fatal("accepted redirected input")
	}
	digits, err := cleanupCode()
	if err != nil || !regexp.MustCompile("^[0-9]{6}$").MatchString(digits) {
		t.Fatal(digits, err)
	}
}

func TestCleanupMenu(t *testing.T) {
	root := t.TempDir()
	hidden := func(o options) {
		t.Helper()
		if out := menuInput(t, root, "", "Q\n", o); strings.Contains(out, "[C]") {
			t.Fatal(out)
		}
	}
	hidden(options{})
	raw, err := json.Marshal(fixture(t, t.TempDir(), "0.2.0-beta.2"))
	must(t, err)
	other := t.TempDir()
	set(t, other, stateName, raw)
	hidden(options{previous: filepath.Join(other, stateName)})
	set(t, root, stateName, raw)
	out := menuInput(t, root, "", "C\nQ\n", options{})
	requireText(t, out, "[C]", "[CLEANUP]", root, "30 days", "manually", "Stop the server", "Closed.")
	if strings.Contains(out, "No changes made") {
		t.Fatal(out)
	}
	set(t, root, loader.Pending, nil)
	hidden(options{})
	if _, err := cleanupRecord(root); err == nil {
		t.Fatal("missed NeoForge marker")
	}
	root = other
	set(t, root, ".ctc/updating/pending.json", nil)
	hidden(options{})
	if _, err := cleanupRecord(root); err == nil {
		t.Fatal("missed pending transaction")
	}
}
