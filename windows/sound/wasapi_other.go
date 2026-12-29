//go:build !windows

package sound

import (
	"errors"
	"math"
	"os"
	"time"
)

// Away from Windows there is no sound to catch. With PRETEND_SOUND set it makes up a beat, so the page can be tested.
func (e *Engine) run(stop chan struct{}) error {
	if os.Getenv("PRETEND_SOUND") == "" {
		return errors.New("room sound needs Windows")
	}
	time.Sleep(300 * time.Millisecond)
	e.state(Ready)
	n, x := 0, make([]float32, 960)
	for t := time.NewTicker(10 * time.Millisecond); ; {
		select {
		case <-stop:
			t.Stop()
			return nil
		case <-t.C:
		}
		v := 1.0
		if e.Levels().State == On {
			v = 1 / e.want
		}
		for i := 0; i < 480; i++ {
			beat := math.Exp(-float64(n%24000) / 4000)
			s := float32(.5 * v * beat * math.Sin(2*math.Pi*70*float64(n)/Rate))
			e.hear(s, s)
			n++
		}
		e.play(x)
	}
}

func ChildOf(pid uint32, name string) uint32 { return 0 }
