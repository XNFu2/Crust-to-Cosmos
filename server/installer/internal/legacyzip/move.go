package legacyzip

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"time"

	"ctc/installer/internal/swap"
	"ctc/installer/internal/txn"
	"ctc/installer/internal/worldguard"
)

// Apply is called only from the interactive menu after the three confirmations.
// Recompute the entire selection under the same installer lock as pack updates.
func Apply(root string, p Plan, action string) error {
	return (store{root, Inventory(), time.Now().UTC()}).apply(p, action)
}

func (s store) apply(p Plan, action string) (result error) {
	allowed := action == "M" && !p.Cached || action == "R" && p.Cached || action == "P" && p.Cached && p.CanPurge
	if !allowed || len(p.Files) == 0 || p.state == "" {
		return errors.New("action unavailable")
	}
	if err := worldguard.Stopped(s.root); err != nil {
		return err
	}
	lock, err := txn.Acquire(s.root)
	if err != nil {
		return err
	}
	defer func() { result = errors.Join(result, lock.Close()) }()
	current, err := s.preview()
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(current, p) {
		return errors.New("files or eligibility changed; review again")
	}
	dir, err := txn.Safe(s.root, Cache)
	if err != nil {
		return err
	}
	record, err := txn.Safe(s.root, receiptName)
	if err != nil {
		return err
	}
	if action == "M" {
		if err = os.Mkdir(dir, 0700); err != nil {
			return err
		}
		r := receipt{Release: p.Version, Created: s.now, Names: p.Files}
		r.Checksum = r.checksum()
		p.batch = r.Checksum
		if err = writeReceipt(record, r); err != nil {
			return errors.Join(err, os.Remove(dir))
		}
	}
	// Record an explicitly confirmed purge before the first permanent change.
	// After interruption, only verified remaining files are offered for R or P.
	if p.Purging || action == "P" {
		marker, e := txn.Safe(s.root, purgingName)
		if e != nil {
			return e
		}
		if !p.Purging {
			if e = swap.MoveNew(record, marker); e != nil {
				return e
			}
		}
		record = marker
	}
	from, to := "", Cache+"/"
	if p.Cached {
		from, to = to, from
	}
	hashes := s.packs[p.Version]
	for i, name := range p.Files {
		err = worldguard.Stopped(s.root)
		if err == nil {
			if action == "P" {
				err = s.purge(name, hashes[name])
			} else {
				err = s.move(from+name, to+name, hashes[name])
			}
		}
		if err == nil {
			continue
		}
		if action == "P" {
			return fmt.Errorf("purge stopped after %d files; check %s: %w", i, Cache, err)
		}
		var revert error
		for j := i - 1; j >= 0; j-- {
			if e := worldguard.Stopped(s.root); e != nil {
				revert = errors.Join(revert, e)
				break
			}
			n := p.Files[j]
			revert = errors.Join(revert, s.move(to+n, from+n, hashes[n]))
		}
		if revert == nil && action == "M" {
			revert = s.finish(record, dir, p.batch)
		}
		if revert != nil {
			return fmt.Errorf("move interrupted; check %s and the server folder: %w", Cache, errors.Join(err, revert))
		}
		return fmt.Errorf("move stopped; earlier moves rolled back: %w", err)
	}
	if p.Cached {
		return s.finish(record, dir, p.batch)
	}
	return nil
}

func writeReceipt(path string, r receipt) error {
	raw, err := json.Marshal(r)
	if err != nil {
		return err
	}
	f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(raw)
	if err == nil {
		err = f.Sync()
	}
	err = errors.Join(err, f.Close())
	if err != nil {
		return errors.Join(err, os.Remove(path))
	}
	return nil
}

// Only the known receipt and a now-empty directory can be removed. No recursion.
func (s store) finish(record, dir, checksum string) error {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return err
	}
	if len(entries) != 1 || entries[0].Name() != filepath.Base(record) {
		return errors.New("cache changed; inspect remaining files manually")
	}
	raw, err := os.ReadFile(record)
	var r receipt
	if err != nil || json.Unmarshal(raw, &r) != nil || r.checksum() != checksum || r.Checksum != checksum {
		return errors.New("cache receipt changed; check it manually")
	}
	expected, _ := json.Marshal(r)
	if string(expected) != string(raw) {
		return errors.New("cache receipt changed; check it manually")
	}
	if err = os.Remove(record); err != nil {
		return err
	}
	return os.Remove(dir)
}

// Each move is a single no-replace operation. No copying or overwriting
// fallback on unsupported filesystems, across volumes or on sharing failures.
func (s store) move(from, to, want string) error {
	src, err := txn.Safe(s.root, from)
	if err != nil {
		return err
	}
	dst, err := txn.Safe(s.root, to)
	if err != nil {
		return err
	}
	if got, e := s.hash(from); e != nil || got != want {
		return fmt.Errorf("source changed: %s", from)
	}
	return swap.MoveNew(src, dst)
}

func (s store) purge(name, want string) error {
	path, err := txn.Safe(s.root, Cache+"/"+name)
	if err != nil {
		return err
	}
	if got, e := s.hash(Cache + "/" + name); e != nil || got != want {
		return fmt.Errorf("changed cache file: %s", name)
	}
	return os.Remove(path)
}
