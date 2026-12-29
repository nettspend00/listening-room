package sound

import (
	"fmt"
	"log"
	"runtime"
	"strings"
	"syscall"
	"time"
	"unsafe"

	"golang.org/x/sys/windows"
)

// The Windows side: hear one program's sound (the same documented way screen recorders do), and play the result.

type object struct{ table *[16]uintptr } // any Windows (COM) object

func (o *object) call(n int, a ...uintptr) error {
	if r, _, _ := syscall.SyscallN(o.table[n], append([]uintptr{uintptr(unsafe.Pointer(o))}, a...)...); int32(r) < 0 {
		return code(r)
	}
	return nil
}
func (o *object) release() {
	if o != nil {
		syscall.SyscallN(o.table[2], uintptr(unsafe.Pointer(o)))
	}
}

type code uint32

func (c code) Error() string { return fmt.Sprintf("Windows said %#08x", uint32(c)) }

// at gives Windows an address, pinned down first: see ptr in main_windows.go.
func at[T any](p *T) uintptr {
	if never {
		pinned = unsafe.Pointer(p)
	}
	return uintptr(unsafe.Pointer(p))
}

var (
	never  bool
	pinned unsafe.Pointer
)

func id(s string) *windows.GUID {
	g, err := windows.GUIDFromString("{" + s + "}")
	if err != nil {
		panic(err)
	}
	return &g
}

var (
	idEnumerator = id("BCDE0395-E52F-467C-8E3D-C4579291692E")
	iidEnum      = id("A95664D2-9614-4F35-A746-DE8DB63617E6")
	iidClient    = id("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2")
	iidCapture   = id("C8ADBD64-E71E-48A0-A4DE-185C395CD317")
	iidRender    = id("F294ACFC-3146-4483-A7BF-ADDCA7C260E2")
	iidDone      = id("41D949AB-9862-444A-80F6-C261334DA5EB")
	iidAgile     = id("94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90")
	iidUnknown   = id("00000000-0000-0000-C000-000000000046")
	formFactor   = propertyKey{*id("1DA5D803-D492-4EDD-8C23-E0C0FFEE7F0E"), 0}

	ole32, mmdev, avrt = windows.NewLazySystemDLL("ole32.dll"), windows.NewLazySystemDLL("mmdevapi.dll"), windows.NewLazySystemDLL("avrt.dll")
)

type propertyKey struct {
	Set windows.GUID
	ID  uint32
}
type variant struct {
	Kind uint16
	_    [3]uint16
	A    uint32
	_    uint32
	P    unsafe.Pointer
}
type listenTo struct{ Kind, PID, Mode uint32 } // kind 1: a program; mode 0: it and everything it started
type format struct {
	Tag, Channels        uint16
	Rate, BytesPerSecond uint32
	Block, Bits, Extra   uint16
}

var float = format{3, 2, Rate, Rate * 8, 8, 32, 0} // 32-bit, so turning the original far down loses nothing

const (
	useEvent = 0x00040000
	loopback = 0x00020000
	convert  = 0x80000000 | 0x08000000
)

func thread() func() {
	runtime.LockOSThread()
	ole32.NewProc("CoInitializeEx").Call(0, 0)
	var n uint32
	task, _ := windows.UTF16PtrFromString("Audio")
	h, _, _ := avrt.NewProc("AvSetMmThreadCharacteristicsW").Call(at(task), at(&n))
	return func() {
		if h != 0 {
			avrt.NewProc("AvRevertMmThreadCharacteristics").Call(h)
		}
		ole32.NewProc("CoUninitialize").Call()
		runtime.UnlockOSThread()
	}
}

// Windows answers a request to listen by calling this small object back.
type waiter struct {
	table *[4]uintptr
	event windows.Handle
}

var waiterTable = [4]uintptr{
	windows.NewCallback(func(w *waiter, want *windows.GUID, out *uintptr) uintptr { // a plain number: Go must not look at what Windows had there before
		if *want == *iidDone || *want == *iidAgile || *want == *iidUnknown {
			*out = uintptr(unsafe.Pointer(w))
			return 0
		}
		*out = 0
		return 0x80004002
	}),
	windows.NewCallback(func(w *waiter) uintptr { return 2 }),
	windows.NewCallback(func(w *waiter) uintptr { return 1 }),
	windows.NewCallback(func(w *waiter, op uintptr) uintptr { windows.SetEvent(w.event); return 0 }),
}
var source = `VAD\Process_Loopback`                                      // Windows' name for "what a program is playing"
var ways = []uintptr{loopback | useEvent | convert, loopback | useEvent} // older builds may refuse the first
var keep []any                                                           // things Windows may still be looking at

