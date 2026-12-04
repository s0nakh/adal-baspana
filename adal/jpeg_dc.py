"""A small, dependency-free JPEG reader that returns the picture at 1/8 size, in grey.

JPEG stores each 8x8 block as frequencies; the first one (DC) is the block's mean brightness. Reading only the DC values of
the brightness channel gives an exact 1/8-scale grey picture without the inverse cosine transform, which is all an image
fingerprint needs. Baseline JPEG: every block's other coefficients are Huffman-decoded only to be skipped. Progressive JPEG
(common on Instagram): its first scan carries the DC values, so reading stops after it.
"""
import struct


class JpegError(ValueError):
    """Not a JPEG this reader understands (damaged, arithmetic-coded, 12-bit, lossless)."""


MAX_PIXELS = 40_000_000        # a decompression-bomb guard: 40 megapixels is far above any phone screenshot


class _Bits:
    def __init__(self, data: bytes, start: int):
        self.data, self.pos, self.acc, self.count = data, start, 0, 0

    def bit(self) -> int:
        if self.count == 0:
            if self.pos >= len(self.data):
                raise JpegError("unexpected end of data")
            byte = self.data[self.pos]
            self.pos += 1
            if byte == 0xFF:
                follower = self.data[self.pos] if self.pos < len(self.data) else 0
                if follower == 0x00:
                    self.pos += 1
                elif 0xD0 <= follower <= 0xD7:
                    raise JpegError("restart marker inside an interval")
                else:
                    return 0                                # a marker: the scan is over, pad with zeros
            self.acc, self.count = byte, 8
        self.count -= 1
        return (self.acc >> self.count) & 1

    def bits(self, n: int) -> int:
        value = 0
        for _ in range(n):
            value = (value << 1) | self.bit()
        return value

    def restart(self) -> None:
        """Skip to the next RSTn marker and past it; the bit buffer is dropped."""
        self.count = 0
        while self.pos + 1 < len(self.data) and not (self.data[self.pos] == 0xFF and 0xD0 <= self.data[self.pos + 1] <= 0xD7):
            self.pos += 1
        self.pos += 2


def _table(lengths: bytes, symbols: bytes) -> dict[tuple[int, int], int]:
    codes, code, k = {}, 0, 0
    for size in range(1, 17):
        for _ in range(lengths[size - 1]):
            codes[(size, code)] = symbols[k]
            code, k = code + 1, k + 1
        code <<= 1
    return codes


def _decode(bits: _Bits, table: dict) -> int:
    code = 0
    for size in range(1, 17):
        code = (code << 1) | bits.bit()
        if (size, code) in table:
            return table[(size, code)]
    raise JpegError("bad Huffman code")


def _extend(value: int, size: int) -> int:
    return value - (1 << size) + 1 if size and value < 1 << (size - 1) else value


