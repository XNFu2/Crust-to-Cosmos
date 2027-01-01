package netx

import (
	"archive/zip"
	"context"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync/atomic"
	"testing"

	"ctc/installer/internal/manifest"
)

func TestGetRetriesAndReportsDescriptiveError(t *testing.T) {
	var attempts atomic.Int32
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := attempts.Add(1)
		if n < 3 {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		_, _ = io.WriteString(w, "ok")
	}))
	defer srv.Close()

	restore := SetClientForTest(srv.Client())
	defer restore()

	got, err := Get(context.Background(), srv.URL+"/file", 1024)
	if err != nil {
		t.Fatalf("expected retry success, got: %v", err)
	}
	if string(got) != "ok" || attempts.Load() != 3 {
		t.Fatalf("unexpected body=%q attempts=%d", got, attempts.Load())
	}

	// Non-retryable 404 preserves real HTTP status.
	srv404 := httptest.NewTLSServer(http.NotFoundHandler())
	defer srv404.Close()
	restore2 := SetClientForTest(srv404.Client())
	defer restore2()
	_, err = Get(context.Background(), srv404.URL+"/missing", 1024)
	if err == nil || !strings.Contains(err.Error(), "HTTP 404") {
		t.Fatalf("expected descriptive HTTP 404 error, got: %v", err)
	}
}

func TestReuseClientZIPAndStageMods(t *testing.T) {
	root := t.TempDir()
	stage := t.TempDir()
	_ = stage
	modBytes := []byte("fake-mod-jar")
	modHash := manifest.SHA256Hex(modBytes)

	tasks := []ModTask{{
		Path:   "mods/example.jar",
		SHA256: modHash,
		Size:   int64(len(modBytes)),
	}}
	// Test reuse across CurseForge (overrides/mods/), Prism-Full (minecraft/mods/), and root mods/.
	for _, prefix := range []string{"overrides/mods/", "minecraft/mods/", "mods/"} {
		t.Run(prefix, func(t *testing.T) {
			zipPath := filepath.Join(t.TempDir(), "client.zip")
			f, err := os.Create(zipPath)
			if err != nil {
				t.Fatal(err)
			}
			zw := zip.NewWriter(f)
			w, _ := zw.Create(prefix + "example.jar")
			_, _ = w.Write(modBytes)
			_ = zw.Close()
			_ = f.Close()

			curStage := t.TempDir()
			rem, reused, err := ReuseClientZIP(context.Background(), curStage, zipPath, tasks)
			if err != nil {
				t.Fatalf("ReuseClientZIP(%s) failed: %v", prefix, err)
			}
			if len(rem) != 0 || reused != int64(len(modBytes)) {
				t.Fatalf("expected full reuse for %s, got rem=%d reused=%d", prefix, len(rem), reused)
			}
		})
	}

	// Import reuse via .ctc/imports/.
	stage2 := t.TempDir()
	importsDir := filepath.Join(root, ".ctc", "imports")
	_ = os.MkdirAll(importsDir, 0755)
	_ = os.WriteFile(filepath.Join(importsDir, "example.jar"), modBytes, 0644)
	if err := StageMods(context.Background(), root, stage2, tasks, 2, nil, nil); err != nil {
		t.Fatalf("StageMods from imports failed: %v", err)
	}
	if got, err := os.ReadFile(filepath.Join(stage2, "mods", "example.jar")); err != nil || string(got) != string(modBytes) {
		t.Fatalf("staged mod mismatch: %v", err)
	}
}

func TestJVMProxyArgs(t *testing.T) {
	t.Setenv("HTTPS_PROXY", "")
	t.Setenv("https_proxy", "")
	t.Setenv("HTTP_PROXY", "")
	t.Setenv("http_proxy", "")
	t.Setenv("NO_PROXY", "")
	t.Setenv("no_proxy", "")

	if args := JVMProxyArgs("https://maven.neoforged.net/"); len(args) != 0 {
		t.Fatalf("expected no proxy args, got %v", args)
	}

	t.Setenv("HTTPS_PROXY", "http://127.0.0.1:7879")
	t.Setenv("NO_PROXY", "localhost, 127.0.0.1")
	got := JVMProxyArgs("https://maven.neoforged.net/")
	want := []string{
		"-Dhttp.proxyHost=127.0.0.1",
		"-Dhttp.proxyPort=7879",
		"-Dhttps.proxyHost=127.0.0.1",
		"-Dhttps.proxyPort=7879",
		"-Dhttp.nonProxyHosts=localhost|127.0.0.1",
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("unexpected JVMProxyArgs:\ngot:  %v\nwant: %v", got, want)
	}
}
