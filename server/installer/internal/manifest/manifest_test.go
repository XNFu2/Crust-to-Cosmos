package manifest

import (
	"encoding/json"
	"strings"
	"testing"
)

func TestVersionOrdering(t *testing.T) {
	cases := [][2]string{
		{"0.2.0-beta", "0.2.0-beta.0"},
		{"0.2.0-beta.0", "0.2.0-beta.1"},
		{"0.2.0-beta.1", "0.2.0-beta.2"},
		{"0.2.0-beta.2", "0.2.0"},
		{"0.2.0", "0.3.0-beta"},
		{"0.3.0-beta", "0.3.1-beta"},
		{"0.3.1-beta", "0.3.2-beta"},
	}
	for _, pair := range cases {
		if !Older(pair[0], pair[1]) {
			t.Fatalf("expected %s < %s", pair[0], pair[1])
		}
		if Older(pair[1], pair[0]) {
			t.Fatalf("unexpected %s < %s", pair[1], pair[0])
		}
	}
	if !CanonicalVersion("0.3.2-beta") || !CanonicalVersion("0.2.0-beta.1") || !CanonicalVersion("1.0.0") {
		t.Fatal("valid canonical versions rejected")
	}
	for _, bad := range []string{"", "01.0.0", "1.0", "1.0.0-alpha", "1.0.0-beta.01"} {
		if CanonicalVersion(bad) {
			t.Fatalf("expected invalid version: %q", bad)
		}
	}
}

func TestValidatePath(t *testing.T) {
	for _, ok := range []string{
		"mods/example-1.0.jar",
		"configureddefaults/server.properties",
		"config/server.toml",
		"config/ftbquests/quests/chapters/a.snbt",
		"kubejs/server_scripts/main.js",
	} {
		if !ValidatePath(ok) {
			t.Fatalf("expected valid path: %q", ok)
		}
	}
	for _, bad := range []string{
		"",
		"server.properties",
		"default-server.properties",
		"mods/sub/a.jar",
		"mods/a.txt",
		"../secret.jar",
		"config/../mods/a.jar",
		"config/bad\\slash.toml",
		"config/bad:name.toml",
		"config/trailing ",
	} {
		if ValidatePath(bad) {
			t.Fatalf("expected invalid path: %q", bad)
		}
	}
}

func TestParseManifestAndVersions(t *testing.T) {
	data := []byte("hello")
	h := SHA256Hex(data)
	raw, _ := json.Marshal(map[string]any{
		"format":    1,
		"pack":      "crust_to_cosmos",
		"version":   "0.3.2-beta",
		"minecraft": "1.21.1",
		"neoforge":  "21.1.268",
		"overrides": map[string]any{"size": len(data), "sha256": h},
		"files": map[string]any{
			"config/a.toml":               map[string]any{"size": len(data), "sha256": h},
			"mods/crust_to_cosmos-0.6.jar": map[string]any{"size": len(data), "sha256": h, "sha1": strings.Repeat("a", 40)},
		},
	})
	m, err := ParseManifest(raw)
	if err != nil {
		t.Fatalf("ParseManifest failed: %v", err)
	}
	if m.Version != "0.3.2-beta" || len(m.Files) != 2 {
		t.Fatalf("unexpected manifest: %+v", m)
	}

	// Duplicate case-insensitive path rejected.
	dupRaw, _ := json.Marshal(map[string]any{
		"format":    1,
		"pack":      "crust_to_cosmos",
		"version":   "0.3.2-beta",
		"minecraft": "1.21.1",
		"neoforge":  "21.1.268",
		"overrides": map[string]any{"size": len(data), "sha256": h},
		"files": map[string]any{
			"config/a.toml": map[string]any{"size": len(data), "sha256": h},
			"config/A.toml": map[string]any{"size": len(data), "sha256": h},
		},
	})
	if _, err := ParseManifest(dupRaw); err == nil {
		t.Fatal("expected case-insensitive duplicate error")
	}

	// Version index sorting.
	idxRaw, _ := json.Marshal(map[string]any{
		"format": 1,
		"versions": []map[string]string{
			{"version": "0.2.0-beta.1", "sha256": h},
			{"version": "0.3.1-beta", "sha256": h},
			{"version": "0.3.0-beta", "sha256": h},
		},
	})
	list, err := ParseVersions(idxRaw)
	if err != nil {
		t.Fatalf("ParseVersions failed: %v", err)
	}
	if list[0].Version != "0.3.1-beta" || list[2].Version != "0.2.0-beta.1" {
		t.Fatalf("unexpected sort order: %+v", list)
	}

	// Mixed channels rejected.
	mixRaw, _ := json.Marshal(map[string]any{
		"format": 1,
		"versions": []map[string]string{
			{"version": "0.3.1-beta", "sha256": h},
			{"version": "0.3.1", "sha256": h},
		},
	})
	if _, err := ParseVersions(mixRaw); err == nil {
		t.Fatal("expected mixed-channel error")
	}
}
