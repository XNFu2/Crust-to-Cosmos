package migrate

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

func writeV1Fixture(t *testing.T, root string) {
	t.Helper()
	ctc := filepath.Join(root, ".ctc")
	for _, dir := range []string{"downloads", "backup-123", "legacy-zip-cache", "imports", "stage-tmp"} {
		if err := os.MkdirAll(filepath.Join(ctc, dir), 0755); err != nil {
			t.Fatal(err)
		}
	}
	body := []byte("ok")
	h := manifest.SHA256Hex(body)
	raw, _ := json.Marshal(map[string]any{
		"format":    1,
		"pack":      "crust_to_cosmos",
		"version":   "0.3.0-beta",
		"minecraft": "1.21.1",
		"neoforge":  "21.1.268",
		"overrides": map[string]any{"size": len(body), "sha256": h},
		"files": map[string]any{
			"config/test.toml":            map[string]any{"size": len(body), "sha256": h},
			"mods/crust_to_cosmos-0.6.jar": map[string]any{"size": len(body), "sha256": h, "sha1": strings.Repeat("b", 40)},
		},
	})
	_ = os.WriteFile(filepath.Join(ctc, "server-manifest.json"), raw, 0644)
	_ = os.WriteFile(filepath.Join(ctc, "source.txt"), []byte("\uFEFFhttps://example.com/feed\n"), 0644)
	_ = os.WriteFile(filepath.Join(ctc, "keep.txt"), []byte("config/test.toml\n"), 0644)
	_ = os.WriteFile(filepath.Join(ctc, "downloads", "cached-mod"), []byte("moddata"), 0644)
	_ = os.WriteFile(filepath.Join(ctc, "backup-123", "old.txt"), []byte("old"), 0644)
	_ = os.WriteFile(filepath.Join(ctc, "legacy-zip-cache", "update.py"), []byte("# old"), 0644)
	_ = os.WriteFile(filepath.Join(ctc, "neoforge-installing.json"), []byte("{}"), 0644)
	_ = os.MkdirAll(filepath.Join(ctc, "updating", "go-installer-v1"), 0755)
}

func TestPreviewDoesNotMutateAndMigrateConverts(t *testing.T) {
	root := t.TempDir()
	writeV1Fixture(t, root)

	if !Needed(root) {
		t.Fatal("expected Needed=true")
	}
	st, ok, err := PreviewV1(root)
	if err != nil || !ok {
		t.Fatalf("PreviewV1 failed: ok=%v err=%v", ok, err)
	}
	if st.Source != "https://example.com/feed" || st.Installed.Version != "0.3.0-beta" {
		t.Fatalf("unexpected preview state: %+v", st)
	}
	// Verify disk untouched.
	if _, err := os.Stat(filepath.Join(root, ".ctc", "state.json")); !os.IsNotExist(err) {
		t.Fatal("PreviewV1 must not create state.json")
	}
	if _, err := os.Stat(filepath.Join(root, ".ctc", "server-manifest.json")); err != nil {
		t.Fatal("PreviewV1 must not move server-manifest.json")
	}

	res, err := MigrateIfNeeded(root)
	if err != nil {
		t.Fatalf("MigrateIfNeeded failed: %v", err)
	}
	if !res.Migrated || res.FromVersion != "0.3.0-beta" {
		t.Fatalf("unexpected migration result: %+v", res)
	}
	if Needed(root) {
		t.Fatal("Needed should be false after migration")
	}

	// Verify v2 layout.
	loaded, exists, err := state.Load(root)
	if err != nil || !exists || loaded.SchemaVersion != 2 || loaded.Source != "https://example.com/feed" {
		t.Fatalf("unexpected v2 state: exists=%v err=%v st=%+v", exists, err, loaded)
	}
	for _, mustExist := range []string{
		".ctc/keep.txt",
		".ctc/cache/cached-mod",
		".ctc/backups/v1-backup-123/old.txt",
		".ctc/backups/legacy-zip-cache/update.py",
		".ctc/backups/v1-meta/server-manifest.json",
		".ctc/backups/v1-meta/source.txt",
	} {
		if _, err := os.Stat(filepath.Join(root, filepath.FromSlash(mustExist))); err != nil {
			t.Fatalf("expected migrated path %s: %v", mustExist, err)
		}
	}
	for _, mustGone := range []string{
		".ctc/server-manifest.json",
		".ctc/source.txt",
		".ctc/downloads",
		".ctc/backup-123",
		".ctc/legacy-zip-cache",
		".ctc/neoforge-installing.json",
		".ctc/stage-tmp",
		".ctc/updating",
	} {
		if _, err := os.Stat(filepath.Join(root, filepath.FromSlash(mustGone))); !os.IsNotExist(err) {
			t.Fatalf("expected v1 path %s to be moved/cleaned", mustGone)
		}
	}
}

func TestInterruptedV1Blocked(t *testing.T) {
	root := t.TempDir()
	writeV1Fixture(t, root)
	if err := os.WriteFile(filepath.Join(root, ".ctc", "updating", "pending.json"), []byte("{}"), 0644); err != nil {
		t.Fatal(err)
	}
	if _, _, err := PreviewV1(root); err == nil {
		t.Fatal("expected PreviewV1 to block interrupted v1 update")
	}
	if _, err := MigrateIfNeeded(root); err == nil {
		t.Fatal("expected MigrateIfNeeded to block interrupted v1 update")
	}
}
