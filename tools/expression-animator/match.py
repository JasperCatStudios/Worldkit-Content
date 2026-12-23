"""Make an edited expression sit exactly on the neutral picture.

An image model never gives the same picture back: the hair, clothes and outline shift a little in every edit, and they would swim
when WorldKit changes the face. So each picture is lined up with the neutral one, its colours are evened out, and only the parts of
the FACE that changed are carried over. Everything else stays the neutral picture's own.
"""
import cv2
import numpy as np


def _flat(img):
    """RGBA on plain grey, as RGB."""
    a = img[..., 3:].astype(np.float32) / 255
    return (img[..., :3] * a + 128 * (1 - a)).astype(np.uint8)


def _lab(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([0.6, 1, 1])


def _middle(eyes):
    mid = sorted(((v[0] + v[2]) / 2, (v[1] + v[3]) / 2) for v in eyes)
    apart = np.hypot(mid[1][0] - mid[0][0], mid[1][1] - mid[0][1])
    apart = max(apart, 1.45 * max(np.hypot(v[2] - v[0], v[3] - v[1]) for v in eyes))
    return (mid[0][0] + mid[1][0]) / 2, (mid[0][1] + mid[1][1]) / 2, apart


def face_area(shape, eyes, grow=1.0):
    """1 inside the face, 0 outside: from above the brows to the chin."""
    cx, cy, a = _middle(eyes)
    area = np.zeros(shape[:2], np.uint8)
    cv2.ellipse(area, (round(cx), round(cy + 0.42 * a)), (round(1.3 * a * grow), round(1.5 * a * grow)), 0, 0, 360, 1, -1)
    return area


def line_up(edit, base, area):
    """The edit moved, turned and scaled onto the neutral, and how much that was; the face itself is not looked at."""
    a, b = cv2.cvtColor(_flat(edit), cv2.COLOR_RGB2GRAY), cv2.cvtColor(_flat(base), cv2.COLOR_RGB2GRAY)
    sift = cv2.SIFT_create(3000)
    ka, da = sift.detectAndCompute(a, None)
    kb, db = sift.detectAndCompute(b, (1 - area).astype(np.uint8) * 255)
    if da is None or db is None or len(ka) < 20 or len(kb) < 20:
        return edit, None
    pairs = [m for m, n in (p for p in cv2.BFMatcher().knnMatch(da, db, k=2) if len(p) == 2) if m.distance < 0.75 * n.distance]
    if len(pairs) < 20:
        return edit, None
    M, good = cv2.estimateAffinePartial2D(np.float32([ka[m.queryIdx].pt for m in pairs]), np.float32([kb[m.trainIdx].pt for m in pairs]),
                                          method=cv2.RANSAC, ransacReprojThreshold=3, maxIters=5000, confidence=0.999)
    if M is None or good.sum() < 20:
        return edit, None
    h, w = base.shape[:2]
    scale = float(np.hypot(M[0, 0], M[1, 0]))
    corners = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
    moved = float(np.abs(corners @ M[:, :2].T + M[:, 2] - corners).max())
    if moved < 0.35:
        return edit, (scale, moved, M)
    pm = edit.astype(np.float32)
    pm[..., :3] *= pm[..., 3:] / 255
    pm = cv2.warpAffine(pm, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    alpha = np.clip(pm[..., 3:], 0, 255)
    rgb = np.where(alpha > 0.5, pm[..., :3] * 255 / np.maximum(alpha, 0.5), 0)
    return np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype(np.uint8), (scale, moved, M)


def even_out(edit, base, area):
    """The edit with the neutral's colours: fitted on what did not change."""
    both = (edit[..., 3] > 240) & (base[..., 3] > 240)
    A, B = cv2.GaussianBlur(edit[..., :3], (0, 0), 2).astype(np.float32), cv2.GaussianBlur(base[..., :3], (0, 0), 2).astype(np.float32)
    near = both & (np.abs(A - B).max(2) < 45)
    inside = near & (area > 0)
    use = inside if inside.sum() > 3000 else near
    if use.sum() < 500:
        return edit
    out = edit.copy()
    for c in range(3):
        x, y = A[..., c][use], B[..., c][use]
        gain, add = np.polyfit(x, y, 1)
        for _ in range(3):  # leave out what the expression changed
            off = np.abs(y - (gain * x + add))
            keep = off <= max(np.percentile(off, 70), 1)
            gain, add = np.polyfit(x[keep], y[keep], 1)
        if not 0.8 < gain < 1.25:
            gain, add = 1.0, float(np.median(y - x))
        out[..., c] = np.clip(edit[..., c] * gain + add, 0, 255).round()
    return out


def clean_edge(img):
    """Cutting out the background leaves a coloured fringe on the outline (often red): give it the colour found just inside."""
    a = img[..., 3]
    inner = cv2.erode((a > 250).astype(np.uint8), np.ones((9, 9), np.uint8), borderValue=1) > 0
    rim = (a > 0) & ~inner
    lab = cv2.cvtColor(img[..., :3], cv2.COLOR_RGB2LAB)
    k = np.ones((91, 91), np.uint8)
    known = cv2.dilate(inner.astype(np.uint8), k) > 0
    for c in (1, 2):
        v = lab[..., c]
        low = cv2.erode(np.where(inner, v, 255).astype(np.uint8), k).astype(int) - 4
        high = cv2.dilate(np.where(inner, v, 0).astype(np.uint8), k).astype(int) + 4
        lab[..., c] = np.where(rim & known, np.clip(v.astype(int), np.minimum(low, high), high).clip(0, 255), v).astype(np.uint8)
    out = img.copy()
    out[..., :3] = np.where(rim[..., None], cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), img[..., :3])
    out[a == 0, :3] = 0
    return out


def moved_eyes(eyes, M):
    """Eye measurements of a picture that line_up moved."""
    k = float(np.hypot(M[0, 0], M[1, 0]))
    at = lambda x, y: [round(float(v)) for v in M[:, :2] @ [x, y] + M[:, 2]]
    return [[*at(e[0], e[1]), *at(e[2], e[3]), round(e[4] * k), round(e[5] * k)] for e in eyes]


def match(edit, base, eyes):
    """(picture, what was found). found: ok, why, moved, scale, outside (share of the picture outside the face that differs)."""
    if edit.shape != base.shape:
        edit = cv2.resize(edit, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
    area = face_area(base.shape, eyes)
    lined, how = line_up(edit, base, area)
    found = {"ok": False, "why": "", "scale": how[0] if how else None, "moved": how[1] if how else None, "matrix": how[2] if how else None, "outside": 1.0}
    if how is None:
        found["why"] = "It could not be lined up with neutral: the pose or the framing is another one."
        return edit, found
    even = even_out(lined, base, area)
    seen = base[..., 3] > 128
    A, B = _lab(cv2.GaussianBlur(_flat(even), (0, 0), 2.2)), _lab(cv2.GaussianBlur(_flat(base), (0, 0), 2.2))
    # a line that moved by a pixel is no change: compare with the neutral's own surroundings
    lo, hi = cv2.erode(B, np.ones((5, 5))), cv2.dilate(B, np.ones((5, 5)))
    diff = np.linalg.norm(np.maximum(0, np.maximum(lo - A, A - hi)), axis=2)
    around = face_area(base.shape, eyes, 1.12) == 0
    found["outside"] = float((diff > 14)[seen & around].mean())
    if found["outside"] > 0.06:
        found["why"] = "More than the face changed: hands, another pose, or the character is closer or further away."
        return edit, found
    plain = np.linalg.norm(A - B, axis=2)
    odd = ((plain > 7) & (area > 0) & seen).astype(np.uint8)
    unit = _middle(eyes)[2]
    odd = cv2.morphologyEx(odd, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = max(3, int(unit * 0.09)) | 1
    odd = cv2.morphologyEx(odd, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, parts, stats, _ = cv2.connectedComponentsWithStats(odd, connectivity=8)
    keep = np.isin(parts, [i for i in range(1, n) if stats[i][4] > (unit * 0.06) ** 2]).astype(np.uint8)
    grow = max(3, int(unit * 0.07)) | 1
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    soft = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), max(1.0, unit * 0.02))
    edge = cv2.GaussianBlur(cv2.erode(area, np.ones((grow, grow), np.uint8)).astype(np.float32), (0, 0), max(1.5, unit * 0.04))
    soft = (soft * edge * (even[..., 3] / 255.0))[..., None]
    out = base.copy()
    out[..., :3] = np.clip(even[..., :3] * soft + base[..., :3] * (1 - soft), 0, 255).round()
    found["ok"] = True
    if keep.sum() < (unit * 0.1) ** 2:
        found["why"] = "It looks the same as neutral."
    return out, found
