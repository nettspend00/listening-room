package sound

import (
	"math"
	"math/rand"
	"testing"
	"time"
)

func base() Scene {
	s := Scene{Lo: V3{-2.6, 0, 0}, Hi: V3{2.6, 2.5, 4.2}, Ear: V3{0, 1.6, 2.6}, Model: Model{Low: 45, High: 19000, Beam: .4}, Deck: Deck{High: 20000, Width: 1}, Volume: .3, Phones: true}
	for i := range s.Absorb {
		s.Absorb[i] = [3]float64{.12, .08, .08}
	}
	s.Soft = [3]float64{3, 5, 6}
	s.Spk = [2]Place{{V3{-.85, .85, .4}, .3}, {V3{.85, .85, .4}, -.3}}
	return s
}
func power(x []float32, ear int) float64 {
	s := 0.0
	for i := ear; i < len(x); i += 2 {
		s += float64(x[i]) * float64(x[i])
	}
	return 10 * math.Log10(s/float64(len(x)/2)+1e-20)
}
func noise(n int, l, r float32) []float32 {
	x, g := make([]float32, n*2), rand.New(rand.NewSource(1))
	for i := 0; i < n; i++ {
		v := float32(g.NormFloat64()) * .1
		x[i*2], x[i*2+1] = v*l, v*r
	}
	return x
}
func tone(hz float64, n int, a float32) []float32 {
	x := make([]float32, n*2)
	for i := 0; i < n; i++ {
		v := a * float32(math.Sin(2*math.Pi*hz*float64(i)/Rate))
		x[i*2], x[i*2+1] = v, v
	}
	return x
}
func through(s Scene, x []float32) []float32 { NewRoom(s).Run(x); return x[len(x)/3&^1:] }

