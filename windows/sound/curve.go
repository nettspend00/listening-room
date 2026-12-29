package sound

import (
	"math"
	"math/cmplx"
)

type Curve struct {
	Hz   []float64  `json:"hz"`
	DB   []float64  `json:"db"`
	Echo [3]float64 `json:"echo"`
	Even float64    `json:"even"` // how uneven it is between 40 Hz and 12 kHz, in dB; lower is better
}

// Measure is the test microphone: it claps in the simulated room where you stand and reports what arrives.
func Measure(s Scene) Curve {
	s.Volume, s.Flat, s.Deck.Wow = .02, false, 0
	const size = 1 << 15
	r := NewRoom(s)
	x := make([]float32, size*2)
	x[0], x[1] = 1, 1
	r.Run(x)
	var ears [2][]complex128
	for e := range ears {
		ears[e] = make([]complex128, size)
		for i := range ears[e] {
			ears[e][i] = complex(float64(x[i*2+e]), 0)
		}
		fft(ears[e])
	}
	c := Curve{Echo: r.RT}
	power := func(lo, hi float64) float64 {
		a, b := int(lo*size/Rate), int(math.Ceil(hi*size/Rate))
		sum := 0.0
		for i := max(a, 1); i <= b; i++ {
			for e := range ears {
				sum += math.Pow(cmplx.Abs(ears[e][i]), 2)
			}
		}
		return sum / float64(b-max(a, 1)+1)
	}
	for hz := 31.5; hz < 17000; hz *= math.Pow(2, 1.0/4) {
		w := math.Pow(2, 1.0/6)
		c.Hz = append(c.Hz, math.Round(hz))
		c.DB = append(c.DB, 10*math.Log10(power(hz/w, hz*w)+1e-14))
	}
	mean, n := 0.0, 0.0
	for i, hz := range c.Hz {
		if hz >= 200 && hz <= 5000 {
			mean, n = mean+c.DB[i], n+1
		}
	}
	mean /= n
	sq, m := 0.0, 0.0
	for i, hz := range c.Hz {
		c.DB[i] = math.Round((c.DB[i]-mean)*10) / 10
		if hz >= 40 && hz <= 12000 {
			want := -1.1 * math.Log2(hz/1000) // people like a gentle slope: a little more bass, a little less treble
			sq, m = sq+math.Pow(c.DB[i]-clamp(want, -4, 4.5), 2), m+1
		}
	}
	c.Even = math.Round(math.Sqrt(sq/m)*10) / 10
	return c
}

func fft(a []complex128) {
	n := len(a)
	for i, j := 1, 0; i < n; i++ {
		b := n >> 1
		for ; j&b != 0; b >>= 1 {
			j ^= b
		}
		if j ^= b; i < j {
			a[i], a[j] = a[j], a[i]
		}
	}
	for l := 2; l <= n; l <<= 1 {
		w := cmplx.Rect(1, -2*math.Pi/float64(l))
		for i := 0; i < n; i += l {
			t := complex(1, 0)
			for k := i; k < i+l/2; k++ {
				u, v := a[k], a[k+l/2]*t
				a[k], a[k+l/2] = u+v, u-v
				t *= w
			}
		}
	}
}
