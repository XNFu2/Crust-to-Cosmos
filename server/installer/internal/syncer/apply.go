package syncer

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"

	"ctc/installer/internal/loader"
	"ctc/installer/internal/manifest"
	"ctc/installer/internal/netx"
	"ctc/installer/internal/state"
)

type BackupMeta struct {
	Created     time.Time `json:"created"`
	FromVersion string    `json:"from_version,omitempty"`
	ToVersion   string    `json:"to_version"`
	Added       []string  `json:"added,omitempty"`
	BackedUp    []string  `json:"backed_up,omitempty"`
}

const backupMetaFile = "backup-meta.json"

type Hooks struct {
	Note     func(format string, args ...any)
	Warn     func(format string, args ...any)
	Progress func(done, total, fetched int, fetchedBytes int64)
	Slow     func(name string, elapsed time.Duration)
	Out      io.Writer
	// Embedded returns bytes for an optional embedded Bridge file (path -> bytes).
	Embedded func(rel string) ([]byte, bool)
}

func (p Plan) Apply(ctx context.Context, root string, st state.State, src Source, m manifest.Manifest, opt Options, hooks Hooks) (backupPath string, err error) {
	if hooks.Note == nil {
		hooks.Note = func(string, ...any) {}
	}
	if hooks.Warn == nil {
		hooks.Warn = func(string, ...any) {}
	}
	if hooks.Out == nil {
		hooks.Out = os.Stdout
	}

	if err := CheckServerNotRunning(root); err != nil {
		return "", err
	}
	if err := os.MkdirAll(root, 0755); err != nil {
		return "", err
	}
	lock, err := state.AcquireLock(root)
	if err != nil {
		return "", err
	}
	defer func() { err = errors.Join(err, lock.Close()) }()

	// Reload state under lock.
	if current, exists, e := state.Load(root); e != nil {
		return "", e
	} else if exists {
		st = current
	}
	if st.PendingBackup != "" {
		return "", fmt.Errorf("an interrupted update is pending recovery (backup %s); run --recover first", st.PendingBackup)
	}

	if p.NeedsFiles() {
		ctcDir := filepath.Join(root, state.Dir)
		if err := os.MkdirAll(ctcDir, 0755); err != nil {
			return "", err
		}
		stageDir, err := os.MkdirTemp(ctcDir, "stage-*")
		if err != nil {
			return "", err
		}
		defer os.RemoveAll(stageDir)

		hooks.Note("Preparing files...")
		mods, err := p.stageFiles(ctx, root, stageDir, src, m, opt, hooks)
		if err != nil {
			return "", err
		}

		// Create backup before mutating the target tree.
		needBackup := p.Motd != nil
		for _, e := range p.Edits {
			if e.Action == ActionReplace || e.Action == ActionRemove {
				needBackup = true
				break
			}
		}

		backupName := fmt.Sprintf("%s-%d", time.Now().UTC().Format("20060102-150405"), time.Now().UTC().UnixNano()%10000)
		backupDir := filepath.Join(root, filepath.FromSlash(state.BackupsDir), backupName)
		meta := BackupMeta{
			Created:     time.Now().UTC(),
			FromVersion: p.FromVersion,
			ToVersion:   m.Version,
		}
		if err := os.MkdirAll(backupDir, 0755); err != nil {
			return "", err
		}

		for _, e := range p.Edits {
			switch e.Action {
			case ActionAdd:
				meta.Added = append(meta.Added, e.Path)
			case ActionReplace, ActionRemove:
				srcPath := filepath.Join(root, filepath.FromSlash(e.Path))
				dstPath := filepath.Join(backupDir, filepath.FromSlash(e.Path))
				if err := copyFile(srcPath, dstPath); err != nil {
					return "", fmt.Errorf("backup %s: %w", e.Path, err)
				}
				meta.BackedUp = append(meta.BackedUp, e.Path)
			}
		}
		if p.Motd != nil {
			srcPath := filepath.Join(root, "server.properties")
			dstPath := filepath.Join(backupDir, "server.properties")
			if err := copyFile(srcPath, dstPath); err != nil {
				return "", fmt.Errorf("backup server.properties: %w", err)
			}
			meta.BackedUp = append(meta.BackedUp, "server.properties")
		}
		if err := writeBackupMeta(backupDir, meta); err != nil {
			return "", err
		}

		st.PendingBackup = backupName
		if err := state.Save(root, st); err != nil {
			return "", err
		}

		hooks.Note("Applying changes...")
		if err := applyStagedEdits(root, stageDir, p.Edits, p.Motd); err != nil {
			rbErr := rollbackWithBackup(root, st, backupName)
			return backupDir, errors.Join(fmt.Errorf("apply failed: %w", err), rbErr)
		}

		// Commit new state.
		st.PendingBackup = ""
		st.Installed = state.FromManifest(m)
		if opt.SaveSrc {
			st.Source = src.ChannelLocation()
		}
		if err := state.Save(root, st); err != nil {
			return backupDir, err
		}

		// Remove empty backup folder if nothing actually needed backing up.
		if !needBackup {
			_ = os.RemoveAll(backupDir)
		} else {
			backupPath = backupDir
		}

		// Clear used cache entries after commit succeeds.
		cacheDir := filepath.Join(root, filepath.FromSlash(state.CacheDir))
		for _, mod := range mods {
			_ = os.Remove(filepath.Join(cacheDir, mod.SHA256))
		}
	} else if opt.SaveSrc {
		st.Source = src.ChannelLocation()
		if err := state.Save(root, st); err != nil {
			return "", err
		}
	}

	if p.InstallLoader {
		hooks.Note("Pack files are ready. Installing NeoForge %s...", m.NeoForge)
		jvmArgs := netx.JVMProxyArgs("https://maven.neoforged.net/")
		if err := loader.Install(ctx, root, m.NeoForge, opt.JavaPath, jvmArgs, netx.Get, hooks.Out); err != nil {
			hooks.Warn("NeoForge setup did not finish. Pack files are saved; fix the issue and re-run to retry NeoForge.")
			return backupPath, err
		}
	}
	return backupPath, nil
}

