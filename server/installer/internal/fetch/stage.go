package fetch

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"sync"
	"time"
)

type Mod struct {
	Path, Prior, SHA256, SHA1 string
	Size, FileID              int64
}

var device = regexp.MustCompile(`(?i)^(con|nul|aux|prn|com[0-9]|lpt[0-9]) *(\.|$)`)

func validPath(p string) bool {
	name, ok := strings.CutPrefix(p, "mods/")
	return ok && filepath.IsLocal(name) && !strings.HasPrefix(name, ".") && strings.HasSuffix(name, ".jar") &&
		!device.MatchString(name) && !strings.ContainsAny(name, `/<>:"\|?*`) && strings.IndexFunc(name, func(r rune) bool { return r < 32 }) < 0
}
func digest(s string, size int) bool {
	if len(s) != size || strings.ToLower(s) != s {
		return false
	}
	_, err := hex.DecodeString(s)
	return err == nil
}

func openDir(dir string) (*os.Root, error) {
	abs, err := filepath.Abs(dir)
	if err != nil {
		return nil, err
	}
	for p := abs; ; p = filepath.Dir(p) {
		info, err := os.Lstat(p)
		if err != nil {
			return nil, err
		}
		if !info.IsDir() {
			return nil, errors.New("expected a directory without links")
		}
		if p == filepath.Dir(p) {
			break
		}
	}
	return os.OpenRoot(abs)
}

func directory(r *os.Root, p string, create bool) error {
	info, err := r.Lstat(p)
	if errors.Is(err, fs.ErrNotExist) {
		if create {
			return r.Mkdir(p, 0755)
		}
		return nil
	}
	if err != nil {
		return err
	}
	if !info.IsDir() {
		return fmt.Errorf("unsafe directory %s", p)
	}
	return nil
}

