package txn

import (
	"crypto/sha256"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func put(t *testing.T, dir, name, body string) string {
	t.Helper()
	p := filepath.Join(dir, name)
	if e := os.MkdirAll(filepath.Dir(p), 0755); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(p, []byte(body), 0600); e != nil {
		t.Fatal(e)
	}
	return fmt.Sprintf("%x", sha256.Sum256([]byte(body)))
}

func acquire(t *testing.T, root string) *Lock {
	t.Helper()
	l, e := Acquire(root)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() {
		if e := l.Close(); e != nil {
			t.Error(e)
		}
	})
	return l
}

func fixture(t *testing.T, root string) (string, []Change) {
	s := filepath.Join(root, ".ctc", "stage-qa")
	return s, []Change{
		{"mods/a.jar", put(t, root, "mods/a.jar", "old"), put(t, s, "mods/a.jar", "new")},
		{"config/b", put(t, root, "config/b", "remove"), ""},
		{"kubejs/c", "", put(t, s, "kubejs/c", "add")},
		{manifest, put(t, root, manifest, "previous"), put(t, s, manifest, "current")},
	}
}

func TestRecoverFirstInstallMarker(t *testing.T) {
	root := t.TempDir()
	lock := acquire(t, root)
	stage := filepath.Join(root, ".ctc/stage-new")
	const marker = ".ctc/neoforge-installing.json"
	first := Change{marker, "", put(t, stage, marker, "marker")}
	record := Change{manifest, "", put(t, stage, manifest, "manifest")}
	p := plan{"backup-123", []Change{first, record}}
	if e := p.prepare(root, stage); e != nil {
		t.Fatal(e)
	}
	if e := p.publish(root, first); e != nil {
		t.Fatal(e)
	}
	if e := lock.Recover(); e != nil {
		t.Fatal(e)
	}
	if _, e := check(root, marker, ""); e != nil {
		t.Fatal(e)
	}
	for _, cs := range [][]Change{
		{{marker, first.After, ""}, record}, {first, {manifest, record.After, record.After}},
		{{".ctc/source.txt", "", first.After}, record},
	} {
		if e := (plan{"backup-987", cs}).validate(root); e == nil {
			t.Fatal("accepted an unrelated state change", cs)
		}
	}
}

func TestApply(t *testing.T) {
	r := t.TempDir()
	l := acquire(t, r)
	s, cs := fixture(t, r)
	if other, e := Acquire(r); e == nil {
		other.Close()
		t.Fatal("second lock accepted")
	}
	b, e := l.Apply(s, cs)
	if e != nil {
		t.Fatal(e)
	}
	for _, c := range cs {
		if _, e = check(r, c.Path, c.After); e != nil {
			t.Fatal(e)
		}
		if _, e = check(b, c.Path, c.Before); e != nil {
			t.Fatal(e)
		}
	}
	if e = l.Close(); e != nil {
		t.Fatal(e)
	}
	if e = os.Mkdir(filepath.Join(r, updating), 0700); e != nil {
		t.Fatal(e)
	}
	if other, e := Acquire(r); e == nil {
		other.Close()
		t.Fatal("Python lock ignored")
	}
}

func TestRestart(t *testing.T) {
	if r := os.Getenv("CTC_TXN_CHILD_ROOT"); r != "" {
		l := acquire(t, r)
		s, cs := fixture(t, r)
		p := plan{"backup-123", cs}
		if e := p.prepare(l.root, s); e != nil {
			t.Fatal(e)
		}
		for _, c := range cs[:3] {
			if e := p.publish(r, c); e != nil {
				t.Fatal(e)
			}
		}
		if e := os.Remove(filepath.Join(r, manifest)); e != nil {
			t.Fatal(e)
		}
		os.Exit(23)
	}
	r := t.TempDir()
	cmd := exec.Command(os.Args[0], "-test.run=^TestRestart$")
	cmd.Env = append(os.Environ(), "CTC_TXN_CHILD_ROOT="+r)
	out, e := cmd.CombinedOutput()
	if e == nil || cmd.ProcessState.ExitCode() != 23 {
		t.Fatalf("%s %v", out, e)
	}
	if ok, e := Pending(r); !ok || e != nil {
		t.Fatal(ok, e)
	}
	l := acquire(t, r)
	if e = os.RemoveAll(filepath.Join(r, ".ctc/stage-qa")); e != nil {
		t.Fatal(e)
	}
	if e = l.Recover(); e != nil {
		t.Fatal(e)
	}
	if e = l.Recover(); e != nil {
		t.Fatal(e)
	}
	for name, body := range map[string]string{"mods/a.jar": "old", "config/b": "remove", manifest: "previous", "kubejs/c": ""} {
		want := ""
		if body != "" {
			want = fmt.Sprintf("%x", sha256.Sum256([]byte(body)))
		}
		if _, e = check(r, name, want); e != nil {
			t.Fatal(e)
		}
	}
}

