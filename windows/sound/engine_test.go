package sound

import (
	"math"
	"testing"
)

// drive plays a note through the engine the way Windows would: uneven little packets in, uneven little packets out.
func drive(e *Engine, secs float64, vol float64, phase *int) (loud, peak float64) {
	n := 0
	for t := 0; t < int(secs*Rate); t += 480 {
		for i := 0; i < 480; i++ {
			v := float32(.4 * vol * math.Sin(2*math.Pi*500*float64(*phase)/Rate))
			e.hear(v, v)
			*phase++
		}
		if t/480%3 == 1 {
			continue
		}
		size := 480 + 480*((t/480)%3/2) // sometimes twice as much at once
		x := make([]float32, size*2)
		e.play(x)
		for _, v := range x {
			loud, peak, n = loud+float64(v*v), math.Max(peak, math.Abs(float64(v))), n+1
		}
	}
	return math.Sqrt(loud / float64(n)), peak
}
func started() *Engine {
	e := NewEngine(nil)
	s := base()
	s.Volume, s.Flat = 1, true
	e.Set(s)
	e.room, e.gain, e.guard, e.level.State = NewRoom(s), 1, 1, Ready
	return e
}
func TestHandover(t *testing.T) {
	e, at := started(), 0
	if v, _ := drive(e, 1, 1, &at); v > 1e-6 {
		t.Errorf("it should stay silent until the original is turned down, got %v", v)
	}
	e.Go(.02)
	drive(e, 1, .02, &at)
	v, _ := drive(e, 1, .02, &at)
	if want := .4 / math.Sqrt2; math.Abs(v/want-1) > .05 {
		t.Errorf("the song should come back at its own loudness: %.3f, wanted %.3f", v, want)
	}
	if l := e.Levels(); l.Mid < .2 {
		t.Errorf("meters should move: %+v", l)
	}
}
func TestCurvedVolume(t *testing.T) { // Spotify's volume might not be a straight line: .02 could really mean .02 cubed
	e, at := started(), 0
	drive(e, 1, 1, &at)
	e.Go(.02)
	drive(e, 2.2, .02*.02*.02, &at)
	if v, _ := drive(e, 1, .02*.02*.02, &at); v < .15 || v > .5 {
		// limited to 20000 times, which is close enough here
		t.Errorf("it should notice and make up for it, got %.4f", v)
	}
}
func TestNeverBlasts(t *testing.T) { // the original ignores being turned down
	e, at := started(), 0
	drive(e, 1, 1, &at)
	e.Go(.02)
	_, p := drive(e, 1, 1, &at)
	if p > 1 {
		t.Errorf("peak %v", p)
	}
	drive(e, 3, 1, &at)
	if e.Levels().State != Failed {
		t.Error("it should give up, so the page can go back to the normal sound")
	}
	if v, _ := drive(e, 1, 1, &at); v > .01 {
		t.Errorf("and go quiet, got %v", v)
	}
}
