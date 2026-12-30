package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestSuggestedTargetAfterInterrupt(t *testing.T) {
	const linux = "CTC-Server-Installer-Linux-x64"
	const windows = "CTC-Server-Installer-Windows-x64.exe"
	const lock = ".ctc/installer.lock"
	for _, tc := range []struct {
		name, exe             string
		imports, empty, child bool
	}{
		{"linux", linux, false, false, false},
		{"linux with imports", linux, true, false, false},
		{"windows", windows, false, false, false},
		{"windows with imports", windows, true, false, false},
		{"before first download", linux, false, true, false},
		{"empty metadata directory", linux, false, false, true},
		{"unrelated metadata", linux, false, false, true},
		{"lock directory", linux, false, false, true},
		{"lock symlink", linux, false, false, true},
		{"mixed folder", linux, false, false, true},
		{"managed child", linux, false, false, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			root := t.TempDir()
			child := filepath.Join(root, "CTC-Server")
			set(t, root, tc.exe, nil)
			mkdir := func(rel string) { t.Helper(); must(t, os.MkdirAll(filepath.Join(root, rel), 0700)) }
			switch tc.name {
			case "empty metadata directory":
				mkdir(".ctc")
			case "unrelated metadata":
				set(t, root, ".ctc/notes.txt", nil)
			default:
				mkdir(".ctc/downloads")
				if !tc.empty {
					data := []byte("cached mod")
					set(t, root, ".ctc/downloads/"+digest(data), data)
				}
				if tc.imports {
					mkdir(".ctc/imports")
				}
				switch tc.name {
				case "lock directory":
					mkdir(lock)
				case "lock symlink":
					target := t.TempDir()
					set(t, target, "file", nil)
					if err := os.Symlink(filepath.Join(target, "file"), filepath.Join(root, lock)); err != nil {
						t.Skipf("cannot create symlink: %v", err)
					}
				default:
					set(t, root, lock, nil)
				}
				if tc.name == "mixed folder" {
					set(t, root, "notes.txt", nil)
				}
				if tc.name == "managed child" {
					set(t, child, stateName, nil)
				}
			}
			want := root
			if tc.child {
				want = child
			}
			if got := suggestedTarget(root); got != want {
				t.Fatalf("suggestedTarget(%q) = %q, want %q", root, got, want)
			}
		})
	}
}
