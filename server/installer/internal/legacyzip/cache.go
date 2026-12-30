package legacyzip

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"time"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/txn"
	"ctc/installer/internal/worldguard"
)

// Cache holds one undoable batch on the server filesystem. Never sweep it at startup.
const Cache = ".ctc/legacy-zip-cache"
const receiptName = Cache + "/receipt.json"
const purgingName = Cache + "/purge-in-progress.json"
const hold = 30 * 24 * time.Hour
const managed = ".ctc/server-manifest.json"

type Plan struct {
	Version          string
	Files, Skipped   []string
	Cached, CanPurge bool
	Purging          bool
	PurgeAfter       time.Time
	state, batch     string
}
type receipt struct {
	Release  string
	Created  time.Time
	Names    []string
	Checksum string
}

type store struct {
	root  string
	packs map[string]map[string]string
	now   time.Time
}

func Preview(root string) (Plan, error) {
	return (store{root, Inventory(), time.Now().UTC()}).preview()
}

// Open only existing regular files with a single directory entry. In particular,
// reject links at either end, even if the bytes match a known ZIP exactly.
func (s store) open(name string) (*os.File, error) {
	p, err := txn.Safe(s.root, name)
	if err != nil {
		return nil, err
	}
	i, err := os.Lstat(p)
	if err != nil {
		return nil, err
	}
	if !i.Mode().IsRegular() || i.Size() > 16<<20 {
		return nil, fmt.Errorf("unexpected file type or size: %s", name)
	}
	f, err := os.Open(p)
	if err != nil {
		return nil, err
	}
	actual, err := f.Stat()
	if err == nil && !os.SameFile(i, actual) {
		err = errors.New("file changed during check")
	}
	if err == nil {
		err = worldguard.SingleLink(f)
	}
	if err != nil {
		f.Close()
		return nil, fmt.Errorf("%s: %w", name, err)
	}
	return f, nil
}

func (s store) hash(name string) (string, error) {
	f, err := s.open(name)
	if os.IsNotExist(err) {
		return "", nil
	}
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err = io.Copy(h, f); err != nil {
		return "", err
	}
	return fmt.Sprintf("%x", h.Sum(nil)), nil
}

func (s store) preview() (Plan, error) {
	var p Plan
	active, err := txn.Pending(s.root)
	if err != nil {
		return p, err
	}
	if active {
		return p, errors.New("finish the interrupted update first")
	}
	pending, err := txn.Safe(s.root, loader.Pending)
	if err != nil {
		return p, err
	}
	if _, e := os.Lstat(pending); !os.IsNotExist(e) {
		return p, errors.New("finish NeoForge setup first")
	}
	p.state, err = s.hash(managed)
	if err != nil {
		return p, err
	}
	if p.state == "" {
		return p, errors.New("no CTC installation record")
	}
	if err = worldguard.Stopped(s.root); err != nil {
		return p, err
	}
	dir, err := txn.Safe(s.root, Cache)
	if err != nil {
		return p, err
	}
	entries, err := os.ReadDir(dir)
	if err == nil {
		return s.cached(p, entries)
	}
	if !os.IsNotExist(err) {
		return p, err
	}

	id, err := s.hash("server-manifest.json")
	if err != nil {
		return p, err
	}
	for v, known := range s.packs {
		if id != "" && id == known["server-manifest.json"] {
			p.Version = v
			break
		}
	}
	if p.Version == "" {
		return p, errors.New("no original Beta.1 or Beta.2 ZIP manifest in the server folder")
	}
	witness := false
	for name, want := range s.packs[p.Version] {
		got, e := s.hash(name)
		if e != nil {
			return p, e
		}
		if got == "" {
			continue
		}
		if got != want {
			p.Skipped = append(p.Skipped, name)
			continue
		}
		p.Files = append(p.Files, name)
		if name == "server-overrides.zip" || name == "update.py" {
			witness = true
		}
	}
	if !witness {
		return Plan{}, errors.New("expected an original update.py or server-overrides.zip beside the ZIP manifest")
	}
	slices.Sort(p.Files)
	slices.Sort(p.Skipped)
	return p, nil
}

func (r receipt) checksum() string {
	r.Checksum = ""
	raw, _ := json.Marshal(r)
	return fmt.Sprintf("%x", sha256.Sum256(raw))
}

// Only compiled inventory names can become paths. The receipt is untrusted.
// A partially completed move can be restored if all unmoved originals match.
func (s store) cached(p Plan, entries []os.DirEntry) (Plan, error) {
	record := receiptName
	for _, entry := range entries {
		if Cache+"/"+entry.Name() == purgingName {
			record = purgingName
			p.Purging = true
		}
	}
	f, err := s.open(record)
	if err != nil {
		return p, fmt.Errorf("unrecognized cache: %w", err)
	}
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, 8193))
	if err != nil {
		return p, err
	}
	var r receipt
	invalid := errors.New("invalid cache receipt; keep the cache for manual recovery")
	if len(b) > 8192 || json.Unmarshal(b, &r) != nil || len(r.Names) < 2 || !slices.IsSorted(r.Names) || r.Created.IsZero() || r.Checksum != r.checksum() {
		return p, invalid
	}
	raw, err := json.Marshal(r)
	known := s.packs[r.Release]
	if err != nil || !bytes.Equal(b, raw) || known == nil || !slices.Contains(r.Names, "server-manifest.json") || !(slices.Contains(r.Names, "server-overrides.zip") || slices.Contains(r.Names, "update.py")) {
		return p, invalid
	}
	for i, name := range r.Names {
		if known[name] == "" || i > 0 && name == r.Names[i-1] {
			return p, invalid
		}
	}
	present := map[string]bool{}
	for _, e := range entries {
		if Cache+"/"+e.Name() == record {
			continue
		}
		if !slices.Contains(r.Names, e.Name()) {
			return p, fmt.Errorf("unexpected cache entry %q; nothing changed", e.Name())
		}
		present[e.Name()] = true
	}
	for _, name := range r.Names {
		if !present[name] {
			got, e := s.hash(name)
			if e != nil || (got != known[name] && !(p.Purging && got == "")) {
				return p, fmt.Errorf("missing or changed cached file: %s", name)
			}
			continue
		}
		got, e := s.hash(Cache + "/" + name)
		if e != nil || got != known[name] {
			return p, fmt.Errorf("unverified cached file: %s", name)
		}
		if got, e = s.hash(name); e != nil || got != "" {
			return p, fmt.Errorf("restore blocked: %s exists or is unsafe; nothing overwritten", name)
		}
		p.Files = append(p.Files, name)
	}
	if len(p.Files) == 0 {
		return p, errors.New("empty cache with a receipt; check it manually")
	}
	p.Version, p.batch, p.Cached = r.Release, r.Checksum, true
	info, err := f.Stat()
	if err != nil {
		return p, err
	}
	since := r.Created
	if info.ModTime().After(since) {
		since = info.ModTime().UTC()
	}
	p.PurgeAfter = since.Add(hold)
	p.CanPurge = (p.Purging || len(p.Files) == len(r.Names)) && !s.now.Before(p.PurgeAfter)
	return p, nil
}
