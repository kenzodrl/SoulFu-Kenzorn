"""Keep original audio assets. Restore the missing Caves line and guard one-shots."""
from pathlib import Path
import sys
base=Path(sys.argv[1])
data=base/'datadir'
p=data/'CAVES.MUS'
raw=p.read_bytes()
assert raw[32:40]==b'-WHIST0\0' and not (data/'-WHIST0.OGG').exists()
assert (data/'-FLUTEB.OGG').is_file()
p.write_bytes(raw[:32]+b'-FLUTEB\0'+raw[40:])
p=data/'PGONNE.SRC'
s=p.read_text('latin1')
a=s.index('// !!!BAD!!!',s.index('// Owner is out of ammo...'))
b=s.index('        owner.action = ACTION_GONNE_NO_AMMO',a)
s=s[:a]+'''        // Short mechanical feedback instead of a menu confirmation.
        PlaySound("FILE:-LOCK.RAW", 460, 220)
'''+s[b:]
assert s.count('PlaySound("FILE:BAD3.RAW", 225 + RollDice(1, 50), 255)')==1
p.write_text(s.replace('225 + RollDice(1, 50), 255)','225 + RollDice(1, 50), 208)'),encoding='latin1')
p=base/'source/sound.c'
s=p.read_text('latin1')
marker='void play_sound(unsigned int start_delay'
assert s.count(marker)==1
s=s.replace(marker,'''// Coalesce matching one-shots only before their first mix. Never consume
// polyphony for multiple identical clicks in one frame. Loops and music
// retain separate channels, as do changes of direction, pitch or volume.
static unsigned char kz_one_shot[MAX_CHANNEL];
static unsigned char kz_origin_pan[MAX_CHANNEL], kz_origin_volume[MAX_CHANNEL];

'''+marker)
i=s.index('    if(unused_channel_count > 0 && sound_file_start && volume > 2)',s.index(marker))
s=s[:i]+'''    if(!pitch_skip || !sound_file_start || volume<=2) return;
    if(!loop_data && !start_delay) {
        for(int n=0;n<MAX_CHANNEL;n++) {
            if(channel_active[n] && kz_one_shot[n] && !channel_start_delay[n] &&
               !channel_position[n] && !channel_total_position[n] &&
               channel_data[n]==(signed short*)(sound_file_start+4) &&
               channel_position_add[n]==pitch_skip &&
               kz_origin_pan[n]==pan && kz_origin_volume[n]==volume) return;
        }
    }
'''+s[i:]
marker='        channel = unused_channel[unused_channel_count];'
assert s.count(marker)==1
p.write_text(s.replace(marker,marker+'''
        kz_one_shot[channel]=(!loop_data && !start_delay);
        kz_origin_pan[channel]=pan;
        kz_origin_volume[channel]=volume;'''),encoding='latin1')
# Keep quiet passages bit exact. Above 75% scale a continuous curve with
# initial slope 1 leaves headroom for overlapping louder samples. Widen
# before negating to keep even the most negative signed input in range.
s=p.read_text('latin1')
marker='void copy_sound_buffer_to_sdl(void *udata, Uint8 *stream, int len)\n{'
assert s.count(marker)==1 and s.count('clip(-32767, value, 32767);')==2
s=s.replace(marker,'''static int kz_limit_sample(int sample)
{
    if(sample>=-24576 && sample<=24576) return sample;
    long long over=(sample<0 ? -(long long)sample : sample)-24576;
    int value=24576+(int)((8191*over)/(8191+over));
    return sample<0 ? -value : value;
}

'''+marker)
p.write_text(s.replace('clip(-32767, value, 32767);','value = kz_limit_sample(value);'),encoding='latin1')
