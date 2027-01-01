//go:build windows

package netx

import (
	"net"
	"net/http"
	"net/url"
	"os"
	"path"
	"strings"
	"syscall"
	"unsafe"
)

func hasProxyEnv() bool {
	for _, key := range []string{"HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy"} {
		if v, ok := os.LookupEnv(key); ok && strings.TrimSpace(v) != "" {
			return true
		}
	}
	return false
}

func configureSystemProxy() {
	if hasProxyEnv() {
		return
	}
	raw, bypass := windowsProxy()
	proxyFn := staticProxy(raw, bypass)
	if proxyFn == nil {
		return
	}
	t := defaultTransport()
	t.Proxy = proxyFn
	httpClient.Transport = t
}

func windowsProxy() (string, string) {
	winhttp, err := syscall.LoadDLL("winhttp.dll")
	if err != nil {
		return "", ""
	}
	defer winhttp.Release()
	get, err := winhttp.FindProc("WinHttpGetIEProxyConfigForCurrentUser")
	if err != nil {
		return "", ""
	}
	var config struct {
		autoDetect         int32
		pac, proxy, bypass *uint16
	}
	if ok, _, _ := get.Call(uintptr(unsafe.Pointer(&config))); ok == 0 {
		return "", ""
	}
	kernel := syscall.NewLazyDLL("kernel32.dll")
	free := kernel.NewProc("GlobalFree")
	for _, ptr := range []*uint16{config.pac, config.proxy, config.bypass} {
		if ptr != nil {
			defer free.Call(uintptr(unsafe.Pointer(ptr)))
		}
	}
	if config.pac != nil || config.proxy == nil {
		return "", ""
	}
	readWide := func(p *uint16) string {
		if p == nil {
			return ""
		}
		length, _, _ := kernel.NewProc("lstrlenW").Call(uintptr(unsafe.Pointer(p)))
		return syscall.UTF16ToString(unsafe.Slice(p, length))
	}
	return readWide(config.proxy), readWide(config.bypass)
}

func staticProxy(raw, bypass string) func(*http.Request) (*url.URL, error) {
	var address string
	for _, item := range strings.FieldsFunc(raw, func(c rune) bool { return c == ';' || c == ' ' }) {
		key, addr, scoped := strings.Cut(item, "=")
		if scoped && strings.EqualFold(key, "https") {
			address = addr
			break
		}
		if !scoped && address == "" {
			address = key
		}
	}
	if address == "" {
		return nil
	}
	if !strings.Contains(address, "://") {
		address = "http://" + address
	}
	proxy, err := url.Parse(address)
	if err != nil || (proxy.Scheme != "http" && proxy.Scheme != "https") || proxy.Hostname() == "" {
		return nil
	}
	exceptions := strings.FieldsFunc(strings.ToLower(bypass), func(c rune) bool { return c == ';' || c == ' ' || c == ',' })
	return func(req *http.Request) (*url.URL, error) {
		host := strings.ToLower(req.URL.Hostname())
		if req.URL.Scheme != "https" || host == "localhost" {
			return nil, nil
		}
		if ip := net.ParseIP(host); ip != nil && ip.IsLoopback() {
			return nil, nil
		}
		port := req.URL.Port()
		if port == "" {
			port = "443"
		}
		for _, pattern := range exceptions {
			if pattern == "<local>" && !strings.ContainsAny(host, ".:") {
				return nil, nil
			}
			m1, _ := path.Match(pattern, host)
			m2, _ := path.Match(pattern, net.JoinHostPort(host, port))
			if m1 || m2 {
				return nil, nil
			}
		}
		return proxy, nil
	}
}
