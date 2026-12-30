package fetch

import (
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

type mock func(*http.Request) *http.Response

func (m mock) RoundTrip(req *http.Request) (*http.Response, error) { return m(req), nil }
func offline(t *testing.T, m mock) {
	old := client.Transport
	client.Transport = m
	t.Cleanup(func() { client.Transport = old })
}
func reply(code int, data string) *http.Response {
	return &http.Response{StatusCode: code, Header: http.Header{}, ContentLength: -1, Body: io.NopCloser(strings.NewReader(data))}
}
func mod(name string) Mod {
	return Mod{Path: "mods/" + name + ".jar", Size: 4, SHA256: fmt.Sprintf("%x", sha256.Sum256([]byte("good"))), SHA1: strings.Repeat("a", 40), FileID: 1002}
}
func put(t *testing.T, root, name, data string) {
	p := filepath.Join(root, name)
	if err := os.MkdirAll(filepath.Dir(p), 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(data), 0644); err != nil {
		t.Fatal(err)
	}
}
func TestGet(t *testing.T) {
	count := 0
	offline(t, func(req *http.Request) *http.Response {
		count++
		if req.URL.Scheme != "https" {
			t.Error("downgrade")
		}
		switch req.URL.Path {
		case "/redirect":
			r := reply(302, "")
			r.Header.Set("Location", "http://example.invalid/")
			return r
		case "/retry":
			if count == 1 {
				return reply(503, "")
			}
			return reply(200, "ok")
		}
		return reply(200, "123")
	})
	data, err := Get(t.Context(), "https://example.invalid/retry", 2)
	if err != nil || string(data) != "ok" || count != 2 {
		t.Fatal(err, count)
	}
	for _, raw := range []string{"http://example.invalid", "https://example.invalid/redirect", "https://example.invalid", "https://user@example.invalid"} {
		if _, err := Get(t.Context(), raw+"?secret=123", 2); err == nil || strings.Contains(err.Error(), "secret") {
			t.Fatal(err)
		}
	}
	if count != 4 {
		t.Fatal(count)
	}
}

func TestStageFallback(t *testing.T) {
	root, stage := t.TempDir(), t.TempDir()
	m := mod("A+B C")
	// Both workers share the digest lock. Either encoded name may win
	// the race to repair the cache, but only one download should be made.
	other := mod("D+E F")
	put(t, root, ".ctc/downloads/"+m.SHA256, "bad!")
	calls := 0
	offline(t, func(req *http.Request) *http.Response {
		calls++
		switch req.URL.String() {
		case "https://edge.forgecdn.net/files/1/2/A%2BB%20C.jar",
			"https://edge.forgecdn.net/files/1/2/D%2BE%20F.jar":
			return reply(200, "bad!")
		case "https://api.modrinth.com/v2/version_file/" + m.SHA1 + "?algorithm=sha1":
			return reply(200, fmt.Sprintf(`{"files":[{"url":"https://cdn.modrinth.com/no","hashes":{"sha1":"bad"}},{"url":"https://wrong.invalid/file","hashes":{"sha1":"%s"}},{"url":"https://cdn.modrinth.com/yes","hashes":{"sha1":"%s"}}]}`, m.SHA1, m.SHA1))
		case "https://cdn.modrinth.com/yes":
			return reply(200, "good")
		}
		t.Error(req.URL)
		return reply(404, "")
	})
	done := 0
	err := Stage(t.Context(), root, stage, []Mod{m, other}, 2, func(d, total, n int, b int64) {
		done++
		if d != done || total != 2 || n > 1 || b != int64(n*4) || (d == 2 && n != 1) {
			t.Error(d, total, n, b)
		}
	})
	if err != nil || done != 2 || calls != 3 {
		t.Fatal(err, done, calls)
	}
	for _, p := range []string{filepath.Join(stage, m.Path), filepath.Join(stage, other.Path), filepath.Join(root, ".ctc/downloads", m.SHA256)} {
		if data, err := os.ReadFile(p); err != nil || string(data) != "good" {
			t.Fatal(p, err)
		}
	}
}

func TestLocal(t *testing.T) {
	offline(t, func(*http.Request) *http.Response { t.Error("unexpected request"); return reply(404, "") })
	m := mod("new")
	m.Prior = "mods/old.jar"
	for _, p := range []string{m.Prior, ".ctc/downloads/" + m.SHA256, ".ctc/imports/new.jar"} {
		root := t.TempDir()
		put(t, root, ".ctc/imports/new.jar", "bad!")
		put(t, root, p, "good")
		if err := Stage(t.Context(), root, t.TempDir(), []Mod{m}, 1, nil); err != nil {
			t.Fatal(err)
		}
	}
	root := t.TempDir()
	put(t, root, ".ctc/imports/new.jar", "bad!")
	if err := Stage(t.Context(), root, t.TempDir(), []Mod{m}, 1, nil); err == nil || !strings.Contains(err.Error(), "manual import") {
		t.Fatal(err)
	}
	for _, bad := range []string{"mods/../x.jar", "mods/NUL.jar", "mods/x.jar:foo.jar", "mods/.x.jar", "mods/a\\b.jar"} {
		m.Path = bad
		if Stage(t.Context(), root, t.TempDir(), []Mod{m}, 1, nil) == nil {
			t.Error(bad)
		}
	}
}

func TestCancel(t *testing.T) {
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	root, stage := t.TempDir(), t.TempDir()
	offline(t, func(*http.Request) *http.Response { cancel(); return reply(503, "") })
	if err := Stage(ctx, root, stage, []Mod{mod("x")}, 1, nil); !errors.Is(err, context.Canceled) {
		t.Fatal(err)
	}
	if list, err := os.ReadDir(filepath.Join(root, ".ctc/downloads")); err != nil || len(list) != 0 {
		t.Fatal(err, list)
	}
}

func TestLinks(t *testing.T) {
	root := t.TempDir()
	if err := os.Symlink(t.TempDir(), filepath.Join(root, ".ctc")); err != nil {
		t.Skip(err)
	}
	offline(t, func(*http.Request) *http.Response { t.Error("unexpected request"); return reply(404, "") })
	if Stage(t.Context(), root, t.TempDir(), []Mod{mod("x")}, 1, nil) == nil {
		t.Fatal("accepted link")
	}
}

func TestConcurrentFailures(t *testing.T) {
	root, stage := t.TempDir(), t.TempDir()
	var mods []Mod
	for i := range 12 {
		name := fmt.Sprintf("%04d", i)
		m := mod(name)
		m.SHA1 = ""
		m.SHA256 = fmt.Sprintf("%x", sha256.Sum256([]byte(name)))
		mods = append(mods, m)
	}
	offline(t, func(req *http.Request) *http.Response {
		name := filepath.Base(req.URL.Path)[:4]
		if name == "0001" {
			return reply(200, "wrong")
		}
		if name == "0002" {
			return reply(200, "bad!")
		}
		return reply(200, name)
	})
	done, count := 0, 0
	err := Stage(t.Context(), root, stage, mods, 3, func(d, total, n int, b int64) {
		done++
		if done != d || total != len(mods) || n < count || n > count+1 || b != int64(4*n) {
			t.Error(d, total, n, b)
		}
		count = n
	})
	if err == nil || !strings.Contains(err.Error(), "0001.jar") || !strings.Contains(err.Error(), "0002.jar") || done != 12 || count != 10 {
		t.Fatal(err, done, count)
	}
	for _, dir := range []string{filepath.Join(root, ".ctc/downloads"), filepath.Join(stage, "mods")} {
		if entries, err := os.ReadDir(dir); err != nil || len(entries) != 10 {
			t.Fatal(dir, entries, err)
		}
	}
}
