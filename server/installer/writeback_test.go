package main

import (
	"archive/zip"
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func buildCustomFeed(t *testing.T, dir, version string, overrides map[string]string) manifest {
	t.Helper()
	companion := []byte("test companion")
	descriptor := func(b []byte) spec { return spec{Size: int64(len(b)), SHA256: digest(b)} }
	c := descriptor(companion)
	c.SHA1 = strings.Repeat("a", 40)
	c.Companion = true
	m := manifest{
		Pack: "crust_to_cosmos", Format: 1, Minecraft: "1.21.1", NeoForge: "21.1.268",
		Version: version, Files: map[string]spec{jar: c},
	}
	var buf bytes.Buffer
	z := zip.NewWriter(&buf)
	for name, v := range overrides {
		f, e := z.Create(name)
		must(t, e)
		_, e = f.Write([]byte(v))
		must(t, e)
		s := descriptor([]byte(v))
		if name == receiver {
			s.Archive = true
			s.SHA1 = strings.Repeat("a", 40)
		}
		m.Files[name] = s
	}
	must(t, z.Close())
	m.Overrides = descriptor(buf.Bytes())
	raw, e := json.Marshal(m)
	must(t, e)
	set(t, dir, companionName, companion)
	set(t, dir, manifestName, raw)
	set(t, dir, overridesName, buf.Bytes())
	return m
}

func newestBackup(t *testing.T, root string, before map[string]bool) string {
	t.Helper()
	matches, err := filepath.Glob(filepath.Join(root, ".ctc", "backup-*"))
	must(t, err)
	for _, b := range matches {
		if !before[b] {
			return b
		}
	}
	t.Fatalf("expected new backup dir in %s, got %v", root, matches)
	return ""
}

func backupSet(t *testing.T, root string) map[string]bool {
	t.Helper()
	matches, err := filepath.Glob(filepath.Join(root, ".ctc", "backup-*"))
	must(t, err)
	seen := make(map[string]bool, len(matches))
	for _, b := range matches {
		seen[b] = true
	}
	return seen
}

func TestManagedUpgradeBacksUpAndReplacesLocalChanges(t *testing.T) {
	for _, pair := range [][2]string{
		{"0.2.0-beta.1", "0.3.1-beta"},
		{"0.4.0-beta", "0.5.0-beta"},
	} {
		t.Run(pair[0]+"_to_"+pair[1], func(t *testing.T) {
			root, src := t.TempDir(), t.TempDir()
			buildCustomFeed(t, src, pair[0], map[string]string{
				"config/local.toml":                "unchanged in release",
				"config/ftbquests/quests/data.snbt": "old fallback_locale zh_cn",
				receiver:                           "receiver",
				adapter:                            "script",
			})
			call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "")

			// Simulate mod-generated configs and owner edits after first boot.
			set(t, root, "config/local.toml", []byte("owner keeps this"))
			set(t, root, "config/ftbquests/quests/data.snbt", []byte("ftbq reformatted"))
			set(t, root, "config/pneumaticcraft-common.toml", []byte("mod generated pnc"))
			set(t, root, "config/servercore/optimizations.yml", []byte("mod generated sc"))

			buildCustomFeed(t, src, pair[1], map[string]string{
				"config/local.toml":                   "unchanged in release",
				"config/ftbquests/quests/data.snbt":    "new fallback_locale en_us",
				"config/pneumaticcraft-common.toml":    "new pnc pcb",
				"config/servercore/optimizations.yml":  "new sc optimized",
				receiver:                              "receiver",
				adapter:                               "script",
			})

			preview := call(t, options{target: root, source: src, filesOnly: true}, "", "")
			requireText(t, preview,
				"3 local changes to back up & update",
				"config/ftbquests/quests/data.snbt (backup & replace)",
				"config/pneumaticcraft-common.toml (backup & replace)",
				"config/servercore/optimizations.yml (backup & replace)",
				".ctc/keep.txt",
			)

			seen := backupSet(t, root)
			out := call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "")
			backup := newestBackup(t, root, seen)
			requireText(t, out, "Local backup", backup, "Backed up 3 modified local file(s)")

			for path, want := range map[string]string{
				"config/local.toml":                   "owner keeps this",
				"config/ftbquests/quests/data.snbt":    "new fallback_locale en_us",
				"config/pneumaticcraft-common.toml":    "new pnc pcb",
				"config/servercore/optimizations.yml":  "new sc optimized",
			} {
				got, err := os.ReadFile(filepath.Join(root, path))
				must(t, err)
				if string(got) != want {
					t.Fatalf("%s: got %q want %q", path, got, want)
				}
			}
			for path, want := range map[string]string{
				"config/ftbquests/quests/data.snbt":   "ftbq reformatted",
				"config/pneumaticcraft-common.toml":   "mod generated pnc",
				"config/servercore/optimizations.yml": "mod generated sc",
			} {
				got, err := os.ReadFile(filepath.Join(backup, path))
				must(t, err)
				if string(got) != want {
					t.Fatalf("backup %s: got %q want %q", path, got, want)
				}
			}

			rerun := call(t, options{target: root, source: src, filesOnly: true}, "", "")
			requireText(t, rerun, "Already up to date", "1 local edit kept")
		})
	}
}

