package main

import (
	"archive/zip"
	"bytes"
	"os"
	"path/filepath"
	"testing"

	"ctc/installer/internal/fetch"
)

func TestReuseOnlyRequestedThirdPartyMods(t *testing.T) {
	var data bytes.Buffer
	z := zip.NewWriter(&data)
	for _, name := range []string{"overrides/mods/correct.jar", "overrides/mods/tampered.jar", "overrides/mods/extra.jar", "overrides/" + jar, "overrides/" + receiver, "overrides/" + adapter, "overrides/config/local.toml"} {
		w, err := z.Create(name)
		must(t, err)
		_, err = w.Write([]byte("data"))
		must(t, err)
	}
	must(t, z.Close())
	root := t.TempDir()
	stage := t.TempDir()
	set(t, root, "client.zip", data.Bytes())
	mods := []fetch.Mod{
		{Path: "mods/correct.jar", SHA256: digest([]byte("data")), Size: 4},
		{Path: "mods/tampered.jar", SHA256: digest([]byte("good")), Size: 4},
		{Path: "mods/missing.jar", SHA256: digest([]byte("data")), Size: 4},
	}
	left, n, err := reuseClient(t.Context(), stage, filepath.Join(root, "client.zip"), mods)
	must(t, err)
	if n != 4 || len(left) != 2 || left[0] != mods[1] || left[1] != mods[2] {
		t.Fatal("unexpected fallback", left, n)
	}
	entries, e := os.ReadDir(filepath.Join(stage, "mods"))
	must(t, e)
	if len(entries) != 1 || entries[0].Name() != "correct.jar" {
		t.Fatal("unrequested client mod extracted")
	}
	top, e := os.ReadDir(stage)
	must(t, e)
	if len(top) != 1 {
		t.Fatal("unexpected client override extracted")
	}
}
