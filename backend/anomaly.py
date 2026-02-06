import pandas as pd
import numpy as np

def detect_anomalies(df, col='airspeed', z_thresh=3.0):
    """Return list of (start_index, end_index) for anomalous segments."""
    vals = df[col].astype(float)
    z = (vals - vals.mean()) / (vals.std() + 1e-12)
    anomalies = np.where(np.abs(z) > z_thresh)[0]
    segs = []
    if anomalies.size == 0:
        return segs
    # group contiguous indices into segments
    start = anomalies[0]
    prev = anomalies[0]
    for idx in anomalies[1:]:
        if idx - prev > 1:
            segs.append((start, prev))
            start = idx
        prev = idx
    segs.append((start, prev))
    return segs
