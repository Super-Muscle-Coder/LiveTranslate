"""Whisper log-mel (80 bins) in pure numpy, so the measuring process never imports torch.

Matches transformers.WhisperFeatureExtractor (verified by verify_logmel.py in a separate
process; tolerance 1e-3 absolute).
"""
import numpy as np

SR, N_FFT, HOP, N_MELS, CHUNK = 16000, 400, 160, 80, 30


def _hz_to_mel(f):
    f = np.asarray(f, dtype=np.float64)
    mels = f / (200.0 / 3)
    log_t, step = 1000.0, np.log(6.4) / 27.0
    return np.where(f >= log_t, 15.0 + np.log(np.maximum(f, 1e-9) / log_t) / step, mels)


def _mel_to_hz(m):
    m = np.asarray(m, dtype=np.float64)
    freqs = (200.0 / 3) * m
    log_t, step = 15.0, np.log(6.4) / 27.0
    return np.where(m >= log_t, 1000.0 * np.exp(step * (m - log_t)), freqs)


def mel_filters():
    fft_freqs = np.linspace(0, SR / 2, 1 + N_FFT // 2)
    pts = _mel_to_hz(np.linspace(_hz_to_mel(0.0), _hz_to_mel(SR / 2), N_MELS + 2))
    fdiff = np.diff(pts)
    ramps = pts[:, None] - fft_freqs[None, :]
    lower = -ramps[:-2] / fdiff[:-1, None]
    upper = ramps[2:] / fdiff[1:, None]
    fb = np.maximum(0, np.minimum(lower, upper))
    fb *= (2.0 / (pts[2:N_MELS + 2] - pts[:N_MELS]))[:, None]  # slaney norm
    return fb.astype(np.float32)  # (80, 201)


_FB = mel_filters()
_WIN = np.hanning(N_FFT + 1)[:-1].astype(np.float32)  # periodic hann


def log_mel(audio):
    """audio: float32 mono 16 kHz. Returns (1, 80, 3000) float32 for a 30 s window."""
    x = np.zeros(CHUNK * SR, dtype=np.float32)
    n = min(len(audio), len(x))
    x[:n] = audio[:n]
    x = np.pad(x, N_FFT // 2, mode="reflect")
    n_frames = 1 + (len(x) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(n_frames)[:, None]
    spec = np.fft.rfft(x[idx] * _WIN, axis=1)
    power = (spec.real ** 2 + spec.imag ** 2)[:-1].T  # drop last frame -> (201, 3000)
    mel = _FB @ power.astype(np.float32)
    ls = np.log10(np.maximum(mel, 1e-10))
    ls = np.maximum(ls, ls.max() - 8.0)
    return ((ls + 4.0) / 4.0).astype(np.float32)[None]