func TestManagedUpgradeKeepListAndUntrackedMods(t *testing.T) {
	root, src := t.TempDir(), t.TempDir()
	buildCustomFeed(t, src, "0.2.0-beta.1", map[string]string{
		"config/servercore/optimizations.yml": "old sc",
		"config/pneumaticcraft-common.toml":   "old pnc",
		receiver:                              "receiver",
		adapter:                               "script",
	})
	call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "")

	set(t, root, "config/servercore/optimizations.yml", []byte("custom sc"))
	set(t, root, "config/pneumaticcraft-common.toml", []byte("custom pnc"))
	set(t, root, "mods/crust_to_cosmos-0.5.0.jar", []byte("stale companion"))
	set(t, root, keepListName, []byte("# Keep custom ServerCore\n\n.\\config\\servercore\\optimizations.yml\nmods/foo.jar\n"))

	buildCustomFeed(t, src, "0.3.1-beta", map[string]string{
		"config/servercore/optimizations.yml": "new sc",
		"config/pneumaticcraft-common.toml":   "new pnc",
		receiver:                              "receiver",
		adapter:                               "script",
	})

	seen := backupSet(t, root)
	out := call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "")
	backup := newestBackup(t, root, seen)
	requireText(t, out,
		"Ignoring .ctc/keep.txt entry \"mods/foo.jar\"",
		"mods/crust_to_cosmos-0.5.0.jar (backup & remove - untracked CTC or Bridge mod)",
		"Backed up 2 modified local file(s)",
	)

	gotSC, err := os.ReadFile(filepath.Join(root, "config/servercore/optimizations.yml"))
	must(t, err)
	if string(gotSC) != "custom sc" {
		t.Fatalf("keep.txt failed to preserve servercore: %q", gotSC)
	}
	gotPNC, err := os.ReadFile(filepath.Join(root, "config/pneumaticcraft-common.toml"))
	must(t, err)
	if string(gotPNC) != "new pnc" {
		t.Fatalf("expected pnc update, got %q", gotPNC)
	}
	if _, err := os.Stat(filepath.Join(root, "mods/crust_to_cosmos-0.5.0.jar")); !os.IsNotExist(err) {
		t.Fatal("stale untracked companion JAR was not removed")
	}
	gotBackedJar, err := os.ReadFile(filepath.Join(backup, "mods/crust_to_cosmos-0.5.0.jar"))
	must(t, err)
	if string(gotBackedJar) != "stale companion" {
		t.Fatalf("backup missing stale companion JAR: %q", gotBackedJar)
	}
}

func TestUnmanagedInstallStillBlocksConflicts(t *testing.T) {
	root, src := t.TempDir(), t.TempDir()
	buildCustomFeed(t, src, "0.3.1-beta", map[string]string{
		"config/servercore/optimizations.yml": "release sc",
		receiver:                              "receiver",
		adapter:                               "script",
	})
	set(t, root, "config/servercore/optimizations.yml", []byte("existing server"))
	call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "local changes conflict")
	got, err := os.ReadFile(filepath.Join(root, "config/servercore/optimizations.yml"))
	must(t, err)
	if string(got) != "existing server" {
		t.Fatal("fresh install overwrote existing file")
	}
}

