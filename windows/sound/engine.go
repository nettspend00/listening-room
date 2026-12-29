package sound

import (
	"errors"
	"fmt"
	"log"
	"math"
	"runtime/debug"
	"sync"
	"sync/atomic"
	"time"
)

// How far along the engine is.
const (
	Off      = iota
	Starting // finding the sound
	Ready    // hears the music, says nothing yet: the page may turn the original down
	On       // the room is what you hear
	Failed
)

type Levels struct {
	State           int
	Bass, Mid, High float64 // 0 to about 1, of the music itself
	Phones          bool    // Windows says headphones are plugged in
}

// Engine listens to one program's sound, puts it in the room and plays the result.
type Engine struct {
	turn   sync.Mutex // one Start or Stop at a time, whoever asks
	mu     sync.Mutex
	scene  Scene
	fresh  bool
	begin  float64 // set by Go, picked up by the player: how many times quieter the original now is
	level  Levels
	why    string
	stop   chan struct{}
	done   sync.WaitGroup
	target func() uint32 // the program to listen to

	ring  [1 << 15][2]float32 // written by the listener, read by the player
	wrote atomic.Int64
	read  float64
	full  bool

	room         *Room
	gain, want   float64 // undoes the turned-down original
	fade, fadeTo float64
	hold         int
	guard        float64
	over         int
	before       float64 // how loud the music was at normal volume, to check the turning down
	after        float64
	checking     int
	f            [2]float64
	lv           [3]float64
}

func NewEngine(target func() uint32) *Engine { return &Engine{target: target} }

func (e *Engine) Set(s Scene) { e.mu.Lock(); e.scene, e.fresh = s, true; e.mu.Unlock() }
func (e *Engine) Levels() Levels {
	e.mu.Lock()
	defer e.mu.Unlock()
	return e.level
}
func (e *Engine) Why() string { e.mu.Lock(); defer e.mu.Unlock(); return e.why }
func (e *Engine) state(n int) { e.mu.Lock(); e.level.State = n; e.mu.Unlock() }
func (e *Engine) fail(err error) {
	log.Println("room sound:", err)
	e.mu.Lock()
	e.level.State, e.why = Failed, err.Error()
	e.mu.Unlock()
}

// caught turns a mistake in the sound code into "3D sound is off" instead of taking the whole app down.
func (e *Engine) caught() {
	if x := recover(); x != nil {
		log.Printf("room sound broke: %v\n%s", x, debug.Stack())
		e.fail(fmt.Errorf("%v", x))
	}
}

// Start begins listening. It returns at once; Levels tells when it is Ready.
func (e *Engine) Start() {
	e.turn.Lock()
	defer e.turn.Unlock()
	e.mu.Lock()
	if e.stop != nil {
		e.mu.Unlock()
		return
	}
	stop := make(chan struct{})
	e.stop, e.level.State, e.why = stop, Starting, ""
	e.room, e.gain, e.want, e.fade, e.fadeTo, e.guard, e.over, e.before, e.after, e.checking, e.full = NewRoom(e.scene), 1, 1, 0, 0, 1, 0, 0, 0, 0, false
	e.read, e.begin = float64(e.wrote.Load()), 0
	e.mu.Unlock()
	e.done.Add(1)
	go func() {
		defer e.done.Done()
		if err := e.run(stop); err != nil {
			e.fail(err)
		}
	}()
}

// Stop fades out and lets go of the sound. After it returns the page can turn the original back up.
func (e *Engine) Stop() {
	e.turn.Lock()
	defer e.turn.Unlock()
	e.mu.Lock()
	stop, on := e.stop, e.level.State == On
	e.fadeTo = 0
	e.mu.Unlock()
	if stop == nil {
		return
	}
	if on {
		time.Sleep(160 * time.Millisecond)
	}
	close(stop)
	e.done.Wait()
	e.mu.Lock()
	e.stop, e.level = nil, Levels{Phones: e.level.Phones}
	e.mu.Unlock()
}

// Go is called once the page has turned the original down to `quiet`. From here on the room is what you hear.
func (e *Engine) Go(quiet float64) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if e.level.State != Ready {
		return
	}
	e.begin, e.fadeTo, e.level.State = 1/clamp(quiet, .001, 1), 1, On
}

func (e *Engine) hear(l, r float32) {
	n := e.wrote.Load()
	e.ring[n&(1<<15-1)] = [2]float32{l, r}
	e.wrote.Store(n + 1)
}

const cushion = 1680 // samples kept in hand (35 ms), enough to ride out Windows being busy