func TestConflict(t *testing.T) {
	r := t.TempDir()
	l := acquire(t, r)
	s, cs := fixture(t, r)
	p := plan{"backup-456", cs}
	if e := p.prepare(r, s); e != nil {
		t.Fatal(e)
	}
	for _, c := range cs {
		if e := p.publish(r, c); e != nil {
			t.Fatal(e)
		}
	}
	dest := filepath.Join(r, "mods/a.jar")
	if e := os.Remove(dest); e != nil {
		t.Fatal(e)
	}
	put(t, r, "mods/a.jar", "new")
	if e := l.Recover(); e == nil {
		t.Fatal("different file with identical hash accepted")
	}
	if _, e := check(r, manifest, cs[3].After); e != nil {
		t.Fatal("partial rollback", e)
	}
	put(t, r, "mods/a.jar", "edited")
	if e := l.Recover(); e == nil {
		t.Fatal("edit overwritten")
	}
	if ok, e := Pending(r); e != nil || !ok {
		t.Fatal(ok, e)
	}
}

func TestUnsafe(t *testing.T) {
	r := t.TempDir()
	for _, s := range []string{"../x", "config/../x", "/x", "x//y", "C:/x", "config/aux.txt", "config/a.", "mods\\a.jar", "x:ads"} {
		if _, e := Safe(r, s); e == nil {
			t.Errorf("accepted %q", s)
		}
	}
	for _, s := range []string{"world/save", "mods/a.txt", "mods/sub/a.jar", "config/.private", ".ctc/foo"} {
		p := plan{"backup-123", []Change{{Path: s}, {Path: manifest, After: strings.Repeat("0", 64)}}}
		if p.validate(r) == nil {
			t.Errorf("accepted %q", s)
		}
	}
	if e := os.Symlink(t.TempDir(), filepath.Join(r, "config")); e != nil {
		t.Skip(e)
	}
	if _, e := Safe(r, "config/item"); e == nil {
		t.Fatal("link accepted")
	}
}

func TestJournalTamper(t *testing.T) {
	r := t.TempDir()
	l := acquire(t, r)
	s, cs := fixture(t, r)
	p := plan{"backup-789", cs}
	if e := p.prepare(r, s); e != nil {
		t.Fatal(e)
	}
	if e := p.publish(r, cs[0]); e != nil {
		t.Fatal(e)
	}
	path := filepath.Join(r, pending)
	data, e := os.ReadFile(path)
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(path, append(data, ' '), 0600); e != nil {
		t.Fatal(e)
	}
	if e = l.Recover(); e == nil {
		t.Fatal("changed journal accepted")
	}
	if _, e = check(r, cs[0].Path, cs[0].After); e != nil {
		t.Fatal(e)
	}
}

func TestStaleSnapshot(t *testing.T) {
	r := t.TempDir()
	l := acquire(t, r)
	s, cs := fixture(t, r)
	edited := put(t, r, "config/b", "changed")
	if _, e := l.Apply(s, cs); e == nil {
		t.Fatal("stale snapshot accepted")
	}
	if _, e := check(r, "config/b", edited); e != nil {
		t.Fatal(e)
	}
	if _, e := check(r, cs[0].Path, cs[0].Before); e != nil {
		t.Fatal(e)
	}
	if active, e := Pending(r); active || e != nil {
		t.Fatal(active, e)
	}
}
