"""A small QR code encoder (byte mode, error correction level M, versions 1 to 6), so a
tablet can scan the address of a game served on the home network. No dependencies."""

# (total codewords, EC codewords per block, number of blocks) for level M, versions 1-6
_TABLE = {1: (26, 10, 1), 2: (44, 16, 1), 3: (70, 26, 1), 4: (100, 18, 2), 5: (134, 24, 2), 6: (172, 16, 4)}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}

_EXP = [0] * 512
_LOG = [0] * 256
_v = 1
for _i in range(255):
    _EXP[_i] = _v
    _LOG[_v] = _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _ec(data, n):
    """Reed-Solomon error correction codewords."""
    gen = [1]
    for i in range(n):
        nxt = [0] * (len(gen) + 1)
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _mul(c, _EXP[i])
        gen = nxt
    rem = list(data) + [0] * n
    for i in range(len(data)):
        f = rem[i]
        if f:
            for j in range(1, len(gen)):
                rem[i + j] ^= _mul(gen[j], f)
    return rem[len(data):]


def _codewords(text):
    data = text.encode("utf-8")
    for ver in range(1, 7):
        total, ecn, blocks = _TABLE[ver]
        cap = total - ecn * blocks
        if len(data) + 2 <= cap:
            break
    else:
        raise ValueError("text too long for a QR code: %r" % text)
    bits = [0, 1, 0, 0] + [(len(data) >> i) & 1 for i in range(7, -1, -1)]
    for b in data:
        bits += [(b >> i) & 1 for i in range(7, -1, -1)]
    bits += [0] * min(4, cap * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    words = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(words) < cap:
        words.append(pad)
        pad ^= 0xEC ^ 0x11
    size = cap // blocks                      # all blocks are the same size up to version 6
    data_blocks = [words[i * size:(i + 1) * size] for i in range(blocks)]
    ec_blocks = [_ec(b, ecn) for b in data_blocks]
    out = [b[i] for i in range(size) for b in data_blocks]
    out += [b[i] for i in range(ecn) for b in ec_blocks]
    return ver, out


_MASKS = [
    lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0, lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
]


def matrix(text):
    """The QR code for text as a list of rows of booleans (True = dark), without quiet zone."""
    ver, words = _codewords(text)
    n = ver * 4 + 17
    m = [[False] * n for _ in range(n)]
    fixed = [[False] * n for _ in range(n)]

    def put(x, y, dark):
        m[y][x] = dark
        fixed[y][x] = True

    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):           # finders and separators
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < n and 0 <= y < n:
                    d = max(abs(dx), abs(dy))
                    put(x, y, d != 2 and d != 4)
    for i in range(n):                                          # timing
        if not fixed[6][i]:
            put(i, 6, i % 2 == 0)
        if not fixed[i][6]:
            put(6, i, i % 2 == 0)
    al = _ALIGN[ver]
    for ay in al:                                               # alignment
        for ax in al:
            if fixed[ay][ax]:
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    put(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)
    for i in range(9):                                          # reserve format areas
        for x, y in ((8, i), (i, 8)):
            if not fixed[y][x]:
                put(x, y, False)
    for i in range(8):
        put(n - 1 - i, 8, False)
        put(8, n - 1 - i, False)
    put(8, n - 8, True)                                         # dark module

    bits = [(w >> i) & 1 for w in words for i in range(7, -1, -1)]
    k = 0
    right = n - 1
    while right >= 1:                                           # zigzag data placement
        if right == 6:
            right = 5
        for vert in range(n):
            for j in range(2):
                x = right - j
                upward = ((right + 1) & 2) == 0
                y = n - 1 - vert if upward else vert
                if not fixed[y][x] and k < len(bits):
                    m[y][x] = bits[k] == 1
                    k += 1
        right -= 2

    best = None
    for mask in range(8):
        t = [row[:] for row in m]
        f = _MASKS[mask]
        for y in range(n):
            for x in range(n):
                if not fixed[y][x] and f(x, y):
                    t[y][x] = not t[y][x]
        _format(t, n, mask)
        score = _penalty(t, n)
        if best is None or score < best[0]:
            best = (score, t)
    return best[1]


def _format(t, n, mask):
    data = (0 << 3) | mask                                      # level M has format bits 00
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    bits = ((data << 10) | rem) ^ 0x5412
    b = [(bits >> i) & 1 == 1 for i in range(15)]
    for i in range(6):
        t[i][8] = b[i]
    t[7][8] = b[6]
    t[8][8] = b[7]
    t[8][7] = b[8]
    for i in range(9, 15):
        t[8][14 - i] = b[i]
    for i in range(8):
        t[8][n - 1 - i] = b[i]
    for i in range(8, 15):
        t[n - 15 + i][8] = b[i]
    t[n - 8][8] = True


def _penalty(t, n):
    score = 0
    for lines in (t, [list(c) for c in zip(*t)]):
        for row in lines:
            run, prev = 0, None
            for v in row:
                if v == prev:
                    run += 1
                else:
                    if run >= 5:
                        score += run - 2
                    run, prev = 1, v
            if run >= 5:
                score += run - 2
            s = "".join("1" if v else "0" for v in row)
            score += 40 * (s.count("10111010000") + s.count("00001011101"))
    for y in range(n - 1):
        for x in range(n - 1):
            if t[y][x] == t[y][x + 1] == t[y + 1][x] == t[y + 1][x + 1]:
                score += 3
    dark = sum(v for row in t for v in row)
    score += 10 * (abs(dark * 20 - n * n * 10) // (n * n))
    return score


def png(text, path, scale=10, border=4):
    from PIL import Image
    q = matrix(text)
    n = len(q) + 2 * border
    im = Image.new("1", (n, n), 1)
    for y, row in enumerate(q):
        for x, v in enumerate(row):
            if v:
                im.putpixel((x + border, y + border), 0)
    im.resize((n * scale, n * scale), Image.NEAREST).save(path, "PNG")
    return path


def terminal(text, border=2):
    """The code drawn with block characters, two rows per line (dark text on light)."""
    q = matrix(text)
    n = len(q)
    get = lambda x, y: 0 <= x < n and 0 <= y < n and q[y][x]
    lines = []
    for y in range(-border, n + border, 2):
        line = ""
        for x in range(-border, n + border):
            top, bot = get(x, y), get(x, y + 1)
            line += {(False, False): "█", (True, False): "▄", (False, True): "▀", (True, True): " "}[(top, bot)]
        lines.append(line)
    return "\n".join(lines)
