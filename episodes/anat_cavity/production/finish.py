"""Camera finish applied to every plate: bloom, slight lateral colour, vignette, sensor grain and a mild unsharp mask."""
import numpy as np
import cv2

def camera_finish(rgb, seed=0, grain=.4, sharp=.75):
    a = np.asarray(rgb, dtype=np.float32) / 255.; h, w = a.shape[:2]; s = w / 1080.
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    hot = np.clip(lum - .78, 0, 1)[..., None] * a
    a = a + .28 * cv2.GaussianBlur(hot, (0, 0), 9 * s) + .07 * cv2.GaussianBlur(hot, (0, 0), 30 * s)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = w / 2, h / 2
    for ch, k in ((0, 1.0018), (2, .9982)):
        a[..., ch] = cv2.remap(a[..., ch], cx + (xx - cx) / k, cy + (yy - cy) / k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    r2 = ((xx - cx) / (w * .5)) ** 2 * .45 + ((yy - cy) / (h * .5)) ** 2 * .55
    a *= (1 - .20 * r2)[..., None]
    a = np.clip(a, 0, 1); a = a * a * (3 - 2 * a) * .35 + a * .65          # gentle contrast
    g = a.mean(-1, keepdims=True); a = np.clip(g + (a - g) * 1.08, 0, 1)
    rng = np.random.default_rng(seed)
    sig = (.011 + .020 * (1 - np.clip(lum, 0, 1)))[..., None] * grain
    ln = cv2.GaussianBlur(rng.standard_normal((h, w, 1)).astype(np.float32), (0, 0), max(.55 * s, .4))[..., None] * 1.9
    cn = cv2.GaussianBlur(rng.standard_normal((h, w, 3)).astype(np.float32), (0, 0), max(1.1 * s, .6)) * 2.2
    a = a + sig * ln + .45 * sig * cn
    blur = cv2.GaussianBlur(a, (0, 0), 1.2 * s); a = a + sharp * (a - blur)
    return np.uint8(np.clip(a, 0, 1) * 255 + .5)
