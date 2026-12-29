// Package sound turns flat stereo into two speakers standing in a real room: reflections off six walls, echo that
// depends on what is in the room, bass that builds up in corners, and a head with two ears that can walk and turn.
// Nothing is stored: sound goes in, and comes out about a twentieth of a second later.
package sound

import "math"

const (
	Rate  = 48000
	speed = 343.0 // metres per second
	lines = 8
	ringN = 1 << 14
	// Real rooms bury the direction of a sound under far more echo than this; your ears undo it in life, less so over headphones.
	bounce, tail, boom = .62, .42, .6

	images = 25 // the speaker itself plus every first and second bounce
)

type V3 [3]float64

// Scene is everything the page tells the engine. Axes match the room: x right, y up, z out of the front wall.
type Scene struct {
	Lo, Hi V3            // opposite corners of the room, metres
	Absorb [6][3]float64 // how much each surface soaks up (left, right, floor, ceiling, front, back) in bass, middle, treble; 0 to 1
	Soft   [3]float64    // the same for furniture, in square metres of perfect absorber
	Ear    V3
	Yaw    float64 // 0 looks at the front wall, positive turns left
	Spk    [2]Place
	Model  Model
	Deck   Deck
	EQ     [3]float64 // bass, middle, treble in dB
	Volume float64
	Phones bool // headphones get the full head model; loudspeakers a simpler left/right picture
	Flat   bool // for comparing: the plain sound, no room
}
type Place struct {
	At  V3
	Yaw float64 // 0 faces out of the front wall
}
type Bump struct{ Hz, Q, DB float64 }
type Model struct {
	Low, High float64 // where it stops reaching, Hz
	Beam      float64 // 0 sprays everywhere, 1 is a narrow horn
	Bumps     []Bump  // its own colour
}
type Deck struct {
	High  float64 // treble limit of the needle, Hz
	Width float64 // stereo separation, 0 to 1
	Wow   float64 // wobble in pitch, per cent
}

type biquad struct{ b0, b1, b2, a1, a2, x1, x2, y1, y2 float64 }

func (q *biquad) run(x float64) float64 {
	y := q.b0*x + q.b1*q.x1 + q.b2*q.x2 - q.a1*q.y1 - q.a2*q.y2
	q.x2, q.x1, q.y2, q.y1 = q.x1, x, q.y1, y
	return y
}
func (q *biquad) set(b0, b1, b2, a0, a1, a2 float64) {
	q.b0, q.b1, q.b2, q.a1, q.a2 = b0/a0, b1/a0, b2/a0, a1/a0, a2/a0
}
func angle(hz, qq float64) (c, a float64) {
	w := 2 * math.Pi * math.Min(hz, Rate*.49) / Rate
	return math.Cos(w), math.Sin(w) / (2 * qq)
}
func (q *biquad) highpass(hz, qq float64) {
	c, a := angle(hz, qq)
	q.set((1+c)/2, -1-c, (1+c)/2, 1+a, -2*c, 1-a)
}
func (q *biquad) lowpass(hz, qq float64) {
	c, a := angle(hz, qq)
	q.set((1-c)/2, 1-c, (1-c)/2, 1+a, -2*c, 1-a)
}
func (q *biquad) band(hz, qq float64) { c, a := angle(hz, qq); q.set(a, 0, -a, 1+a, -2*c, 1-a) }
func (q *biquad) bell(hz, qq, db float64) {
	c, a := angle(hz, qq)
	A := math.Pow(10, db/40)
	q.set(1+a*A, -2*c, 1-a*A, 1+a/A, -2*c, 1-a/A)
}
func (q *biquad) shelf(hz, db float64, high bool) {
	c, a := angle(hz, .7071)
	A, s := math.Pow(10, db/40), 1.0
	if high {
		s = -1
	}
	r := 2 * math.Sqrt(A) * a
	q.set(A*((A+1)-s*(A-1)*c+r), s*2*A*((A-1)-s*(A+1)*c), A*((A+1)-s*(A-1)*c-r), (A+1)+s*(A-1)*c+r, -s*2*((A-1)+s*(A+1)*c), (A+1)+s*(A-1)*c-r)
}

