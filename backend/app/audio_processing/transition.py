from pydub import AudioSegment
import os
import requests
import librosa
import numpy as np
import soundfile as sf
import tempfile

KEY_TO_SEMITONE = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, 
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, 
    "A#": 10, "Bb": 10, "B": 11
}

def get_semitone_diff(target_key_str, current_key_str):
    if target_key_str == "Unknown" or current_key_str == "Unknown":
        return 0
    k1 = target_key_str.split()[0]
    k2 = current_key_str.split()[0]
    s1 = KEY_TO_SEMITONE.get(k1, 0)
    s2 = KEY_TO_SEMITONE.get(k2, 0)
    
    diff = s1 - s2
    if diff > 6:
        diff -= 12
    elif diff < -6:
        diff += 12
    return diff

def match_track_dsp_pydub(track_path: str, orig_bpm: float, target_bpm: float) -> AudioSegment:
    """
    Uses Pydub to change the speed (and naturally the pitch) exactly like a vinyl turntable.
    This avoids the robotic/metallic artifacts of Librosa's phase vocoder.
    """
    sound = AudioSegment.from_file(track_path)
    
    rate = target_bpm / max(orig_bpm, 1)
    if abs(rate - 1.0) > 0.02 and 0.5 < rate < 2.0:
        print(f"   Vinyl-style speed shift to {target_bpm} BPM ({rate:.2f}x)")
        # Alter the frame rate to change speed (and pitch naturally)
        new_frame_rate = int(sound.frame_rate * rate)
        altered_sound = sound._spawn(sound.raw_data, overrides={
            "frame_rate": new_frame_rate
        })
        # Resample back to original standard frame rate
        sound = altered_sound.set_frame_rate(sound.frame_rate)
        
    return sound

def find_energy_peak_ms(file_path: str) -> int:
    """Finds the absolute highest energy peak (the drop) in a track using RMS."""
    y, sr = librosa.load(file_path)
    rms = librosa.feature.rms(y=y)[0]
    peak_frame = np.argmax(rms)
    peak_time = librosa.frames_to_time(peak_frame, sr=sr)
    return int(peak_time * 1000)

def download_real_riser_fx() -> AudioSegment:
    """Downloads a real EDM Riser FX sample from a direct public domain source."""
    # A royalty-free 4-second EDM riser preview from Freesound
    fx_url = "https://cdn.freesound.org/previews/415/415510_7758362-lq.mp3"
    temp_mp3 = tempfile.mktemp(suffix=".mp3")
    
    try:
        response = requests.get(fx_url, timeout=5)
        if not response.ok:
            raise ValueError(f"Failed to download FX: {response.status_code}")
        with open(temp_mp3, 'wb') as f:
            f.write(response.content)
        riser = AudioSegment.from_file(temp_mp3)
        # Match duration to 4 seconds and lower volume to sit in the mix
        riser = riser[:4000] - 5
        return riser
    except Exception as e:
        print(f"Failed to download FX: {e}")
        # Fallback to silence if network fails
        return AudioSegment.silent(duration=4000)

def create_mix(playlist: list, output_path: str, crossfade_duration_ms: int = 4000, mix_mode: str = "transition") -> str:
    if len(playlist) < 2:
        raise ValueError("Need at least 2 tracks to mix")
        
    print(f"Generating mix in {mix_mode.upper()} mode...")
    
    # Process the first pair (Track 1 and Track 2)
    track1 = playlist[0]
    track2 = playlist[1]
    
    # Calculate Midway Targets
    midway_bpm = (track1["bpm"] + track2["bpm"]) / 2.0
    
    # Process Track 1
    mix = match_track_dsp_pydub(track1["file_path"], track1["bpm"], midway_bpm)
    
    # Process Track 2
    next_track = match_track_dsp_pydub(track2["file_path"], track2["bpm"], midway_bpm)
    
    if mix_mode == "mashup":
        print("   Mashup Mode: Calculating Peak-Synchronized Alignment...")
        
        # 1. Analyze Peak Energy of BOTH tracks
        peak1_ms_orig = find_energy_peak_ms(track1["file_path"])
        peak2_ms_orig = find_energy_peak_ms(track2["file_path"])
        
        # 2. Adjust peaks based on time stretching
        stretch1 = track1["bpm"] / midway_bpm
        stretch2 = track2["bpm"] / midway_bpm
        
        peak1_ms = int(peak1_ms_orig * stretch1)
        peak2_ms = int(peak2_ms_orig * stretch2)
        
        print(f"   Track 1 Drop: {peak1_ms}ms | Track 2 Drop: {peak2_ms}ms")
        
        # 3. Calculate offset and synchronize
        next_track = next_track - 4 # Duck volume slightly so it sits underneath
        
        if peak1_ms > peak2_ms:
            # Track 1's drop is later. Delay Track 2 by adding silence.
            offset = peak1_ms - peak2_ms
            print(f"   Delaying Track 2 by {offset}ms to perfectly align drops!")
            silence = AudioSegment.silent(duration=offset)
            next_track_aligned = silence + next_track
            mix = mix.overlay(next_track_aligned, position=0)
        else:
            # Track 2's drop is later. Delay Track 1 by adding silence.
            offset = peak2_ms - peak1_ms
            print(f"   Delaying Track 1 by {offset}ms to perfectly align drops!")
            silence = AudioSegment.silent(duration=offset)
            mix_aligned = silence + mix
            mix = mix_aligned.overlay(next_track, position=0)
    else:
        # Find Drop
        peak_ms = find_energy_peak_ms(track2["file_path"])
        # We must adjust peak_ms by the stretch factor of track 2
        stretch_factor = track2["bpm"] / midway_bpm
        adjusted_peak_ms = int(peak_ms * stretch_factor)
        print(f"   Found energy drop at {adjusted_peak_ms}ms")
        
        # Crossfade
        mix = mix.append(next_track, crossfade=crossfade_duration_ms)
        
        # Overlay FX
        print("Pre-fetching Professional DJ FX Riser...")
        riser_fx = download_real_riser_fx()
        
        next_track_start_ms = len(mix) - len(next_track)
        peak_in_mix_ms = next_track_start_ms + adjusted_peak_ms
        riser_start_ms = peak_in_mix_ms - len(riser_fx)
        
        if riser_start_ms > 0:
            print("   Overlaying Real EDM Riser FX leading up to the drop...")
            mix = mix.overlay(riser_fx, position=riser_start_ms)
        
    print(f"Exporting mix to {output_path}...")
    mix.export(output_path, format="mp3", bitrate="192k")
    return output_path
