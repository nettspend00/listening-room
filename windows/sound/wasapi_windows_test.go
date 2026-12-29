package sound

import (
	"math"
	"os"
	"testing"
	"time"
)

// Runs the real Windows calls. On a machine without sound it can only check that they fail politely.
func TestWindowsCalls(t *testing.T) {
	e := NewEngine(func() uint32 { return uint32(os.Getpid()) })
	e.Set(base())
	e.Start()
	time.Sleep(7 * time.Second)
	t.Logf("state %d, why %q", e.Levels().State, e.Why())
	e.Go(.02)
	time.Sleep(time.Second)
	e.Stop()
	if e.Levels().State != Off {
		t.Error("should be off")
	}
	if ChildOf(uint32(os.Getppid()), "nothing.exe") != 0 {
		t.Error("found a program that isn't there")
	}
}

// With a sound card: play a note for real, listen to the whole card (older Windows can't pick one program), and put it in the room.
func TestWithSoundCard(t *testing.T) {
	defer thread()()
	d, name, phones, err := device()
	if err != nil {
		t.Skip("no sound card: ", err)
	}
	d.release()
	t.Logf("card %q, headphones %v", name, phones)
	old := source
	source, ways = "{2EEF81BE-33FA-4800-9670-1CD474972C3F}", []uintptr{useEvent | convert} // the default input, which here is the card's own monitor
	defer func() { source = old }()
	stop := make(chan struct{})
	note := NewEngine(nil) // plays a steady note, standing in for the music
	s := base()
	s.Flat, s.Volume = true, 1
	note.Set(s)
	note.room, note.gain, note.guard, note.fade, note.fadeTo, note.level.State = NewRoom(s), 1, 1, 1, 1, On
	n := 0
	go func() {
		for {
			select {
			case <-stop:
				return
			case <-time.After(5 * time.Millisecond):
			}
			for float64(note.wrote.Load())-note.read < 4000 {
				v := float32(.3 * math.Sin(2*math.Pi*300*float64(n)/Rate))
				note.hear(v, v)
				n++
			}
		}
	}()
	go func() { t.Log("note: ", note.output(stop)) }()
	time.Sleep(time.Second)
	e := NewEngine(func() uint32 { return uint32(os.Getpid()) })
	e.Set(base())
	e.Start()
	time.Sleep(3 * time.Second)
	t.Logf("state %d, why %q, heard %d samples, loudness %.3f", e.Levels().State, e.Why(), e.wrote.Load(), e.before)
	if e.Levels().State != Ready || e.wrote.Load() < Rate || e.before < .1 {
		t.Error("did not hear the note")
	}
	began := e.wrote.Load()
	time.Sleep(4 * time.Second)
	t.Logf("%.0f samples a second", float64(e.wrote.Load()-began)/4)
	e.Stop()
	close(stop)
	time.Sleep(200 * time.Millisecond)
}