type tap struct{ gain, to, late, lateTo, air, airTo, low float64 } // one path to one ear: loudness, delay, how much treble survives
type mode struct {
	f        biquad
	axis, n  int
	peak     float64
	gain, to float64
}
type speaker struct {
	hp, lp biquad
	bumps  [4]biquad
	nb     int
	eq     [3]biquad
	ring   [ringN]float64
	taps   [images][2]tap
	modes  []mode
}
type line struct {
	buf          []float64
	i            int
	l1, l2       float64
	low, mid, hi float64
}

type Room struct {
	S       Scene
	spk     [2]speaker
	fdn     [lines]line
	send    biquad
	pre     [4096]float64
	pos     int
	wet, to float64
	vol     float64
	volTo   float64
	wow     [2][4096]float64
	phase   float64
	needle  [2]biquad
	limit   float64
	started bool
	RT      [3]float64 // echo time in bass, middle, treble, seconds
	flat    float64
}

var lengths = [lines]int{1087, 1283, 1481, 1693, 1901, 2129, 2377, 2647}

func NewRoom(s Scene) *Room {
	r := &Room{limit: 1}
	for i := range r.fdn {
		r.fdn[i].buf = make([]float64, lengths[i])
	}
	r.send.highpass(110, .7071)
	r.Set(s)
	return r
}

func clamp(x, a, b float64) float64 { return math.Max(a, math.Min(b, x)) }

// echo works out how long the room rings (Eyring) and how strong the echo is next to a speaker one metre away.
func (r *Room) echo() float64 {
	s := &r.S
	d := V3{s.Hi[0] - s.Lo[0], s.Hi[1] - s.Lo[1], s.Hi[2] - s.Lo[2]}
	vol, area := d[0]*d[1]*d[2], [3]float64{d[1] * d[2], d[0] * d[2], d[0] * d[1]}
	total := 2 * (area[0] + area[1] + area[2])
	var sabins [3]float64
	for b := 0; b < 3; b++ {
		a := s.Soft[b]
		for w := 0; w < 6; w++ {
			a += area[w/2] * s.Absorb[w][b]
		}
		mean := clamp(a/total, .01, .9)
		sabins[b] = -total * math.Log(1-mean)
		air := [3]float64{0, .002, .012}[b] * 4 * vol
		r.RT[b] = clamp(.161*vol/(sabins[b]+air), .08, 4)
	}
	return 16 * math.Pi / sabins[1] / 1.6 // 1.6: a speaker aims some of its sound at you
}

// Set moves everything to a new scene. Sound glides there over a few hundredths of a second, so nothing clicks.
func (r *Room) Set(s Scene) {
	for a := 0; a < 3; a++ {
		if s.Hi[a]-s.Lo[a] < 1 {
			s.Hi[a] = s.Lo[a] + 1
		}
		s.Ear[a] = clamp(s.Ear[a], s.Lo[a]+.05, s.Hi[a]-.05)
		for k := range s.Spk {
			s.Spk[k].At[a] = clamp(s.Spk[k].At[a], s.Lo[a]+.05, s.Hi[a]-.05)
		}
	}
	old := r.S
	r.S = s
	strength := r.echo()
	r.volTo = clamp(s.Volume, 0, 1)
	voice := !r.started || !same(old.Model, s.Model) || old.EQ != s.EQ
	if !r.started || old.Deck != s.Deck {
		for c := range r.needle {
			r.needle[c].lowpass(clamp(s.Deck.High, 2000, 22000), .65)
		}
	}
	for k := range r.spk {
		p := &r.spk[k]
		if voice {
			p.hp.highpass(clamp(s.Model.Low, 18, 400), .75)
			p.lp.lowpass(clamp(s.Model.High, 3000, 22500), .7)
			p.nb = min(len(s.Model.Bumps), len(p.bumps))
			for i := 0; i < p.nb; i++ {
				b := s.Model.Bumps[i]
				p.bumps[i].bell(clamp(b.Hz, 20, 20000), clamp(b.Q, .2, 12), clamp(b.DB, -15, 15))
			}
			p.eq[0].shelf(140, clamp(s.EQ[0], -12, 12), false)
			p.eq[1].bell(1100, .55, clamp(s.EQ[1], -12, 12))
			p.eq[2].shelf(5200, clamp(s.EQ[2], -12, 12), true)
		}
		r.paths(k)
		r.waves(k)
	}
	size := 0.0
	for i := range r.fdn {
		l := &r.fdn[i]
		t := float64(len(l.buf)) / Rate
		l.low, l.mid, l.hi = math.Pow(10, -3*t/r.RT[0]), math.Pow(10, -3*t/r.RT[1]), math.Pow(10, -3*t/r.RT[2])
		size += 1 / (1 - l.mid*l.mid) / lines
	}
	r.to = math.Sqrt(strength*math.Pow(10, -6*.025/r.RT[1])/size) * math.Sqrt2 * tail // the part the early bounces have not already covered
	if !r.started {
		r.started, r.vol, r.wet = true, r.volTo, r.to
		for k := range r.spk {
			for i := range r.spk[k].taps {
				for e := range r.spk[k].taps[i] {
					t := &r.spk[k].taps[i][e]
					t.gain, t.late, t.air = t.to, t.lateTo, t.airTo
				}
			}
			for i := range r.spk[k].modes {
				r.spk[k].modes[i].gain = r.spk[k].modes[i].to
			}
		}
	}
}