func (p Plan) stageFiles(ctx context.Context, root, stageDir string, src Source, m manifest.Manifest, opt Options, hooks Hooks) ([]netx.ModTask, error) {
	var mods []netx.ModTask
	needed := map[string]bool{}
	for _, edit := range p.Edits {
		if edit.Action == ActionRemove {
			continue
		}
		name := edit.Path
		spec := m.Files[name]
		switch {
		case spec.Companion:
			b, err := src.ReadFile(ctx, manifest.CompanionFile, spec.Size)
			if err != nil {
				return nil, fmt.Errorf("cannot download %s: %w", manifest.CompanionFile, err)
			}
			if err := manifest.CheckBytes(spec, b); err != nil {
				return nil, fmt.Errorf("CTC companion: %w", err)
			}
			if err := state.WriteAtomic(filepath.Join(stageDir, filepath.FromSlash(name)), b, 0644); err != nil {
				return nil, err
			}
		case spec.Archive || !strings.HasPrefix(name, "mods/"):
			if hooks.Embedded != nil {
				if b, ok := hooks.Embedded(name); ok && manifest.CheckBytes(spec, b) == nil {
					if err := state.WriteAtomic(filepath.Join(stageDir, filepath.FromSlash(name)), b, 0644); err != nil {
						return nil, err
					}
					continue
				}
			}
			needed[name] = true
		default:
			task := netx.ModTask{
				Path:      name,
				PriorPath: p.PriorModByHash[spec.SHA256],
				SHA256:    spec.SHA256,
				SHA1:      spec.SHA1,
				Size:      spec.Size,
			}
			if spec.Curse != nil {
				task.CurseFileID = spec.Curse.File
			}
			mods = append(mods, task)
		}
	}

	if err := src.ExtractOverrides(ctx, stageDir, m, needed); err != nil {
		return nil, err
	}

	if opt.ClientZIP != "" && len(mods) > 0 {
		hooks.Note("Checking local client ZIP for matching mods...")
		remaining, bytes, err := netx.ReuseClientZIP(ctx, stageDir, opt.ClientZIP, mods)
		if err != nil {
			return nil, err
		}
		hooks.Note("Client ZIP: reused %d of %d mods (%.2f MiB).", len(mods)-len(remaining), len(mods), float64(bytes)/(1<<20))
		mods = remaining
	}

	threads := opt.Threads
	if threads <= 0 {
		threads = 8
	}
	if err := netx.StageMods(ctx, root, stageDir, mods, threads, hooks.Progress, hooks.Slow); err != nil {
		return nil, err
	}
	return mods, nil
}

