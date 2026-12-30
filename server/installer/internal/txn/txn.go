package txn

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

const manifest = ".ctc/server-manifest.json"

type Change struct{ Path, Before, After string }
type plan struct {
	Backup  string
	Changes []Change
}

var digest = regexp.MustCompile("^[0-9a-f]{64}$")
var backupName = regexp.MustCompile("^backup-[0-9]+$")

func (p plan) validate(root string) error {
	if !backupName.MatchString(p.Backup) || len(p.Changes) == 0 {
		return errors.New("invalid transaction header")
	}
	seen := map[string]bool{}
	for j, c := range p.Changes {
		if _, e := Safe(root, c.Path); e != nil {
			return e
		}
		key := strings.ToLower(c.Path)
		if seen[key] || c.Before != "" && !digest.MatchString(c.Before) || c.After != "" && !digest.MatchString(c.After) {
			return fmt.Errorf("duplicate path or invalid digest for %s", c.Path)
		}
		seen[key] = true
		if j == len(p.Changes)-1 {
			if c.Path != manifest || c.After == "" {
				return errors.New("transaction must publish the manifest last")
			}
			continue
		}
		// Only a fresh install can add the loader marker, immediately
		// before publishing its first manifest. Never replace or remove one.
		if c.Path == ".ctc/neoforge-installing.json" && j == len(p.Changes)-2 &&
			c.Before == "" && c.After != "" && p.Changes[j+1].Before == "" {
			continue
		}
		parts := strings.Split(c.Path, "/")
		if len(parts) < 2 || !(parts[0] == "config" || parts[0] == "kubejs" || parts[0] == "mods" && len(parts) == 2 && strings.HasSuffix(c.Path, ".jar")) {
			return fmt.Errorf("unmanaged file %s", c.Path)
		}
		for _, s := range parts {
			if strings.HasPrefix(s, ".") {
				return fmt.Errorf("hidden component in %s", c.Path)
			}
		}
	}
	return nil
}

func check(root, path, want string) (string, error) {
	p, e := Safe(root, path)
	if e != nil {
		return "", e
	}
	got, e := Hash(p)
	if e != nil {
		return "", e
	}
	if got != want {
		return "", fmt.Errorf("unexpected contents or missing file: %s", p)
	}
	return p, nil
}

func link(src, dest string) error {
	if e := os.MkdirAll(filepath.Dir(dest), 0755); e != nil {
		return e
	}
	if e := os.Link(src, dest); e != nil {
		return fmt.Errorf("cannot create exclusive hard link; use one local volume supporting hard links: %w", e)
	}
	return nil
}

func same(a, b string) bool {
	x, e := os.Lstat(a)
	if e != nil {
		return false
	}
	y, e := os.Lstat(b)
	return e == nil && os.SameFile(x, y)
}

func (p plan) base() string { return ".ctc/" + p.Backup + "/" }

func (p plan) proof(data []byte) string {
	return fmt.Sprintf("%splan-%x.json", p.base(), sha256.Sum256(data))
}

// Pin both versions before publishing the journal. This makes recovery
// independent of the download cache and of the lifetime of the stage.
func (p plan) prepare(root, stage string) error {
	if e := p.validate(root); e != nil {
		return e
	}
	for _, c := range p.Changes {
		dest, e := check(root, c.Path, c.Before)
		if e != nil {
			return e
		}
		if c.Before != "" {
			old, e := Safe(root, p.base()+c.Path)
			if e != nil {
				return e
			}
			if e = link(dest, old); e != nil {
				return e
			}
		}
		if c.After != "" {
			src, e := check(stage, c.Path, c.After)
			if e != nil {
				return e
			}
			next, e := Safe(root, p.base()+".new/"+c.Path)
			if e != nil {
				return e
			}
			if e = link(src, next); e != nil {
				return e
			}
		}
	}
	data, e := json.Marshal(p)
	if e != nil {
		return e
	}
	path, e := Safe(root, p.proof(data))
	if e != nil {
		return e
	}
	f, e := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if e != nil {
		return e
	}
	_, e = f.Write(data)
	if e == nil {
		e = f.Sync()
	}
	if e = errors.Join(e, f.Close()); e != nil {
		return e
	}
	journal, e := Safe(root, pending)
	if e != nil {
		return e
	}
	return link(path, journal)
}