func same(a, b Model) bool {
	if a.Low != b.Low || a.High != b.High || a.Beam != b.Beam || len(a.Bumps) != len(b.Bumps) {
		return false
	}
	for i := range a.Bumps {
		if a.Bumps[i] != b.Bumps[i] {
			return false
		}
	}
	return true
}

var bounces = func() (L [images][3]int) { // which mirror room each bounce appears to come from
	i := 0
	for n := 0; n <= 2; n++ {
		for x := -2; x <= 2; x++ {
			for y := -2; y <= 2; y++ {
				for z := -2; z <= 2; z++ {
					if abs(x)+abs(y)+abs(z) == n {
						L[i] = [3]int{x, y, z}
						i++
					}
				}
			}
		}
	}
	return
}()

func abs(x int) int { return max(x, -x) }

func (r *Room) paths(k int) {
	s, p := &r.S, &r.spk[k]
	src := s.Spk[k]
	face := V3{math.Sin(src.Yaw), 0, math.Cos(src.Yaw)}
	for i, m := range bounces {
		var at, aim V3
		keep := [3]float64{1, 1, 1}
		for a := 0; a < 3; a++ {
			L := s.Hi[a] - s.Lo[a]
			q := src.At[a] - s.Lo[a]
			at[a], aim[a] = s.Lo[a]+float64(m[a])*L+q, face[a]
			if m[a]&1 != 0 {
				at[a], aim[a] = s.Lo[a]+float64(m[a])*L+L-q, -face[a]
			}
			lo, hi := abs(m[a])/2, abs(m[a])/2 // how often it touched each of the two walls
			if m[a]&1 != 0 {
				if m[a] < 0 {
					lo++
				} else {
					hi++
				}
			}
			for b := range keep {
				keep[b] *= math.Pow(1-clamp(s.Absorb[a*2][b], 0, .99), float64(lo)/2) * math.Pow(1-clamp(s.Absorb[a*2+1][b], 0, .99), float64(hi)/2)
			}
		}
		d := V3{at[0] - s.Ear[0], at[1] - s.Ear[1], at[2] - s.Ear[2]}
		dist := math.Sqrt(d[0]*d[0] + d[1]*d[1] + d[2]*d[2])
		far := math.Max(dist, .35)
		on := clamp(-(d[0]*aim[0]+d[1]*aim[1]+d[2]*aim[2])/math.Max(dist, .01), -1, 1) // 1: it points straight at you
		half := (1 + on) / 2
		mid := (1 - .45*s.Model.Beam) + .45*s.Model.Beam*half
		mid *= .75 + .25*half
		treble := math.Pow(math.Max(half, .02), 1+2.6*s.Model.Beam)
		// into the listener's own directions
		sn, cs := math.Sincos(s.Yaw)
		right, ahead := (d[0]*cs-d[2]*sn)/math.Max(dist, .01), (-d[0]*sn-d[2]*cs)/math.Max(dist, .01)
		g := keep[1] * mid / far
		if i > 0 {
			g *= bounce
		}
		hf := keep[2] / math.Max(keep[1], .05) * treble / mid * math.Exp(-.012*dist)
		if ahead < 0 {
			hf *= 1 + .35*ahead // ears face forwards
		}
		for e := 0; e < 2; e++ {
			t := &p.taps[i][e]
			side := right * float64(e*2-1) // 1: this ear faces it
			lat := 0.0
			var gain, shade float64
			if s.Phones {
				az := math.Asin(clamp(side, -1, 1))
				lat = -.0875 / speed * (math.Sin(az) + az) / 2 * Rate // the far ear hears it later
				gain = 1 + .22*side
				shade = (1.05 + .95*math.Cos(1.2*(math.Pi/2-az))) / .756
			} else {
				gain, shade = math.Sqrt2*math.Sin(math.Pi/4*(1+clamp(side*1.25, -1, 1))), 1
			}
			t.to, t.lateTo, t.airTo = g*gain, dist/speed*Rate+lat+40, clamp(hf*shade, .02, 2.2)
		}
	}
}