func applyStagedEdits(root, stageDir string, edits []FileEdit, motd *MotdEdit) error {
	for _, e := range edits {
		dest := filepath.Join(root, filepath.FromSlash(e.Path))
		if e.Action == ActionRemove {
			if err := os.Remove(dest); err != nil && !os.IsNotExist(err) {
				return fmt.Errorf("remove %s: %w", e.Path, err)
			}
			continue
		}
		src := filepath.Join(stageDir, filepath.FromSlash(e.Path))
		if err := moveOrCopyAtomic(src, dest); err != nil {
			return fmt.Errorf("write %s: %w", e.Path, err)
		}
	}
	if motd != nil {
		dest := filepath.Join(root, "server.properties")
		if err := state.WriteAtomic(dest, motd.Data, 0644); err != nil {
			return fmt.Errorf("update server.properties MOTD: %w", err)
		}
	}
	return nil
}

// Rollback restores all backed-up files and removes files added during an interrupted apply.
func Rollback(root string) error {
	lock, err := state.AcquireLock(root)
	if err != nil {
		return err
	}
	defer lock.Close()

	st, exists, err := state.Load(root)
	if err != nil {
		return err
	}
	if !exists || st.PendingBackup == "" {
		return nil
	}
	return rollbackWithBackup(root, st, st.PendingBackup)
}

func rollbackWithBackup(root string, st state.State, backupName string) error {
	backupDir := filepath.Join(root, filepath.FromSlash(state.BackupsDir), backupName)
	raw, err := os.ReadFile(filepath.Join(backupDir, backupMetaFile))
	if err != nil {
		return fmt.Errorf("cannot read backup metadata %s: %w", backupName, err)
	}
	var meta BackupMeta
	if err := json.Unmarshal(raw, &meta); err != nil {
		return fmt.Errorf("invalid backup metadata %s: %w", backupName, err)
	}
	for _, rel := range meta.Added {
		if err := os.Remove(filepath.Join(root, filepath.FromSlash(rel))); err != nil && !os.IsNotExist(err) {
			return fmt.Errorf("rollback remove %s: %w", rel, err)
		}
	}
	for _, rel := range meta.BackedUp {
		src := filepath.Join(backupDir, filepath.FromSlash(rel))
		dst := filepath.Join(root, filepath.FromSlash(rel))
		data, err := os.ReadFile(src)
		if err != nil {
			return fmt.Errorf("rollback read %s: %w", rel, err)
		}
		if err := state.WriteAtomic(dst, data, 0644); err != nil {
			return fmt.Errorf("rollback write %s: %w", rel, err)
		}
	}
	st.PendingBackup = ""
	return state.Save(root, st)
}

func writeBackupMeta(backupDir string, meta BackupMeta) error {
	data, err := json.MarshalIndent(meta, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')
	return state.WriteAtomic(filepath.Join(backupDir, backupMetaFile), data, 0644)
}

func copyFile(src, dst string) error {
	if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
		return err
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.Create(dst)
	if err != nil {
		return err
	}
	if _, err := io.Copy(out, in); err != nil {
		_ = out.Close()
		return err
	}
	return out.Close()
}

func moveOrCopyAtomic(src, dst string) error {
	if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
		return err
	}
	if err := os.Rename(src, dst); err == nil {
		return nil
	}
	data, err := os.ReadFile(src)
	if err != nil {
		return err
	}
	return state.WriteAtomic(dst, data, 0644)
}
