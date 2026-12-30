package main

import (
	"bytes"
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func put(t *testing.T, root, path string, b []byte) {
	t.Helper()
	p := filepath.Join(root, path)
	if e := os.MkdirAll(filepath.Dir(p), 0755); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(p, b, 0644); e != nil {
		t.Fatal(e)
	}
}
func fixture(t *testing.T) (string, []release) {
	t.Helper()
	root := t.TempDir()
	put(t, root, "instance.cfg", []byte("[General]\r\nManagedPack=true\r\nManagedPackType=flame\r\n"))
	put(t, root, "flame/manifest.json", []byte(`{"version":"1","files":[],"name":"CTC"}`))
	put(t, root, "flame/overrides.txt", []byte("json\r\nmods/a.jar\r\nmods/custom.jar\r\n"))
	put(t, root, ".minecraft/mods/a.jar", []byte("a"))
	put(t, root, ".minecraft/mods/other.jar", []byte("personal"))
	put(t, root, ".minecraft/mods/.index/a", []byte("user index"))
	return root, []release{{"1", map[string]any{"version": "1", "files": []any{"id"}, "name": "CTC"}, []string{trimTag, "mods/custom.jar"}, map[string]string{"a.jar": fmt.Sprintf("%x", sha256.Sum256([]byte("a")))}}}
}
func TestRoundTrip(t *testing.T) {
	root, db := fixture(t)
	p, e := inspect(filepath.Join(root, ".minecraft"), false, db)
	if e != nil || p == nil {
		t.Fatal(e)
	}
	if _, e := os.Lstat(filepath.Join(root, backupName)); !os.IsNotExist(e) {
		t.Fatal("preview wrote backup")
	}
	if e = p.write(); e != nil {
		t.Fatal(e)
	}
	if q, e := inspect(root, false, db); q != nil || e != nil {
		t.Fatal("not idempotent", e)
	}
	b, e := read(filepath.Join(root, "flame", "overrides.txt"))
	if e != nil || string(b) != trimTag+"\nmods/custom.jar\n" {
		t.Fatal("unexpected paths", e)
	}
	q, e := inspect(root, true, db)
	if e != nil || q == nil {
		t.Fatal(e)
	}
	if e = q.write(); e != nil {
		t.Fatal(e)
	}
	for path, want := range map[string][]byte{"flame/manifest.json": p.before.Manifest, "flame/overrides.txt": p.before.Overrides, ".minecraft/mods/other.jar": []byte("personal"), ".minecraft/mods/.index/a": []byte("user index")} {
		got, e := read(filepath.Join(root, path))
		if e != nil || !bytes.Equal(got, want) {
			t.Fatal(path, e)
		}
	}
}
func TestRefuse(t *testing.T) {
	for _, tc := range [][2]string{
		{"instance.cfg", "ManagedPack=false\nManagedPackType=flame"},
		{"flame/manifest.json", `{"version":"1","files":[],"name":"other"}`},
		{"flame/overrides.txt", "json\nmods/a.jar\nunknown"},
		{"flame/overrides.txt", "json\nmods/a.jar\nmods/a.jar"},
		{".minecraft/mods/a.jar", "modified"},
		{".minecraft/mods/a.jar.disabled", "a"},
		{backupName, "unknown"},
	} {
		root, db := fixture(t)
		put(t, root, tc[0], []byte(tc[1]))
		if _, e := inspect(root, false, db); e == nil {
			t.Fatal(tc)
		}
	}
}
func TestInterrupted(t *testing.T) {
	root, db := fixture(t)
	p, e := inspect(root, false, db)
	if e != nil {
		t.Fatal(e)
	}
	if e = p.write(); e != nil {
		t.Fatal(e)
	}
	put(t, root, "flame/overrides.txt", p.before.Overrides)
	for _, back := range []bool{false, true} {
		if q, e := inspect(root, back, db); q == nil || e != nil {
			t.Fatal(back, e)
		}
	}
	put(t, root, "flame/manifest.json", []byte(`{"version":"2"}`))
	if _, e := inspect(root, true, db); e == nil {
		t.Fatal("allowed downgrade")
	}
}

func TestRefuseAmbiguousOrMissingFiles(t *testing.T) {
	root, db := fixture(t)
	if err := os.Remove(filepath.Join(root, ".minecraft/mods/a.jar")); err != nil {
		t.Fatal(err)
	}
	if _, err := inspect(root, false, db); err == nil {
		t.Fatal("adopted missing JAR")
	}
	put(t, root, ".minecraft/mods/a.jar", []byte("a"))
	put(t, root, "minecraft/mods/a.jar", []byte("a"))
	if _, err := inspect(root, false, db); err == nil {
		t.Fatal("accepted ambiguous game directory")
	}
}

func TestChangedAfterInspection(t *testing.T) {
	for _, file := range []string{backupName, "flame/overrides.txt"} {
		root, db := fixture(t)
		p, err := inspect(root, false, db)
		if err != nil || p == nil {
			t.Fatal(err)
		}
		put(t, root, file, []byte("changed"))
		if p.write() == nil {
			t.Fatal("ignored unexpected change", file)
		}
		for path, want := range map[string][]byte{file: []byte("changed"), "flame/manifest.json": p.before.Manifest} {
			if got, err := read(filepath.Join(root, path)); err != nil || !bytes.Equal(got, want) {
				t.Fatal("overwrote", path, err)
			}
		}
	}
}
