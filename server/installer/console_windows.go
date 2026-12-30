package main

import (
	"os"
	"strings"
	"syscall"
	"unsafe"
)

var (
	kernel     = syscall.NewLazyDLL("kernel32.dll")
	user       = syscall.NewLazyDLL("user32.dll")
	setMode    = kernel.NewProc("SetConsoleMode")
	getFont    = kernel.NewProc("GetCurrentConsoleFontEx")
	setFont    = kernel.NewProc("SetCurrentConsoleFontEx")
	screenInfo = kernel.NewProc("GetConsoleScreenBufferInfo")
)

func consoleWidth(fd uintptr) int {
	// CONSOLE_SCREEN_BUFFER_INFO is eleven consecutive 16-bit values.
	var info [11]int16
	if ok, _, _ := screenInfo.Call(fd, uintptr(unsafe.Pointer(&info))); ok == 0 {
		return 0
	}
	return int(info[7]-info[5]) + 1
}

type consoleFont struct {
	size, index    uint32
	x, y           int16
	family, weight uint32
	face           [32]uint16
}

func currentFont(fd uintptr) (f consoleFont, ok bool) {
	f.size = uint32(unsafe.Sizeof(f))
	r, _, _ := getFont.Call(fd, 0, uintptr(unsafe.Pointer(&f)))
	return f, r != 0
}

// A shell, an editor and Windows Terminal own their font choices. Only a
// standalone classic console gets a temporary font, and no profile is edited.
func standalone() uintptr {
	if os.Getenv("WT_SESSION") != "" || os.Getenv("TERM_PROGRAM") != "" || os.Getenv("SSH_TTY") != "" {
		return 0
	}
	var pid uint32
	n, _, _ := kernel.NewProc("GetConsoleProcessList").Call(uintptr(unsafe.Pointer(&pid)), 1)
	if n != 1 || int(pid) != os.Getpid() {
		return 0
	}
	hwnd, _, _ := kernel.NewProc("GetConsoleWindow").Call()
	if hwnd == 0 {
		return 0
	}
	visible, _, _ := user.NewProc("IsWindowVisible").Call(hwnd)
	var class [64]uint16
	user.NewProc("GetClassNameW").Call(hwnd, uintptr(unsafe.Pointer(&class[0])), uintptr(len(class)))
	if visible == 0 || syscall.UTF16ToString(class[:]) != "ConsoleWindowClass" {
		return 0
	}
	return hwnd
}

func highContrast() bool {
	var hc struct {
		size, flags uint32
		scheme      uintptr
	}
	hc.size = uint32(unsafe.Sizeof(hc))
	ok, _, _ := user.NewProc("SystemParametersInfoW").Call(0x42, uintptr(hc.size), uintptr(unsafe.Pointer(&hc)), 0)
	return ok == 0 || hc.flags&1 != 0
}

// Set attributes of this one console window. Older Windows versions may
// support only dark mode, or none of the per-window DWM attributes.
func darkFrame(hwnd uintptr) func() {
	noop := func() {}
	var dir [260]uint16
	n, _, _ := kernel.NewProc("GetSystemDirectoryW").Call(uintptr(unsafe.Pointer(&dir[0])), uintptr(len(dir)))
	if n == 0 || n >= uintptr(len(dir)) {
		return noop
	}
	dwm, err := syscall.LoadDLL(syscall.UTF16ToString(dir[:]) + `\dwmapi.dll`)
	if err != nil {
		return noop
	}
	set, e1 := dwm.FindProc("DwmSetWindowAttribute")
	get, e2 := dwm.FindProc("DwmGetWindowAttribute")
	if e1 != nil || e2 != nil {
		dwm.Release()
		return noop
	}
	type attr struct {
		key   uintptr
		value uint32
	}
	apply := func(a attr) bool {
		hr, _, _ := set.Call(hwnd, a.key, uintptr(unsafe.Pointer(&a.value)), 4)
		return hr == 0
	}
	// DWMWA_USE_IMMERSIVE_DARK_MODE, BORDER_COLOR, CAPTION_COLOR and
	// TEXT_COLOR. COLORREF is 0x00BBGGRR. Write-only colors reset to default.
	var restore []attr
	for _, a := range []attr{{20, 1}, {34, 0x41392e}, {35, 0x201a17}, {36, 0xecdbcd}} {
		prev := attr{a.key, 0xffffffff}
		if r, _, _ := get.Call(hwnd, a.key, uintptr(unsafe.Pointer(&prev.value)), 4); r != 0 {
			if a.key == 20 {
				prev.value = 0
			} else {
				prev.value = 0xffffffff
			}
		}
		if apply(a) {
			restore = append(restore, prev)
		}
	}
	return func() {
		for _, a := range restore {
			apply(a)
		}
		dwm.Release()
	}
}

