#!/usr/bin/env python3
"""
mus2xm.py - MUS to XM (FastTracker II Extended Module) converter
Converts MUS music files to XM format with OGG sample support.
"""
import math
import struct
import sys
import os
import warnings
# Try to import soundfile for OGG support
try:
    import soundfile as sf
    HAVE_SOUNDFILE = True
except ImportError:
    HAVE_SOUNDFILE = False
    warnings.warn("soundfile module not found. Install with: pip install soundfile")

def create_xm_header():
    """
    Create a valid XM header according to the FastTracker II specification.
    Returns a bytes object containing the complete header.
    
    XM Header Structure (336 bytes total):
    Offset  Size  Description
    0       17    ID text: "Extended Module: "
    17      20    Module name (space padded)
    37      1     $1A (ASCII 26) - always 0x1A
    38      20    Tracker name (usually "FastTracker v2.00")
    58      2     Version number (hex, little-endian)
    60      4     Header size (little-endian)
    64      2     Song length in patterns (little-endian)
    66      2     Restart position (little-endian)
    68      2     Number of channels (little-endian)
    70      2     Number of patterns (little-endian)
    72      2     Number of instruments (little-endian)
    74      2     Flags (little-endian)
    76      2     Default tempo (little-endian)
    78      2     Default BPM (little-endian)
    80     256    Pattern order table (0-255)
    """
    
    # Start building the header
    header = bytearray()
    
    # 0-16: ID text (17 bytes)
    # Must be exactly "Extended Module: " (including the space)
    id_text = b"Extended Module: "
    if len(id_text) != 17:
        raise ValueError(f"ID text must be 17 bytes, got {len(id_text)}")
    header.extend(id_text)
    
    # 17-36: Module name (20 bytes, space padded)
    module_name = "Test Module"
    # Pad with spaces to 20 bytes
    module_name_bytes = module_name.ljust(20).encode('ascii')[:20]
    header.extend(module_name_bytes)
    
    # 37: $1A byte (always 0x1A)
    header.append(0x1A)
    
    # 38-57: Tracker name (20 bytes)
    tracker_name = "FastTracker v2.00"
    tracker_name_bytes = tracker_name.ljust(20).encode('ascii')[:20]
    header.extend(tracker_name_bytes)
    
    # 58-59: Version number (hex, little-endian)
    # Format: 0x0104 for version 1.04
    version = 0x0104
    header.extend(struct.pack('<H', version))
    
    # 60-63: Header size (little-endian)
    # The XM header size is always 336 bytes (0x150)
    # It is counted since the start of the field,
    # not the beginning of the file!
    header_size = 336 - 60 # subtract the offset
    header.extend(struct.pack('<I', header_size))
    
    # 64-65: Song length in patterns (little-endian)
    # This is the number of entries in the pattern order table that are actually used
    song_length = 1
    header.extend(struct.pack('<H', song_length))
    
    # 66-67: Restart position (little-endian)
    restart_position = 0
    header.extend(struct.pack('<H', restart_position))
    
    # 68-69: Number of channels (little-endian)
    num_channels = 32
    header.extend(struct.pack('<H', num_channels))
    
    # 70-71: Number of patterns (little-endian)
    num_patterns = 1
    header.extend(struct.pack('<H', num_patterns))
    
    # 72-73: Number of instruments (little-endian)
    num_instruments = 1
    header.extend(struct.pack('<H', num_instruments))
    
    # 74-75: Flags (little-endian)
    # Bit 0: Amiga frequency table (0=Amiga, 1=Linear)
    # We'll use linear frequency table (bit 0 = 1)
    flags = 0x0001
    header.extend(struct.pack('<H', flags))
    
    # 76-77: Default tempo (little-endian)
    default_tempo = 6
    header.extend(struct.pack('<H', default_tempo))
    
    # 78-79: Default BPM (little-endian)
    default_bpm = 125
    header.extend(struct.pack('<H', default_bpm))
    
    # 80-335: Pattern order table (256 bytes)
    # This table defines the order in which patterns are played
    # Each byte is a pattern number (0-255)
    # Unused entries should be set to 0xFF
    pattern_order = bytearray(256)
    # Set first entry to pattern 0
    pattern_order[0] = 0
    # Fill the rest with 0xFF (unused)
    for i in range(1, 256):
        pattern_order[i] = 0xFF
    header.extend(pattern_order)
    
    return bytes(header)

