package selfupdate

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"slices"
	"strings"
	"sync"

	"ctc/installer/internal/fetch"
)

var client = &http.Client{
	Transport: &http.Transport{
		Proxy:                  fetch.Proxy,
		DisableCompression:     true,
		DisableKeepAlives:      true,
		MaxResponseHeaderBytes: 64 << 10,
	},
	CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
}

func transfer(ctx context.Context, base, name string, w io.Writer, limit int64) (int64, error) {
	u, err := url.Parse(base)
	if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || strings.ContainsAny(base, "?#\\") {
		return 0, errors.New("invalid installer update source")
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, u.JoinPath(name).String(), nil)
	if err != nil {
		return 0, errors.New("invalid update request")
	}
	req.Header.Set("Accept-Encoding", "identity")
	res, err := client.Do(req)
	if err != nil {
		if ctx.Err() != nil {
			return 0, ctx.Err()
		}
		return 0, errors.New("installer update request failed")
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return 0, fmt.Errorf("installer update HTTP %d", res.StatusCode)
	}
	if res.ContentLength > limit {
		return 0, errors.New("update response too large")
	}
	n, err := io.Copy(w, io.LimitReader(res.Body, limit+1))
	if ctx.Err() != nil {
		return 0, ctx.Err()
	}
	if err != nil {
		return 0, errors.New("installer update transfer failed")
	}
	if n > limit {
		return 0, errors.New("update response too large")
	}
	return n, nil
}

func CheckChannel(ctx context.Context, base, keyHex, current string, ch Channel) (Manifest, error) {
	cur, err := version(current)
	if err != nil {
		return Manifest{}, err
	}
	if !hex32(keyHex) {
		return Manifest{}, errors.New("invalid release public key")
	}
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	var raw, sig bytes.Buffer
	var wg sync.WaitGroup
	var first sync.Once
	var failure error
	get := func(name string, w io.Writer, limit int64) {
		defer wg.Done()
		if _, e := transfer(ctx, base, name, w, limit); e != nil {
			first.Do(func() { failure = e; cancel() })
		}
	}
	wg.Add(2)
	go get("latest.json", &raw, maxManifest)
	go get("latest.json.sig", &sig, ed25519.SignatureSize)
	wg.Wait()
	if failure != nil {
		return Manifest{}, failure
	}
	m, err := VerifyChannel(raw.Bytes(), sig.Bytes(), keyHex, ch)
	if err != nil {
		return Manifest{}, err
	}
	next, _ := version(m.Version)
	if slices.Compare(next[:], cur[:]) < 0 {
		return Manifest{}, errors.New("installer downgrade rejected")
	}
	if err := ctx.Err(); err != nil {
		return Manifest{}, err
	}
	return m, nil
}

func Check(ctx context.Context, base, keyHex, current string) (Manifest, error) {
	return CheckChannel(ctx, base, keyHex, current, Stable)
}

// DownloadChannel requires a manifest authenticated by CheckChannel or VerifyChannel.
// On success the caller owns the closed, non-executable staging file.
func DownloadChannel(ctx context.Context, base string, m Manifest, dir string, ch Channel) (path string, err error) {
	if err = m.validateFor(ch); err != nil {
		return "", err
	}
	name := ch.Filename()
	if name == "" {
		return "", errors.New("unsupported installer platform")
	}
	a := m.Files[name]
	f, err := os.CreateTemp(dir, ".ctc-update-*")
	if err != nil {
		return "", err
	}
	defer func() {
		if err != nil {
			err = errors.Join(err, os.Remove(f.Name()))
		}
	}()
	h := sha256.New()
	n, err := transfer(ctx, base, name, io.MultiWriter(f, h), a.Size)
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return "", err
	}
	if n != a.Size || hex.EncodeToString(h.Sum(nil)) != a.SHA256 {
		return "", errors.New("installer size or SHA-256 mismatch")
	}
	if err = ctx.Err(); err != nil {
		return "", err
	}
	return f.Name(), nil
}

func Download(ctx context.Context, base string, m Manifest, dir string) (string, error) {
	return DownloadChannel(ctx, base, m, dir, Stable)
}
