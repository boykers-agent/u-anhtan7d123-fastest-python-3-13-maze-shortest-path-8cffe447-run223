import os

# '#' and '\n' -> '0' (wall / row padding), everything else -> '1' (open)
_BITS = bytes(48 if i in (35, 10) else 49 for i in range(256))
# '#' and '\n' -> 3 (wall), everything else -> 0 (open, unvisited)
_MARKS = bytes(3 if i in (35, 10) else 0 for i in range(256))
# byte -> its 8 bits as 0/1 bytes, least significant bit first
_EXPAND = [bytes((b >> i) & 1 for i in range(8)) for b in range(256)]


def _bidir(maze, stride, s, e, use_list=False):
    """Bidirectional level BFS over a padded byte grid.

    Marks: 0 open, 1 reached from S, 2 reached from E, 3 wall/padding.
    Always expand the smaller frontier one level. When a step from the
    level-da frontier first touches a cell reached from E, that cell is
    exactly db from E (any closer and the previous S frontier would
    already have touched the E region), so the answer is da + db.
    """
    if use_list:
        # list indexing beats bytearray when much of the grid is explored
        marks = [3] * stride + list(maze.translate(_MARKS)) + [3] * stride
    else:
        marks = bytearray(b"\x03" * stride)
        marks += maze.translate(_MARKS)
        marks += b"\x03" * stride
    s += stride
    e += stride
    marks[s] = 1
    marks[e] = 2
    fa = [s]
    fb = [e]
    da = db = 0
    while fa and fb:
        if len(fa) <= len(fb):
            da += 1
            nf = []
            ap = nf.append
            for u in fa:
                v = u - 1
                m = marks[v]
                if m == 0:
                    marks[v] = 1
                    ap(v)
                elif m == 2:
                    return da + db
                v = u + 1
                m = marks[v]
                if m == 0:
                    marks[v] = 1
                    ap(v)
                elif m == 2:
                    return da + db
                v = u - stride
                m = marks[v]
                if m == 0:
                    marks[v] = 1
                    ap(v)
                elif m == 2:
                    return da + db
                v = u + stride
                m = marks[v]
                if m == 0:
                    marks[v] = 1
                    ap(v)
                elif m == 2:
                    return da + db
            fa = nf
        else:
            db += 1
            nf = []
            ap = nf.append
            for u in fb:
                v = u - 1
                m = marks[v]
                if m == 0:
                    marks[v] = 2
                    ap(v)
                elif m == 1:
                    return da + db
                v = u + 1
                m = marks[v]
                if m == 0:
                    marks[v] = 2
                    ap(v)
                elif m == 1:
                    return da + db
                v = u - stride
                m = marks[v]
                if m == 0:
                    marks[v] = 2
                    ap(v)
                elif m == 1:
                    return da + db
                v = u + stride
                m = marks[v]
                if m == 0:
                    marks[v] = 2
                    ap(v)
                elif m == 1:
                    return da + db
            fb = nf
    return -1


def _queue_from(maze, stride, e, open_mask, avail, frontier, d):
    """Continue a bitset BFS (frontier at distance d from S) as a queue BFS.

    Used when the frontier stays narrow (long corridors), where widening
    a whole-grid bitset per step is wasteful. Visited cells become mark 1
    in a padded byte grid; E is mark 2.
    """
    length = len(maze)
    visited = open_mask ^ avail
    vb = visited.to_bytes((length + 7) // 8, "little")
    # bit p of visited is byte index length-1-p of the maze
    expanded = b"".join(map(_EXPAND.__getitem__, vb))[:length][::-1]
    base = b"\x03" * stride + maze.translate(_MARKS) + b"\x03" * stride
    combined = int.from_bytes(base, "little") | (
        int.from_bytes(expanded, "little") << (8 * stride)
    )
    marks = list(combined.to_bytes(len(base), "little"))
    marks[e + stride] = 2
    fa = []
    f = frontier
    while f:
        lsb = f & -f
        fa.append(length - lsb.bit_length() + stride)
        f ^= lsb
    while fa:
        d += 1
        nf = []
        ap = nf.append
        for u in fa:
            v = u - 1
            m = marks[v]
            if m == 0:
                marks[v] = 1
                ap(v)
            elif m == 2:
                return d
            v = u + 1
            m = marks[v]
            if m == 0:
                marks[v] = 1
                ap(v)
            elif m == 2:
                return d
            v = u - stride
            m = marks[v]
            if m == 0:
                marks[v] = 1
                ap(v)
            elif m == 2:
                return d
            v = u + stride
            m = marks[v]
            if m == 0:
                marks[v] = 1
                ap(v)
            elif m == 2:
                return d
        fa = nf
    return -1


def solve(maze):
    nl = maze.find(b"\n")
    cols = nl if nl >= 0 else len(maze)
    stride = cols + 1  # newline byte is the padding column
    length = len(maze)
    s = maze.find(b"S")
    e = maze.find(b"E")
    diff = e - s
    if diff == 1 or diff == -1 or diff == stride or diff == -stride:
        return 1
    rows = (length + 1) // stride
    cells = rows * cols
    sr, sc = divmod(s, stride)
    er, ec = divmod(e, stride)
    manhattan = abs(sr - er) + abs(sc - ec)
    for pos, r, c in ((s, sr, sc), (e, er, ec)):
        if not (
            (c and maze[pos - 1] != 35)
            or (c < cols - 1 and maze[pos + 1] != 35)
            or (r and maze[pos - stride] != 35)
            or (r < rows - 1 and maze[pos + stride] != 35)
        ):
            return -1
    open_mask = int(maze.translate(_BITS), 2)
    open_count = open_mask.bit_count()
    if open_count == cells:
        return manhattan
    if cells >= 20000 and (
        open_count * 25 < cells * 16
        or (
            cells >= 50000
            and manhattan > 1250
            and cols > 2 * rows
            and open_count * 25 < cells * 23
        )
    ):
        # over 36% walls: perfect/looped/dense mazes, narrow frontiers;
        # or a wide maze, where bitset levels are many and stride shifts
        # are dearer than a queue search
        return _bidir(maze, stride, s, e, open_count * 20 > cells * 11)
    frontier = 1 << (length - 1 - s)
    target = 1 << (length - 1 - e)
    avail = open_mask ^ frontier
    d = 0
    narrow = False
    while frontier:
        d += 1
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << stride)
            | (frontier >> stride)
        ) & avail
        if frontier & target:
            return d
        avail ^= frontier
        if frontier and cells >= 4000 and not d & 31:
            if d == 32:
                narrow = frontier.bit_count() <= 12
            elif d == 64:
                if narrow and frontier.bit_count() <= 12:
                    return _queue_from(
                        maze, stride, e, open_mask, avail, frontier, d
                    )
            elif d > 4 * manhattan + 256 and frontier.bit_count() <= 40:
                return _queue_from(maze, stride, e, open_mask, avail, frontier, d)
    return -1


def main():
    names = os.listdir("/input")
    name = next((n for n in names if n.endswith(".in")), names[0])
    with open(os.path.join("/input", name), "rb") as fh:
        data = fh.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    if b"\r" in data:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    data = data.strip(b"\n")
    answers = [solve(maze) for maze in data.split(b"\n\n")] if data else []
    out = ("\n".join(map(str, answers)) + "\n").encode() if answers else b""
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        pass
    base = name[:-3] if name.endswith(".in") else name
    with open(os.path.join("/output", base + ".out"), "wb") as fh:
        fh.write(out)


if __name__ == "__main__":
    main()
