"""Find a mouth below the eyes, and open or close it, without painting by hand."""
import cv2
import numpy as np


def _face(eyes):
    """Middle between the eyes, a unit of size, and the head's tilt."""
    if len(eyes) == 1:
        eyes = [eyes[0], eyes[0]]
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


def beside(m, near, a):
    """Is this mouth about where the neutral picture has it? A lip's shadow or a nostril is not."""
    line, home = (m[1] + m[3]) / 2, (near[1] + near[3]) / 2
    return abs(line - home) < 0.3 * a and abs((m[0] + m[2]) - (near[0] + near[2])) / 2 < 0.4 * a


def _measure(x, y, ww, hh, odd, x0, y0):
    part = odd[y:y + hh, x:x + ww]
    ends = [np.nonzero(part[:, c])[0].mean() for c in (slice(0, max(2, ww // 10)), slice(-max(2, ww // 10), None))]
    left, right = y0 + y + ends[0], y0 + y + ends[1]
    line = (left + right) / 2
    return [round(x0 + x), round(left), round(x0 + x + ww), round(right), round(line - (y0 + y)), round(y0 + y + hh - line)]


def find_changed(img, base, eyes, near):
    """The mouth, from what is different from the neutral picture around its mouth. For pictures match.py laid on it."""
    _, _, a = _face(eyes)
    wide = max(near[2] - near[0], 0.35 * a)
    mx, my = (near[0] + near[2]) / 2, (near[1] + near[3]) / 2
    x0, x1 = max(int(mx - wide - 0.25 * a), 0), int(mx + wide + 0.25 * a)
    y0, y1 = max(int(my - 0.3 * a), 0), int(my + 0.55 * a)
    lab = lambda p: cv2.cvtColor(p[y0:y1, x0:x1, :3], cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([0.5, 1, 1])
    A, B = lab(img), lab(base)
    skin = np.median(A.reshape(-1, 3), 0)
    odd = ((np.linalg.norm(A - B, axis=2) > 9) & (np.linalg.norm(A - skin, axis=2) > 11)).astype(np.uint8)
    # the neutral's own closed line is gone when the mouth is open: only what is not skin now counts
    odd = cv2.morphologyEx(odd, cv2.MORPH_CLOSE, np.ones((max(3, int(a * 0.05)) | 1,) * 2, np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(odd, connectivity=8)
    best, score = None, 0
    for x, y, ww, hh, area in stats[1:]:
        if not 0.16 * a < ww < 1.3 * a or hh > ww * 1.5 or area < ww * 2:
            continue
        m = _measure(x, y, ww, hh, odd, x0, y0)
        s = ww * hh
        if beside(m, near, a) and s > score:
            best, score = m, s
    return best


def find_on_neutral(img, base, eyes, near):
    """The mouth of a picture that lies on the neutral one, whose mouth is at `near`; None when neither way finds one."""
    _, _, a = _face(eyes)
    m = find_mouth(img, eyes)
    if m and beside(m, near, a) and (is_open(img, m) or abs((m[1] + m[3]) - (near[1] + near[3])) / 2 <= 0.12 * a):
        return m
    # a thin thing lower down is the shadow under the lip: the real mouth is a wide grin that touches something
    m = find_changed(img, base, eyes, near)
    return m if m and m[4] + m[5] < 0.52 * a else None


def other_eye(eye, side, apart=1.45):
    """Where the second eye would be, when hair or a patch hides it."""
    wide = np.hypot(eye[2] - eye[0], eye[3] - eye[1]) * apart
    return [round(eye[0] + side * wide), eye[1], round(eye[2] + side * wide), eye[3], eye[4], eye[5]]


def _one_eye(img, eye):
    """A face with one eye to see: the mouth is on one side of it or the other; the wider find is the mouth."""
    for apart in (1.45, 1.9, 1.1, 2.6, 3.2):  # a turned head shows its eyes closer together or further apart
        got = [m for m in (find_mouth(img, [eye, other_eye(eye, side, apart)]) for side in (-1, 1)) if m]
        if got:
            return max(got, key=lambda m: m[2] - m[0])
    return None


def find_mouth(img, eyes):
    """[left x, left y, right x, right y, up, down] like an eye, or None when no mouth is plain to see."""
    if len(eyes) == 1:
        return _one_eye(img, eyes[0])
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
            m = _measure(*found, x0, y0)
            return _line_above(img, m, a, cx) or m
    return None


def teeth_above(img, m, eyes):
    """Bare teeth above what was found: then that was the shadow under the lip of a wide grin, not the mouth."""
    _, _, a = _face(eyes)
    mx, top = (m[0] + m[2]) / 2, min(m[1], m[3]) - m[4]
    box = img[max(int(top - 0.42 * a), 0): max(int(top - 0.02 * a), 1), max(int(mx - 0.25 * a), 0): int(mx + 0.25 * a), :3]
    if not box.size:
        return False
    lab = cv2.cvtColor(box, cv2.COLOR_RGB2LAB).astype(int)
    white = (lab[..., 0] > 200) & (np.hypot(lab[..., 1] - 128, lab[..., 2] - 128) < 11)
    return white.sum() > 0.02 * a * a


def is_open(img, m):
    """Whether the lips are apart: the dark part is thick. Lipstick, a curved smile or a shadow beside the line is not that."""
    x0, y0, x1, y1, up, down = m
    w = max(x1 - x0, 8)
    top, low = int(max(min(y0, y1) - up, 0)), int(max(y0, y1) + down + 1)
    if low - top <= 0.2 * w:
        return False
    head = top - max(top - int(w * 0.25), 0)
    lum = cv2.cvtColor(img[top - head:low, x0:x1, :3], cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32)
    skin = np.median(lum[:max(head - 2, 1)])
    return float(np.median((lum[head:, w // 5: w - w // 5] < 0.7 * skin).sum(0))) > 0.19 * w


def _line_above(img, m, a, cx):
    """The line of the lips above `m`, when `m` was only the shadow under the lower lip. It may run into folds or a beard."""
    x0, x1 = max(int(cx - 0.5 * a), 0), int(cx + 0.5 * a)
    low = int(min(m[1], m[3]) - m[4]) - 1
    y0 = max(low - int(0.33 * a), 0)
    box = img[y0:low, x0:x1]
    if min(box.shape[:2]) < 6:
        return None
    lum = cv2.cvtColor(box[..., :3], cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32)
    dark = ((lum < np.median(lum) - 38) & (box[..., 3] > 200)).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((3, max(3, int(a * 0.08)) | 1), np.uint8))
    n, parts, stats, _ = cv2.connectedComponentsWithStats(dark, connectivity=8)
    best = None
    for k in range(1, n):
        own = parts == k
        cols = np.nonzero(own.any(0))[0]
        if len(cols) < 0.36 * a:
            continue
        ys = np.arange(own.shape[0])[:, None]
        mid = (own * ys).sum(0)[cols] / own.sum(0)[cols]
        # folds and a beard at the ends climb or fall away from the line: only the part that runs along is the mouth
        core = np.abs(cols - (cx - x0)) < 0.3 * a
        if core.sum() < 0.3 * a:
            continue
        fit = np.polyfit(cols[core], mid[core], 2)
        good = np.abs(mid - np.polyval(fit, cols)) < 0.05 * a
        if good[core].mean() < 0.8 or abs(fit[0]) * (0.3 * a) ** 2 > 0.14 * a:
            continue
        tall = own.sum(0)[cols]
        keep = cols[good & (tall < 0.3 * a)]
        if len(keep) < 0.36 * a or np.median(tall[core]) > 0.13 * a:  # a nose is thicker
            continue
        l, r = int(keep.min()), int(keep.max())
        if r - l < 1.12 * (m[2] - m[0]):  # lips are wider than their shadow; a nose is not wider than lips
            continue
        trim = max(0, (r - l) - int(0.78 * a)) // 2
        l, r = l + trim, r - trim
        line = np.polyval(fit, [l, r])
        half = float(np.median(tall[core])) / 2 + 2
        # what matters is where it is lowest: the nearest line above the shadow
        if best is None or mid[core].mean() > best[0]:
            best = mid[core].mean(), [x0 + l, round(y0 + line[0]), x0 + r, round(y0 + line[1]), round(half + max(0, line.mean() - np.polyval(fit, (l + r) / 2))), round(half + max(0, np.polyval(fit, (l + r) / 2) - line.mean()))]
    return best and best[1]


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
    if is_open(img, m):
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
