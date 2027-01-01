//go:build !windows

package main

import (
	"os"
	"strings"
	"syscall"
	"unsafe"
)

func consoleWidth(fd uintptr) int {
	var sz [4]uint16
	if _, _, errno := syscall.Syscall(syscall.SYS_IOCTL, fd, syscall.TIOCGWINSZ, uintptr(unsafe.Pointer(&sz))); errno != 0 {
		return -1
	}
	return int(sz[1])
}

func configureConsole(u *terminal, _ bool, allowColor bool) func() {
	u.width = func() int { return consoleWidth(os.Stdout.Fd()) }
	u.live = u.width() >= 0
	u.keyboard = consoleWidth(os.Stdin.Fd()) >= 0
	term := os.Getenv("TERM")
	ct := os.Getenv("COLORTERM")
	u.color = u.live && allowColor && term != ""
	u.rgb = u.color && (strings.EqualFold(ct, "truecolor") || strings.EqualFold(ct, "24bit") || strings.HasSuffix(term, "-direct"))
	u.errColor = u.color && consoleWidth(os.Stderr.Fd()) >= 0
	return func() {}
}
