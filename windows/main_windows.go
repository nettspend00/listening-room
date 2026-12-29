package main

import (
	"encoding/json"
	"errors"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"sync/atomic"
	"time"
	"unsafe"

	"github.com/wailsapp/go-webview2/pkg/edge"
	"github.com/wailsapp/go-webview2/webviewloader"
	"golang.org/x/sys/windows"

	"listeningroom/sound"
)

const (
	title     = "The listening room"
	class     = "ListeningRoomWindow"
	night     = 0x000d0c0a // #0a0c0d, the way Windows writes colours (BGR)
	cream     = 0x00cbe7f6
	version   = "1.1.13"
	getEngine = "https://go.microsoft.com/fwlink/p/?LinkId=2124703" // Microsoft's own WebView2 installer
)

var (
	user32, gdi32, dwm = windows.NewLazySystemDLL("user32.dll"), windows.NewLazySystemDLL("gdi32.dll"), windows.NewLazySystemDLL("dwmapi.dll")
	call               = func(name string, a ...uintptr) uintptr { r, _, _ := user32.NewProc(name).Call(a...); return r }
	hwnd               uintptr
	view               *edge.Chromium
	full               bool
	before             placement
	blind              bool // only for testing without a browser (-tags standin)
	dataDir            string
	engine             *sound.Engine
	again, closing     bool
	shown              atomic.Bool // the browser part has taken over the window
	began              = time.Now()
)

type rect struct{ L, T, R, B int32 }
type point struct{ X, Y int32 }
type placement struct {
	Length, Flags, ShowCmd uint32
	Min, Max               point
	Normal                 rect
}
type wndClass struct {
	Size, Style                        uint32
	Proc                               uintptr
	ClsExtra, WndExtra                 int32
	Instance, Icon, Cursor, Background uintptr
	Menu, Name                         *uint16
	IconSm                             uintptr
}
type message struct {
	Hwnd           uintptr
	Msg            uint32
	WParam, LParam uintptr
	Time           uint32
	Pt             point
	Private        uint32
}
type minMax struct{ Reserved, MaxSize, MaxPos, MinTrack, MaxTrack point }
type monitor struct {
	Size          uint32
	Monitor, Work rect
	Flags         uint32
}

// ptr gives Windows an address. Go moves small local variables around when a thread needs more room, and Windows would go on
// writing to the old place, so anything passed through here is first pinned down where it never moves.
func ptr[T any](p *T) uintptr {
	if never {
		pinned = unsafe.Pointer(p)
	}
	return uintptr(unsafe.Pointer(p))
}

var (
	never  bool
	pinned unsafe.Pointer
)

func text(s string) *uint16 { p, _ := windows.UTF16PtrFromString(s); return p }

func say(s string, style uint32) int32 {
	r, _ := windows.MessageBox(windows.HWND(hwnd), text(s), text(title), style)
	return r
}

func openOutside(u string) {
	if err := windows.ShellExecute(0, text("open"), text(u), nil, nil, windows.SW_SHOWNORMAL); err != nil {
		log.Println("could not open", err)
	}
}

func toFront(h uintptr) {
	if call("IsIconic", h) != 0 {
		call("ShowWindow", h, windows.SW_RESTORE)
	}
	call("SetForegroundWindow", h)
}

