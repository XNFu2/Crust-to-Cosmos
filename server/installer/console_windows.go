//go:build windows

package main

import (
	"os"
	"syscall"
	"unsafe"
)

var (
	kernel32   = syscall.NewLazyDLL("kernel32.dll")
	procSetMod = kernel32.NewProc("SetConsoleMode")
	procCSBI   = kernel32.NewProc("GetConsoleScreenBufferInfo")
)

const enableVT = 0x0001 | 0x0004 // ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING

func consoleWidth(fd uintptr) int {
	var info [11]int16
	if ok, _, _ := procCSBI.Call(fd, uintptr(unsafe.Pointer(&info))); ok == 0 {
		return 0
	}
	return int(info[7]-info[5]) + 1
}

func configureConsole(u *terminal, noArgs, allowColor bool) func() {
	var inMode, outMode, errMode uint32
	stdout := os.Stdout.Fd()
	u.live = syscall.GetConsoleMode(syscall.Handle(stdout), &outMode) == nil
	u.keyboard = syscall.GetConsoleMode(syscall.Handle(os.Stdin.Fd()), &inMode) == nil
	u.pauseOnExit = noArgs && u.live && u.keyboard
	if u.live {
		u.width = func() int { return consoleWidth(stdout) }
	}
	if !allowColor || !u.live {
		return func() {}
	}
	if ok, _, _ := procSetMod.Call(stdout, uintptr(outMode|enableVT)); ok == 0 {
		return func() {}
	}
	u.color = true
	u.rgb = true
	u.errColor = syscall.GetConsoleMode(syscall.Handle(os.Stderr.Fd()), &errMode) == nil && errMode&enableVT != 0
	return func() {
		_, _, _ = procSetMod.Call(stdout, uintptr(outMode))
	}
}