func regular(r *os.Root, p string) (bool, error) {
	info, err := r.Lstat(p)
	if errors.Is(err, fs.ErrNotExist) {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	if !info.Mode().IsRegular() {
		return false, fmt.Errorf("unsafe file %s", p)
	}
	return true, nil
}

// Stage uses a private, existing stage directory. Only verified downloads are
// published to the cache. Progress includes failed jobs in done.
func Stage(ctx context.Context, root, stage string, mods []Mod, threads int, progress func(done, total, downloaded int, bytes int64)) error {
	return StageWithStatus(ctx, root, stage, mods, threads, progress, nil)
}

// StageWithStatus reports the oldest active filename and elapsed job time
// (including retries and active transfers). Both callbacks are serialized.
func StageWithStatus(ctx context.Context, root, stage string, mods []Mod, threads int, progress func(done, total, downloaded int, bytes int64), waiting func(string, time.Duration)) error {
	if threads < 1 || threads > 32 {
		return errors.New("threads must be between 1 and 32")
	}
	if ctx.Err() != nil {
		return ctx.Err()
	}
	seen := map[string]bool{}
	cacheLocks := map[string]*sync.Mutex{}
	for _, m := range mods {
		key := strings.ToLower(m.Path)
		if !validPath(m.Path) || seen[key] || (m.Prior != "" && !validPath(m.Prior)) || !digest(m.SHA256, 64) || (m.SHA1 != "" && !digest(m.SHA1, 40)) || m.Size <= 0 || m.Size > 512<<20 || m.FileID < 0 {
			return errors.New("invalid or duplicate mod specification")
		}
		seen[key] = true
		cacheLocks[m.SHA256] = new(sync.Mutex)
	}
	if len(mods) == 0 {
		return nil
	}
	r, err := openDir(root)
	if err != nil {
		return err
	}
	defer r.Close()
	s, err := openDir(stage)
	if err != nil {
		return err
	}
	defer s.Close()
	ri, err := r.Stat(".")
	if err != nil {
		return err
	}
	si, err := s.Stat(".")
	if err != nil {
		return err
	}
	if os.SameFile(ri, si) {
		return errors.New("stage must differ from server root")
	}
	for _, p := range []string{"mods", ".ctc", ".ctc/imports", ".ctc/downloads"} {
		if err := directory(r, p, p == ".ctc" || p == ".ctc/downloads"); err != nil {
			return err
		}
	}
	if err := directory(s, "mods", true); err != nil {
		return err
	}

	var mu sync.Mutex
	var done, count int
	var bytes int64
	var failures []string
	active := make(map[string]time.Time)
	if waiting != nil {
		stop := make(chan struct{})
		var monitor sync.WaitGroup
		monitor.Go(func() {
			tick := time.NewTicker(time.Second)
			defer tick.Stop()
			var last time.Time
			for {
				select {
				case <-ctx.Done():
					return
				case <-stop:
					return
				case now := <-tick.C:
					if now.Sub(last) < 10*time.Second {
						continue
					}
					mu.Lock()
					var oldest string
					var elapsed time.Duration
					for name, start := range active {
						if age := now.Sub(start); age > elapsed {
							oldest, elapsed = name, age
						}
					}
					if elapsed >= 5*time.Second && ctx.Err() == nil {
						waiting(path.Base(oldest), elapsed)
						last = now
					}
					mu.Unlock()
				}
			}
		})
		defer func() {
			close(stop)
			monitor.Wait()
		}()
	}
	jobs := make(chan Mod)
	var workers sync.WaitGroup
	for range min(threads, len(mods)) {
		workers.Go(func() {
			for m := range jobs {
				if ctx.Err() != nil {
					return
				}
				lock := cacheLocks[m.SHA256]
				lock.Lock()
				if waiting != nil {
					mu.Lock()
					active[m.Path] = time.Now()
					mu.Unlock()
				}
				got, err := stageOne(ctx, r, s, m)
				lock.Unlock()
				mu.Lock()
				delete(active, m.Path)
				done++
				if got {
					count++
					bytes += m.Size
				}
				if err != nil {
					failures = append(failures, m.Path+": "+err.Error())
				}
				if progress != nil {
					progress(done, len(mods), count, bytes)
				}
				mu.Unlock()
			}
		})
	}
loop:
	for _, m := range mods {
		select {
		case jobs <- m:
		case <-ctx.Done():
			break loop
		}
	}
	close(jobs)
	workers.Wait()
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if len(failures) > 0 {
		sort.Strings(failures)
		return fmt.Errorf("%d mod(s) failed. Place matching files in .ctc/imports/ and retry.\n%s", len(failures), strings.Join(failures, "\n"))
	}
	return nil
}

var mismatch = errors.New("size or SHA-256 mismatch")

// publish writes beside the target, then atomically replaces it only on success.
func publish(ctx context.Context, r *os.Root, p string, m Mod, write func(func() (io.Writer, error)) error) error {
	tmp := path.Join(path.Dir(p), ".ctc-"+rand.Text())
	f, err := r.OpenFile(tmp, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0644)
	if err != nil {
		return err
	}
	defer r.Remove(tmp)
	h := sha256.New()
	reset := func() (io.Writer, error) {
		h.Reset()
		if err := f.Truncate(0); err != nil {
			return nil, err
		}
		if _, err := f.Seek(0, 0); err != nil {
			return nil, err
		}
		return io.MultiWriter(f, h), nil
	}
	err = write(reset)
	size, e := f.Seek(0, io.SeekCurrent)
	closeErr := f.Close()
	if err != nil {
		return err
	}
	if e != nil || closeErr != nil {
		return localError
	}
	if size != m.Size || hex.EncodeToString(h.Sum(nil)) != m.SHA256 {
		return mismatch
	}
	if ctx.Err() != nil {
		return ctx.Err()
	}
	return r.Rename(tmp, p)
}

func stageOne(ctx context.Context, r, s *os.Root, m Mod) (bool, error) {
	cache := ".ctc/downloads/" + m.SHA256
	manual := ".ctc/imports/" + path.Base(m.Path)
	if ok, err := regular(s, m.Path); err != nil || ok {
		if err != nil {
			return false, err
		}
		return false, errors.New("stage destination already exists")
	}
	copyFrom := func(p string) error {
		src, err := r.Open(p)
		if err != nil {
			return err
		}
		defer src.Close()
		return publish(ctx, s, m.Path, m, func(reset func() (io.Writer, error)) error {
			dst, err := reset()
			if err != nil {
				return err
			}
			_, err = io.Copy(dst, io.LimitReader(src, m.Size+1))
			return err
		})
	}
	for _, p := range []string{m.Prior, cache, manual} {
		if p == "" {
			continue
		}
		exists, err := regular(r, p)
		if err != nil {
			return false, err
		}
		if !exists {
			continue
		}
		err = copyFrom(p)
		if !errors.Is(err, mismatch) {
			return false, err
		}
		if p == manual {
			return false, fmt.Errorf("manual import: %w", err)
		}
		if p == cache {
			if err := r.Remove(cache); err != nil {
				return false, err
			}
		}
	}
	download := func(raw string) error {
		return publish(ctx, r, cache, m, func(reset func() (io.Writer, error)) error {
			return transfer(ctx, raw, m.Size, reset)
		})
	}
	var reasons []string
	if m.FileID > 0 {
		name := strings.ReplaceAll(url.QueryEscape(path.Base(m.Path)), "+", "%20")
		raw := fmt.Sprintf("https://edge.forgecdn.net/files/%d/%d/%s", m.FileID/1000, m.FileID%1000, name)
		err := download(raw)
		if err == nil {
			return true, copyFrom(cache)
		}
		if ctx.Err() != nil || errors.Is(err, localError) {
			return false, err
		}
		reasons = append(reasons, "CurseForge: "+err.Error())
	}
	if m.SHA1 != "" {
		raw, err := modrinth(ctx, m.SHA1)
		if err == nil {
			err = download(raw)
		}
		if err == nil {
			return true, copyFrom(cache)
		}
		reasons = append(reasons, "Modrinth: "+err.Error())
	}
	if len(reasons) == 0 {
		return false, errors.New("no download source")
	}
	return false, errors.New(strings.Join(reasons, ", "))
}