def create_pattern_header(pattern_index, num_rows, num_channels):
    """
    Create a pattern header for the given pattern.
    
    Pattern Header Structure:
    Offset  Size  Description
    0       4     Pattern header length (little-endian)
    4       1     Packing type (always 0)
    5       2     Number of rows in pattern (1-256, little-endian)
    7       2     Packed pattern data size (little-endian)
    9       ?     Pattern data (size from above)
    """
    header = bytearray()
    
    # Pattern header length (always 9 for XM)
    pattern_header_length = 9
    header.extend(struct.pack('<I', pattern_header_length))
    
    # Packing type (always 0 for XM, which means no packing)
    header.append(0)
    
    # Number of rows (must be between 1 and 256)
    if num_rows < 1 or num_rows > 256:
        raise ValueError(f"Number of rows must be between 1 and 256, got {num_rows}")
    header.extend(struct.pack('<H', num_rows))
    
    # Packed pattern data size
    # Since we're using unpacked data, the size is num_rows * num_channels * 5
    data_size = num_rows * num_channels * 5
    header.extend(struct.pack('<H', data_size))
    
    return header




def parse_mus_file(filename):
    """
    Parse a MUS file according to the specification.
    Returns a dictionary with instruments and notes.
    """
    with open(filename, 'rb') as f:
        # Read the 16-byte header string
        header_str = f.read(16).decode('ascii', errors='ignore').strip()
        print(f"Header: {header_str}")
        
        # Extract number of instruments from header
        # Format: "XX INSTRUMENTS  " where XX is the number
        try:
            num_instruments = int(header_str.split()[0])
        except:
            num_instruments = 32  # Default fallback
        print(f"Number of instruments: {num_instruments}")
        
        instruments = []
        
        # Parse each instrument
        for i in range(num_instruments):
            # 8-byte sound file name
            sound_name_bytes = f.read(8)
            # Decode and clean: remove null bytes and trailing spaces
            sound_name = sound_name_bytes.decode('ascii', errors='ignore')
            # Remove null characters and any trailing whitespace
            sound_name = sound_name.replace('\x00', '').strip()
            
            # 1-byte null terminator (separate byte after the 8-byte name)
            null_term = f.read(1)
            # 1-byte tempo (instrument 0 only)
            # tempo == 100 means that 1 time unit equals to 16th seconds
            tempo = f.read(1)
            # 1-byte intro time (instrument 0 only)
            intro_time = f.read(1)
            # 1 unused byte
            unused = f.read(1)
            # 1-byte fade out time
            fade_out = f.read(1)
            # 3-byte loop start
            loop_start_bytes = f.read(3)
            
            # Convert loop start from 3 bytes to integer
            loop_start = 0
            if len(loop_start_bytes) == 3:
                loop_start = (loop_start_bytes[0] << 16) | (loop_start_bytes[1] << 8) | loop_start_bytes[2]
            
            # For instrument 0, we have tempo and intro time
            if i == 0:
                tempo_val = tempo[0] if tempo else 0
                intro_time_val = intro_time[0] if intro_time else 0
            else:
                tempo_val = 0
                intro_time_val = 0
            
            fade_out_val = fade_out[0] if fade_out else 0
            
            instrument = {
                'index': i,
                'sound_name': sound_name,
                'tempo': tempo_val,
                'intro_time': intro_time_val,
                'fade_out': fade_out_val,
                'loop_start': loop_start,
                'has_sample': len(sound_name) > 0
            }
            instruments.append(instrument)
            print(f"Instrument {i}: '{sound_name}' (tempo={tempo_val}, fade_out={fade_out_val})")
        
        # Read the 16-byte notes header string
        notes_header = f.read(16).decode('ascii', errors='ignore').strip()
        print(f"Notes header: {notes_header}")
        
        # Extract number of notes from header
        try:
            num_notes = int(notes_header.split()[0])
        except:
            # Estimate based on remaining file size
            f.seek(0, 2)
            file_size = f.tell()
            f.seek(-16, 1)  # Go back to after reading notes header
            remaining = file_size - f.tell()
            num_notes = remaining // 8  # Each note is 8 bytes
        print(f"Number of notes: {num_notes}")
        
        notes = []
        
        # Parse each note
        for i in range(num_notes):
            # 2-byte time (4096 sec)
            time_bytes = f.read(2)
            if len(time_bytes) < 2:
                break
            time = (time_bytes[0] << 8) | time_bytes[1]
            
            # 2-byte duration (4096)
            dur_bytes = f.read(2)
            if len(dur_bytes) < 2:
                break
            duration = (dur_bytes[0] << 8) | dur_bytes[1]
            
            # 1-byte instrument
            instrument_byte = f.read(1)
            instrument_idx = instrument_byte[0] if instrument_byte else 0
            
            # 1-byte volume
            volume_byte = f.read(1)
            volume = volume_byte[0] if volume_byte else 0
            
            # 1-byte pitch
            pitch_byte = f.read(1)
            pitch = pitch_byte[0] if pitch_byte else 0
            
            # 1-byte pan
            pan_byte = f.read(1)
            pan = pan_byte[0] if pan_byte else 0
            
            note = {
                'time': time,
                'duration': duration,
                'instrument': instrument_idx,
                'volume': volume,
                'pitch': pitch,
                'pan': pan
            }
            notes.append(note)
            print(note)
        
        return {
            'instruments': instruments,
            'notes': notes,
            'tempo': instruments[0]['tempo'] if instruments else 0,
            'intro_time': instruments[0]['intro_time'] if instruments else 0
        }

