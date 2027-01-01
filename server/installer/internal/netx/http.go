// Package netx provides a unified HTTPS client with proxy detection, retries, and mod staging.
package netx

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

// JVMProxyArgs translates the active HTTP/HTTPS proxy configuration (explicit proxy
// environment variables, or Windows system proxy settings) into Java system property flags.
func JVMProxyArgs(targetURL string) []string {
	req, err := http.NewRequest(http.MethodGet, targetURL, nil)
	if err != nil {
		return nil
	}
	var proxyURL *url.URL
	rawEnv := os.Getenv("HTTPS_PROXY")
	if rawEnv == "" {
		rawEnv = os.Getenv("https_proxy")
	}
	if rawEnv == "" {
		rawEnv = os.Getenv("HTTP_PROXY")
	}
	if rawEnv == "" {
		rawEnv = os.Getenv("http_proxy")
	}
	if rawEnv != "" {
		if !strings.Contains(rawEnv, "://") {
			rawEnv = "http://" + rawEnv
		}
		if u, parseErr := url.Parse(strings.TrimSpace(rawEnv)); parseErr == nil {
			proxyURL = u
		}
	} else if t, ok := httpClient.Transport.(*http.Transport); ok && t.Proxy != nil {
		proxyURL, _ = t.Proxy(req)
	}
	if proxyURL == nil {
		return nil
	}
	host := proxyURL.Hostname()
	if host == "" {
		return nil
	}
	scheme := strings.ToLower(proxyURL.Scheme)
	port := proxyURL.Port()
	if port == "" {
		switch scheme {
		case "https":
			port = "443"
		case "socks", "socks5", "socks5h":
			port = "1080"
		default:
			port = "80"
		}
	}
	if scheme == "socks" || scheme == "socks5" || scheme == "socks5h" {
		return []string{"-DsocksProxyHost=" + host, "-DsocksProxyPort=" + port}
	}
	args := []string{
		"-Dhttp.proxyHost=" + host,
		"-Dhttp.proxyPort=" + port,
		"-Dhttps.proxyHost=" + host,
		"-Dhttps.proxyPort=" + port,
	}
	rawNoProxy := os.Getenv("NO_PROXY")
	if rawNoProxy == "" {
		rawNoProxy = os.Getenv("no_proxy")
	}
	if rawNoProxy != "" {
		var hosts []string
		for _, item := range strings.Split(rawNoProxy, ",") {
			if h := strings.TrimSpace(item); h != "" {
				hosts = append(hosts, h)
			}
		}
		if len(hosts) > 0 {
			args = append(args, "-Dhttp.nonProxyHosts="+strings.Join(hosts, "|"))
		}
	}
	return args
}

const (
	idleTimeout = 30 * time.Second
	maxRetries  = 3
)

var (
	errIdle    = errors.New("no data received for 30s")
	errTooBig  = errors.New("response exceeds size limit")
	httpClient = &http.Client{
		Transport: defaultTransport(),
		CheckRedirect: func(req *http.Request, via []*http.Request) error {
			req.Header.Del("Referer")
			if len(via) >= 10 {
				return errors.New("too many redirects")
			}
			if !isSecureURL(req.URL) {
				return errors.New("refusing redirect to non-HTTPS URL")
			}
			return nil
		},
	}
)

func defaultTransport() *http.Transport {
	if base, ok := http.DefaultTransport.(*http.Transport); ok {
		t := base.Clone()
		t.Proxy = http.ProxyFromEnvironment
		return t
	}
	return &http.Transport{Proxy: http.ProxyFromEnvironment}
}

func isSecureURL(u *url.URL) bool {
	return u != nil && u.Scheme == "https" && u.Hostname() != "" && u.User == nil
}

// ConfigureNetwork applies proxy settings once at startup.
// Explicit environment variables (case-insensitive) always take priority over Windows system proxy settings.
func ConfigureNetwork() {
	configureSystemProxy()
}

// SetClientForTest replaces the HTTP client during unit tests and returns a restore function.
func SetClientForTest(c *http.Client) func() {
	prev := httpClient
	httpClient = c
	return func() { httpClient = prev }
}

