# Upright Piano

An upright piano, one recording per key from A0 to C8, one velocity layer.

- **Recordings:** [Upright piano multisamples](https://freesound.org/people/beskhu/packs/17088/)
  by beskhu on Freesound, recorded on a Zoom H4n. 16-bit, 44.1 kHz, stereo.
- **License:** CC0 1.0. Each sample's `source` in `pack.json` links its Freesound page.

## How it was prepared

`build.py` builds the release zip from the pack as downloaded from Freesound:

```sh
python3 build.py ~/Downloads/17088__beskhu__upright-piano-multisamples out/
```

- **Notes.** Each recording sounds an octave above its file name, so its note is its number
  plus 12. This was measured on every file, and the recordist confirms it on Freesound.
- **Trim.** Each recording starts 5 ms before its onset. It ends where it falls 60 dB below its
  loudest point or 6 dB above the noise floor, at 20 s at most, with a 300 ms fade.
- **Tuning.** The piano is about 15 cents flat. Each sample's fundamental is measured by fitting
  its partials as a stiff string's. `tuneCents` brings it to equal temperament with a usual
  stretch: up to 25 cents flat at A0 and 25 cents sharp at C8.
- **Level.** The keys were played at uneven strength. `gainDb` brings each one to a smooth
  curve across the keyboard, at most 9 dB either way.

The audio is not resampled or level-changed: the tuning and level corrections are in
`pack.json`, for the sampler to apply.