def create_xm_from_mus(mus_data, output_filename, mus_filename=None):
    """
    Create an XM file from parsed MUS data.
    mus_filename: original MUS filename (optional)
    """
    print(f"Creating XM from MUS data with {len(mus_data['instruments'])} instruments and {len(mus_data['notes'])} notes")
    
    # Pass the MUS filename to use as the XM module name
    write_xm_file_from_mus(mus_data, output_filename, mus_filename)

def write_xm_file_from_mus(mus_data, filename, mus_filename=None):
    """
    Write a complete XM file from MUS data.
    mus_filename: original MUS filename (optional)
    """
    with open(filename, 'wb') as f:
        # Create and write the main header
        num_instruments = len(mus_data['instruments'])
        
        # Calculate how many patterns we need
        notes = mus_data['notes']
        if notes:
            # Find the maximum end time (time + duration) of any note
            max_end_time = 0
            for note in notes:
                end_time = note['time'] + note['duration']
                if end_time > max_end_time:
                    max_end_time = end_time
            # Use 64 rows per pattern
            rows_per_pattern = 64
            # With 1 time unit = 1 row, total rows needed is max_end_time + 1
            total_rows_needed = max_end_time + 1
            num_patterns = (total_rows_needed + rows_per_pattern - 1) // rows_per_pattern
            num_patterns = max(1, min(256, num_patterns))
        else:
            num_patterns = 1
            rows_per_pattern = 64
        
        num_channels = 32
        
        # Create a custom header
        header = bytearray()
        
        # ID text
        header.extend(b"Extended Module: ")
        
        # Module name - use the original MUS filename if provided
        if mus_filename:
            import os
            base_name = os.path.basename(mus_filename)
            module_name = os.path.splitext(base_name)[0]
            module_name = module_name[:20]
        else:
            module_name = "MUS Conversion"
        
        module_name_bytes = module_name.ljust(20).encode('ascii')[:20]
        header.extend(module_name_bytes)
        
        # $1A byte
        header.append(0x1A)
        
        # Tracker name
        tracker_name = "MUS Converter"
        tracker_name_bytes = tracker_name.ljust(20).encode('ascii')[:20]
        header.extend(tracker_name_bytes)
        
        # Version
        header.extend(struct.pack('<H', 0x0104))
        
        # Header size (from offset 60)
        header_size = 336 - 60
        header.extend(struct.pack('<I', header_size))
        
        # Song length in patterns
        header.extend(struct.pack('<H', num_patterns))
        
        # Restart position
        header.extend(struct.pack('<H', 0))
        
        # Number of channels
        header.extend(struct.pack('<H', num_channels))
        
        # Number of patterns
        header.extend(struct.pack('<H', num_patterns))
        
        # Number of instruments
        header.extend(struct.pack('<H', num_instruments))
        
        # Flags (linear frequency table)
        header.extend(struct.pack('<H', 0x0001))
        
        # Default tempo - set to 3 to make 1 row = 1/16 seconds
        tempo = 3
        header.extend(struct.pack('<H', tempo))
        
        # Default BPM - adjust based on MUS tempo (120 BPM corresponds to MUS tempo=100)
        mus_tempo = mus_data.get('tempo', 0)
        if mus_tempo > 0:
            # Calculate proportional BPM: bpm = (mus_tempo * 120) // 100
            bpm = (mus_tempo * 120) // 100
            # Clamp to valid XM range (32-255)
            bpm = max(32, min(255, bpm))
        else:
            bpm = 120  # Default fallback
        header.extend(struct.pack('<H', bpm))
        
        # Pattern order table
        pattern_order = bytearray(256)
        for i in range(num_patterns):
            pattern_order[i] = i
        for i in range(num_patterns, 256):
            pattern_order[i] = 0xFF
        header.extend(pattern_order)
        
        f.write(bytes(header))
        
        # Write pattern headers and data
        for pattern_index in range(num_patterns):
            pattern_header = create_pattern_header(pattern_index, rows_per_pattern, num_channels)
            f.write(pattern_header)
            
            pattern_data = create_pattern_data_from_mus(mus_data, rows_per_pattern, num_channels, pattern_index, tempo, bpm)
            f.write(pattern_data)
        
        # Write instrument headers
        for i in range(num_instruments):
            instrument_header = create_instrument_header_for_mus(i, mus_data['instruments'][i])
            f.write(instrument_header)
    
    print(f"Successfully wrote {filename}")

