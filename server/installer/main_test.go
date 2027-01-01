package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"context"
	"crypto/sha1"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

func TestParseArgs(t *testing.T) {
	o, err := parseArgs(nil)
	if err != nil || o.target != "" {
		t.Fatalf("expected interactive defaults with no args, got o=%+v err=%v", o, err)
	}
	o, err = parseArgs([]string{"--target", "srv", "--apply", "--files-only", "--keep-local", "--pack-version", "0.3.2-beta"})
	if err != nil {
		t.Fatalf("unexpected parse error: %v", err)
	}
	if !o.apply || !o.filesOnly || !o.keepLocal || o.pick.Version != "0.3.2-beta" {
		t.Fatalf("unexpected options: %+v", o)
	}
	for _, bad := range [][]string{
		{"--apply"},
		{"--target", "srv", "--pack-version", "invalid"},
		{"--target", "srv", "--interactive"},
		{"--target", "srv", "--threads", "4"},
		{"--target", "srv", "--no-color"},
		{"--target", "srv", "--verbose"},
		{"--target", "srv", "--adopt"},
		{"--target", "srv", "--save-source"},
		{"--check-installer"},
		{"extra-pos"},
	} {
		if _, err := parseArgs(bad); err == nil {
			t.Fatalf("expected parse error for %v", bad)
		}
	}
}

func TestMenuConflictPromptBackAndCancel(t *testing.T) {
	root := t.TempDir()
	feed := t.TempDir()

	body := []byte("v2")
	modBody := []byte("mod2")
	modSum := sha1.Sum(modBody)
	files := map[string][]byte{
		"config/app.toml":              body,
		"mods/crust_to_cosmos-0.6.jar": modBody,
	}
	zipPath := filepath.Join(feed, manifest.OverridesFile)
	zf, err := os.Create(zipPath)
	if err != nil {
		t.Fatal(err)
	}
	zw := zip.NewWriter(zf)
	specs := map[string]manifest.FileSpec{}
	for name, b := range files {
		w, _ := zw.Create(name)
		_, _ = w.Write(b)
		sp := manifest.FileSpec{Size: int64(len(b)), SHA256: manifest.SHA256Hex(b)}
		if strings.HasPrefix(name, "mods/") {
			sp.SHA1 = hex.EncodeToString(modSum[:])
			sp.Archive = true
		}
		specs[name] = sp
	}
	_ = zw.Close()
	_ = zf.Close()
	ovBytes, _ := os.ReadFile(zipPath)
	m := manifest.Manifest{
		Format: 1, Pack: "crust_to_cosmos", Version: "0.3.1-beta",
		Minecraft: "1.21.1", NeoForge: "21.1.268",
		Overrides: manifest.FileSpec{Size: int64(len(ovBytes)), SHA256: manifest.SHA256Hex(ovBytes)},
		Files:     specs,
	}
	raw, _ := json.Marshal(m)
	_ = os.WriteFile(filepath.Join(feed, manifest.ManifestFile), raw, 0644)

	_ = os.MkdirAll(filepath.Join(root, "config"), 0755)
	_ = os.WriteFile(filepath.Join(root, "config", "app.toml"), []byte("user-edit"), 0644)
	_ = state.Save(root, state.State{
		Installed: &state.InstalledPack{
			Pack: "crust_to_cosmos", Version: "0.3.0-beta", Minecraft: "1.21.1", NeoForge: "21.1.268",
			Files: map[string]state.InstalledFile{
				"config/app.toml": {Size: 2, SHA256: manifest.SHA256Hex([]byte("v1"))},
			},
		},
	})

	var out bytes.Buffer
	ui := &terminal{input: bufio.NewReader(strings.NewReader("B\n")), out: &out}
	err = executeReview(context.Background(), ui, options{
		target: root, source: feed, filesOnly: true,
	}, true)
	if !errors.Is(err, errBack) {
		t.Fatalf("expected errBack on B in menu, got: %v", err)
	}
	if !strings.Contains(out.String(), "[B]  Back") {
		t.Fatalf("expected [B]  Back shown in menu, got:\n%s", out.String())
	}

	out.Reset()
	ui = &terminal{input: bufio.NewReader(strings.NewReader("N\n")), out: &out}
	err = executeReview(context.Background(), ui, options{
		target: root, source: feed, filesOnly: true,
	}, true)
	if err != nil {
		t.Fatalf("expected clean cancel on N, got: %v", err)
	}
	if !strings.Contains(out.String(), "Cancelled.") {
		t.Fatalf("expected Cancelled., got:\n%s", out.String())
	}
}

func TestHeaderPlainAndColored(t *testing.T) {
	var plain bytes.Buffer
	uiPlain := &terminal{out: &plain}
	uiPlain.header()
	if strings.Contains(plain.String(), "\x1b[") {
		t.Fatalf("plain header must not contain ANSI codes: %q", plain.String())
	}

	var colored bytes.Buffer
	uiColor := &terminal{out: &colored, color: true, rgb: true, width: func() int { return 80 }}
	uiColor.header()
	if !strings.Contains(colored.String(), "╭") || !strings.Contains(colored.String(), "╰") || !strings.Contains(colored.String(), "\x1b[") {
		t.Fatalf("expected framed colored header, got:\n%s", colored.String())
	}
}
