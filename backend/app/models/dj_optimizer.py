CAMELOT_WHEEL = {
    "B Major": "1B", "G# Minor": "1A",
    "F# Major": "2B", "D# Minor": "2A",
    "Db Major": "3B", "Bb Minor": "3A",
    "Ab Major": "4B", "F Minor": "4A",
    "Eb Major": "5B", "C Minor": "5A",
    "Bb Major": "6B", "G Minor": "6A",
    "F Major": "7B", "D Minor": "7A",
    "C Major": "8B", "A Minor": "8A",
    "G Major": "9B", "E Minor": "9A",
    "D Major": "10B", "B Minor": "10A",
    "A Major": "11B", "F# Minor": "11A",
    "E Major": "12B", "C# Minor": "12A",
    # Equivalents (enharmonics) for matching
    "C# Major": "3B", "Gb Major": "2B", "D# Major": "5B",
    "G# Major": "4B", "A# Major": "6B",
    "Ab Minor": "1A", "A# Minor": "3A", "Eb Minor": "2A"
}

def get_camelot_key(key_string: str) -> str:
    """
    Converts a standard musical key string (e.g., 'C Major') to Camelot Wheel notation (e.g., '8B').
    """
    return CAMELOT_WHEEL.get(key_string, "Unknown")

def is_camelot_compatible(key1: str, key2: str) -> bool:
    """
    Checks if two Camelot keys are compatible for mixing.
    Compatible keys are the same, +/- 1 on the number (same letter), or same number with different letter.
    E.g. 8A is compatible with 8A, 7A, 9A, and 8B.
    """
    if key1 == "Unknown" or key2 == "Unknown":
        return False
        
    num1, let1 = int(key1[:-1]), key1[-1]
    num2, let2 = int(key2[:-1]), key2[-1]
    
    if num1 == num2 and let1 == let2:
        return True # Perfect match
    
    if num1 == num2 and let1 != let2:
        return True # Relative Major/Minor
        
    if let1 == let2 and (abs(num1 - num2) == 1 or abs(num1 - num2) == 11):
        return True # Perfect Fourth/Fifth

    return False

def calculate_transition_score(track1: dict, track2: dict) -> float:
    """
    Calculates a compatibility score (0-100) between two tracks based on BPM and Key.
    """
    score = 100.0
    
    # 1. BPM Penalty (More than 5% difference is harsh, more than 10% is very hard)
    min_bpm = max(min(track1["bpm"], track2["bpm"]), 1) # Prevent division by zero
    bpm_ratio = max(track1["bpm"], track2["bpm"]) / min_bpm
    bpm_diff_pct = (bpm_ratio - 1) * 100
    if bpm_diff_pct > 8:
        score -= (bpm_diff_pct * 3) # Heavy penalty
    else:
        score -= (bpm_diff_pct)
        
    # 2. Key Compatibility
    cam1 = get_camelot_key(track1["key"])
    cam2 = get_camelot_key(track2["key"])
    
    if cam1 != "Unknown" and cam2 != "Unknown":
        if is_camelot_compatible(cam1, cam2):
            score += 10 # Bonus for harmonic mixing
        else:
            score -= 45 # Clashing keys: enough to fall below the 60 cutoff on its own
            
    # 3. Energy Flow (prefer slight increases or keeping it steady)
    # Energy difference: if track2 is much lower energy than track1, it might kill the vibe,
    # though it depends on the desired curve. For a basic optimizer, we want smooth transitions.
    energy_diff = track2["energy"] - track1["energy"]
    if energy_diff < -0.1: 
        score -= 10 # Big energy drop
        
    return max(0, min(100, score))

def optimize_playlist_order(tracks: list) -> list:
    """
    Given a list of analyzed track dicts, sorts them to create the smoothest flow.
    Uses a simple greedy approach starting from the track with the lowest BPM/energy.
    """
    if not tracks:
        return []
        
    # Start with track that has lowest BPM
    unmixed = tracks.copy()
    current_track = min(unmixed, key=lambda x: x["bpm"])
    unmixed.remove(current_track)
    
    playlist = [current_track]
    
    while unmixed:
        # Find the best next track
        best_track = None
        best_score = -1
        
        for candidate in unmixed:
            score = calculate_transition_score(current_track, candidate)
            if score > best_score:
                best_score = score
                best_track = candidate
                
        playlist.append(best_track)
        unmixed.remove(best_track)
        current_track = best_track
        
    return playlist
