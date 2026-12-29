package main

import (
	"fmt"
	"log"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	"golang.org/x/sys/windows"
)

// This file makes sure nobody is ever left looking at an empty window.

const freshStart = 0x8000 + 7 // our own message: close, clean up and open again

var slow, stuck = 45 * time.Second, 8 * time.Second // how long before it asks

// older deals with a copy that is already open. The same version comes to the front; an older or frozen one makes room for this one.
func older() bool {
	h := call("FindWindowW", ptr(text(class)), 0)
	if h == 0 {
		return false
	}
	frozen := call("IsHungAppWindow", h) != 0
	if same := call("GetPropW", h, ptr(text("version"))); same == number() && !frozen {
		toFront(h)
		return true
	}
	log.Println("closing the copy that was open, frozen:", frozen)
	var id uint32
	call("GetWindowThreadProcessId", h, ptr(&id))
	p, err := windows.OpenProcess(windows.SYNCHRONIZE|windows.PROCESS_TERMINATE, false, id)
	if err != nil {
		log.Println("could not reach it:", err)
		return false
	}
	defer windows.CloseHandle(p)
	if !frozen {
		call("PostMessageW", h, 0x0010, 0, 0)
	}
	if e, _ := windows.WaitForSingleObject(p, map[bool]uint32{true: 0, false: 5000}[frozen]); e != windows.WAIT_OBJECT_0 {
		log.Println("it would not close, stopping it:", windows.TerminateProcess(p, 0))
		windows.WaitForSingleObject(p, 3000)
	}
	return false
}

// number turns "1.2.3" into 10203, plus one so it is never nothing.
func number() uintptr {
	var a, b, c int
	fmt.Sscanf(version, "%d.%d.%d", &a, &b, &c)
	return uintptr(a*10000+b*100+c)*2 + 1 + map[bool]uintptr{true: 1}[soundTest != ""]
}

// fresh picks the folder the browser part keeps its things in. After somebody asked for a fresh start that is a new, empty one;
// folders left over from before are removed as soon as nothing is using them any more.
func fresh() {
	mark, note := filepath.Join(dataDir, "fresh"), filepath.Join(dataDir, "folder.txt")
	name := "Data"
	if b, err := os.ReadFile(note); err == nil && strings.HasPrefix(string(b), "Data") && filepath.Base(string(b)) == string(b) {
		name = string(b)
	}
	if _, err := os.Stat(mark); err == nil {
		os.Remove(mark)
		name = "Data" + strconv.FormatInt(time.Now().Unix(), 10)
		log.Println("fresh start in", name, os.WriteFile(note, []byte(name), 0o644))
	}
	keep = filepath.Join(dataDir, name)
	go func() {
		time.Sleep(time.Minute)
		old, _ := filepath.Glob(filepath.Join(dataDir, "Data*"))
		for _, f := range old {
			if f != keep {
				log.Println("removing", filepath.Base(f), os.RemoveAll(f))
			}
		}
	}()
}

var keep string // the browser part's folder

// watch waits for the room to appear. If it doesn't, it writes down how far things got and offers to put it right.
func watch(s *room) {
	for t := time.Now(); !s.up.Load(); time.Sleep(200 * time.Millisecond) {
		if closing {
			return
		}
		if time.Since(t) > slow {
			log.Printf("the room did not appear: window ready %v, page fetched %v", shown.Load(), s.asked.Load())
			offer("The room is not showing up.")
			return
		}
	}
	for i := 0; i < 60 && !closing; i++ { // it says it is there: look at the window itself to be sure
		time.Sleep(time.Second)
		if call("GetForegroundWindow") != hwnd || call("IsIconic", hwnd) != 0 {
			continue
		}
		c, flat := looks()
		log.Printf("the window shows: %06x, one flat colour: %v", c, flat)
		if !flat {
			return
		}
		if i >= int(stuck/time.Second) {
			offer("The room is running, but the window stays empty.")
			return
		}
	}
}

func offer(what string) {
	if say(what+"\n\nStart fresh? The room closes, clears its temporary files and opens again. You may have to log in to Spotify again.\n\nIf this keeps happening, send the file\n"+filepath.Join(dataDir, "log.txt"), windows.MB_YESNO|windows.MB_ICONWARNING) == 6 {
		call("PostMessageW", hwnd, freshStart, 0, 0)
	}
}

// looks reads colours at 35 spots across the window, straight from the screen.
func looks() (first uint32, flat bool) {
	var r rect
	var o point
	call("GetClientRect", hwnd, ptr(&r))
	call("ClientToScreen", hwnd, ptr(&o))
	dc := call("GetDC", 0)
	defer call("ReleaseDC", 0, dc)
	flat = true
	get := gdi32.NewProc("GetPixel")
	for y := int32(1); y <= 5; y++ {
		for x := int32(1); x <= 7; x++ {
			v, _, _ := get.Call(dc, uintptr(o.X+r.R*x/8), uintptr(o.Y+r.B*y/6))
			if v&0xffffffff == 0xffffffff { // Windows won't say
				return 0, false
			}
			c := uint32(v)
			if x == 1 && y == 1 {
				first = c
			}
			for k := 0; k < 24; k += 8 {
				if d := int(c>>k&255) - int(first>>k&255); d > 6 || d < -6 {
					flat = false
				}
			}
		}
	}
	return first&0xff<<16 | first&0xff00 | first>>16&0xff, flat
}

type paintStruct struct {
	DC      uintptr
	Erase   int32
	Area    rect
	Restore int32
	Update  int32
	_       [32]byte
}

func paint(h uintptr) {
	var p paintStruct
	var r rect
	dc := call("BeginPaint", h, ptr(&p))
	call("GetClientRect", h, ptr(&r))
	font, _, _ := gdi32.NewProc("CreateFontW").Call(^uintptr(29), 0, 0, 0, 500, 0, 0, 0, 1, 0, 0, 5, 0, ptr(text("Segoe UI")))
	was, _, _ := gdi32.NewProc("SelectObject").Call(dc, font)
	gdi32.NewProc("SetBkMode").Call(dc, 1)
	gdi32.NewProc("SetTextColor").Call(dc, uintptr(cream))
	call("DrawTextW", dc, ptr(text("Opening the room")), ^uintptr(0), ptr(&r), 0x25)
	gdi32.NewProc("SelectObject").Call(dc, was)
	gdi32.NewProc("DeleteObject").Call(font)
	call("EndPaint", h, ptr(&p))
}
