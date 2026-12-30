package worldguard

import (
	"os"
	"path/filepath"
	"testing"
)

func put(t *testing.T, root, path, data string) string {
	t.Helper()
	p := filepath.Join(root, path)
	if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(data), 0600); err != nil {
		t.Fatal(err)
	}
	return p
}
func TestStopped(t *testing.T) {
	root := t.TempDir()
	if Stopped(root) == nil {
		t.Fatal("accepted empty server")
	}
	if entries, err := os.ReadDir(root); err != nil || len(entries) != 0 {
		t.Fatal("created files", err)
	}
	put(t, root, "server.properties", "# level-name=bad\r\nlevel-name : saves/my world\r\nmotd=ax\\:b")
	lock := put(t, root, "saves/my world/session.lock", "☃")
	if err := Stopped(root); err != nil {
		t.Fatal(err)
	}
	if data, err := os.ReadFile(lock); err != nil || string(data) != "☃" {
		t.Fatal("changed lock", err)
	}
	put(t, root, "other/session.lock", "bad")
	if Stopped(root) == nil {
		t.Fatal("ignored malformed secondary lock")
	}
}
func TestRequireConfiguredLock(t *testing.T) {
	root := t.TempDir()
	put(t, root, "world/session.lock", "☃")
	put(t, root, "server.properties", "level-name=active")
	if Stopped(root) == nil {
		t.Fatal("an unrelated idle world cannot establish shutdown")
	}
}

func TestUnsafe(t *testing.T) {
	root := t.TempDir()
	put(t, root, "world/session.lock", "☃")
	for _, v := range []string{"", "..", "../else", "/abs", "C:/path", "a/../b", "a\\b", "foo\\\nbar", "a."} {
		put(t, root, "server.properties", "level-name="+v)
		if Stopped(root) == nil {
			t.Errorf("accepted %q", v)
		}
	}
}
func TestLink(t *testing.T) {
	root := t.TempDir()
	put(t, root, "world/session.lock", "☃")
	if err := os.Symlink(t.TempDir(), filepath.Join(root, "other")); err != nil {
		t.Skip(err)
	}
	if Stopped(root) == nil {
		t.Fatal("accepted linked world")
	}
}

func TestHardlink(t *testing.T) {
	root := t.TempDir()
	p := put(t, root, "world/session.lock", "☃")
	if err := os.Link(p, filepath.Join(root, "copy")); err != nil {
		t.Skip(err)
	}
	if Stopped(root) == nil {
		t.Fatal("accepted hard link")
	}
}
