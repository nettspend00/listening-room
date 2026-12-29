// Fourteen invented records, only used until Spotify is connected. Names, art, music and words are all made up for this app.
const A = (id, title, artist, year, ink, style, bpm, key, tracks, words) => ({ id, title, artist, year: String(year), cover: `covers/${id}.webp`, ink, style, bpm, key, sample: true, tracks: tracks.map((t, i) => ({ title: t, artist, album: title, ms: (74 + ((i * 37 + id.length * 11) % 28)) * 1000, seed: i * 7 + id.length, words: i === 0 && words ? words : null })) });
const w = (t0, step, s) => s.trim().split('\n').map((l, i) => [t0 + i * step, l.trim()]);
export const samples = [
  A('low-tide-motel', 'Low Tide Motel', 'Marlow & the Quiet Hours', 1978, ['#e2795b', '#ffe9c9'], 'lofi', 78, 2, ['Vacancy', 'Ice Machine', 'Room Nine', 'The Pool at Night', 'Checkout'], w(6.2, 4.6, `The sign says vacancy in half its letters
    You keep the engine running for the heat
    I counted every light along the water
    And lost the number somewhere in my sleep
    Leave the window open to the tide
    Leave the radio on low
    If the morning wants us it can find us
    It knows the way to go
    There's salt on all the postcards in the lobby
    There's sand in every pocket of my coat
    You said the sea was only being patient
    I said the sea was learning how to float
    Leave the window open to the tide
    Leave the radio on low`)),
  A('blue-rooms', 'Blue Rooms', 'Etta Vandermeer Quartet', 1961, ['#0f2f6b', '#f2b632'], 'jazz', 112, 10, ['After Midnight, Upstairs', 'Brushes', 'Room With No Piano', 'Seven Stairs']), A('persimmon', 'Persimmon', 'Odile Faure', 1969, ['#e2571e', '#f1e3c8'], 'bossa', 124, 5, ['Persimmon', 'Le Petit Balcon', 'October Fruit', 'Soft Knife', 'Seeds'], w(5.4, 4.2, `Orange in the window of the evening
    Orange on the corner of the street
    I was only going out for matches
    I came home with something sweet
    Wait until it gives beneath your fingers
    Wait until the winter's at the door
    Everything worth having in October
    Takes a little longer than before
    Orange in the pocket of your raincoat
    Orange on the table by the key
    You were only stopping for a minute
    And you're still here with me`)),
  A('nightbus', 'nightbus', 'kilo amari', 2011, ['#0d1118', '#ffcf7d'], 'motorik', 126, 9, ['n47', 'top deck, front seat', 'wet asphalt', 'last stop']), A('velvet-static', 'Velvet Static', 'Juno Halloway', 1974, ['#9c2b2f', '#f2c879'], 'soul', 92, 3, ['Velvet Static', 'Slow Signal', 'Turn the Dial', 'Goodnight, Channel Five'], w(5.6, 4.9, `There's a hum between the stations
    Where I always find your voice
    Not the song and not the silence
    Just the soft part of the noise
    Turn it down, turn it down
    Till the needle finds the glow
    I can hear you in the velvet
    Of the only song I know
    There's a light behind the numbers
    Like a town across the bay
    I've been driving toward it always
    And it's always miles away`)),
  A('motorik', 'Motorik Garden', 'Neumann Strasse', 1973, ['#1f4f59', '#eab13d'], 'motorik', 142, 4, ['Gartenlicht', 'Wheel within Wheel', 'Allee', 'Automatic Bloom']), A('sunday', 'Sunday, slowly', 'Tomás Ibarra', 1965, ['#17566b', '#f5ecd9'], 'bossa', 116, 0, ['Sunday, slowly', 'Two Chairs', 'The Tide Table', 'Lemon Ice']), A('cassiopeia', 'Cassiopeia Drive', 'Lightyear Social Club', 1979, ['#8a4f86', '#f3d9a4'], 'disco', 118, 9, ['Mirrorball Orbit', 'Cassiopeia Drive', 'Zero-G Hustle', 'Re-entry']), A('paper-tigers', 'Paper Tigers', 'The Evening Posters', 2004, ['#f3a51f', '#17120d'], 'motorik', 134, 7, ['Paper Tigers', 'Wheatpaste', 'Stripes', 'Ripped Corner']), A('long-way-down', 'The Long Way Down', 'Wren Ashby', 1971, ['#20302b', '#eadfbf'], 'bossa', 96, 7, ['The Long Way Down', 'Cairn', 'Lantern', 'Switchback']), A('telephone', 'Telephone Summer', 'The Parasols', 1967, ['#1f6f6b', '#f4b9a7'], 'soul', 104, 0, ['Telephone Summer', 'Party Line', 'Long Cord', 'Operator'], w(5, 4.3, `Ring me when the paint is dry
    Ring me when the sun goes in
    I'll be sitting on the kitchen counter
    With the cord wrapped round my chin
    Oh, it's a telephone summer
    All my evenings on the line
    You've got your half of the moonlight
    And I've got mine
    Tell me what the radio's playing
    Hold it closer to the phone
    I can dance across the kitchen
    And never dance alone`)),
  A('salt', 'Salt', 'North Harbour Choir', 1998, ['#15161a', '#e0432a'], 'ambient', 60, 2, ['Salt', 'Harbour Wall', 'Fog Signal']), A('mineral', 'Mineral', 'Oda Kishimoto', 1986, ['#8d918f', '#eeebe4'], 'ambient', 64, 5, ['Feldspar', 'Mica', 'Slate', 'Persimmon Stone']), A('sleeping', 'Field recordings for sleeping', 'Hollow Pines', 1982, ['#4d6a66', '#f5f0df'], 'ambient', 56, 9, ['First Ridge', 'Second Ridge', 'Third Ridge', 'Rain on the Tent', 'The Long Meadow', 'Owl, Far Off', 'River Under Ice', 'Four in the Morning', 'Pine Resin', 'A Gate Somewhere', 'Fog Lifting', 'Last Ridge', 'Boathouse', 'Reeds', 'Low Cloud', 'Swallows', 'The Hay Barn', 'Bees at Noon', 'Dry Stream', 'Heat Lightning', 'Moths', 'The Porch Light', 'Crickets', 'Home by the Lane']),
];