// waves sets up the room's own bass notes: the standing waves between opposite walls that make a corner boom.
func (r *Room) waves(k int) {
	s, p := &r.S, &r.spk[k]
	if p.modes == nil {
		for a := 0; a < 3; a++ {
			for n := 1; n <= 3; n++ {
				p.modes = append(p.modes, mode{axis: a, n: n})
			}
		}
	}
	vol := (s.Hi[0] - s.Lo[0]) * (s.Hi[1] - s.Lo[1]) * (s.Hi[2] - s.Lo[2])
	for i := range p.modes {
		m := &p.modes[i]
		L := s.Hi[m.axis] - s.Lo[m.axis]
		hz := speed / 2 * float64(m.n) / L
		if hz > 130 {
			m.to = 0
			continue
		}
		loss := 6.91 / math.Min(r.RT[0], .9)
		w := 2 * math.Pi * hz
		m.f.band(hz, w/(2*loss))
		m.peak = 8 * math.Pi * speed * speed / vol / (2 * loss * w)
		at := func(v V3) float64 { return math.Cos(float64(m.n) * math.Pi * (v[m.axis] - s.Lo[m.axis]) / L) }
		m.to = boom * m.peak * at(s.Spk[k].At) * at(s.Ear)
	}
}

const louder = 1.55 // so that a normal seat is about as loud as the plain song

// Run plays interleaved stereo through the room, in place.
func (r *Room) Run(x []float32) {
	n := len(x) / 2
	for at := 0; at < n; at += 128 {
		r.block(x[at*2 : min(n, at+128)*2])
	}
}

