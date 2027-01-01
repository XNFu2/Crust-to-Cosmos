package netx

import (
	"archive/zip"
	"context"
	"errors"
	"fmt"
	"io"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"

	"ctc/installer/internal/manifest"
	"ctc/installer/internal/state"
)

type ModTask struct {
	Path        string
	PriorPath   string
	SHA256      string
	SHA1        string
	Size        int64
	CurseFileID int64
}

// ReuseClientZIP copies matching third-party mods from a Client-Full or Prism-Full ZIP into stageDir.
// It accepts entries under overrides/mods/, minecraft/mods/, .minecraft/mods/, mods/, or similar wrappers.
func ReuseClientZIP(ctx context.Context, stageDir, zipPath string, tasks []ModTask) ([]ModTask, int64, error) {
	if len(tasks) == 0 {
		return nil, 0, nil
	}
	z, err := zip.OpenReader(zipPath)
	if err != nil {
		return nil, 0, fmt.Errorf("cannot read client ZIP: %w", err)
	}
	defer z.Close()

	candidates := make(map[string][]*zip.File, len(tasks))
	for _, f := range z.File {
		if f.FileInfo().IsDir() {
			continue
		}
		norm := strings.TrimPrefix(strings.TrimPrefix(strings.ReplaceAll(f.Name, "\\", "/"), "./"), "/")
		if !strings.HasPrefix(norm, "mods/") && !strings.Contains(norm, "/mods/") {
			continue
		}
		key := strings.ToLower(path.Base(norm))
		candidates[key] = append(candidates[key], f)
	}

	var remaining []ModTask
	var reused int64
	for _, t := range tasks {
		if err := ctx.Err(); err != nil {
			return nil, 0, err
		}
		matched := false
		key := strings.ToLower(path.Base(t.Path))
		for _, f := range candidates[key] {
			if f.UncompressedSize64 != uint64(t.Size) {
				continue
			}
			data, err := readZipEntry(f, t.Size)
			if err == nil && int64(len(data)) == t.Size && manifest.SHA256Hex(data) == t.SHA256 {
				dest := filepath.Join(stageDir, filepath.FromSlash(t.Path))
				if err := state.WriteAtomic(dest, data, 0644); err != nil {
					return nil, 0, err
				}
				reused += t.Size
				matched = true
				break
			}
		}
		if !matched {
			remaining = append(remaining, t)
		}
	}
	return remaining, reused, nil
}

func readZipEntry(f *zip.File, limit int64) ([]byte, error) {
	r, err := f.Open()
	if err != nil {
		return nil, err
	}
	defer r.Close()
	data, err := io.ReadAll(io.LimitReader(r, limit+1))
	if err != nil {
		return nil, err
	}
	if int64(len(data)) > limit {
		return nil, errors.New("zip entry exceeds expected size")
	}
	return data, nil
}

// StageMods resolves each mod from prior install, .ctc/cache, .ctc/imports, CurseForge CDN, or Modrinth.
func StageMods(
	ctx context.Context,
	root, stageDir string,
	tasks []ModTask,
	threads int,
	onProgress func(done, total, fetched int, fetchedBytes int64),
	onSlow func(name string, elapsed time.Duration),
) error {
	if len(tasks) == 0 {
		return nil
	}
	if threads < 1 || threads > 32 {
		return errors.New("threads must be between 1 and 32")
	}
	cacheDir, err := state.EnsureDir(root, state.CacheDir)
	if err != nil {
		return err
	}
	importsDir := filepath.Join(root, filepath.FromSlash(state.ImportsDir))
	if err := os.MkdirAll(filepath.Join(stageDir, "mods"), 0755); err != nil {
		return err
	}

	hashLocks := make(map[string]*sync.Mutex, len(tasks))
	for _, t := range tasks {
		if _, ok := hashLocks[t.SHA256]; !ok {
			hashLocks[t.SHA256] = new(sync.Mutex)
		}
	}

	var mu sync.Mutex
	var done, fetched int
	var fetchedBytes int64
	var failures []string
	active := map[string]time.Time{}

	if onSlow != nil {
		stop := make(chan struct{})
		var mon sync.WaitGroup
		mon.Go(func() {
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
					var longest time.Duration
					for name, start := range active {
						if d := now.Sub(start); d > longest {
							oldest, longest = name, d
						}
					}
					if longest >= 5*time.Second && ctx.Err() == nil {
						onSlow(path.Base(oldest), longest)
						last = now
					}
					mu.Unlock()
				}
			}
		})
		defer func() {
			close(stop)
			mon.Wait()
		}()
	}

	jobs := make(chan ModTask)
	var wg sync.WaitGroup
	for range min(threads, len(tasks)) {
		wg.Go(func() {
			for t := range jobs {
				if ctx.Err() != nil {
					return
				}
				hl := hashLocks[t.SHA256]
				hl.Lock()
				if onSlow != nil {
					mu.Lock()
					active[t.Path] = time.Now()
					mu.Unlock()
				}
				dl, err := stageOneMod(ctx, root, stageDir, cacheDir, importsDir, t)
				hl.Unlock()

				mu.Lock()
				delete(active, t.Path)
				done++
				if dl {
					fetched++
					fetchedBytes += t.Size
				}
				if err != nil {
					failures = append(failures, t.Path+": "+err.Error())
				}
				if onProgress != nil {
					onProgress(done, len(tasks), fetched, fetchedBytes)
				}
				mu.Unlock()
			}
		})
	}

