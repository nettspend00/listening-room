package main

import (
	"runtime"
	"testing"

	"golang.org/x/sys/windows"
)

//go:noinline
func deep(n int) int { // makes Go move this thread's memory to a bigger place, as busy window code does
	var pad [512]byte
	pad[n%512] = byte(n)
	if n == 0 {
		return int(pad[0])
	}
	return deep(n-1) + int(pad[n%512])
}

// While we wait for a message, Windows may call our window code. The message must still arrive where we look for it.
func TestMessagesSurviveMoving(t *testing.T) {
	bad := 0
	for round := 0; round < 40; round++ {
		done := make(chan bool)
		go func() {
			runtime.LockOSThread() // a fresh, small stack every time
			var inst windows.Handle
			windows.GetModuleHandleEx(0, nil, &inst)
			size := 40 << (round % 6)
			name := text("moving" + string(rune('a'+round%26)) + string(rune('a'+round/26)))
			c := wndClass{Proc: windows.NewCallback(func(h, msg, w, l uintptr) uintptr {
				if msg == 0x8001 {
					deep(size)
					runtime.GC()
				}
				return call("DefWindowProcW", h, msg, w, l)
			}), Instance: uintptr(inst), Name: name}
			c.Size = 80
			call("RegisterClassExW", ptr(&c))
			h := call("CreateWindowExW", 0, ptr(name), 0, 0, 0, 0, 10, 10, ^uintptr(2), 0, uintptr(inst), 0)
			id := uintptr(windows.GetCurrentThreadId())
			_ = id
			go func() {
				call("SendNotifyMessageW", h, 0x8001, 0, 0) // handled inside GetMessage
				call("PostMessageW", h, 0x8002, 77, 88)     // and then this is what GetMessage returns
			}()
			done <- wait1(h)
		}()
		if !<-done {
			bad++
		}
	}
	if bad > 0 {
		t.Errorf("%d of 40 messages landed in memory we had already left", bad)
	}
}

//go:noinline
func wait1(h uintptr) bool {
	var m message
	call("GetMessageW", ptr(&m), 0, 0, 0)
	return m.Msg == 0x8002 && m.WParam == 77 && m.LParam == 88
}
