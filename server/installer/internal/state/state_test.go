package state

import (
	"os"
	"path/filepath"
	"testing"
)

func TestSaveLoadKeepAndLock(t *testing.T) {
	root := t.TempDir()
	st, ok, err := Load(root)
	if err != nil || ok {
		t.Fatalf("expected missing state, got ok=%v err=%v", ok, err)
	}
	st = State{
		Source: "https://example.com/feed",
		Installed: &InstalledPack{
			Pack:      "crust_to_cosmos",
			Version:   "0.3.2-beta",
			Minecraft: "1.21.1",
			NeoForge:  "21.1.268",
			Files: map[string]InstalledFile{
				"config/a.toml": {Size: 3, SHA256: "abc"},
			},
		},
	}
	if err := Save(root, st); err != nil {
		t.Fatalf("Save failed: %v", err)
	}
	got, ok, err := Load(root)
	if err != nil || !ok {
		t.Fatalf("Load failed: ok=%v err=%v", ok, err)
	}
	if got.SchemaVersion != SchemaVersion || got.Source != st.Source || got.Installed.Version != "0.3.2-beta" {
		t.Fatalf("unexpected state: %+v", got)
	}

	// Keep list supports exact paths and directory prefixes, warns on mods/.
	keepPath := filepath.Join(root, filepath.FromSlash(KeepFile))
	if err := os.WriteFile(keepPath, []byte("# comment\nconfig/custom.toml\nkubejs/server_scripts/local/\nmods/foo.jar\n"), 0644); err != nil {
		t.Fatal(err)
	}
	rules, warnings, err := ReadKeepList(root)
	if err != nil {
		t.Fatal(err)
	}
	if len(rules) != 2 || len(warnings) != 1 {
		t.Fatalf("unexpected rules=%v warnings=%v", rules, warnings)
	}
	if !MatchesKeep("config/custom.toml", rules) || !MatchesKeep("kubejs/server_scripts/local/my.js", rules) {
		t.Fatal("expected keep matches")
	}
	if MatchesKeep("config/other.toml", rules) {
		t.Fatal("unexpected keep match")
	}

	// Exclusive lock.
	l1, err := AcquireLock(root)
	if err != nil {
		t.Fatalf("AcquireLock failed: %v", err)
	}
	if _, err := AcquireLock(root); err == nil {
		t.Fatal("expected second lock acquisition to fail")
	}
	if err := l1.Close(); err != nil {
		t.Fatal(err)
	}
	l2, err := AcquireLock(root)
	if err != nil {
		t.Fatalf("AcquireLock after close failed: %v", err)
	}
	_ = l2.Close()
}
