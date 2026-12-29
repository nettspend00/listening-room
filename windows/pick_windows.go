package main

import (
	"errors"
	"fmt"
	"runtime"
	"syscall"
	"unsafe"

	"golang.org/x/sys/windows"
)

// pickFolder opens the normal Windows window for choosing a folder. Empty means they changed their mind.
func pickFolder() (dir string, err error) {
	done := make(chan struct{})
	go func() { // it needs a thread of its own
		defer close(done)
		defer func() {
			if e := recover(); e != nil {
				err = fmt.Errorf("%v", e)
			}
		}()
		runtime.LockOSThread()
		if e := windows.CoInitializeEx(0, windows.COINIT_APARTMENTTHREADED); e != nil && !errors.Is(e, syscall.Errno(1)) {
			err = e
			return
		}
		defer windows.CoUninitialize()
		class, face := windows.GUID{Data1: 0xDC1C5A9C, Data2: 0xE88A, Data3: 0x4DDE, Data4: [8]byte{0xA5, 0xA1, 0x60, 0xF8, 0x2A, 0x20, 0xAE, 0xF7}}, windows.GUID{Data1: 0xD57C7288, Data2: 0xD4AD, Data3: 0x4768, Data4: [8]byte{0xBE, 0x02, 0x9D, 0x96, 0x95, 0x32, 0xD9, 0x60}}
		var box, item, name uintptr
		if r, _, _ := create.Call(ptr(&class), 0, 1, ptr(&face), ptr(&box)); int32(r) < 0 {
			err = syscall.Errno(r)
			return
		}
		defer com(box, 2)
		var how uint32
		com(box, 10, ptr(&how))
		com(box, 9, uintptr(how|0x20|0x40)) // folders only, and only real ones on this PC
		com(box, 17, ptr(text("Choose a folder with music")))
		com(box, 18, ptr(text("Use this folder")))
		if r := com(box, 3, hwnd); int32(r) < 0 {
			if uint32(r) != 0x800704C7 {
				err = syscall.Errno(r)
			}
			return
		}
		if r := com(box, 20, ptr(&item)); int32(r) < 0 {
			err = syscall.Errno(r)
			return
		}
		defer com(item, 2)
		if r := com(item, 5, 0x80058000, ptr(&name)); int32(r) < 0 {
			err = syscall.Errno(r)
			return
		}
		dir = windows.UTF16PtrToString(*(**uint16)(unsafe.Pointer(&name)))
		windows.CoTaskMemFree(*(*unsafe.Pointer)(unsafe.Pointer(&name)))
	}()
	<-done
	return
}

var create = windows.NewLazySystemDLL("ole32.dll").NewProc("CoCreateInstance")

// com calls one method of a Windows object: the object starts with the address of its list of methods
func com(o uintptr, n int, a ...uintptr) uintptr {
	list := *(**[32]uintptr)(*(*unsafe.Pointer)(unsafe.Pointer(&o)))
	r, _, _ := syscall.SyscallN(list[n], append([]uintptr{o}, a...)...)
	return r
}

func musicHome() string {
	p, err := windows.KnownFolderPath(windows.FOLDERID_Music, 0)
	if err != nil {
		return ""
	}
	return p + `\Listening Room`
}
