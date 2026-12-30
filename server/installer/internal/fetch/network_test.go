package fetch

import (
	"context"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"strings"
	"testing"
	"testing/synctest"
	"time"
)

type failedTransport struct{ err error }

func (f failedTransport) RoundTrip(*http.Request) (*http.Response, error) { return nil, f.err }

func TestSafeNetworkErrors(t *testing.T) {
	for _, tc := range []struct {
		want string
		err  error
	}{
		{"DNS", &net.DNSError{Name: "private", Err: "private"}},
		{"TLS", &tls.CertificateVerificationError{Err: x509.HostnameError{Host: "private", Certificate: &x509.Certificate{}}}},
		{"timeout", context.DeadlineExceeded},
		{"HTTP 403", nil},
		{"proxy rejected tunnel (HTTP 403)", proxyStatus(403)},
	} {
		t.Run(tc.want, func(t *testing.T) {
			synctest.Test(t, func(t *testing.T) {
				offline(t, func(*http.Request) *http.Response { return reply(403, "private") })
				if tc.err != nil {
					client.Transport = failedTransport{tc.err}
				}
				_, err := Get(t.Context(), "https://mods.invalid/private?token=private", 1024)
				if err == nil {
					t.Fatal("expected download failure")
				}
				msg := err.Error()
				if !strings.Contains(msg, "mods.invalid") || !strings.Contains(strings.ToLower(msg), strings.ToLower(tc.want)) || strings.Contains(msg, "private") || strings.Contains(msg, "token") {
					t.Errorf("unsafe or uninformative error: %v", err)
				}
			})
		})
	}
}

type stalledBody struct{ ctx context.Context }

func (b stalledBody) Read([]byte) (int, error) { <-b.ctx.Done(); return 0, b.ctx.Err() }

func TestStalledTransfer(t *testing.T) {
	for _, phase := range []string{"headers", "body"} {
		t.Run(phase, func(t *testing.T) {
			synctest.Test(t, func(t *testing.T) {
				attempts := 0
				offline(t, func(req *http.Request) *http.Response {
					attempts++
					if phase == "headers" {
						<-req.Context().Done()
					}
					r := reply(200, "")
					r.Body = io.NopCloser(io.MultiReader(strings.NewReader("ab"), stalledBody{req.Context()}))
					return r
				})
				start := time.Now()
				_, err := Get(t.Context(), "https://mods.invalid/a?token=private", 4)
				t.Logf("attempts=%d elapsed=%v err=%v", attempts, time.Since(start), err)
				if err == nil || !strings.Contains(err.Error(), "mods.invalid") || !strings.Contains(err.Error(), "timeout") ||
					strings.Contains(err.Error(), "private") || attempts < 1 || attempts > 2 ||
					time.Since(start) < 30*time.Second || time.Since(start) > 90*time.Second {
					t.Errorf("attempts=%d elapsed=%v err=%v", attempts, time.Since(start), err)
				}
			})
		})
	}
}

type slowBody struct {
	data string
	ctx  context.Context
}

func (b *slowBody) Read(p []byte) (int, error) {
	if b.data == "" {
		return 0, io.EOF
	}
	select {
	case <-b.ctx.Done():
		return 0, b.ctx.Err()
	case <-time.After(12 * time.Second):
	}
	p[0] = b.data[0]
	b.data = b.data[1:]
	return 1, nil
}

func TestSlowTransferKeepsMoving(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		attempts := 0
		offline(t, func(req *http.Request) *http.Response {
			attempts++
			r := reply(200, "")
			r.Body = io.NopCloser(&slowBody{"good", req.Context()})
			return r
		})
		data, err := Get(t.Context(), "https://mods.invalid/a", 4)
		if err != nil || string(data) != "good" || attempts != 1 {
			t.Fatal(err, string(data), attempts)
		}
	})
}

func TestWaitingCancelsLastMod(t *testing.T) {
	root, stage := t.TempDir(), t.TempDir()
	synctest.Test(t, func(t *testing.T) {
		ctx, cancel := context.WithCancel(t.Context())
		defer cancel()
		offline(t, func(req *http.Request) *http.Response {
			<-req.Context().Done()
			return reply(503, "")
		})
		calls := 0
		start := time.Now()
		err := StageWithStatus(ctx, root, stage, []Mod{mod("last")}, 1, nil, func(name string, wait time.Duration) {
			calls++
			if name != "last.jar" || wait < 5*time.Second || wait > 10*time.Second || time.Since(start) > 10*time.Second {
				t.Errorf("name=%s wait=%v elapsed=%v", name, wait, time.Since(start))
			}
			cancel()
		})
		if !errors.Is(err, context.Canceled) || calls != 1 {
			t.Fatal(err, calls)
		}
	})
}

func TestRetryResetsPartialBody(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		attempts := 0
		offline(t, func(req *http.Request) *http.Response {
			attempts++
			if attempts == 1 {
				r := reply(200, "")
				r.Body = io.NopCloser(io.MultiReader(strings.NewReader("ab"), stalledBody{req.Context()}))
				return r
			}
			return reply(200, "good")
		})
		data, err := Get(t.Context(), "https://mods.invalid/a", 4)
		if err != nil || string(data) != "good" || attempts != 2 {
			t.Fatal(err, string(data), attempts)
		}
	})
}

func TestWaitingStopsOnCompletion(t *testing.T) {
	root, stage := t.TempDir(), t.TempDir()
	synctest.Test(t, func(t *testing.T) {
		offline(t, func(req *http.Request) *http.Response {
			if strings.HasSuffix(req.URL.Path, "fast.jar") {
				return reply(200, "fast")
			}
			time.Sleep(24 * time.Second)
			return reply(200, "good")
		})
		done, calls := 0, 0
		var last time.Duration
		fast := mod("fast")
		fast.SHA256 = fmt.Sprintf("%x", sha256.Sum256([]byte("fast")))
		err := StageWithStatus(t.Context(), root, stage, []Mod{fast, mod("slow")}, 2, func(d, total, n int, b int64) {
			done = d
		}, func(name string, wait time.Duration) {
			t.Logf("done=%d name=%s wait=%v", done, name, wait)
			if done != 1 || wait-last < 5*time.Second || name != "slow.jar" {
				t.Errorf("unexpected status %s after %v (last %v, done %d)", name, wait, last, done)
			}
			calls++
			last = wait
		})
		time.Sleep(20 * time.Second)
		if err != nil || done != 2 || calls < 2 || calls > 3 {
			t.Fatal(err, done, calls)
		}
	})
}