def create_pattern_data_from_mus(mus_data, num_rows, num_channels, pattern_index=0, tempo=3, bpm=120):
    """
    Create pattern data from MUS notes.
    pattern_index: which pattern we're creating (for offset calculation)
    tempo: XM tempo (ticks per row) - set to 3 to make 1 row = 1/16 seconds
    bpm: beats per minute - adjusted based on MUS tempo
    """
    notes = mus_data['notes']
    
    # With tempo=3 and appropriate bpm, 1 row = 1/16 seconds = 1 time unit
    # So no scaling is needed
    scale_factor = 1.0
    
    # First, process all notes to determine their start and end rows
    processed_notes = []
    for note in notes:
        # 1 time unit = 1 row
        start_row = note['time']
        # Calculate end row based on duration
        duration = note['duration']
        end_row = start_row + max(1, duration)
        
        # Check if note belongs to current pattern
        pattern_start_row = pattern_index * num_rows
        pattern_end_row = (pattern_index + 1) * num_rows
        
        # Process if note overlaps with this pattern at all
        if not (end_row <= pattern_start_row or start_row >= pattern_end_row):
            # Adjust to pattern-local rows
            local_start = max(0, start_row - pattern_start_row)
            local_end = min(num_rows, end_row - pattern_start_row)
            
            # Only add if there's at least one row in this pattern
            if local_start < num_rows and local_end > 0:
                processed_notes.append({
                    'note': note,
                    'local_start': local_start,
                    'local_end': local_end,
                    'instrument': note['instrument'],
                    'pitch': note['pitch'],
                    'volume': note['volume'],
                    'pan': note['pan']
                })
    
    # Sort notes by start time
    processed_notes.sort(key=lambda x: x['local_start'])
    
    # Create pattern data - initialize with empty notes
    pattern_data = []
    for row in range(num_rows):
        row_data = []
        for channel in range(num_channels):
            row_data.append({
                'note': 0,
                'instrument': 0,
                'volume': 0,
                'effect_type': 0,
                'effect_param': 0
            })
        pattern_data.append(row_data)
    
    # Assign notes to channels and add note-off events
    # Track channel usage
    channel_end_times = [-1] * num_channels
    
    # Process each note
    for pnote in processed_notes:
        note = pnote['note']
        local_start = pnote['local_start']
        local_end = pnote['local_end']
        
        # Find an available channel
        assigned_channel = -1
        # First, try to find a channel that's free at this time
        for ch in range(num_channels):
            if channel_end_times[ch] < local_start:
                assigned_channel = ch
                break
        
        # If no free channel, use the one with the earliest end time
        if assigned_channel == -1:
            assigned_channel = min(range(num_channels), key=lambda ch: channel_end_times[ch])
        
        # Update channel end time
        channel_end_times[assigned_channel] = local_end
        
        mus_pitch_val = note['pitch']
        
        # MAX_PITCH is 32, pitch table has 25 entries
        # The game uses: pitch_table[pitch & (MAX_PITCH-1)]
        # where MAX_PITCH-1 = 31 (0x1F)
        note_index = mus_pitch_val & 0x1F  # Lower 5 bits
        # Clamp to valid pitch table indices (0-24)
        if note_index >= 25:
            note_index = 24
        
        # This corresponds to middle C (C-4) in XM note 49
        # Each index step is a semitone
        # According to the specification:
        # - Pitch 0-24 refers to notes from C5 to C3
        # - Lower pitch numbers correspond to higher notes
        # - Pitch 12 refers to note C4 (natural frequency)
        # Therefore, semitone offset = 12 - note_index
        semitone_offset = 12 - note_index  # +12 (C5) to -12 (C3)
        
        # Calculate XM note number
        # Middle C (C-4) is XM note 49
        # Each octave shift adds 12 semitones
        xm_note = 73 + semitone_offset
        
        # Clamp to valid XM note range (1-96)
        xm_note = max(1, min(96, xm_note))
        
        # Add note-on at start row
        pattern_data[local_start][assigned_channel]['note'] = xm_note
        pattern_data[local_start][assigned_channel]['instrument'] = note['instrument'] + 1
        # Volume (convert 0-255 to 0-64) with rounding
        volume_val = note['volume']
        xm_volume = max(0, min(64, int(math.sqrt(volume_val * 16))))
        # Convert to volume column format expected by XM
        xm_volume = 0x10 + xm_volume
        pattern_data[local_start][assigned_channel]['volume'] = xm_volume
        
        # Panning effect
        mus_pan = note['pan']
        if mus_pan != 128:
            pattern_data[local_start][assigned_channel]['effect_type'] = 8
            pattern_data[local_start][assigned_channel]['effect_param'] = max(0, min(255, mus_pan))
        
        # Note-off events are removed as requested
        # No note-off will be added
    
    # Convert pattern data to bytearray
    result = bytearray()
    for row in range(num_rows):
        for channel in range(num_channels):
            cell = pattern_data[row][channel]
            result.append(cell['note'])
            result.append(cell['instrument'])
            result.append(cell['volume'])
            result.append(cell['effect_type'])
            result.append(cell['effect_param'])
    
    return bytes(result)

