// Package fetch stages verified third-party mods for the CTC server installer.
package fetch

import (
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"syscall"
	"time"
)

var client = &http.Client{
	Timeout: 5 * time.Minute,
	CheckRedirect: func(req *http.Request, via []*http.Request) error {

		req.Header.Del("Referer")
		if len(via) >= 10 || !secure(req.URL) {
			return http.ErrUseLastResponse
		}
		return nil
	},
}

type proxyStatus int

func (s proxyStatus) Error() string { return fmt.Sprintf("proxy rejected tunnel (HTTP %d)", int(s)) }

// Record only the response code. A proxy's status text can contain sensitive details.
func ConfigureNetwork() {
	configureSystemProxy()
	base := client.Transport
	if base == nil {
		base = http.DefaultTransport
	}
	if t, ok := base.(*http.Transport); ok {
		transport := t.Clone()
		transport.OnProxyConnectResponse = func(_ context.Context, _ *url.URL, _ *http.Request, resp *http.Response) error {
			if resp.StatusCode != http.StatusOK {
				return proxyStatus(resp.StatusCode)
			}
			return nil
		}
		client.Transport = transport
	}
}

// Proxy shares the startup proxy selection, including Windows system settings.
// Call ConfigureNetwork before starting concurrent requests.
func Proxy(req *http.Request) (*url.URL, error) {
	if t, ok := client.Transport.(*http.Transport); ok && t.Proxy != nil {
		return t.Proxy(req)
	}
	return http.ProxyFromEnvironment(req)
}

func secure(u *url.URL) bool {
	return u.Scheme == "https" && u.Hostname() != "" && u.User == nil
}

// Get retrieves a bounded HTTPS resource. Errors omit URLs and headers.
func Get(ctx context.Context, raw string, limit int64) ([]byte, error) {
	var buf bytes.Buffer
	err := transfer(ctx, raw, limit, func() (io.Writer, error) {
		buf.Reset()
		return &buf, nil
	})
	if err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

var tooLarge = errors.New("download exceeds size limit")
var localError = errors.New("cannot write temporary file")

func transfer(ctx context.Context, raw string, limit int64, reset func() (io.Writer, error)) error {
	if limit < 0 || limit == 1<<63-1 {
		return errors.New("invalid size limit")
	}
	for attempt := 0; ; attempt++ {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		delay, err := request(ctx, raw, limit, reset)
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if delay == 0 || attempt > 0 {
			return err
		}
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(delay):
		}
	}
}

const idleTimeout = 30 * time.Second

var errIdle = errors.New("timeout: no data for 30s")

// Classify by type, never echo transport errors (URLs, proxy credentials,
// certificate details and redirect targets may contain sensitive data).
func networkFailure(ctx context.Context, host string, err error, fallback string) (time.Duration, error) {
	var dns *net.DNSError
	var timeout net.Error
	var cert *tls.CertificateVerificationError
	var unknown x509.UnknownAuthorityError
	var invalid x509.CertificateInvalidError
	var hostname x509.HostnameError
	var record tls.RecordHeaderError
	var alert tls.AlertError
	var op *net.OpError
	var proxy proxyStatus
	retry := time.Second
	reason := fallback
	switch {
	case errors.Is(context.Cause(ctx), errIdle):
		reason = errIdle.Error()
	case errors.As(err, &proxy):
		reason = proxy.Error()
		if proxy >= 400 && proxy < 500 && proxy != 429 {
			retry = 0
		}
	case errors.As(err, &dns):
		reason = "DNS lookup failed"
		if dns.Timeout() {
			reason = "DNS timeout"
		} else if dns.IsNotFound {
			retry = 0
		}
	case errors.Is(err, context.DeadlineExceeded) || (errors.As(err, &timeout) && timeout.Timeout()):
		reason = "network timeout"
	case errors.As(err, &cert), errors.As(err, &unknown), errors.As(err, &invalid), errors.As(err, &hostname):
		reason, retry = "TLS certificate verification failed", 0
	case errors.As(err, &record), errors.As(err, &alert), errors.Is(err, http.ErrSchemeMismatch):
		reason, retry = "TLS handshake failed", 0
	case errors.Is(err, syscall.ECONNREFUSED):
		reason = "connection refused"
	case errors.Is(err, syscall.ECONNRESET):
		reason = "connection reset"
	case errors.As(err, &op) && op.Op == "proxyconnect":
		reason = "proxy connection failed"
	}
	return retry, fmt.Errorf("%s: %s", host, reason)
}

func request(ctx context.Context, raw string, limit int64, reset func() (io.Writer, error)) (time.Duration, error) {
	ctx, cancel := context.WithCancelCause(ctx)
	defer cancel(nil)
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, raw, nil)
	if err != nil || !secure(req.URL) {
		return 0, errors.New("invalid HTTPS URL")
	}
	req.Header.Set("User-Agent", "XNFu2/CTC-Server/1.0")
	host := req.URL.Hostname()
	timer := time.AfterFunc(idleTimeout, func() { cancel(errIdle) })
	defer timer.Stop()
	resp, err := client.Do(req)
	if err != nil {
		return networkFailure(ctx, host, err, "connection failed")
	}
	defer resp.Body.Close()
	timer.Reset(idleTimeout)
	if resp.Request != nil && resp.Request.URL != nil {
		host = resp.Request.URL.Hostname()
	}
	if resp.StatusCode != 200 {
		err := fmt.Errorf("%s: HTTP %d", host, resp.StatusCode)
		switch resp.StatusCode {
		case 429, 502, 503, 504:
			value := strings.TrimSpace(resp.Header.Get("Retry-After"))
			if value == "" {
				return 2 * time.Second, err
			}
			if n, e := strconv.Atoi(value); e == nil && n >= 0 && n <= 15 {
				return time.Duration(max(1, n)) * time.Second, err
			}
		}
		return 0, err
	}
	if resp.ContentLength > limit {
		return 0, tooLarge
	}
	dst, err := reset()
	if err != nil {
		return 0, localError
	}
	n, err := io.Copy(checkedWriter{dst, timer}, io.LimitReader(resp.Body, limit+1))
	if n > limit {
		return 0, tooLarge
	}
	if errors.Is(err, localError) {
		return 0, err
	}
	if err != nil || ctx.Err() != nil || (resp.ContentLength >= 0 && n != resp.ContentLength) {
		return networkFailure(ctx, host, err, "incomplete download")
	}
	return 0, nil
}

type checkedWriter struct {
	io.Writer
	timer *time.Timer
}

func (w checkedWriter) Write(p []byte) (int, error) {
	w.timer.Reset(idleTimeout)
	n, err := w.Writer.Write(p)
	if err != nil || n != len(p) {
		return n, localError
	}
	return n, nil
}

func modrinth(ctx context.Context, sha string) (string, error) {
	data, err := Get(ctx, "https://api.modrinth.com/v2/version_file/"+sha+"?algorithm=sha1", 8<<20)
	if err != nil {
		return "", err
	}
	var meta struct {
		Files []struct {
			Hashes struct{ SHA1 string }
			URL    string
		}
	}
	if json.Unmarshal(data, &meta) != nil {
		return "", errors.New("invalid Modrinth response")
	}
	for _, f := range meta.Files {
		u, err := url.Parse(f.URL)
		if err == nil && secure(u) && u.Host == "cdn.modrinth.com" && f.Hashes.SHA1 == sha {
			return f.URL, nil
		}
	}
	return "", errors.New("no matching SHA-1")
}