func TestDirection(t *testing.T) {
	for _, phones := range []bool{true, false} {
		s := base()
		s.Phones = phones
		x := through(s, noise(Rate, 0, 1))
		if d := power(x, 1) - power(x, 0); d < 1.5 {
			t.Errorf("phones %v: right speaker is only %.1f dB louder on the right", phones, d)
		}
		s.Yaw = math.Pi
		x = through(s, noise(Rate, 0, 1))
		if d := power(x, 0) - power(x, 1); d < 1.5 {
			t.Errorf("phones %v: turned round, it should be on the left: %.1f dB", phones, d)
		}
		s.Yaw = -math.Pi / 2 // facing right, so both speakers are on the left hand
		x = through(s, noise(Rate, 1, 1))
		if d := power(x, 0) - power(x, 1); d < 1.5 {
			t.Errorf("phones %v: facing the right wall, the front wall is on your left: %.1f dB", phones, d)
		}
	}
}
func TestDistance(t *testing.T) {
	s := base()
	s.Ear = V3{-.85, 1, 1}
	near := power(through(s, noise(Rate, 1, 0)), 0)
	s.Ear = V3{1.8, 1.6, 3.9}
	if d := near - power(through(s, noise(Rate, 1, 0)), 0); d < 5 || d > 22 {
		t.Errorf("walking away should make it 5 to 22 dB quieter, got %.1f", d)
	}
}
func TestSeatLoudness(t *testing.T) {
	s := base()
	s.Volume = .5
	x := noise(Rate, 1, 1)
	in := power(x, 0)
	d := power(through(s, x), 0) - 20*math.Log10(.5) - in
	t.Logf("a normal seat is %.1f dB away from the plain song", d)
	if math.Abs(d) > 5 {
		t.Errorf("a normal seat should be about as loud as the plain song, got %.1f dB", d)
	}
}
func decay(s Scene) float64 { // clap, and time how long it takes to fade
	x := make([]float32, Rate*6)
	g := rand.New(rand.NewSource(2))
	for i := 0; i < 400; i++ {
		x[i] = float32(g.NormFloat64())
	}
	NewRoom(s).Run(x)
	e := make([]float64, len(x)/2+1)
	for i := len(x)/2 - 1; i >= 0; i-- {
		e[i] = e[i+1] + float64(x[i*2])*float64(x[i*2])
	}
	at := func(db float64) int {
		for i := range e {
			if 10*math.Log10(e[i]/e[0]+1e-30) < db {
				return i
			}
		}
		return len(e)
	}
	return float64(at(-30)-at(-10)) / Rate * 3
}
func TestEcho(t *testing.T) {
	soft := base()
	bare := base()
	bare.Soft = [3]float64{}
	for i := range bare.Absorb {
		bare.Absorb[i] = [3]float64{.05, .04, .05}
	}
	a, b := decay(soft), decay(bare)
	want, wantBare := NewRoom(soft).RT[1], NewRoom(bare).RT[1]
	t.Logf("furnished %.2f s (sum says %.2f), bare %.2f s (sum says %.2f)", a, want, b, wantBare)
	if a > .7 || b < 1.1 || b < 2*a {
		t.Errorf("a bare room should ring far longer: %.2f against %.2f", b, a)
	}
	if math.Abs(a/want-1) > .35 || math.Abs(b/wantBare-1) > .35 {
		t.Errorf("echo times are off: %.2f/%.2f and %.2f/%.2f", a, want, b, wantBare)
	}
}
func TestCornerBass(t *testing.T) {
	mid, corner := base(), base()
	mid.Spk = [2]Place{{V3{-.8, .9, 1.3}, .3}, {V3{.8, .9, 1.3}, -.3}}
	corner.Spk = [2]Place{{V3{-2.4, .5, .2}, .6}, {V3{2.4, .5, .2}, -.6}}
	most := func(s Scene) (m float64) {
		c := Measure(s)
		for i, hz := range c.Hz {
			if hz < 110 {
				m = math.Max(m, c.DB[i])
			}
		}
		return
	}
	a, b := most(mid), most(corner)
	t.Logf("strongest bass: %.1f dB in the open, %.1f dB in the corners", a, b)
	if b < a+3 || b > 24 {
		t.Errorf("corners should boom: %.1f against %.1f", b, a)
	}
}
func TestTuning(t *testing.T) {
	s := base()
	at := func(s Scene, want float64) float64 {
		c := Measure(s)
		for i, hz := range c.Hz {
			if hz >= want {
				return c.DB[i]
			}
		}
		return 0
	}
	flat := at(s, 60)
	s.EQ[0] = 8
	if d := at(s, 60) - flat; d < 5 {
		t.Errorf("bass knob up 8 only gave %.1f", d)
	}
	s.EQ, s.Model.High = [3]float64{}, 7000
	if a, b := at(base(), 14000), at(s, 14000); b > a-6 {
		t.Errorf("a cheap speaker should lose treble: %.1f against %.1f", b, a)
	}
}
func TestSafe(t *testing.T) { // full blast, wild numbers, constant jumping about: never too loud, never broken
	g := rand.New(rand.NewSource(3))
	r := NewRoom(base())
	for k := 0; k < 300; k++ {
		s := base()
		f := func(a, b float64) float64 { return a + g.Float64()*(b-a) }
		s.Ear, s.Yaw, s.Volume, s.Phones, s.Flat = V3{f(-9, 9), f(-1, 4), f(-1, 9)}, f(-9, 9), f(0, 1), k%2 == 0, k%7 == 0
		s.EQ, s.Model.Beam, s.Model.Bumps = [3]float64{f(-30, 30), f(-30, 30), f(-30, 30)}, f(0, 1), []Bump{{f(10, 30000), f(0, 20), f(-40, 40)}}
		s.Deck = Deck{High: f(0, 40000), Width: f(0, 1), Wow: f(0, .5)}
		s.Spk[0].At, s.Spk[0].Yaw = V3{f(-9, 9), f(-9, 9), f(-9, 9)}, f(-9, 9)
		r.Set(s)
		x := noise(480, 9, 9)
		r.Run(x)
		for _, v := range x {
			if v != v || v > .981 || v < -.981 {
				t.Fatalf("step %d gave %v", k, v)
			}
		}
	}
}
func TestNoClicks(t *testing.T) { // hold a pure note and walk, turn and drag a speaker: any click would show up as a jump
	r := NewRoom(base())
	r.Run(tone(220, Rate, .2))
	last, bend, worst := 0.0, 0.0, 0.0
	x := tone(220, Rate*3, .2)
	for k := 0; k < 300; k++ {
		s := base()
		a := float64(k) / 300
		s.Ear, s.Yaw, s.Spk[0].At[0] = V3{-1.5 + 3*a, 1.6, 3 - 2*a}, 4*a, -.85-a
		if k > 150 {
			s.Phones = false
		}
		r.Set(s)
		p := x[k*960 : k*960+960]
		r.Run(p)
		for i := 0; i < len(p); i += 2 {
			d := float64(p[i]) - last
			if k > 0 || i > 8 {
				worst = math.Max(worst, math.Abs(d-bend))
			}
			bend, last = d, float64(p[i])
		}
	}
	t.Logf("biggest jump %.5f", worst)
	if worst > .004 {
		t.Errorf("clicks while moving: %.4f", worst)
	}
}
func TestSpeed(t *testing.T) {
	r, x := NewRoom(base()), noise(Rate*4, 1, 1)
	at := time.Now()
	r.Run(x)
	used := time.Since(at).Seconds() / 4 * 100
	t.Logf("uses %.1f%% of one processor core", used)
	if used > 30 {
		t.Errorf("too slow: %.0f%%", used)
	}
}
