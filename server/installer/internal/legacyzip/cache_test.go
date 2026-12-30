package legacyzip

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func write(t *testing.T, s store, path, data string) string {
	t.Helper()
	p := filepath.Join(s.root, path)
	if e := os.MkdirAll(filepath.Dir(p), 0700); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(p, []byte(data), 0600); e != nil {
		t.Fatal(e)
	}
	return p
}
func fixture(t *testing.T) store {
	t.Helper()
	files := map[string]string{}
	s := store{t.TempDir(), map[string]map[string]string{"test": files}, time.Now().UTC()}
	for n := range Inventory()["0.2.0-beta.1"] {
		write(t, s, n, n)
		files[n] = fmt.Sprintf("%x", sha256.Sum256([]byte(n)))
	}
	write(t, s, "world/session.lock", "☃")
	for _, n := range []string{managed, "world/level.dat", "mods/anything.jar", "run.sh", "eula.txt", "extra.py", "readme.txt"} {
		write(t, s, n, "private")
	}
	return s
}
func checkFile(t *testing.T, s store, name, want string) {
	t.Helper()
	raw, err := os.ReadFile(filepath.Join(s.root, name))
	if err != nil || string(raw) != want {
		t.Fatal(name, err)
	}
}
func mustPlan(t *testing.T, s store, n int) Plan {
	t.Helper()
	p, e := s.preview()
	if e != nil || len(p.Files) != n {
		t.Fatalf("plan %+v %v", p, e)
	}
	return p
}
func stage(t *testing.T, s store) {
	t.Helper()
	if e := s.apply(mustPlan(t, s, 8), "M"); e != nil {
		t.Fatal(e)
	}
}
func TestRoundTrip(t *testing.T) {
	s := fixture(t)
	write(t, s, "README.md", "my notes")
	p := mustPlan(t, s, 7)
	if p.Cached || len(p.Skipped) != 1 || p.Skipped[0] != "README.md" {
		t.Fatal(p)
	}
	if e := s.apply(p, "M"); e != nil {
		t.Fatal(e)
	}
	c := mustPlan(t, s, 7)
	if !c.Cached || c.CanPurge || s.apply(c, "P") == nil {
		t.Fatal(c)
	}
	for _, n := range c.Files {
		checkFile(t, s, Cache+"/"+n, n)
	}
	if e := s.apply(c, "R"); e != nil {
		t.Fatal(e)
	}
	for _, n := range c.Files {
		checkFile(t, s, n, n)
	}
	if _, e := os.Lstat(filepath.Join(s.root, Cache)); !os.IsNotExist(e) {
		t.Fatal("left cache")
	}
	checkFile(t, s, "README.md", "my notes")
	for _, n := range []string{managed, "world/level.dat", "mods/anything.jar", "run.sh", "eula.txt", "extra.py", "readme.txt"} {
		checkFile(t, s, n, "private")
	}
}
func TestChangesCancel(t *testing.T) {
	for _, n := range []string{"install.sh", managed, "server-manifest.json", "world/session.lock", ".ctc/updating/pending.json", ".ctc/neoforge-installing.json"} {
		t.Run(n, func(t *testing.T) {
			s := fixture(t)
			p := mustPlan(t, s, 8)
			write(t, s, n, "edited")
			if s.apply(p, "M") == nil {
				t.Fatal("accepted changed selection")
			}
			checkFile(t, s, n, "edited")
			checkFile(t, s, "update.py", "update.py")
		})
	}
	s := fixture(t)
	write(t, s, "update.py", "custom")
	write(t, s, "server-overrides.zip", "custom")
	if _, err := s.preview(); err == nil {
		t.Fatal("no witness")
	}
}
func TestConflicts(t *testing.T) {
	for _, name := range []string{"install.sh", Cache + "/install.sh", Cache + "/note", receiptName} {
		t.Run(name, func(t *testing.T) {
			s := fixture(t)
			stage(t, s)
			p := mustPlan(t, s, 8)
			write(t, s, name, "private")
			if s.apply(p, "R") == nil {
				t.Fatal("accepted conflict")
			}
			checkFile(t, s, name, "private")
			checkFile(t, s, Cache+"/update.py", "update.py")
		})
	}
}
func TestNoOverwriteOrAliases(t *testing.T) {
	s := fixture(t)
	if e := s.move("update.py", "run.sh", s.packs["test"]["update.py"]); e == nil {
		t.Fatal("clobber")
	}
	checkFile(t, s, "run.sh", "private")
	if e := os.Link(filepath.Join(s.root, "update.py"), filepath.Join(s.root, "copy")); e != nil {
		t.Fatal(e)
	}
	if _, e := s.preview(); e == nil {
		t.Fatal("accepted hard link")
	}
}
func TestForeignReceipt(t *testing.T) {
	s := fixture(t)
	stage(t, s)
	r := receipt{Release: "test", Created: s.now, Names: []string{"../world/level.dat", "server-manifest.json", "update.py"}}
	r.Checksum = r.checksum()
	b, _ := json.Marshal(r)
	write(t, s, receiptName, string(b))
	if _, err := s.preview(); err == nil {
		t.Fatal("trusted receipt path")
	}
	checkFile(t, s, "world/level.dat", "private")
}
func TestPartialAndLateRestore(t *testing.T) {
	s := fixture(t)
	stage(t, s)
	if e := s.move(Cache+"/README.md", "README.md", s.packs["test"]["README.md"]); e != nil {
		t.Fatal(e)
	}
	s.now = s.now.Add(hold + time.Hour)
	p := mustPlan(t, s, 7)
	if p.CanPurge {
		t.Fatal("purge partial move")
	}
	if e := s.apply(p, "R"); e != nil {
		t.Fatal(e)
	}
	mustPlan(t, s, 8)
}
func TestPurge(t *testing.T) {
	for _, action := range []string{"P", "resume-P", "resume-R"} {
		t.Run(action, func(t *testing.T) {
			s := fixture(t)
			stage(t, s)
			due := mustPlan(t, s, 8).PurgeAfter
			s.now = due.Add(-time.Second)
			c := mustPlan(t, s, 8)
			if c.CanPurge || s.apply(c, "P") == nil {
				t.Fatal("early purge")
			}
			s.now = due
			c = mustPlan(t, s, 8)
			if !c.CanPurge {
				t.Fatal("past hold")
			}
			if action != "P" {
				if err := os.Rename(filepath.Join(s.root, receiptName), filepath.Join(s.root, purgingName)); err != nil {
					t.Fatal(err)
				}
				if err := os.Remove(filepath.Join(s.root, Cache, "README.md")); err != nil {
					t.Fatal(err)
				}
				c = mustPlan(t, s, 7)
				if !c.Purging {
					t.Fatal("missing purge marker")
				}
			}
			if err := s.apply(c, action[len(action)-1:]); err != nil {
				t.Fatal(err)
			}
			if _, e := os.Lstat(filepath.Join(s.root, Cache)); !os.IsNotExist(e) {
				t.Fatal("left cache")
			}
			if action == "resume-R" {
				checkFile(t, s, "update.py", "update.py")
			} else if _, e := os.Lstat(filepath.Join(s.root, "update.py")); !os.IsNotExist(e) {
				t.Fatal("unexpected root file")
			}
			checkFile(t, s, "world/level.dat", "private")
		})
	}
}
