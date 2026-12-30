package legacyzip

import (
	"crypto/sha256"
	"fmt"
	"testing"
)

func TestInventory(t *testing.T) {
	names := []string{"README.md", "ctc-companion.jar", "install.bat", "install.sh", "quest-writebacks.json", "server-manifest.json", "server-overrides.zip", "update.py"}
	// Each digest covers sorted "filename sha256\n" lines from the original ZIP.
	want := map[string]string{
		"0.2.0-beta.1": "503ab03b47b67076e3b3fa9f0b0f2a401422a4b54a1eb6da06be507404768ad5",
		"0.2.0-beta.2": "26ae96ebffdb4a8396de7b8f56fa3c9dfac63202d64c2f0ee6dc11fb62d2dda7",
	}
	got := Inventory()
	if len(got) != len(want) {
		t.Fatalf("got %d versions, want %d", len(got), len(want))
	}
	for version, digest := range want {
		files := got[version]
		if len(files) != len(names) {
			t.Errorf("%s: got %d files, want %d", version, len(files), len(names))
		}
		h := sha256.New()
		for _, name := range names {
			fmt.Fprintf(h, "%s %s\n", name, files[name])
		}
		if fmt.Sprintf("%x", h.Sum(nil)) != digest {
			t.Errorf("%s: inventory differs from original ZIP", version)
		}
	}
}

func TestIndependentInventory(t *testing.T) {
	first, second := Inventory(), Inventory()
	for version, files := range first {
		delete(files, "README.md")
		delete(first, version)
		if second[version]["README.md"] == "" || Inventory()[version]["README.md"] == "" {
			t.Errorf("%s: shared inventory", version)
		}
	}
}
