#!/usr/bin/env python3
"""Bake four periodic scalar noise fields. No raster artwork is used."""
from pathlib import Path
import numpy as np
n = 512
rng = np.random.default_rng(15021)
x = np.fft.fftfreq(n) * n
freq = np.hypot(x[:, None], x)
fields = []
for power, minimum, ceiling in [(1.58,4,221), (1.32,6,240), (1.92,3,17),(1.1,12,234)]:
    weights = 1 / np.maximum(freq, minimum)**power
    weights *= np.exp(-(freq / ceiling)**4)
    values = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * weights).real
    fields.append(np.clip(127.5+values/values.std()*42,0,255).astype(np.uint8))
Path('assets/fields.rgba').write_bytes(np.stack(fields, axis=2).tobytes())