def load_ogg_sample(sound_name):
    """
    Load an OGG file from the instruments folder.
    Assumes the sample represents a C4 note.
    Returns (sample_data, sample_rate, sample_length) or None if not found/error.
    sample_data is a list of 16-bit signed integers (-32768 to 32767).
    """
    if not HAVE_SOUNDFILE:
        print(f"Error: soundfile module not installed. Cannot load OGG samples.")
        print("Install with: pip install soundfile")
        return None
    
    # Clean the sound name (remove any remaining nulls or special characters)
    sound_name_clean = sound_name.replace('\x00', '').strip()
    
    # Construct the OGG filename
    ogg_filename = os.path.join("instruments", f"{sound_name_clean}.OGG")
    
    if not os.path.exists(ogg_filename):
        # Try with different case
        ogg_filename = os.path.join("instruments", f"{sound_name_clean}.ogg")
        if not os.path.exists(ogg_filename):
            print(f"Error: OGG file not found: {ogg_filename}")
            print(f"Expected file: instruments/{sound_name_clean}.OGG or instruments/{sound_name_clean}.ogg")
            return None
    
    try:
        # Load the OGG file
        data, sample_rate = sf.read(ogg_filename, dtype='float32')
        
        # Convert to mono if stereo
        if len(data.shape) > 1:
            # Average channels
            data = data.mean(axis=1)
        
        # Convert to 16-bit signed PCM (-32768 to 32767)
        # First, normalize to [-1.0, 1.0]
        if data.max() > 0 or data.min() < 0:
            # Normalize to use full range
            max_val = max(abs(data.max()), abs(data.min()))
            if max_val > 0:
                data = data / max_val
        
        # Scale to 16-bit signed range
        data_16bit = (data * 32767).astype('int16')
        
        # Convert to list of ints
        samples = data_16bit.tolist()
        
        print(f"  Loaded OGG: {ogg_filename}, {len(samples)} samples, {sample_rate} Hz, 16-bit")
        return samples, sample_rate, len(samples)
    
    except Exception as e:
        print(f"Error loading OGG file {ogg_filename}: {e}")
        return None