sendLoop:
	for _, t := range tasks {
		select {
		case jobs <- t:
		case <-ctx.Done():
			break sendLoop
		}
	}
	close(jobs)
	wg.Wait()
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if len(failures) > 0 {
		sort.Strings(failures)
		return fmt.Errorf("%d mod(s) failed. You can place matching JARs in %s/ and retry.\n%s",
			len(failures), state.ImportsDir, strings.Join(failures, "\n"))
	}
	return nil
}

func stageOneMod(ctx context.Context, root, stageDir, cacheDir, importsDir string, t ModTask) (bool, error) {
	dest := filepath.Join(stageDir, filepath.FromSlash(t.Path))
	cachePath := filepath.Join(cacheDir, t.SHA256)
	importPath := filepath.Join(importsDir, path.Base(t.Path))

	candidates := []struct {
		path   string
		kind   string
		remove bool
	}{
		{path: priorAbs(root, t.PriorPath), kind: "prior"},
		{path: cachePath, kind: "cache", remove: true},
		{path: importPath, kind: "import"},
	}
	for _, c := range candidates {
		if c.path == "" {
			continue
		}
		if _, err := os.Stat(c.path); os.IsNotExist(err) {
			continue
		}
		ok, err := copyVerified(c.path, dest, t.Size, t.SHA256)
		if err != nil {
			return false, err
		}
		if ok {
			return false, nil
		}
		if c.kind == "import" {
			return false, fmt.Errorf("manual import in %s failed SHA-256 check", state.ImportsDir)
		}
		if c.remove {
			_ = os.Remove(c.path)
		}
	}

	var reasons []string
	if t.CurseFileID > 0 {
		name := strings.ReplaceAll(url.QueryEscape(path.Base(t.Path)), "+", "%20")
		cfURL := fmt.Sprintf("https://edge.forgecdn.net/files/%d/%d/%s", t.CurseFileID/1000, t.CurseFileID%1000, name)
		if err := DownloadToFile(ctx, cfURL, cachePath, t.Size, t.SHA256); err == nil {
			ok, err := copyVerified(cachePath, dest, t.Size, t.SHA256)
			if err != nil {
				return true, err
			}
			if !ok {
				return true, errors.New("cached download failed verification")
			}
			return true, nil
		} else {
			if ctx.Err() != nil {
				return false, ctx.Err()
			}
			reasons = append(reasons, "CurseForge: "+err.Error())
		}
	}
	if t.SHA1 != "" {
		mrURL, err := resolveModrinth(ctx, t.SHA1)
		if err == nil {
			err = DownloadToFile(ctx, mrURL, cachePath, t.Size, t.SHA256)
		}
		if err == nil {
			ok, err := copyVerified(cachePath, dest, t.Size, t.SHA256)
			if err != nil {
				return true, err
			}
			if !ok {
				return true, errors.New("cached download failed verification")
			}
			return true, nil
		}
		if ctx.Err() != nil {
			return false, ctx.Err()
		}
		reasons = append(reasons, "Modrinth: "+err.Error())
	}
	if len(reasons) == 0 {
		return false, errors.New("no download source available")
	}
	return false, errors.New(strings.Join(reasons, "; "))
}

func priorAbs(root, rel string) string {
	if rel == "" {
		return ""
	}
	return filepath.Join(root, filepath.FromSlash(rel))
}

func copyVerified(src, dst string, wantSize int64, wantSHA256 string) (bool, error) {
	info, err := os.Stat(src)
	if err != nil {
		return false, err
	}
	if !info.Mode().IsRegular() || info.Size() != wantSize {
		return false, nil
	}
	data, err := os.ReadFile(src)
	if err != nil {
		return false, err
	}
	if int64(len(data)) != wantSize || manifest.SHA256Hex(data) != wantSHA256 {
		return false, nil
	}
	if err := state.WriteAtomic(dst, data, 0644); err != nil {
		return false, err
	}
	return true, nil
}