// play fills x with the next piece of room sound.
func (e *Engine) play(x []float32) {
	e.mu.Lock()
	if e.fresh {
		e.room.Set(e.scene)
		e.fresh = false
	}
	if e.begin > 0 {
		e.want, e.gain, e.hold, e.checking, e.begin = e.begin, e.begin, Rate*3/10, Rate*3/2, 0
	}
	state := e.level.State
	fadeTo := e.fadeTo
	e.mu.Unlock()
	n := len(x) / 2
	have := float64(e.wrote.Load()) - e.read
	if have > 1<<14 { // fell far behind (the PC slept): jump to now
		e.read += have - cushion
		have = cushion
	}
	if !e.full && have >= cushion {
		e.full = true
	}
	rate := 1 + clamp((have-cushion)/cushion*.002, -.004, .004) // the two clocks never quite agree; lean on it far too gently to hear
	if have < float64(n)*rate+4 {
		e.full = false
	}
	var in, top float64
	for i := 0; i < n; i++ {
		var s [2]float64
		if e.full {
			w := int64(e.read)
			f := e.read - float64(w)
			for c := range s {
				a, b, d, g := float64(e.ring[(w-1)&(1<<15-1)][c]), float64(e.ring[w&(1<<15-1)][c]), float64(e.ring[(w+1)&(1<<15-1)][c]), float64(e.ring[(w+2)&(1<<15-1)][c])
				s[c] = b + .5*f*(d-a+f*(2*a-5*b+4*d-g+f*(3*(b-d)+g-a)))
			}
			e.read += rate
		}
		peak := math.Max(math.Abs(s[0]), math.Abs(s[1]))
		in += peak * peak
		top = math.Max(top, peak*e.gain)
		if m := peak * e.gain; m*e.guard > 1.02 { // the original was not turned down as asked: never blast
			e.guard = 1.02 / m
		} else {
			e.guard = math.Min(1, e.guard*1.00002)
		}
		g := e.gain * e.guard
		x[i*2], x[i*2+1] = float32(s[0]*g), float32(s[1]*g)
	}
	in = math.Sqrt(in / float64(n))
	switch {
	case state == Ready:
		e.before = math.Max(e.before*math.Exp(-float64(n)/Rate/3), in)
	case state == On && e.hold > 0:
		if e.hold -= n; e.hold <= 0 { // what was still on its way when the original was turned down has gone by now
			e.guard = 1
		}
	case state == On && e.checking > 0:
		e.after = math.Max(e.after, in)
		if e.checking -= n; e.checking <= 0 {
			e.check()
		}
	}
	if e.guard < .4 && state == On && e.hold <= 0 {
		if e.over += n; e.over > Rate*2 {
			e.fail(errors.New("the original sound would not turn down"))
			e.mu.Lock()
			e.fadeTo = 0
			e.mu.Unlock()
		}
	} else {
		e.over = 0
	}
	e.meter(x, state)
	e.room.Run(x)
	if e.hold > 0 {
		fadeTo = 0
	}
	for i := 0; i < n; i++ {
		e.fade += clamp(fadeTo-e.fade, -1./(Rate*.12), 1./(Rate*.3))
		x[i*2] *= float32(e.fade)
		x[i*2+1] *= float32(e.fade)
	}
}

// check compares the music before and after it was turned down, in case the volume control isn't a straight line.
func (e *Engine) check() {
	if e.before < .005 || e.after < 1e-7 {
		return
	}
	is := e.before / e.after
	log.Printf("room sound: turned down %.0f times, expected %.0f", is, e.want)
	if is > e.want*2.5 {
		e.gain = math.Min(is, 200000)
		log.Println("room sound: corrected")
	}
}

func (e *Engine) meter(x []float32, state int) {
	n := len(x) / 2
	var s [3]float64
	for i := 0; i < n; i++ {
		m := float64(x[i*2]+x[i*2+1]) / 2
		e.f[0] += (m - e.f[0]) * .0156 // 120 Hz
		e.f[1] += (m - e.f[1]) * .28   // 2.5 kHz
		s[0] += e.f[0] * e.f[0]
		s[1] += (e.f[1] - e.f[0]) * (e.f[1] - e.f[0])
		s[2] += (m - e.f[1]) * (m - e.f[1])
	}
	t := float64(n) / Rate
	for i, k := range [3]float64{3.4, 3, 9} {
		v := math.Min(1, math.Sqrt(s[i]/float64(n))*k)
		if v > e.lv[i] {
			e.lv[i] += (v - e.lv[i]) * (1 - math.Exp(-t/.008))
		} else {
			e.lv[i] += (v - e.lv[i]) * (1 - math.Exp(-t/.09))
		}
	}
	e.mu.Lock()
	e.level.Bass, e.level.Mid, e.level.High = e.lv[0], e.lv[1], e.lv[2]
	e.mu.Unlock()
}