// Hide the bright scrollbar only if the whole page fits. Keep the scrollback
// buffer intact and re-enable navigation for long output and installation.
func menuScroll(u *terminal, hwnd, fd uintptr) {
	getStyle := user.NewProc("GetWindowLongW")
	hasBar := func() bool {
		style, _, _ := getStyle.Call(hwnd, ^uintptr(15)) // GWL_STYLE
		return style&0x00200000 != 0                     // WS_VSCROLL
	}
	if !hasBar() {
		return
	}
	show := user.NewProc("ShowScrollBar")
	// Clearing a page on conhost advances the viewport in the buffer.
	// Compare against its new origin and leave prior pages in scrollback.
	var top int16
	u.markPage = func() {
		var info [11]int16
		top = -1
		if ok, _, _ := screenInfo.Call(fd, uintptr(unsafe.Pointer(&info))); ok != 0 {
			top = info[6]
		}
	}
	u.scroll = func(compact bool) {
		var info [11]int16
		if compact {
			ok, _, _ := screenInfo.Call(fd, uintptr(unsafe.Pointer(&info)))
			compact = ok != 0 && info[6] == top && info[3] < info[8]-1
		}
		if compact == hasBar() {
			visible := uintptr(1)
			if compact {
				visible = 0
			}
			show.Call(hwnd, 1, visible)
		}
	}
}

func dressWindow(fd uintptr) func() {
	var title [1024]uint16
	n, _, _ := kernel.NewProc("GetConsoleTitleW").Call(uintptr(unsafe.Pointer(&title[0])), uintptr(len(title)))
	setTitle := kernel.NewProc("SetConsoleTitleW")
	if n > 0 && n < uintptr(len(title)-1) {
		name, _ := syscall.UTF16PtrFromString("Crust to Cosmos  |  Server Installer")
		setTitle.Call(uintptr(unsafe.Pointer(name)))
	}
	before, ok := currentFont(fd)
	changed := false
	// With OEM code page 936, conhost can report success but silently
	// substitute the old CJK font. Only change the private window's output
	// page. Go still reads Unicode lines and the input page is untouched.
	page, _, _ := kernel.NewProc("GetConsoleOutputCP").Call()
	setPage := kernel.NewProc("SetConsoleOutputCP")
	restorePage := func() {
		if page != 0 && page != 65001 {
			setPage.Call(page)
		}
	}
	if ok && before.y <= 20 {
		if page != 0 && page != 65001 {
			setPage.Call(65001)
		}
		for _, face := range []string{"Cascadia Mono", "Sarasa Term SC", "Consolas"} {
			f := consoleFont{size: before.size, y: 20, family: 54, weight: 400}
			name, _ := syscall.UTF16FromString(face)
			copy(f.face[:], name)
			if r, _, _ := setFont.Call(fd, 0, uintptr(unsafe.Pointer(&f))); r == 0 {
				continue
			}
			now, valid := currentFont(fd)
			if valid && strings.EqualFold(syscall.UTF16ToString(now.face[:]), face) && now.y >= before.y {
				changed = true
				break
			}
			setFont.Call(fd, 0, uintptr(unsafe.Pointer(&before)))
		}
		if !changed {
			restorePage()
		}
	}
	return func() {
		if changed {
			restorePage()
			setFont.Call(fd, 0, uintptr(unsafe.Pointer(&before)))
		}
		if n > 0 && n < uintptr(len(title)-1) {
			setTitle.Call(uintptr(unsafe.Pointer(&title[0])))
		}
	}
}

func configureConsole(u *terminal, noArgs, allowColor bool) func() {
	var input, output, stderr uint32
	stdout := os.Stdout.Fd()
	u.live = syscall.GetConsoleMode(syscall.Handle(stdout), &output) == nil
	u.keyboard = syscall.GetConsoleMode(syscall.Handle(os.Stdin.Fd()), &input) == nil
	restore := func() {}
	if noArgs && u.live && u.keyboard {
		if hwnd := standalone(); hwnd != 0 {
			u.private = true
			if highContrast() {
				allowColor = false
			} else if allowColor {
				resetFrame := darkFrame(hwnd)
				resetWindow := dressWindow(stdout)
				menuScroll(u, hwnd, stdout)
				restore = func() {
					if u.scroll != nil {
						u.scroll(false)
					}
					resetWindow()
					resetFrame()
				}
			}
		}
	}
	if u.live {
		u.width = func() int { return consoleWidth(stdout) }
	}
	if !allowColor || !u.live {
		return restore
	}
	// Enable processed output and VT for this session. Redirected handles never
	// receive escape sequences, even when stdout and stderr point elsewhere.
	const flags = 0x0001 | 0x0004
	if r, _, _ := setMode.Call(stdout, uintptr(output|flags)); r == 0 {
		return restore
	}
	u.color, u.rgb = true, true
	u.errColor = syscall.GetConsoleMode(syscall.Handle(os.Stderr.Fd()), &stderr) == nil && stderr&flags == flags
	return func() {
		setMode.Call(stdout, uintptr(output))
		restore()
	}
}