func (r *Room) block(x []float32) {
	n := len(x) / 2
	step := 1 - math.Exp(-float64(n)/Rate/.045) // everything glides towards its new value
	flatTo := 0.0
	if r.S.Flat {
		flatTo = 1
	}
	var out [128][2]float64
	var dry [128][2]float64
	wow, width := r.S.Deck.Wow/100, clamp(r.S.Deck.Width, 0, 1)
	depth := wow * Rate / (2 * math.Pi * .5556) // so the pitch moves by that many per cent, once per turn of the record
	for i := 0; i < n; i++ {
		at := (r.pos + i) & 4095
		l, q := float64(x[i*2]), float64(x[i*2+1])
		dry[i] = [2]float64{l, q}
		m := (l + q) / 2
		r.wow[0][at], r.wow[1][at] = m+(l-m)*width, m+(q-m)*width
		r.phase += .5556 / Rate
		if r.phase >= 1 {
			r.phase--
		}
		late := 0.0
		if depth > 0 {
			late = math.Min(depth, 1800) * (1 + math.Sin(2*math.Pi*r.phase))
		}
		w := int(late)
		f := late - float64(w)
		for k := range r.spk {
			p := &r.spk[k]
			v := r.wow[k][(at-w)&4095]*(1-f) + r.wow[k][(at-w-1)&4095]*f
			v = p.lp.run(p.hp.run(r.needle[k].run(v)))
			for b := 0; b < p.nb; b++ {
				v = p.bumps[b].run(v)
			}
			p.ring[(r.pos+i)&(ringN-1)] = p.eq[2].run(p.eq[1].run(p.eq[0].run(v)))
		}
	}
	inv := 1 / float64(n)
	for k := range r.spk {
		p := &r.spk[k]
		for j := range p.taps {
			for e := 0; e < 2; e++ {
				t := &p.taps[j][e]
				g, d, a := t.gain, t.late, t.air
				t.gain += (t.to - t.gain) * step
				t.late += (t.lateTo - t.late) * step
				t.air += (t.airTo - t.air) * step
				if math.Abs(t.gain) < 1e-5 && math.Abs(g) < 1e-5 {
					continue
				}
				dg, dd, da := (t.gain-g)*inv, (t.late-d)*inv, (t.air-a)*inv
				low := t.low
				for i := 0; i < n; i++ {
					w := int(d)
					f := d - float64(w)
					v := p.ring[(r.pos+i-w)&(ringN-1)]*(1-f) + p.ring[(r.pos+i-w-1)&(ringN-1)]*f
					low += (v - low) * .28 // about 2.5 kHz
					out[i][e] += (low + (v-low)*a) * g
					g, d, a = g+dg, d+dd, a+da
				}
				t.low = low
			}
		}
		for j := range p.modes {
			m := &p.modes[j]
			g := m.gain
			m.gain += (m.to - m.gain) * step
			dg := (m.gain - g) * inv
			for i := 0; i < n; i++ {
				v := m.f.run(p.ring[(r.pos+i)&(ringN-1)]) * g
				out[i][0] += v
				out[i][1] += v
				g += dg
			}
		}
	}
	wet, vol, flat := r.wet, r.vol, r.flat
	r.wet += (r.to - r.wet) * step
	r.vol += (r.volTo - r.vol) * step
	r.flat += (flatTo - r.flat) * step
	dw, dv, df := (r.wet-wet)*inv, (r.vol-vol)*inv, (r.flat-flat)*inv
	for i := 0; i < n; i++ {
		at := r.pos + i
		r.pre[at&4095] = r.send.run(r.spk[0].ring[at&(ringN-1)] + r.spk[1].ring[at&(ringN-1)])
		in := r.pre[(at-1200)&4095] * .3535534
		var o [lines]float64
		sum := 0.0
		for j := range r.fdn {
			l := &r.fdn[j]
			v := l.buf[l.i]
			l.l1 += (v - l.l1) * .0322 // splits at 250 Hz and 3.5 kHz
			l.l2 += (v - l.l2) * .368
			o[j] = l.l1*l.low + (l.l2-l.l1)*l.mid + (v-l.l2)*l.hi
			sum += o[j]
		}
		sum *= 2.0 / lines
		a, b := 0.0, 0.0
		for j := range r.fdn {
			l := &r.fdn[j]
			l.buf[l.i] = in + o[j] - sum + 1e-20
			if l.i++; l.i == len(l.buf) {
				l.i = 0
			}
			if j&1 == 0 {
				a += o[j] * float64(1-j&2)
			} else {
				b += o[j] * float64(1-(j&2))
			}
		}
		L, R := (out[i][0]+a*wet)*louder, (out[i][1]+b*wet)*louder
		L, R = (L+(dry[i][0]-L)*flat)*vol, (R+(dry[i][1]-R)*flat)*vol
		if top := math.Max(math.Abs(L), math.Abs(R)) * r.limit; top > .97 { // never louder than your PC's own full volume
			r.limit *= .97 / top
		} else {
			r.limit = math.Min(1, r.limit*1.00008)
		}
		x[i*2], x[i*2+1] = float32(L*r.limit), float32(R*r.limit)
		wet, vol, flat = wet+dw, vol+dv, flat+df
	}
	r.pos = (r.pos + n) & (1<<28 - 1)
}