func TestKeepLocalShortcutAndFlag(t *testing.T) {
	// Reject --keep-local with --recover or --retry-neoforge.
	for _, bad := range [][]string{
		{"--target", ".", "--recover", "--keep-local"},
		{"--target", ".", "--retry-neoforge", "--keep-local"},
	} {
		if _, err := parse(bad); err == nil {
			t.Fatalf("expected parse error for %v", bad)
		}
	}

	// Interactive menu shortcut K keeps local differing configs while still
	// removing stale untracked CTC JARs and applying remaining updates.
	root, src := t.TempDir(), t.TempDir()
	buildCustomFeed(t, src, "0.2.0-beta.1", map[string]string{
		"config/ftbquests/quests/data.snbt": "old data",
		"config/clean.toml":                 "old clean",
		receiver:                            "receiver",
		adapter:                             "script",
	})
	call(t, options{target: root, source: src, filesOnly: true, apply: true}, "", "")

	set(t, root, "config/ftbquests/quests/data.snbt", []byte("custom data"))
	set(t, root, "config/pneumaticcraft-common.toml", []byte("custom pnc"))
	set(t, root, "config/servercore/optimizations.yml", []byte("custom sc"))
	set(t, root, "mods/crust_to_cosmos-0.5.0.jar", []byte("stale companion"))

	buildCustomFeed(t, src, "0.3.1-beta", map[string]string{
		"config/ftbquests/quests/data.snbt":   "new data",
		"config/pneumaticcraft-common.toml":   "new pnc",
		"config/servercore/optimizations.yml": "new sc",
		"config/clean.toml":                   "new clean",
		receiver:                              "receiver",
		adapter:                               "script",
	})

	seen := backupSet(t, root)
	out := menuInput(t, root, "", "r\nk\n", options{target: root, source: src, filesOnly: true})
	backup := newestBackup(t, root, seen)
	requireText(t, out,
		"Confirm & keep local differing configs (3)",
		"Keeping 3 local differing config/kubejs file(s); syncing remaining updates.",
		"DONE",
	)
	for path, want := range map[string]string{
		"config/ftbquests/quests/data.snbt":   "custom data",
		"config/pneumaticcraft-common.toml":   "custom pnc",
		"config/servercore/optimizations.yml": "custom sc",
		"config/clean.toml":                   "new clean",
	} {
		got, err := os.ReadFile(filepath.Join(root, path))
		must(t, err)
		if string(got) != want {
			t.Fatalf("%s: got %q want %q", path, got, want)
		}
	}
	if _, err := os.Stat(filepath.Join(root, "mods/crust_to_cosmos-0.5.0.jar")); !os.IsNotExist(err) {
		t.Fatal("K shortcut should still remove stale untracked companion JAR")
	}
	if _, err := os.Stat(filepath.Join(backup, "mods/crust_to_cosmos-0.5.0.jar")); err != nil {
		t.Fatalf("backup missing removed companion JAR: %v", err)
	}
	rerun := call(t, options{target: root, source: src, filesOnly: true}, "", "")
	requireText(t, rerun, "Already up to date", "3 local edits kept")

	// CLI --keep-local flag behaves identically.
	set(t, root, "config/clean.toml", []byte("custom clean"))
	buildCustomFeed(t, src, "0.3.2-beta", map[string]string{
		"config/ftbquests/quests/data.snbt":   "newer data",
		"config/pneumaticcraft-common.toml":   "newer pnc",
		"config/servercore/optimizations.yml": "newer sc",
		"config/clean.toml":                   "newer clean",
		receiver:                              "receiver",
		adapter:                               "script",
	})
	call(t, options{target: root, source: src, filesOnly: true, keepLocal: true, apply: true}, "", "")
	gotClean, err := os.ReadFile(filepath.Join(root, "config/clean.toml"))
	must(t, err)
	if string(gotClean) != "custom clean" {
		t.Fatalf("--keep-local failed to keep config/clean.toml: %q", gotClean)
	}
	rerun = call(t, options{target: root, source: src, filesOnly: true}, "", "")
	requireText(t, rerun, "Already up to date", "4 local edits kept")
}