def grey_eighth(data: bytes) -> tuple[int, int, list[float]]:
    """(width, height, pixels) of the brightness channel at 1/8 size, row by row, values 0..255."""
    if data[:2] != b"\xff\xd8":
        raise JpegError("not a JPEG")
    pos, quant, dc_tables, ac_tables, frame, restart = 2, {}, {}, {}, None, 0
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise JpegError("marker expected")
        marker = data[pos + 1]
        if marker == 0xFF:
            pos += 1
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        body = data[pos + 4:pos + 2 + length]
        if marker == 0xDB:
            k = 0
            while k < len(body):
                precision, slot = body[k] >> 4, body[k] & 15
                quant[slot] = struct.unpack(">H", body[k + 1:k + 3])[0] if precision else body[k + 1]   # the DC step only
                k += 1 + (128 if precision else 64)
        elif marker == 0xC4:
            k = 0
            while k < len(body):
                kind, slot = body[k] >> 4, body[k] & 15
                lengths = body[k + 1:k + 17]
                total = sum(lengths)
                (ac_tables if kind else dc_tables)[slot] = _table(lengths, body[k + 17:k + 17 + total])
                k += 17 + total
        elif marker in (0xC0, 0xC1, 0xC2):
            if body[0] != 8:
                raise JpegError("only 8-bit JPEG is supported")
            height, width = struct.unpack(">HH", body[1:5])
            if not width or not height or width * height > MAX_PIXELS:
                raise JpegError("picture size out of range")
            comps = [{"id": body[6 + 3 * i], "h": body[7 + 3 * i] >> 4, "v": body[7 + 3 * i] & 15, "q": body[8 + 3 * i]} for i in range(body[5])]
            frame = {"w": width, "h": height, "progressive": marker == 0xC2, "comps": comps}
        elif marker in (0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            raise JpegError("lossless, hierarchical or arithmetic-coded JPEG is not supported")
        elif marker == 0xDD:
            restart = struct.unpack(">H", body[:2])[0]
        elif marker == 0xDA:
            if frame is None:
                raise JpegError("scan before frame header")
            result = _scan(data, pos + 2 + length, body, frame, quant, dc_tables, ac_tables, restart)
            if result is not None:
                return result
            pos = _next_marker(data, pos + 2 + length)
            continue
        elif marker == 0xD9:
            break
        pos += 2 + length
    raise JpegError("no luminance DC values found")


def _next_marker(data: bytes, pos: int) -> int:
    while pos + 1 < len(data) and not (data[pos] == 0xFF and data[pos + 1] not in (0x00,) and not 0xD0 <= data[pos + 1] <= 0xD7):
        pos += 1
    return pos


def _scan(data, start, header, frame, quant, dc_tables, ac_tables, restart):
    """Decode one scan; returns the DC picture when this scan carries the luminance DC values, else None (keep looking)."""
    count = header[0]
    members = []
    for i in range(count):
        cid, tables = header[1 + 2 * i], header[2 + 2 * i]
        index = next(k for k, c in enumerate(frame["comps"]) if c["id"] == cid)
        members.append((index, tables >> 4, tables & 15))
    ss, se, al = header[1 + 2 * count], header[2 + 2 * count], header[3 + 2 * count] & 15
    luma = frame["comps"][0]
    if not any(index == 0 for index, _, _ in members) or ss != 0 or (frame["progressive"] and header[3 + 2 * count] >> 4):
        return None                                         # not the first DC scan of the brightness channel
    if luma["q"] not in quant:
        raise JpegError("missing quantisation table")
    hmax, vmax = max(c["h"] for c in frame["comps"]), max(c["v"] for c in frame["comps"])
    mcu_w, mcu_h = 8 * hmax, 8 * vmax
    if count == 1:                                          # non-interleaved: blocks of the one component in raster order
        across = -(-frame["w"] * luma["h"] // (hmax * 8))
        down = -(-frame["h"] * luma["v"] // (vmax * 8))
        layout = [(r, c) for r in range(down) for c in range(across)]
        units = [[(0, members[0][0], 0, r, c)] for r, c in layout]
    else:
        mx, my = -(-frame["w"] // mcu_w), -(-frame["h"] // mcu_h)
        units = []
        for my_i in range(my):
            for mx_i in range(mx):
                unit = []
                for slot, (index, _, _) in enumerate(members):
                    comp = frame["comps"][index]
                    for by in range(comp["v"]):
                        for bx in range(comp["h"]):
                            unit.append((slot, index, 0, my_i * comp["v"] + by, mx_i * comp["h"] + bx))
                units.append(unit)
    across = -(-frame["w"] * luma["h"] // (hmax * 8))
    down = -(-frame["h"] * luma["v"] // (vmax * 8))
    grid = {}
    bits = _Bits(data, start)
    pred = [0] * len(frame["comps"])
    scale = quant[luma["q"]]
    for n, unit in enumerate(units):
        if restart and n and n % restart == 0:
            bits.restart()
            pred = [0] * len(frame["comps"])
        for slot, index, _, row, col in unit:
            _, dc_id, ac_id = members[slot] if count > 1 else members[0]
            size = _decode(bits, dc_tables[dc_id])
            pred[index] += _extend(bits.bits(size), size)
            if not frame["progressive"]:                    # skip this block's frequencies
                k = 1
                while k < 64:
                    rs = _decode(bits, ac_tables[ac_id])
                    run, size = rs >> 4, rs & 15
                    if size == 0:
                        if run != 15:
                            break
                        k += 16
                        continue
                    bits.bits(size)
                    k += run + 1
            if index == 0:
                grid[(row, col)] = (pred[0] << al) * scale / 8 + 128
    pixels = [max(0.0, min(255.0, grid.get((r, c), 128.0))) for r in range(down) for c in range(across)]
    return across, down, pixels