func sanitizeErr(err error) string {
	if err == nil {
		return ""
	}
	var ue *url.Error
	if errors.As(err, &ue) {
		// Strip userinfo from URLs while keeping actionable network details.
		if parsed, e := url.Parse(ue.URL); e == nil && parsed.Host != "" {
			return fmt.Sprintf("%s %s: %v", ue.Op, parsed.Host, ue.Err)
		}
		return fmt.Sprintf("%s: %v", ue.Op, ue.Err)
	}
	return err.Error()
}

func retryDelay(resp *http.Response, attempt int) time.Duration {
	if resp != nil {
		if raw := strings.TrimSpace(resp.Header.Get("Retry-After")); raw != "" {
			if n, err := strconv.Atoi(raw); err == nil && n >= 0 {
				if n > 15 {
					n = 15
				}
				return time.Duration(max(1, n)) * time.Second
			}
		}
	}
	return time.Duration(1<<attempt) * time.Second // 1s, 2s, 4s
}

func shouldRetryStatus(code int) bool {
	return code == http.StatusTooManyRequests ||
		code == http.StatusBadGateway ||
		code == http.StatusServiceUnavailable ||
		code == http.StatusGatewayTimeout
}

func shouldRetryError(ctx context.Context, err error) bool {
	if ctx.Err() != nil {
		return false
	}
	if errors.Is(err, errTooBig) {
		return false
	}
	msg := strings.ToLower(err.Error())
	if strings.Contains(msg, "non-https") || strings.Contains(msg, "too many redirects") ||
		strings.Contains(msg, "certificate") || strings.Contains(msg, "x509:") {
		return false
	}
	return true
}

// Get retrieves a bounded HTTPS resource with automatic retry.
func Get(ctx context.Context, rawURL string, limit int64) ([]byte, error) {
	var buf bytes.Buffer
	err := transfer(ctx, rawURL, limit, func() (io.Writer, error) {
		buf.Reset()
		return &buf, nil
	})
	if err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

// DownloadToFile streams an HTTPS resource directly to destPath, verifying size and optional SHA-256.
func DownloadToFile(ctx context.Context, rawURL, destPath string, expectedSize int64, expectedSHA256 string) error {
	if err := os.MkdirAll(filepath.Dir(destPath), 0755); err != nil {
		return err
	}
	f, err := os.CreateTemp(filepath.Dir(destPath), ".ctc-dl-*")
	if err != nil {
		return err
	}
	tmp := f.Name()
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmp)
		}
	}()
	h := sha256.New()
	var written int64
	err = transfer(ctx, rawURL, expectedSize, func() (io.Writer, error) {
		h.Reset()
		written = 0
		if err := f.Truncate(0); err != nil {
			return nil, err
		}
		if _, err := f.Seek(0, 0); err != nil {
			return nil, err
		}
		return countWriter{w: io.MultiWriter(f, h), n: &written}, nil
	})
	closeErr := f.Close()
	if err != nil {
		return err
	}
	if closeErr != nil {
		return closeErr
	}
	if expectedSize >= 0 && written != expectedSize {
		return fmt.Errorf("download size mismatch (got %d, want %d)", written, expectedSize)
	}
	if expectedSHA256 != "" {
		got := hex.EncodeToString(h.Sum(nil))
		if !strings.EqualFold(got, expectedSHA256) {
			return fmt.Errorf("download SHA-256 mismatch (got %s, want %s)", got, expectedSHA256)
		}
	}
	if err := os.Rename(tmp, destPath); err != nil {
		return err
	}
	cleanup = false
	return nil
}

type countWriter struct {
	w io.Writer
	n *int64
}

func (c countWriter) Write(p []byte) (int, error) {
	k, err := c.w.Write(p)
	*c.n += int64(k)
	return k, err
}

type idleWriter struct {
	w     io.Writer
	timer *time.Timer
}

func (w idleWriter) Write(p []byte) (int, error) {
	w.timer.Reset(idleTimeout)
	return w.w.Write(p)
}

