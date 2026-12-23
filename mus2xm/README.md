# MUS to XM Converter (mus2xm.py)

A Python tool for converting MUS music files to FastTracker 2 Extended Module (XM) format.

## Features

- Converts MUS format to XM with proper timing and pitch mapping
- Loads 16-bit OGG samples from an `instruments/` directory
- Preserves note volume, panning, and instrument assignments
- Supports tempo mapping (MUS tempo 100 = 120 BPM)
- Generates multi-pattern XM files with 32 channels for polyphony
- Maintains sample looping based on MUS fade-out settings

## Requirements

- Python 3.6 or higher
- `soundfile` library for OGG sample loading
- OGG instrument samples in the `instruments/` directory

## Installation

1. Clone or download this repository
2. Install the required Python package:

```bash
pip install soundfile
```

3. Ensure your OGG instrument files are in the `instruments/` directory

## Usage

### Basic Conversion

```bash
python3 mus2xm.py convert input.mus output.xm
```

If no output filename is specified, it defaults to the input name with `.xm` extension:

```bash
python3 mus2xm.py convert song.mus
# Creates song.xm
```

### File Structure

- `mus2xm.py` - Main conversion script (formerly smc.py)
- `instruments/` - Directory containing OGG sample files (must match MUS instrument names)
- `examples/` - Example MUS files (optional)

## How It Works

### Timing Conversion

- 1 MUS time unit = 1/16 seconds = 1 XM row
- Default XM timing: Tempo=3 (ticks per row), BPM=120
- MUS tempo scales BPM proportionally (MUS tempo 100 = 120 BPM)

### Pitch Mapping

- MUS pitch 0-24 maps to notes C5 to C3 (lower pitch = higher note)
- Pitch 12 corresponds to C4 (middle C)
- OGG samples are assumed to be recorded at C4

### Volume Conversion

- MUS volume (0-255) is linearly scaled to XM volume (0-64)
- Volume 255 becomes 64 (maximum)
- Volume 0 becomes 0 (silent)

### Sample Handling

- OGG files are loaded as 16-bit PCM samples
- Samples are delta-encoded for XM format
- Loop points are preserved from MUS fade-out settings
- Relative note is set to -7 (experimentally determined)

### Pattern Organization

- Notes are organized into patterns of 64 rows each
- 32 channels provide ample polyphony
- Note-off events are omitted (notes stop when new notes start on same channel)

## Limitations

- Requires OGG samples with exact filenames matching MUS instrument names
- Some MUS features may not have direct XM equivalents
- Large MUS files may create many patterns
- Tested with specific MUS format; other variants may not work

## Troubleshooting

### "OGG file not found" errors
Ensure your OGG files are in the `instruments/` directory with correct filenames (case-sensitive).

### "soundfile module not installed"
Install the required package: `pip install soundfile`

### Conversion stops early
Check if the MUS file is corrupted or uses unsupported features.

### Poor sound quality
Verify that OGG samples are good quality and properly normalized.

## License

This tool is provided for educational and preservation purposes. Please respect the original game's copyright when using converted files.

## Acknowledgments

- Based on reverse engineering of the MUS format
- Uses FastTracker 2 XM format specification
- OGG loading via `soundfile` library