def create_instrument_header_for_mus(instrument_index, mus_instrument):
    """
    Create an instrument header for MUS instrument.
    Load OGG sample or report error and quit.
    """
    # Create a custom instrument header using MUS instrument data
    header = bytearray()
    
    # Placeholder for instrument size (will be updated later)
    instrument_size_pos = len(header)
    header.extend(struct.pack('<I', 0))  # Placeholder
    
    # Instrument name (22 bytes) - use MUS sound name
    instrument_name = mus_instrument['sound_name']
    if not instrument_name:
        instrument_name = f"Instrument {instrument_index+1}"
    
    # Pad with spaces, ensure exactly 22 bytes
    instrument_name_bytes = instrument_name.encode('ascii', 'ignore')
    if len(instrument_name_bytes) > 22:
        instrument_name_bytes = instrument_name_bytes[:22]
    else:
        instrument_name_bytes = instrument_name_bytes.ljust(22, b' ')
    header.extend(instrument_name_bytes)
    
    # Instrument type (0 = sample-based)
    header.append(0)
    
    # Number of samples (2 bytes)
    num_samples = 1
    header.extend(struct.pack('<H', num_samples))
    
    # If number of samples > 0, we need to include the extended instrument data
    if num_samples > 0:
        # Sample header size (4 bytes) - usually 40 for XM 1.04
        sample_header_size = 40
        header.extend(struct.pack('<I', sample_header_size))
        
        # Sample number for all notes (96 bytes) - all zero for now
        for _ in range(96):
            header.append(0)
        
        # Points for volume envelope (48 bytes) - all zero
        for _ in range(48):
            header.append(0)
        
        # Points for panning envelope (48 bytes) - all zero
        for _ in range(48):
            header.append(0)
        
        # Number of volume points (1 byte)
        header.append(0)
        
        # Number of panning points (1 byte)
        header.append(0)
        
        # Volume sustain point (1 byte)
        header.append(0)
        
        # Volume loop start point (1 byte)
        header.append(0)
        
        # Volume loop end point (1 byte)
        header.append(0)
        
        # Panning sustain point (1 byte)
        header.append(0)
        
        # Panning loop start point (1 byte)
        header.append(0)
        
        # Panning loop end point (1 byte)
        header.append(0)
        
        # Volume type (1 byte) - all bits off
        header.append(0)
        
        # Panning type (1 byte) - all bits off
        header.append(0)
        
        # Vibrato type (1 byte)
        header.append(0)
        
        # Vibrato sweep (1 byte)
        header.append(0)
        
        # Vibrato depth (1 byte)
        header.append(0)
        
        # Vibrato rate (1 byte)
        header.append(0)
        
        # Get MUS instrument properties for volume fadeout
        mus_fade_out = mus_instrument['fade_out']
        # MUS fade out: 0-255, where 255 means infinite loop
        # XM volume fadeout: 0-65535 (higher = faster fade)
        if mus_fade_out == 0xFF:  # 255 = infinite loop
            xm_volume_fadeout = 0  # No fade out
            loop_enabled = True
        elif mus_fade_out == 0:  # 0 = no looping
            xm_volume_fadeout = 65535  # Fast fade out (immediate)
            loop_enabled = False
        else:
            # Convert MUS fade out (1-254) to XM fade out (0-65535)
            # Higher value in XM means faster fade, so invert
            xm_volume_fadeout = min(65535, (255 - mus_fade_out) * 258)
            loop_enabled = True
        
        # Volume fadeout (2 bytes)
        header.extend(struct.pack('<H', xm_volume_fadeout))
        
        # Reserved (22 bytes)
        for _ in range(22):
            header.append(0)

        # Now, update the instrument size
        # The instrument size includes everything up to this point
        # but NOT the sample headers and data
        instrument_size = len(header)
        header[instrument_size_pos:instrument_size_pos+4] = struct.pack('<I', instrument_size)

        # Load OGG sample - report error and quit if fails
        ogg_result = load_ogg_sample(mus_instrument['sound_name'])
        
        if ogg_result is None:
            print(f"Error: Failed to load OGG sample for instrument '{instrument_name}'")
            print("Conversion aborted.")
            sys.exit(1)
        
        raw_samples, sample_rate, sample_length = ogg_result
        print(f"  Using OGG sample with {sample_length} samples")
        
        # Get MUS instrument properties
        mus_loop_start = mus_instrument['loop_start']
        
        # Apply MUS loop start to XM
        # MUS loop start is in bytes (for 8-bit samples)
        # Ensure it's within sample bounds
        loop_start = min(mus_loop_start, sample_length - 1)
        if loop_start >= sample_length:
            loop_start = 0
        
        # Set loop length (loop to end of sample)
        loop_length = sample_length - loop_start
        
        # Determine if we should enable looping
        # Use the loop_enabled flag from fade out calculation
        # Also check if loop length is reasonable
        if loop_enabled:
            loop_enabled = loop_length > 0 and loop_start < sample_length
        else:
            # If fade out is 0, disable looping regardless of loop settings
            loop_enabled = False
        
        # Sample header for the first (and only) sample
        # Sample length (4 bytes) - in bytes for 16-bit samples (2 bytes per sample)
        sample_length_bytes = sample_length * 2
        header.extend(struct.pack('<I', sample_length_bytes))
        
        # Sample loop start (4 bytes) - in bytes
        loop_start_bytes = loop_start * 2
        header.extend(struct.pack('<I', loop_start_bytes))
        
        # Sample loop length (4 bytes) - in bytes
        loop_length_bytes = loop_length * 2
        header.extend(struct.pack('<I', loop_length_bytes))
        
        # Volume (1 byte) - 0-64
        volume = 64  # Maximum volume
        header.append(volume)
        
        # Fine tune (1 byte, signed) - -128 to +127
        # OGG samples are at C4, so no fine-tuning needed
        fine_tune = 0
        header.append(fine_tune & 0xFF)
        
        # Type flags (1 byte)
        # Bits 0-1: 00 = no loop, 01 = forward loop, 11 = ping-pong loop
        # Bit 4: 0 = 8-bit, 1 = 16-bit
        if loop_enabled:
            type_flags = 0b00010001  # Forward loop, 16-bit (bit 4 = 1)
        else:
            type_flags = 0b00010000  # No loop, 16-bit (bit 4 = 1)
        header.append(type_flags)
        
        # Panning (1 byte) - 0-255, 128 = center
        panning = 128  # Center
        header.append(panning)
        
        # Relative note number (1 byte, signed) - -96 to +95
        # OGG samples are assumed to represent C4 note, so set to 0
        relative_note = -7  # adjusted experimentally
        header.append(relative_note & 0xFF)
        
        # Reserved (1 byte)
        header.append(0)
        
        # Sample name (22 bytes)
        # Use the instrument name for the sample name too
        sample_name = instrument_name
        # Pad with spaces, ensure exactly 22 bytes
        sample_name_bytes = sample_name.encode('ascii', 'ignore')
        if len(sample_name_bytes) > 22:
            sample_name_bytes = sample_name_bytes[:22]
        else:
            sample_name_bytes = sample_name_bytes.ljust(22, b' ')
        header.extend(sample_name_bytes)
        
        # Convert to delta-encoded format for 16-bit samples
        sample_data = bytearray()
        old = 0
        for sample in raw_samples:
            # Delta encoding: store difference from previous value
            delta = sample - old
            # Convert to signed 16-bit little-endian
            # Clamp to 16-bit range
            delta_clamped = max(-32768, min(32767, delta))
            # Store as little-endian 16-bit
            sample_data.extend(struct.pack('<h', delta_clamped))
            old = sample
        
        header.extend(sample_data)
    else:
        # If no samples, just update the instrument size
        instrument_size = len(header)
        header[instrument_size_pos:instrument_size_pos+4] = struct.pack('<I', instrument_size)
    
    return bytes(header)

def main():
    """
    Main function to convert MUS files to XM.
    """
    if len(sys.argv) > 2 and sys.argv[1] == 'convert':
        mus_filename = sys.argv[2]
        if len(sys.argv) > 3:
            xm_filename = sys.argv[3]
        else:
            xm_filename = mus_filename.replace('.mus', '.xm').replace('.MUS', '.XM')
        
        try:
            # Parse MUS file
            mus_data = parse_mus_file(mus_filename)
            # Convert to XM, passing the original MUS filename
            create_xm_from_mus(mus_data, xm_filename, mus_filename)
            print(f"Converted '{mus_filename}' to '{xm_filename}'")
        except Exception as e:
            print(f"Error converting MUS file: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    else:
        print("Usage:")
        print("  Convert MUS: python3 mus2xm.py convert <input.mus> [output.xm]")
        sys.exit(1)

if __name__ == "__main__":
    main()
