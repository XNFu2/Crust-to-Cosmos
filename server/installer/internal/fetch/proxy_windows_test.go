package fetch

import (
	"net/http"
	"testing"
)

func TestStaticProxySelection(t *testing.T) {
	for _, setting := range []string{"127.0.0.1:8080", "http=example.org:80;https=127.0.0.1:8080;ftp=x", "http://127.0.0.1:8080"} {
		pick := staticProxy(setting, "<local>;*.example.org;intra.test:443;10.*;192.168.*")
		if pick == nil {
			t.Fatal("valid proxy unavailable")
		}
		for address, want := range map[string]bool{
			"https://raw.githubusercontent.com/file": true,
			"https://edge.forgecdn.net/files/":       true,
			"https://example.org":                    true,
			"https://server":                         false,
			"https://intra.test":                     false,
			"https://intra.test:8443":                true,
			"https://x.EXAMPLE.org/test":             false,
			"https://192.168.1.12":                   false,
			"https://127.0.0.1:1234":                 false,
			"https://[::1]":                          false,
			"https://localhost":                      false,
		} {
			r, err := http.NewRequest("GET", address, nil)
			if err != nil {
				t.Fatal(err)
			}
			u, err := pick(r)
			if err != nil || (u != nil) != want || u != nil && u.String() != "http://127.0.0.1:8080" {
				t.Fatalf("routing for %s", address)
			}
		}
	}
	for _, raw := range []string{"", "http=example.org:8080", "ftp://example.org:8600", "http://example.org/dir", "https://user@example.org/"} {
		if staticProxy(raw, "") != nil {
			t.Fatal("unexpected proxy selection")
		}
	}
}

func TestRespectProxyEnvironment(t *testing.T) {
	for _, key := range []string{"HTTPS_PROXY", "NO_PROXY"} {
		t.Run(key, func(t *testing.T) {
			t.Setenv(key, "example.org")
			before := client.Transport
			configureSystemProxy()
			if client.Transport != before {
				t.Fatal("replaced an explicit environment setting")
			}
		})
	}
}
