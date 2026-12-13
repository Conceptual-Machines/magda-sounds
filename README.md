# MAGDA Sounds

Sound packs for [MAGDA](https://github.com/Conceptual-Machines/magda-core). MAGDA does not ship
samples in its installer: an instrument that needs a pack offers to download it, from this
repository's releases.

## How a pack is released

Each pack is one release, tagged `<pack>-v<version>`, for example `piano-upright-v1`. The
release has one asset, `<pack>-v<version>.zip`. A published release is never changed: a new
version of a pack is a new release.

MAGDA pins each pack it can download by the asset's URL, size and SHA-256. A download that does
not match is discarded.

## What a pack holds

The zip holds the samples as FLAC and a `pack.json` that describes them:

```json
{
  "id": "piano-upright",
  "version": 1,
  "name": "Upright Piano",
  "license": "CC0-1.0",
  "source": "https://freesound.org/people/beskhu/packs/17088/",
  "samples": [
    { "file": "060.flac", "rootNote": 60, "lowNote": 60, "highNote": 60 }
  ]
}
```

- `rootNote` is the MIDI note the sample sounds at, measured from the audio, not taken from
  the original file name;
- `lowNote` and `highNote` are the keys the sample plays, inclusive.

## What this repository holds

The samples live only in the releases. The repository holds, for each pack under `packs/<pack>/`:

- a README: where the recordings come from, their license, and how they were prepared;
- the script that builds the release zip from the original recordings, so a pack can be built
  again.

## Licenses

Each pack has its own license, stated in its README and in its `pack.json`. The scripts in this
repository are GPL-3.0-or-later, as MAGDA is.
