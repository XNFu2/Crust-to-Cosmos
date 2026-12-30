//go:build !windows

package fetch

// Keep the standard Go proxy environment on other platforms.
func configureSystemProxy() {}