func main() {
	runtime.LockOSThread()
	base, err := os.UserCacheDir()
	if err != nil {
		base = os.TempDir()
	}
	dataDir = filepath.Join(base, "Listening Room")
	os.MkdirAll(dataDir, 0o755)
	logs, how := filepath.Join(dataDir, "log.txt"), os.O_CREATE|os.O_WRONLY|os.O_APPEND
	if i, err := os.Stat(logs); err == nil && i.Size() > 200<<10 { // keeps the last few runs, but never grows for ever
		how = os.O_CREATE | os.O_WRONLY | os.O_TRUNC
	}
	if f, err := os.OpenFile(logs, how, 0o644); err == nil {
		log.SetOutput(f)
		debug.SetCrashOutput(f, debug.CrashOptions{}) // if it ever dies, the reason is in the log
	}
	log.Println("---- opened, version", version, map[bool]string{true: "sound test " + soundTest}[soundTest != ""])
	defer func() {
		if e := recover(); e != nil {
			if closing { // shut while it was still opening: nothing is wrong
				reopen()
				os.Exit(0)
			}
			log.Println("stopped:", e)
			say("Something went wrong and the room had to close. There are details in\n"+filepath.Join(dataDir, "log.txt"), windows.MB_ICONERROR)
			os.Exit(1)
		}
	}()

	if older() {
		return
	}
	fresh()
	s := newRoom(openOutside, func() { toFront(hwnd) }, music)
	s.keep = filepath.Join(dataDir, "room.json")
	s.music = newMusic(musicHome(), filepath.Join(dataDir, "music.json"), pickFolder, openOutside)
	s.music.scan()
	if err := s.serve(); err != nil {
		log.Println(err)
		say("Another program is using the address this app needs (http://"+addr+"). Restart your PC and open the listening room again.", windows.MB_ICONERROR)
		return
	}
	engine = s.engine
	have, err := webviewloader.GetAvailableCoreWebView2BrowserVersionString("")
	log.Println("engine", have, err)
	if have == "" {
		if say("The listening room needs a free part of Windows called WebView2, and this PC doesn't have it.\n\nDownload it from Microsoft now? Install it, then open the listening room again.", windows.MB_YESNO|windows.MB_ICONINFORMATION) == 6 {
			openOutside(getEngine)
		}
		return
	}

	makeWindow()
	go watch(s)
	if blind {
		wait()
		return
	}
	view = edge.NewChromium()
	view.DataPath = keep
	view.SetErrorCallback(func(err error) {
		log.Println("window:", err)
		if errors.Is(err, windows.ERROR_SUCCESS) {
			return
		}
		if closing {
			reopen()
			os.Exit(0)
		}
		say("The room's window could not start.\n\n"+err.Error(), windows.MB_ICONERROR)
	})
	view.ContainsFullScreenElementChangedCallback = func(v *edge.ICoreWebView2, _ *edge.ICoreWebView2ContainsFullScreenElementChangedEventArgs) {
		on, _ := v.GetContainsFullScreenElement()
		setFull(on)
	}
	view.ProcessFailedCallback = func(_ *edge.ICoreWebView2, a *edge.ICoreWebView2ProcessFailedEventArgs) {
		k, _ := a.GetProcessFailedKind()
		log.Println("part of the window stopped:", k)
		switch k {
		case edge.COREWEBVIEW2_PROCESS_FAILED_KIND_BROWSER_PROCESS_EXITED:
			again = time.Since(began) > 20*time.Second // open afresh, unless it died straight away
			call("PostMessageW", hwnd, 0x0010, 0, 0)
		case edge.COREWEBVIEW2_PROCESS_FAILED_KIND_RENDER_PROCESS_EXITED:
			view.Navigate("http://" + addr + "/")
		}
	}
	view.Embed(hwnd)
	if c := view.GetController().GetICoreWebView2Controller3(); c != nil { // follow the screen's scaling when moved between monitors
		c.PutShouldDetectMonitorScaleChanges(true)
	}
	view.SetBackgroundColour(0x0a, 0x0c, 0x0d, 255)
	if o, err := view.GetSettings(); err == nil { // no browser habits: no address popups, zooming or find bar
		o.PutIsStatusBarEnabled(false)
		o.PutIsZoomControlEnabled(false)
		o.PutAreDevToolsEnabled(false)
		o.PutAreBrowserAcceleratorKeysEnabled(false)
		o.PutIsPinchZoomEnabled(false)
		o.PutIsSwipeNavigationEnabled(false)
	}
	view.Resize()
	view.Navigate("http://" + addr + "/")
	view.Focus()
	shown.Store(true)
	log.Println("window ready")

	wait()
}

func wait() {
	var m message
	for int32(call("GetMessageW", ptr(&m), 0, 0, 0)) > 0 {
		call("TranslateMessage", ptr(&m))
		call("DispatchMessageW", ptr(&m))
	}
	reopen()
}

func reopen() {
	log.Println("closed")
	if again {
		if me, err := os.Executable(); err == nil {
			log.Println("opening again:", exec.Command(me).Start())
		}
	}
}

// music says which program is making the sound we listen to: our own window's browser part.
func music() uint32 {
	if blind {
		return windows.GetCurrentProcessId()
	}
	return sound.ChildOf(windows.GetCurrentProcessId(), "msedgewebview2.exe")
}

