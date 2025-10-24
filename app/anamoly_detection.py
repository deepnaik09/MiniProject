import numpy as np
def detect_anomaly(series):
    # Rolling z-score for anomaly detection in sensor values
    mean = np.mean(series[-10:])
    std = np.std(series[-10:])
    return abs(series[-1] - mean) > 3 * std