func (p plan) publish(root string, c Change) error {
	dest, e := check(root, c.Path, c.Before)
	if e != nil {
		return e
	}
	if c.Before != "" {
		old, e := Safe(root, p.base()+c.Path)
		if e != nil {
			return e
		}
		if !same(dest, old) {
			return fmt.Errorf("local file replaced: %s", dest)
		}
		if e = os.Remove(dest); e != nil {
			return e
		}
	}
	if c.After != "" {
		next, e := check(root, p.base()+".new/"+c.Path, c.After)
		if e != nil {
			return e
		}
		return link(next, dest)
	}
	return nil
}

func (l *Lock) Apply(stage string, changes []Change) (string, error) {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.file == nil {
		return "", errors.New("installer lock closed")
	}
	if active, e := Pending(l.root); e != nil {
		return "", e
	} else if active {
		return "", errors.New("recover the pending transaction first")
	}
	stage, e := filepath.Abs(stage)
	if e != nil {
		return "", e
	}
	dir, e := Safe(l.root, ".ctc")
	if e != nil {
		return "", e
	}
	if filepath.Dir(stage) != dir || !strings.HasPrefix(filepath.Base(stage), "stage-") {
		return "", errors.New("invalid stage directory")
	}
	backup, e := os.MkdirTemp(dir, "backup-")
	if e != nil {
		return "", e
	}
	p := plan{filepath.Base(backup), changes}
	if e = p.prepare(l.root, stage); e != nil {
		os.RemoveAll(backup)
		return "", e
	}
	for _, c := range changes {
		if e = p.publish(l.root, c); e != nil {
			break
		}
	}
	if e == nil {
		e = l.finish()
	}
	if e != nil {
		return backup, errors.Join(e, l.recover())
	}
	// Journal deletion commits. Cleanup failure cannot undo that decision.
	os.RemoveAll(filepath.Join(backup, ".new"))
	return backup, nil
}

func (l *Lock) finish() error {
	path, e := Safe(l.root, pending)
	if e != nil {
		return e
	}
	return os.Remove(path)
}

func (l *Lock) Recover() error {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.file == nil {
		return errors.New("installer lock closed")
	}
	return l.recover()
}

func (l *Lock) recover() error {
	active, e := Pending(l.root)
	if e != nil || !active {
		return e
	}
	journal, e := Safe(l.root, pending)
	if e != nil {
		return e
	}
	info, e := os.Lstat(journal)
	if e != nil {
		return e
	}
	if !info.Mode().IsRegular() {
		return errors.New("invalid journal type")
	}
	data, e := os.ReadFile(journal)
	if e != nil {
		return e
	}
	var p plan
	if e = json.Unmarshal(data, &p); e != nil {
		return e
	}
	if e = p.validate(l.root); e != nil {
		return e
	}
	proof, e := Safe(l.root, p.proof(data))
	if e != nil {
		return e
	}
	if !same(proof, journal) {
		return errors.New("journal does not match original transaction")
	}
	// Audit the whole plan first, then re-check each file just before rollback.
	for _, apply := range []bool{false, true} {
		for j := len(p.Changes) - 1; j >= 0; j-- {
			if e = p.restore(l.root, p.Changes[j], apply); e != nil {
				return fmt.Errorf("recovery stopped; journal retained: %w", e)
			}
		}
	}
	if e = l.finish(); e != nil {
		return e
	}
	// Drop only the known aliases. Never recursively delete a journal-supplied tree.
	for _, c := range p.Changes {
		for _, prefix := range []string{"", ".new/"} {
			if file, e := Safe(l.root, p.base()+prefix+c.Path); e == nil {
				os.Remove(file)
			}
		}
	}
	return nil
}

func (p plan) restore(root string, c Change, apply bool) error {
	old, e := check(root, p.base()+c.Path, c.Before)
	if e != nil {
		return e
	}
	next, e := check(root, p.base()+".new/"+c.Path, c.After)
	if e != nil {
		return e
	}
	dest, e := Safe(root, c.Path)
	if e != nil {
		return e
	}
	got, e := Hash(dest)
	if e != nil {
		return e
	}
	if got == c.Before {
		return nil
	}
	if got != "" && (got != c.After || !same(dest, next)) {
		return fmt.Errorf("local file changed: %s", dest)
	}
	if !apply {
		return nil
	}
	if got != "" {
		if e = os.Remove(dest); e != nil {
			return e
		}
	}
	if c.Before != "" {
		return link(old, dest)
	}
	return nil
}