func listen(pid uint32, flags uintptr) (client *object, event windows.Handle, err error) {
	if err := mmdev.NewProc("ActivateAudioInterfaceAsync").Find(); err != nil {
		return nil, 0, err
	}
	ev, err := windows.CreateEvent(nil, 0, 0, nil)
	if err != nil {
		return nil, 0, err
	}
	w := &waiter{&waiterTable, ev}
	p := &listenTo{1, pid, 0}
	v := &variant{Kind: 65, A: uint32(unsafe.Sizeof(*p)), P: unsafe.Pointer(p)}
	keep = append(keep, w, p, v)
	path, _ := windows.UTF16PtrFromString(source)
	var op *object
	if r, _, _ := mmdev.NewProc("ActivateAudioInterfaceAsync").Call(at(path), at(iidClient), at(v), at(w), at(&op)); int32(r) < 0 {
		return nil, 0, code(r)
	}
	defer op.release()
	if r, _ := windows.WaitForSingleObject(ev, 6000); r != 0 {
		return nil, 0, fmt.Errorf("Windows did not answer")
	}
	var result uint32
	if err := op.call(3, at(&result), at(&client)); err != nil {
		return nil, 0, err
	}
	if int32(result) < 0 {
		return nil, 0, code(result)
	}
	if err := client.call(3, 0, flags, 200000, 0, at(&float), 0); err != nil {
		client.release()
		return nil, 0, fmt.Errorf("listening format: %w", err)
	}
	if err := client.call(13, uintptr(ev)); err != nil {
		client.release()
		return nil, 0, err
	}
	return client, ev, nil
}

func (e *Engine) capture(stop chan struct{}, ready chan<- error) {
	defer thread()()
	defer e.caught()
	pid := uint32(0)
	for k := 0; k < 40 && pid == 0; k++ {
		select {
		case <-stop: // closing: nobody is waiting for an answer any more
			return
		default:
		}
		if pid = e.target(); pid == 0 {
			time.Sleep(100 * time.Millisecond)
		}
	}
	if pid == 0 {
		ready <- fmt.Errorf("could not find the window's sound")
		return
	}
	var client *object
	var ev windows.Handle
	var err error
	for _, f := range ways {
		if client, ev, err = listen(pid, f); err == nil {
			break
		}
		log.Printf("room sound: listening with %#x: %v", f, err)
	}
	if err != nil {
		ready <- err
		return
	}
	defer client.release()
	var box *object
	if err = client.call(14, at(iidCapture), at(&box)); err == nil {
		err = client.call(10)
	}
	if ready <- err; err != nil {
		return
	}
	defer box.release()
	defer client.call(11)
	heard := false
	for {
		select {
		case <-stop:
			return
		default:
		}
		if r, _ := windows.WaitForSingleObject(ev, 200); r == windows.WAIT_FAILED {
			time.Sleep(20 * time.Millisecond)
		}
		for packets := 0; packets < 64; packets++ { // then look whether it is time to stop, whatever Windows says
			var n, flags uint32
			var data *[1 << 20][2]float32
			if box.call(5, at(&n)) != nil || n == 0 {
				break
			}
			if box.call(3, at(&data), at(&n), at(&flags), 0, 0) != nil {
				break
			}
			for i := uint32(0); i < n; i++ {
				if flags&2 != 0 || data == nil {
					e.hear(0, 0)
				} else {
					if !heard && data[i][0] != 0 {
						heard = true
						log.Println("room sound: hears the music")
					}
					e.hear(data[i][0], data[i][1])
				}
			}
			box.call(4, uintptr(n))
		}
	}
}