func transfer(ctx context.Context, rawURL string, limit int64, reset func() (io.Writer, error)) error {
	if limit < 0 || limit == 1<<63-1 {
		return errors.New("invalid size limit")
	}
	u, err := url.Parse(rawURL)
	if err != nil || !isSecureURL(u) {
		return fmt.Errorf("invalid HTTPS URL")
	}
	var lastErr error
	for attempt := 0; attempt <= maxRetries; attempt++ {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		retry, delay, err := doOnce(ctx, u, limit, attempt, reset)
		if err == nil {
			return nil
		}
		lastErr = err
		if !retry || attempt == maxRetries {
			return lastErr
		}
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(delay):
		}
	}
	return lastErr
}

func doOnce(ctx context.Context, u *url.URL, limit int64, attempt int, reset func() (io.Writer, error)) (bool, time.Duration, error) {
	reqCtx, cancel := context.WithCancelCause(ctx)
	defer cancel(nil)
	req, err := http.NewRequestWithContext(reqCtx, http.MethodGet, u.String(), nil)
	if err != nil {
		return false, 0, fmt.Errorf("invalid request: %w", err)
	}
	req.Header.Set("User-Agent", "XNFu2/CTC-Server/2.0")
	host := u.Hostname()
	timer := time.AfterFunc(idleTimeout, func() { cancel(errIdle) })
	defer timer.Stop()

	resp, err := httpClient.Do(req)
	if err != nil {
		if ctx.Err() != nil {
			return false, 0, ctx.Err()
		}
		if errors.Is(context.Cause(reqCtx), errIdle) {
			return true, time.Second, fmt.Errorf("%s: %w", host, errIdle)
		}
		wrapped := fmt.Errorf("%s: %s", host, sanitizeErr(err))
		return shouldRetryError(ctx, err), time.Second, wrapped
	}
	defer resp.Body.Close()
	timer.Reset(idleTimeout)
	if resp.Request != nil && resp.Request.URL != nil {
		host = resp.Request.URL.Hostname()
	}
	if resp.StatusCode != http.StatusOK {
		err := fmt.Errorf("%s: HTTP %d %s", host, resp.StatusCode, http.StatusText(resp.StatusCode))
		if shouldRetryStatus(resp.StatusCode) {
			return true, retryDelay(resp, attempt), err
		}
		return false, 0, err
	}
	if resp.ContentLength > limit {
		return false, 0, fmt.Errorf("%s: %w (%d > %d)", host, errTooBig, resp.ContentLength, limit)
	}
	dst, err := reset()
	if err != nil {
		return false, 0, err
	}
	n, err := io.Copy(idleWriter{w: dst, timer: timer}, io.LimitReader(resp.Body, limit+1))
	if n > limit {
		return false, 0, fmt.Errorf("%s: %w", host, errTooBig)
	}
	if err != nil {
		if ctx.Err() != nil {
			return false, 0, ctx.Err()
		}
		if errors.Is(context.Cause(reqCtx), errIdle) {
			return true, time.Second, fmt.Errorf("%s: %w", host, errIdle)
		}
		return true, time.Second, fmt.Errorf("%s: download interrupted: %v", host, err)
	}
	if resp.ContentLength >= 0 && n != resp.ContentLength {
		return true, time.Second, fmt.Errorf("%s: incomplete download (%d of %d bytes)", host, n, resp.ContentLength)
	}
	return false, 0, nil
}

func resolveModrinth(ctx context.Context, sha1Hex string) (string, error) {
	data, err := Get(ctx, "https://api.modrinth.com/v2/version_file/"+sha1Hex+"?algorithm=sha1", 8<<20)
	if err != nil {
		return "", err
	}
	var meta struct {
		Files []struct {
			Hashes struct{ SHA1 string }
			URL    string
		}
	}
	if err := json.Unmarshal(data, &meta); err != nil {
		return "", errors.New("invalid Modrinth API response")
	}
	for _, f := range meta.Files {
		u, err := url.Parse(f.URL)
		if err == nil && isSecureURL(u) && u.Host == "cdn.modrinth.com" && f.Hashes.SHA1 == sha1Hex {
			return f.URL, nil
		}
	}
	return "", errors.New("no matching SHA-1 on Modrinth")
}
