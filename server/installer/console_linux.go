package main

import (
	"os"
	"strings"
	"syscall"
	"unsafe"
)

func consoleWidth(fd uintptr) int {
	var size [4]uint16
	if _, _, e := syscall.Syscall(syscall.SYS_IOCTL, fd, syscall.TIOCGWINSZ, uintptr(unsafe.Pointer(&size))); e != 0 {
		return -1
	}
	return int(size[1])
}

func configureConsole(u *terminal, _ bool, allowColor bool) func() {
	u.width = func() int { return consoleWidth(os.Stdout.Fd()) }
	u.live, u.keyboard = u.width() >= 0, consoleWidth(os.Stdin.Fd()) >= 0
	term := os.Getenv("TERM")
	u.color = u.live && allowColor && term != ""
	u.rgb = strings.EqualFold(os.Getenv("COLORTERM"), "truecolor") || os.Getenv("COLORTERM") == "24bit" || strings.HasSuffix(term, "-direct")
	u.errColor = u.color && consoleWidth(os.Stderr.Fd()) >= 0
	return func() {}
}