func (e *Engine) run(stop chan struct{}) (err error) {
	defer thread()()
	defer e.caught()
	v := windows.RtlGetVersion()
	log.Printf("room sound: Windows %d.%d build %d", v.MajorVersion, v.MinorVersion, v.BuildNumber)
	ready, quit := make(chan error, 1), make(chan struct{})
	e.done.Add(1)
	go func() { defer e.done.Done(); e.capture(quit, ready) }()
	defer close(quit)
	select {
	case err := <-ready:
		if err != nil {
			return err
		}
	case <-stop:
		return nil
	case <-time.After(20 * time.Second):
		return fmt.Errorf("Windows never answered")
	}
	misses := 0
	for {
		began := time.Now()
		err := e.output(stop)
		if err == nil {
			return nil
		}
		log.Println("room sound: playing:", err)
		if time.Since(began) > 10*time.Second {
			misses = 0
		}
		if misses++; misses > 12 {
			return err
		}
		select {
		case <-stop:
			return nil
		case <-time.After(250 * time.Millisecond):
		}
	}
}

func device() (dev *object, name string, phones bool, err error) {
	var list *object
	if r, _, _ := ole32.NewProc("CoCreateInstance").Call(at(idEnumerator), 0, 23, at(iidEnum), at(&list)); int32(r) < 0 {
		return nil, "", false, code(r)
	}
	defer list.release()
	if err = list.call(4, 0, 1, at(&dev)); err != nil {
		return
	}
	var s *uint16
	if dev.call(5, at(&s)) == nil && s != nil {
		name = windows.UTF16PtrToString(s)
		windows.CoTaskMemFree(unsafe.Pointer(s))
	}
	var store *object
	if dev.call(4, 0, at(&store)) == nil {
		var v variant
		if store.call(5, at(&formFactor), at(&v)) == nil && v.Kind == 19 {
			phones = v.A == 3 || v.A == 5
		}
		store.release()
	}
	return
}

// output plays to whatever Windows is using right now. An error means: try again, perhaps on another device.
func (e *Engine) output(stop chan struct{}) error {
	dev, name, phones, err := device()
	if err != nil {
		return err
	}
	defer dev.release()
	var client, box *object
	if err := dev.call(3, at(iidClient), 23, 0, at(&client)); err != nil {
		return err
	}
	defer client.release()
	if err := client.call(3, 0, useEvent|convert, 300000, 0, at(&float), 0); err != nil {
		return err
	}
	ev, err := windows.CreateEvent(nil, 0, 0, nil)
	if err != nil {
		return err
	}
	defer windows.CloseHandle(ev)
	var size uint32
	if err := client.call(13, uintptr(ev)); err != nil {
		return err
	}
	if err := client.call(4, at(&size)); err != nil {
		return err
	}
	if err := client.call(14, at(iidRender), at(&box)); err != nil {
		return err
	}
	defer box.release()
	if err := client.call(10); err != nil {
		return err
	}
	defer client.call(11)
	log.Printf("room sound: playing, headphones %v, buffer %d", phones, size)
	e.mu.Lock()
	e.level.Phones = phones
	if e.level.State == Starting {
		e.level.State = Ready
	}
	e.mu.Unlock()
	look := time.Now()
	for {
		select {
		case <-stop:
			return nil
		default:
		}
		if r, _ := windows.WaitForSingleObject(ev, 1000); r != 0 {
			return fmt.Errorf("the speakers stopped asking for sound")
		}
		var queued uint32
		if err := client.call(6, at(&queued)); err != nil {
			return err
		}
		if n := size - queued; n > 0 {
			var data *float32
			if err := box.call(3, uintptr(n), at(&data)); err != nil {
				return err
			}
			if data == nil { // Windows gave us nowhere to write: open the sound card again
				return fmt.Errorf("no room to write")
			}
			e.play(unsafe.Slice(data, n*2))
			if err := box.call(4, uintptr(n), 0); err != nil {
				return err
			}
		}
		if time.Since(look) > time.Second { // headphones plugged in or out
			look = time.Now()
			if d, now, _, err := device(); err == nil {
				d.release()
				if now != name {
					return fmt.Errorf("moved to another device")
				}
			}
		}
	}
}

// ChildOf finds a program that another one started.
func ChildOf(pid uint32, name string) uint32 {
	h, err := windows.CreateToolhelp32Snapshot(windows.TH32CS_SNAPPROCESS, 0)
	if err != nil {
		return 0
	}
	defer windows.CloseHandle(h)
	p := windows.ProcessEntry32{}
	p.Size = uint32(unsafe.Sizeof(p))
	for err = windows.Process32First(h, &p); err == nil; err = windows.Process32Next(h, &p) {
		if p.ParentProcessID == pid && strings.EqualFold(windows.UTF16ToString(p.ExeFile[:]), name) {
			return p.ProcessID
		}
	}
	return 0
}
