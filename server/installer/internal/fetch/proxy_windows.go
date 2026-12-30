package fetch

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

// configureSystemProxy runs once before the first download. Explicit proxy
// environment settings win. Keep this scoped to the installer's HTTP client.
func configureSystemProxy() {
	for _, key := range []string{"HTTPS_PROXY", "NO_PROXY"} {
		if _, set := os.LookupEnv(key); set {
			return
		}
	}
	raw, bypass := windowsProxy()
	proxy := staticProxy(raw, bypass)
	base, ok := http.DefaultTransport.(*http.Transport)
	if !ok || proxy == nil {
		return
	}
	transport := base.Clone()
	transport.Proxy = proxy
	client.Transport = transport
}

// Read only the current user's static proxy. Never evaluate PAC scripts,
// request credentials or change Windows settings or the child environment.
func windowsProxy() (string, string) {
	kernel := syscall.NewLazyDLL("kernel32.dll")
	var dir [260]uint16
	n, _, _ := kernel.NewProc("GetSystemDirectoryW").Call(uintptr(unsafe.Pointer(&dir[0])), uintptr(len(dir)))
	if n == 0 || n >= uintptr(len(dir)) {
		return "", ""
	}
	winhttp, err := syscall.LoadDLL(syscall.UTF16ToString(dir[:]) + `\winhttp.dll`)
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
	free := kernel.NewProc("GlobalFree")
	for _, ptr := range []*uint16{config.pac, config.proxy, config.bypass} {
		if ptr != nil {
			defer free.Call(uintptr(unsafe.Pointer(ptr)))
		}
	}
	if config.pac != nil || config.proxy == nil {
		return "", ""
	}
	value := func(p *uint16) string {
		if p == nil {
			return ""
		}
		length, _, _ := kernel.NewProc("lstrlenW").Call(uintptr(unsafe.Pointer(p)))
		return syscall.UTF16ToString(unsafe.Slice(p, length))
	}
	return value(config.proxy), value(config.bypass)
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
	if !strings.Contains(address, "://") {
		address = "http://" + address
	}
	proxy, err := url.Parse(address)
	if err != nil || (proxy.Scheme != "http" && proxy.Scheme != "https") || proxy.Hostname() == "" || proxy.User != nil ||
		proxy.RawQuery != "" || proxy.Fragment != "" || (proxy.Path != "" && proxy.Path != "/") {
		return nil
	}
	exceptions := strings.FieldsFunc(strings.ToLower(bypass), func(c rune) bool { return c == ';' || c == ' ' || c == ',' })
	return func(req *http.Request) (*url.URL, error) {
		host := strings.ToLower(req.URL.Hostname())
		if req.URL.Scheme != "https" || host == "localhost" || net.ParseIP(host).IsLoopback() {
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
			match, _ := path.Match(pattern, host)
			withPort, _ := path.Match(pattern, net.JoinHostPort(host, port))
			if match || withPort {
				return nil, nil
			}
		}
		return proxy, nil
	}
}
