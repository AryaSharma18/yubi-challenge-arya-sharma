"""Vectorised pricing of many bonds at once (NumPy). Inputs are per-bond arrays."""
import numpy as np

def dirty_batch(coupon_rate, n_remaining, w, freq, y):
    """coupon_rate, y: annual decimals; n_remaining: coupons left; w: fraction of period to next coupon."""
    coupon_rate = np.asarray(coupon_rate, float); y = np.asarray(y, float)
    n = np.asarray(n_remaining, int); w = np.asarray(w, float)
    c = coupon_rate * 100 / freq
    k = np.arange(int(n.max()))[None, :]
    mask = k < n[:, None]
    amounts = np.where(mask, c[:, None], 0.0)
    amounts[np.arange(len(n)), n - 1] += 100.0
    base = 1 + y / freq
    return (amounts / base[:, None] ** (w[:, None] + k)).sum(axis=1)
