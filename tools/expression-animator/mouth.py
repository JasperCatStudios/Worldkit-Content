"""Find a mouth below the eyes, and open or close it, without painting by hand."""
import cv2
import numpy as np


def _face(eyes):
    """Middle between the eyes, a unit of size, and the head's tilt."""
    mid = sorted(((v[0] + v[2]) / 2, (v[1] + v[3]) / 2) for v in eyes)
    dx, dy = mid[1][0] - mid[0][0], mid[1][1] - mid[0][1]
    unit = max(np.hypot(dx, dy), 1.45 * max(np.hypot(v[2] - v[0], v[3] - v[1]) for v in eyes))
    return (mid[0][0] + mid[1][0]) / 2, (mid[0][1] + mid[1][1]) / 2, unit


def _look(lab, skin, box, limit, a, cx):
    """The widest thing near the middle that is not skin and stands free of hair, jaw and hands."""
    h, w = lab.shape[:2]
    odd = ((np.linalg.norm(lab - skin, axis=2) > limit) & (box[..., 3] > 200)).astype(np.uint8)
    odd = cv2.morphologyEx(odd, cv2.MORPH_CLOSE, np.ones((3, max(3, int(a * 0.06)) | 1), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(odd, connectivity=8)
    best, score = None, 0
    for x, y, ww, hh, area in stats[1:]:
        if x <= 0 or y <= 0 or x + ww >= w or y + hh >= h:
            continue  # hair, jaw, collar or a hand running out of the window
        if not 0.16 * a < ww < 1.15 * a or hh > ww * 1.5:
            continue
        off = abs(x + ww / 2 - cx) / a
        if off > 0.4:
            continue
        s = ww * (1 - off)
        if s > score:
            best, score = (x, y, ww, hh, odd), s
    return best


def find_mouth(img, eyes):
    """[left x, left y, right x, right y, up, down] like an eye, or None when no mouth is plain to see."""
    if len(eyes) != 2:
        return None
    cx, cy, a = _face(eyes)
    x0, x1, y0, y1 = int(cx - 0.75 * a), int(cx + 0.85 * a), int(cy + 0.35 * a), int(cy + 1.6 * a)
    x0, y0 = max(x0, 0), max(y0, 0)
    box = img[y0:y1, x0:x1]
    if min(box.shape[:2]) < 12:
        return None
    lab = cv2.cvtColor(box[..., :3], cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([0.5, 1, 1])
    # skin is the commonest colour in the middle of the face
    h, w = lab.shape[:2]
    mid = lab[: int(h * 0.8), int(w * 0.25): int(w * 0.75)].reshape(-1, 3)
    skin = np.median(mid, 0)
    for limit in (13, 20, 28):
        found = _look(lab, skin, box, limit, a, cx - x0)
        if found:
            x, y, ww, hh, odd = found
            break
    else:
        return None
    part = odd[y:y + hh, x:x + ww]
    ends = [np.nonzero(part[:, c])[0].mean() for c in (slice(0, max(2, ww // 10)), slice(-max(2, ww // 10), None))]
    left, right = y0 + y + ends[0], y0 + y + ends[1]
    line = (left + right) / 2
    return [round(x0 + x), round(left), round(x0 + x + ww), round(right), round(line - (y0 + y)), round(y0 + y + hh - line)]


def is_open(m):
    return (m[4] + m[5]) > 0.36 * (m[2] - m[0])


def speak(img, m, amount):
    """A copy of RGBA `img` with the mouth moved: a shut mouth opens, an open one closes by `amount` (0..1)."""
    x0, y0, x1, y1, up, down = m
    w = max(x1 - x0, 8)
    pad = int(w * 0.9) + 8
    bx0, bx1 = max(x0 - pad, 0), min(x1 + pad, img.shape[1])
    by0, by1 = max(min(y0, y1) - up - pad, 0), min(max(y0, y1) + down + pad, img.shape[0])
    roi = img[by0:by1, bx0:bx1].astype(np.float32)
    gx, gy = np.meshgrid(np.arange(bx0, bx1, dtype=np.float32), np.arange(by0, by1, dtype=np.float32))
    mx = (x0 + x1) / 2
    t = (gx - mx) / (w / 2)
    out = img.copy()
    if is_open(m):
        # squeeze it from top to bottom; the skin between it and the jaw stretches, and the jaw stays where it is
        top, line = min(y0, y1) - up, (y0 + y1) / 2
        low = max(y0, y1) + down
        lab = cv2.cvtColor(roi[..., :3].astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([0.5, 1, 1])
        around = lab[int(max(top - by0 - w * 0.2, 0)): int(max(top - by0 - 1, 4)), pad:-pad].reshape(-1, 3)  # skin, just above the mouth
        odd = (np.linalg.norm(lab - np.median(around, 0), axis=2) > 24) | (roi[..., 3] < 200)
        # the jaw is what is not skin and runs out of the picture's cut or is wider than the mouth
        n, parts, stats, _ = cv2.connectedComponentsWithStats(odd.astype(np.uint8), connectivity=8)
        own = parts[int(max(top - by0, 0)): int(low - by0) + 1, int(x0 - bx0): int(x1 - bx0)]
        own = np.bincount(own[own > 0], minlength=n).argmax() if (own > 0).any() else 0
        H, W = odd.shape
        jaw = np.isin(parts, [k for k in range(1, n) if k != own and (stats[k][2] > w * 1.15 or stats[k][0] <= 0 or stats[k][0] + stats[k][2] >= W or stats[k][1] + stats[k][3] >= H)])
        jaw[: int(line - by0)] = False
        cols = t[0]
        lip = line + (low - line) * np.sqrt(np.clip(1 - (cols / 1.15) ** 2, 0, 1))  # the mouth's lower edge, by column
        room = np.where(jaw.any(0), jaw.argmax(0) + by0, low + w * 0.75) - 1 - lip
        room = np.clip(cv2.erode(room.astype(np.float32)[None], np.ones((1, max(3, int(w * 0.08)) | 1), np.uint8))[0], 0.5, w * 0.75)
        side = np.clip((1.25 - np.abs(cols)) / 0.4, 0, 1)
        lost = np.minimum((lip - top) * 0.55, room * 1.8) * side * side * (3 - 2 * side) * amount
        lost = cv2.GaussianBlur(lost.astype(np.float32)[None], (0, 0), max(w * 0.1, 0.8), borderType=cv2.BORDER_REPLICATE)[0]
        moved = np.where(gy < top, 0, np.where(gy < lip - lost, (gy - top) * lost / np.maximum(lip - top - lost, 1),
                         lost * np.clip(1 - (gy - lip + lost) / (room + lost), 0, 1)))
        side = 1
        warp = cv2.remap(roi, gx - bx0, gy - by0 + (moved * side).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        out[by0:by1, bx0:bx1] = np.clip(warp, 0, 255).round().astype(np.uint8)
        return out
    # a shut mouth: follow its line, part the lips there, and lower the skin below it
    lum = roi[..., :3].mean(2)
    cols = np.arange(max(x0, bx0), min(x1, bx1))
    a, b = max(min(y0, y1) - up - 1 - by0, 0), max(y0, y1) + down + 2 - by0
    darkest = a + np.argmin(cv2.GaussianBlur(lum, (3, 3), 0)[a:b][:, cols - bx0], axis=0) + by0
    tc = (cols - mx) / (w / 2)
    fit = np.polyfit(tc, darkest, 2)
    fit = np.polyfit(tc, np.where(abs(darkest - np.polyval(fit, tc)) < w * 0.06, darkest, np.polyval(fit, tc)), 2)
    line = np.polyval(fit, t)
    reach = 0.72  # the opening is narrower than the line, as when speaking
    shape = np.sqrt(np.clip(1 - (t / reach) ** 2, 0, 1))
    gap = w * 0.30 * amount * shape
    lift = gap * 0.22
    drop = gap - lift
    soft = np.clip(1 - (gy - line - drop) / (w * 0.9), 0, 1)
    soft_up = np.clip(1 - (line - lift - gy) / (w * 0.35), 0, 1)
    src = np.where(gy > line, gy - drop * soft, gy + lift * soft_up)
    ss = 4
    warp = cv2.remap(roi, gx - bx0, (src - by0).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    big = cv2.resize(np.clip(warp, 0, 255), None, fx=ss, fy=ss, interpolation=cv2.INTER_CUBIC)
    X = np.linspace(-reach, reach, 60)
    ly = np.polyval(fit, X); g = w * 0.30 * amount * np.sqrt(np.clip(1 - (X / reach) ** 2, 0, 1))
    px = (mx + X * w / 2 - bx0 + 0.5) * ss
    upper = np.stack([px, (ly - g * 0.22 - by0 + 0.5) * ss], 1); lower = np.stack([px, (ly + g * 0.78 - by0 + 0.5) * ss], 1)
    hole = np.zeros(big.shape[:2], np.uint8)
    pts = np.round(np.vstack([upper, lower[::-1]]) * 16).astype(np.int32)
    cv2.fillPoly(hole, [pts], 255, cv2.LINE_AA, 4)
    ink = roi[darkest.astype(int) - by0, cols - bx0, :3]
    ink = np.percentile(ink, 25, axis=0) * 0.75
    skin = np.median(roi[: max(4, int(pad * 0.5)), :, :3].reshape(-1, 3), 0)
    inside = np.float32([120, 48, 52]) * 0.75 + skin * 0.12
    tongue = np.float32([196, 104, 104]) * 0.8 + skin * 0.15
    paint = np.empty(big.shape[:2] + (3,), np.float32); paint[:] = inside
    c = (int(px.mean() * 16), int((lower[30, 1] + g.max() * ss * 0.12) * 16))
    cv2.ellipse(paint, c, (int(w * 0.23 * ss * 16), int(g.max() * ss * 0.42 * 16)), 0, 0, 360, tongue.tolist(), -1, cv2.LINE_AA, 4)
    k = (hole / 255.0)[..., None].astype(np.float32)
    big[..., :3] = big[..., :3] * (1 - k) + paint * k
    edge = np.zeros(big.shape[:2], np.uint8)
    thick = max(1.0, w * 0.02) * ss
    cv2.polylines(edge, [np.round(upper * 16).astype(np.int32)], False, 255, int(thick * 1.3), cv2.LINE_AA, 4)
    cv2.polylines(edge, [np.round(lower * 16).astype(np.int32)], False, 255, max(1, int(thick * 0.8)), cv2.LINE_AA, 4)
    k = (edge / 255.0)[..., None].astype(np.float32)
    big[..., :3] = big[..., :3] * (1 - k) + ink * k
    small = cv2.resize(big, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_AREA)
    # only where something moved, so the rest of the picture stays exactly as it was
    near = np.clip(1.25 - np.abs(t), 0, 0.25) / 0.25
    res = roi * (1 - near[..., None]) + small * near[..., None]
    out[by0:by1, bx0:bx1, :3] = np.clip(res[..., :3], 0, 255).round().astype(np.uint8)
    return out