func makeWindow() {
	var inst windows.Handle
	windows.GetModuleHandleEx(0, nil, &inst)
	brush, _, _ := gdi32.NewProc("CreateSolidBrush").Call(night)
	icon := func(px uintptr) uintptr { return call("LoadImageW", uintptr(inst), 1, 1, px, px, 0) }
	c := wndClass{Style: 3, Proc: windows.NewCallback(proc), Instance: uintptr(inst), Icon: icon(call("GetSystemMetrics", 11)), IconSm: icon(call("GetSystemMetrics", 49)), Cursor: call("LoadCursorW", 0, 32512), Background: brush, Name: text(class)}
	c.Size = uint32(unsafe.Sizeof(c))
	if call("RegisterClassExW", ptr(&c)) == 0 {
		panic("no window class")
	}
	use := uintptr(0x80000000) // let Windows choose
	hwnd = call("CreateWindowExW", 0, ptr(text(class)), ptr(text(title)), 0x00CF0000, use, use, 1440, 860, 0, 0, uintptr(inst), 0)
	if hwnd == 0 {
		panic("no window")
	}
	call("SetPropW", hwnd, ptr(text("version")), number())
	for k, v := range map[uintptr]uint32{20: 1, 35: night, 36: cream} { // dark title bar that blends into the room
		dwm.NewProc("DwmSetWindowAttribute").Call(hwnd, k, ptr(&v), 4)
	}
	show := uintptr(windows.SW_SHOWMAXIMIZED)
	if b, err := os.ReadFile(filepath.Join(dataDir, "window.json")); err == nil { // the size and place it had last time
		var p placement
		if json.Unmarshal(b, &p) == nil && p.Normal.R-p.Normal.L >= 640 && p.Normal.B-p.Normal.T >= 360 {
			p.Length = uint32(unsafe.Sizeof(p))
			if p.ShowCmd != windows.SW_SHOWMAXIMIZED {
				p.ShowCmd = windows.SW_SHOWNORMAL
			}
			show = uintptr(p.ShowCmd)
			call("SetWindowPlacement", hwnd, ptr(&p))
		}
	}
	call("ShowWindow", hwnd, show)
	call("UpdateWindow", hwnd)
}

func setFull(on bool) {
	if on == full {
		return
	}
	const styleIndex, framed = ^uintptr(15), 0x10CF0000
	if full = on; on {
		before.Length = uint32(unsafe.Sizeof(before))
		call("GetWindowPlacement", hwnd, ptr(&before))
		var m monitor
		m.Size = uint32(unsafe.Sizeof(m))
		call("GetMonitorInfoW", call("MonitorFromWindow", hwnd, 2), ptr(&m))
		call("SetWindowLongPtrW", hwnd, styleIndex, 0x90000000)
		call("SetWindowPos", hwnd, 0, uintptr(m.Monitor.L), uintptr(m.Monitor.T), uintptr(m.Monitor.R-m.Monitor.L), uintptr(m.Monitor.B-m.Monitor.T), 0x0024)
		return
	}
	call("SetWindowLongPtrW", hwnd, styleIndex, framed)
	call("SetWindowPlacement", hwnd, ptr(&before))
	call("SetWindowPos", hwnd, 0, 0, 0, 0, 0, 0x0027)
}

func remember() {
	p := before
	if !full {
		p.Length = uint32(unsafe.Sizeof(p))
		if call("GetWindowPlacement", hwnd, ptr(&p)) == 0 {
			return
		}
	}
	if b, err := json.Marshal(p); err == nil {
		os.WriteFile(filepath.Join(dataDir, "window.json"), b, 0o644)
	}
}

func proc(h, msg, w, l uintptr) uintptr {
	switch msg {
	case 0x0002: // destroyed
		call("PostQuitMessage", 0)
		return 0
	case 0x000F: // until the room itself appears, the window says what it is doing
		if !shown.Load() {
			paint(h)
			return 0
		}
	case freshStart:
		again = true
		os.WriteFile(filepath.Join(dataDir, "fresh"), nil, 0o644)
		call("PostMessageW", h, 0x0010, 0, 0)
		return 0
	case 0x0010: // closing
		closing = true
		remember()
		if engine != nil { // let the sound fade out, but never keep the window waiting for it
			quiet := make(chan bool)
			go func() { engine.Stop(); close(quiet) }()
			select {
			case <-quiet:
			case <-time.After(1500 * time.Millisecond):
				log.Println("room sound: still busy while closing")
			}
		}
		if view != nil {
			view.ShuttingDown()
		}
		call("DestroyWindow", h)
		return 0
	case 0x0003: // moved
		if view != nil && view.GetController() != nil {
			view.NotifyParentWindowPositionChanged()
		}
	case 0x0005: // resized
		if view != nil && view.GetController() != nil {
			if w == 1 { // minimised: stop drawing, keep playing
				view.Hide()
			} else {
				view.Show()
				view.Resize()
			}
		}
	case 0x0007: // focused
		if view != nil && view.GetController() != nil {
			view.Focus()
		}
		return 0
	case 0x0024: // smallest useful size
		(*minMax)(unsafe.Pointer(l)).MinTrack = point{760, 480}
		return 0
	case 0x02E0: // moved to a screen with another scale
		r := (*rect)(unsafe.Pointer(l))
		call("SetWindowPos", h, 0, uintptr(r.L), uintptr(r.T), uintptr(r.R-r.L), uintptr(r.B-r.T), 0x0014)
		return 0
	}
	return call("DefWindowProcW", h, msg, w, l)
}
