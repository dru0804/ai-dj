import librosa
import numpy as np

def analyze_audio(file_path: str):
    """
    Analyzes an audio file to extract BPM, Key, Energy, and Duration.
    
    Args:
        file_path (str): Path to the audio file.
        
    Returns:
        dict: A dictionary containing bpm, key, energy, and duration.
    """
    # Load audio (we can limit duration for faster initial processing if needed, 
    # but let's load full for accurate bpm/key)
    y, sr = librosa.load(file_path, sr=None)
    
    # 1. BPM (Tempo)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, _ = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr)
    if isinstance(tempo, np.ndarray):
        bpm = float(tempo[0])
    else:
        bpm = float(tempo)
        
    # 2. Key Detection
    # Extract chroma features to determine the musical key
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    
    # Simple key estimation using pitch classes
    # 0 = C, 1 = C#, 2 = D, 3 = D#, 4 = E, 5 = F, 6 = F#, 7 = G, 8 = G#, 9 = A, 10 = A#, 11 = B
    pitch_classes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    estimated_key_idx = np.argmax(chroma_mean)
    estimated_key = pitch_classes[estimated_key_idx]
    
    # Very rudimentary major/minor detection based on third intervals could be done,
    # but for simplicity we'll just return the root note or standard approximation.
    # In a real IIT D project, we'd do a full template matching against Major/Minor profiles.
    # Let's implement a basic Major/Minor template matcher:
    
    major_profile = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
    minor_profile = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
    
    major_profile = np.array(major_profile)
    minor_profile = np.array(minor_profile)
    
    best_corr = -1
    best_key = "C"
    best_scale = "Major"
    
    for i in range(12):
        # Rotate profiles
        maj_rot = np.roll(major_profile, i)
        min_rot = np.roll(minor_profile, i)
        
        corr_maj = np.corrcoef(chroma_mean, maj_rot)[0, 1]
        corr_min = np.corrcoef(chroma_mean, min_rot)[0, 1]
        
        if corr_maj > best_corr:
            best_corr = corr_maj
            best_key = pitch_classes[i]
            best_scale = "Major"
            
        if corr_min > best_corr:
            best_corr = corr_min
            best_key = pitch_classes[i]
            best_scale = "Minor"

    final_key = f"{best_key} {best_scale}"

    # 3. Energy Detection (RMS)
    rms = librosa.feature.rms(y=y)
    energy = float(np.mean(rms))
    
    # 4. Duration
    duration = librosa.get_duration(y=y, sr=sr)
    
    return {
        "bpm": round(bpm, 2),
        "key": final_key,
        "energy": energy,
        "duration": duration,
        "file_path": file_path
    }

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        res = analyze_audio(sys.argv[1])
        print(res)
    else:
        print("Usage: python analyzer.py <path_to_audio_file>")
