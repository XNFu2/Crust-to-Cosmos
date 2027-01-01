package syncer

import (
	"archive/zip"
	"context"
	"crypto/sha1"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

func buildFeedFixture(t *testing.T, ver, neoforge string, files map[string][]byte) (string, manifest.Manifest) {
	t.Helper()
	feedDir := t.TempDir()
	zipPath := filepath.Join(feedDir, manifest.OverridesFile)
	f, err := os.Create(zipPath)
	if err != nil {
		t.Fatal(err)
	}
	zw := zip.NewWriter(f)
	fileSpecs := make(map[string]manifest.FileSpec, len(files))
	for name, body := range files {
		spec := manifest.FileSpec{
			Size:   int64(len(body)),
			SHA256: manifest.SHA256Hex(body),
		}
		if len(name) > 5 && name[:5] == "mods/" {
			s1 := sha1.Sum(body)
			spec.SHA1 = hex.EncodeToString(s1[:])
			spec.Archive = true
		}
		w, _ := zw.Create(name)
		_, _ = w.Write(body)
		fileSpecs[name] = spec
	}
	_ = zw.Close()
	_ = f.Close()

	ovBytes, _ := os.ReadFile(zipPath)
	m := manifest.Manifest{
		Format:    1,
		Pack:      "crust_to_cosmos",
		Version:   ver,
		Minecraft: "1.21.1",
		NeoForge:  neoforge,
		Overrides: manifest.FileSpec{Size: int64(len(ovBytes)), SHA256: manifest.SHA256Hex(ovBytes)},
		Files:     fileSpecs,
	}
	raw, _ := json.MarshalIndent(m, "", "  ")
	_ = os.WriteFile(filepath.Join(feedDir, manifest.ManifestFile), raw, 0644)
	return feedDir, m
}

func TestInstallUpdateKeepLocalMotdAndRollback(t *testing.T) {
	root := t.TempDir()
	_ = os.WriteFile(filepath.Join(root, "server.properties"), []byte("motd=Crust-to-Cosmos-0.3.0-beta-Server\r\nserver-port=25565\r\n"), 0644)

	feed1Dir, m1 := buildFeedFixture(t, "0.3.0-beta", "21.1.268", map[string][]byte{
		"config/a.toml":                []byte("v1"),
		"config/b.toml":                []byte("v1"),
		"mods/crust_to_cosmos-0.6.jar": []byte("ctc1"),
	})
	src1, err := ParseSource(feed1Dir)
	if err != nil {
		t.Fatal(err)
	}
	opt := Options{FilesOnly: true, SaveSrc: true}
	p1, err := BuildPlan(root, state.State{}, m1, opt)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := p1.Apply(context.Background(), root, state.State{}, src1, m1, opt, Hooks{}); err != nil {
		t.Fatalf("initial install failed: %v", err)
	}

	// Simulate user editing config/a.toml AND keeping config/b.toml via keep.txt.
	_ = os.WriteFile(filepath.Join(root, "config", "a.toml"), []byte("user-edit-a"), 0644)
	_ = os.WriteFile(filepath.Join(root, "config", "b.toml"), []byte("user-edit-b"), 0644)
	_ = os.WriteFile(filepath.Join(root, ".ctc", "keep.txt"), []byte("config/b.toml\n"), 0644)

	// Upgrade to 0.3.2-beta (with NeoForge change — allowed!).
	feed2Dir, m2 := buildFeedFixture(t, "0.3.2-beta", "21.1.270", map[string][]byte{
		"config/a.toml":                []byte("v2"),
		"config/b.toml":                []byte("v2"),
		"mods/crust_to_cosmos-0.7.jar": []byte("ctc2"),
	})
	src2, _ := ParseSource(feed2Dir)
	st, _, err := state.Load(root)
	if err != nil {
		t.Fatal(err)
	}
	p2, err := BuildPlan(root, st, m2, opt)
	if err != nil {
		t.Fatalf("update plan should allow NeoForge upgrade: %v", err)
	}
	if p2.Motd == nil {
		t.Fatal("expected MOTD update plan")
	}
	if p2.KeepableOverwrites() != 1 {
		t.Fatalf("expected 1 keepable overwrite (config/a.toml), got %d", p2.KeepableOverwrites())
	}
	backup, err := p2.Apply(context.Background(), root, st, src2, m2, opt, Hooks{})
	if err != nil {
		t.Fatalf("update apply failed: %v", err)
	}
	if backup == "" {
		t.Fatal("expected backup path on update")
	}

	// config/a.toml updated (and backed up), config/b.toml kept by keep.txt, MOTD updated preserving CRLF!
	gotA, _ := os.ReadFile(filepath.Join(root, "config", "a.toml"))
	gotB, _ := os.ReadFile(filepath.Join(root, "config", "b.toml"))
	gotProps, _ := os.ReadFile(filepath.Join(root, "server.properties"))
	if string(gotA) != "v2" {
		t.Fatalf("expected config/a.toml=v2, got %q", gotA)
	}
	if string(gotB) != "user-edit-b" {
		t.Fatalf("expected config/b.toml preserved, got %q", gotB)
	}
	if string(gotProps) != "motd=Crust-to-Cosmos-0.3.2-beta-Server\r\nserver-port=25565\r\n" {
		t.Fatalf("unexpected server.properties: %q", gotProps)
	}
	// Verify backup contains original edited config/a.toml and original server.properties.
	bkA, err := os.ReadFile(filepath.Join(backup, "config", "a.toml"))
	if err != nil || string(bkA) != "user-edit-a" {
		t.Fatalf("expected backup of user-edit-a, got %q err=%v", bkA, err)
	}

	// Second preview should show zero changes and no MOTD edit.
	st2, _, _ := state.Load(root)
	p3, err := BuildPlan(root, st2, m2, Options{FilesOnly: true})
	if err != nil {
		t.Fatal(err)
	}
	if p3.NeedsFiles() || p3.Motd != nil {
		t.Fatalf("expected no pending file edits after update, got %+v", p3)
	}

	// Verify explicit rollback restores backed-up files.
	st2.PendingBackup = filepath.Base(backup)
	_ = state.Save(root, st2)
	if err := Rollback(root); err != nil {
		t.Fatalf("Rollback failed: %v", err)
	}
	rbA, _ := os.ReadFile(filepath.Join(root, "config", "a.toml"))
	if string(rbA) != "user-edit-a" {
		t.Fatalf("expected rollback to restore user-edit-a, got %q", rbA)
	}
}

func TestResolveTargetMotdFromDefaultConfig(t *testing.T) {
	root := t.TempDir()
	_ = os.WriteFile(filepath.Join(root, "server.properties"), []byte("# hdr\r\nmotd=A Minecraft Server\r\nserver-port=25566\r\n"), 0644)

	feedDir, m := buildFeedFixture(t, "0.3.2-beta", "21.1.268", map[string][]byte{
		"configureddefaults/server.properties": []byte("motd=Crust-to-Cosmos-CustomTag\nonline-mode=true\n"),
		"mods/crust_to_cosmos-0.6.9.jar":       []byte("ctc"),
	})
	src, err := ParseSource(feedDir)
	if err != nil {
		t.Fatal(err)
	}
	targetMotd, err := ResolveTargetMotd(context.Background(), root, src, m)
	if err != nil {
		t.Fatalf("ResolveTargetMotd failed: %v", err)
	}
	if targetMotd != "Crust-to-Cosmos-CustomTag" {
		t.Fatalf("expected MOTD from configureddefaults/server.properties, got %q", targetMotd)
	}

	st := state.State{
		Installed: &state.InstalledPack{
			Pack: "crust_to_cosmos", Version: "0.3.1-beta", Minecraft: "1.21.1", NeoForge: "21.1.268",
			Files: map[string]state.InstalledFile{},
		},
	}
	opt := Options{FilesOnly: true, TargetMotd: targetMotd}
	p, err := BuildPlan(root, st, m, opt)
	if err != nil {
		t.Fatal(err)
	}
	if p.Motd == nil || p.Motd.Target != "Crust-to-Cosmos-CustomTag" {
		t.Fatalf("unexpected Motd plan: %+v", p.Motd)
	}
	backup, err := p.Apply(context.Background(), root, st, src, m, opt, Hooks{})
	if err != nil {
		t.Fatal(err)
	}
	gotProps, _ := os.ReadFile(filepath.Join(root, "server.properties"))
	wantProps := "# hdr\r\nmotd=Crust-to-Cosmos-CustomTag\r\nserver-port=25566\r\n"
	if string(gotProps) != wantProps {
		t.Fatalf("unexpected server.properties: %q", gotProps)
	}
	bkProps, err := os.ReadFile(filepath.Join(backup, "server.properties"))
	if err != nil || string(bkProps) != "# hdr\r\nmotd=A Minecraft Server\r\nserver-port=25566\r\n" {
		t.Fatalf("expected backup of original server.properties, got %q err=%v", bkProps, err)
	}
}
