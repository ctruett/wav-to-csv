# -*- coding: utf-8 -*-
"""
BMCL BAEKSUWHAN
@author: lukious
"""

import argparse
import sys, os, os.path, glob
from scipy.io import wavfile
import numpy as np
import pandas as pd

DB_OFFSET = 24.0
TRIM_DB_BELOW_PEAK = 60.0  # trim leading/trailing bins >60 dB below peak
DEFAULT_SMOOTHING = '1/3'
MAX_SMOOTHING_FRACTION = 16
SMOOTHING_ALIASES = {
    '1': '1/1',
    '1-octave': '1/1',
    'half': '1/2',
    'third': '1/3',
    'fifth': '1/5',
    'none': ('no smoothing', None),
    'no': ('no smoothing', None),
    'off': ('no smoothing', None),
}
WAV_DIR = './input'
OUTPUT_DIR = './output'


def fft_magnitude(samples):
    n = samples.shape[0]
    spec = np.fft.rfft(samples, axis=0)
    mag = np.abs(spec) / n
    if mag.ndim == 1:
        mag[1:-1] *= 2.0
    else:
        mag[1:-1, :] *= 2.0
    return mag


def fractional_octave_smooth_freq(amp, freqs, fraction):
    n = amp.shape[0]
    half = 2.0 ** (1.0 / (2.0 * fraction))
    out = np.empty_like(amp)
    for i in range(n):
        f = freqs[i]
        if f <= 0:
            out[i] = amp[i]
            continue
        f_lo = f / half
        f_hi = f * half
        lo = np.searchsorted(freqs, f_lo, side='left')
        hi = np.searchsorted(freqs, f_hi, side='right')
        if hi <= lo:
            out[i] = amp[i]
        else:
            out[i] = amp[lo:hi].mean()
    return out


def smooth_columns(amp, freqs, fraction):
    if fraction is None:
        return amp
    if amp.ndim == 1:
        return fractional_octave_smooth_freq(amp, freqs, fraction)
    return np.column_stack([fractional_octave_smooth_freq(amp[:, i], freqs, fraction) for i in range(amp.shape[1])])


def process(path, smoothing_label, smoothing_fraction):
    filename = os.path.basename(path)
    stem = filename[:-4]
    print('Processing ' + filename)
    print('  Smoothing: ' + smoothing_label)

    samrate, data = wavfile.read(path)

    if np.issubdtype(data.dtype, np.integer):
        full_scale = float(np.iinfo(data.dtype).max)
        samples = data.astype(np.float64) / full_scale
    else:
        samples = data.astype(np.float64)

    mag = fft_magnitude(samples)
    freqs = np.fft.rfftfreq(samples.shape[0], d=1.0 / samrate)

    mag = smooth_columns(mag, freqs, smoothing_fraction)

    tiny = np.finfo(np.float64).tiny
    safe = np.where(mag > 0, mag, tiny)
    db = 20.0 * np.log10(safe) + DB_OFFSET

    per_bin_mag = mag.max(axis=1) if mag.ndim > 1 else mag
    threshold = per_bin_mag.max() * (10 ** (-TRIM_DB_BELOW_PEAK / 20.0))
    above = np.where(per_bin_mag > threshold)[0]
    if above.size:
        sl = slice(above[0], above[-1] + 1)
        db = db[sl]
        freqs = freqs[sl]

    wavData = pd.DataFrame(db, index=freqs)

    if len(wavData.columns) == 2:
        print('  Stereo')
        wavData.columns = ['L', 'R']
        left_path = os.path.join(OUTPUT_DIR, stem + "_L.csv")
        right_path = os.path.join(OUTPUT_DIR, stem + "_R.csv")
        pd.DataFrame(wavData['L']).to_csv(left_path, mode='w', float_format='%.4f', header=False)
        pd.DataFrame(wavData['R']).to_csv(right_path, mode='w', float_format='%.4f', header=False)
        print('  Saved ' + left_path + ', ' + right_path)
    elif len(wavData.columns) == 1:
        print('  Mono')
        wavData.columns = ['M']
        output_path = os.path.join(OUTPUT_DIR, stem + ".csv")
        wavData.to_csv(output_path, mode='w', float_format='%.4f', header=False)
        print('  Saved ' + output_path)
    else:
        print('  Multi channel (' + str(len(wavData.columns)) + ')')
        output_path = os.path.join(OUTPUT_DIR, stem + ".csv")
        wavData.to_csv(output_path, mode='w', float_format='%.4f', header=False)
        print('  Saved ' + output_path)


def smoothing_choice(value):
    normalized = value.strip().lower().replace('-', '/')
    alias = SMOOTHING_ALIASES.get(normalized)
    if isinstance(alias, tuple):
        return alias
    if alias:
        normalized = alias

    parts = normalized.split('/')
    if len(parts) == 2 and parts[0] == '1' and parts[1].isdigit():
        fraction = int(parts[1])
        if 1 <= fraction <= MAX_SMOOTHING_FRACTION:
            label = '1 octave' if fraction == 1 else '1/' + str(fraction) + ' octave'
            return label, float(fraction)

    raise argparse.ArgumentTypeError(
        'choose 1, 1/2 through 1/16, or none'
    )


def parse_args():
    parser = argparse.ArgumentParser(description='Convert .wav files to frequency-response CSV files.')
    parser.add_argument(
        '--smoothing',
        default=DEFAULT_SMOOTHING,
        type=smoothing_choice,
        metavar='CHOICE',
        help='smoothing amount: 1, 1/2 through 1/16, or none (default: 1/3)',
    )
    return parser.parse_args()


def main():
    args = parse_args()
    smoothing_label, smoothing_fraction = args.smoothing

    if not os.path.isdir(WAV_DIR):
        print('WARNING!! ' + WAV_DIR + ' directory not found')
        sys.exit()

    paths = sorted(glob.glob(os.path.join(WAV_DIR, '*.wav')))
    if not paths:
        print('No .wav files found in ' + WAV_DIR)
        sys.exit()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for path in paths:
        process(path, smoothing_label, smoothing_fraction)

    print('Done.')


if __name__ == '__main__':
    main()
