package main

import (
	"archive/zip"
	"context"
	"fmt"
	"os"

	"ctc/installer/internal/fetch"
)

// An optional client archive supplies bytes only. Target names, sizes and
// hashes always come from the server plan, never from the client archive.
func reuseClient(ctx context.Context, stage, archive string, mods []fetch.Mod) ([]fetch.Mod, int64, error) {
	info, err := os.Lstat(archive)
	if err != nil {
		return nil, 0, err
	}
	if !info.Mode().IsRegular() {
		return nil, 0, fmt.Errorf("use a regular Client-Full ZIP file")
	}
	z, err := zip.OpenReader(archive)
	if err != nil {
		return nil, 0, fmt.Errorf("cannot read Client-Full ZIP: %w", err)
	}
	defer z.Close()
	selected := map[string]*zip.File{}
	for _, m := range mods {
		selected["overrides/"+m.Path] = nil
	}
	for _, entry := range z.File {
		if previous, want := selected[entry.Name]; want {
			if previous != nil {
				return nil, 0, fmt.Errorf("ambiguous client mod %q; omit --client-zip to continue", entry.Name)
			}
			selected[entry.Name] = entry
		}
	}
	var missing []fetch.Mod
	var used int64
	for _, m := range mods {
		if err := ctx.Err(); err != nil {
			return nil, 0, err
		}
		if f := selected["overrides/"+m.Path]; f != nil && f.UncompressedSize64 == uint64(m.Size) {
			b, err := readEntry(f, m.Size)
			if err == nil && int64(len(b)) == m.Size && digest(b) == m.SHA256 {
				if err := put(stage, m.Path, b); err != nil {
					return nil, 0, err
				}
				used += m.Size
				continue
			}
		}
		missing = append(missing, m)
	}
	return missing, used, nil
}
