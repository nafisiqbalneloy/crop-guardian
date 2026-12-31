"""Crop Guardian's mark.

A leaf is what you get where two circles overlap. That is also what the app
is: two checks that look at the photo on their own, and an answer only where
they agree. The orange dot is the one thing being looked for.
"""
import math

GREEN, PAPER, MARIGOLD = "#2e5a32", "#f3f2ec", "#e39b0c"
BOX, MARGIN = 100.0, 7.0


def build(r=30.0, d=22.0, tilt=-38.0):
    a = math.radians(tilt)
    rot = lambda x, y: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))

    h = math.sqrt(r * r - (d / 2) ** 2)  # half the leaf's length
    w = r - d / 2                        # half the leaf's width
    centres = [rot(-d / 2, 0), rot(d / 2, 0)]

    # Centre the two circles together in the box, then scale them to fit it.
    xs = [c[0] for c in centres]
    ys = [c[1] for c in centres]
    span = max(max(xs) - min(xs) + 2 * r, max(ys) - min(ys) + 2 * r)
    k = (BOX - 2 * MARGIN) / span
    ox = BOX / 2 - k * (min(xs) - r + span / 2)
    oy = BOX / 2 - k * (min(ys) - r + span / 2)
    put = lambda p: (ox + k * p[0], oy + k * p[1])
    R = r * k

    tip, base = put(rot(0, -h)), put(rot(0, h))
    f = lambda p: f"{p[0]:.2f} {p[1]:.2f}"
    leaf = f"M {f(tip)} A {R:.2f} {R:.2f} 0 0 1 {f(base)} A {R:.2f} {R:.2f} 0 0 1 {f(tip)} Z"

    veins = []
    for t in (0.28, 0.52, 0.76):  # 0 at the tip, 1 at the base
        y = -h + 2 * h * t
        start = put(rot(0, y))
        ey = y - h * 0.17                                     # the vein rises toward the tip
        room = math.sqrt(max(r * r - ey * ey, 0.0)) - d / 2   # leaf width where it ends
        reach = min(math.sqrt(max(r * r - y * y, 0.0)) - d / 2, room) * 0.76
        for s in (-1, 1):
            end = put(rot(s * reach, ey))
            ctrl = put(rot(s * reach * 0.42, y - h * 0.045))
            veins.append(f"M {f(start)} Q {f(ctrl)} {f(end)}")

    # The midrib stops short of both tips, where the leaf is too narrow to hold it.
    rib = f"M {f(put(rot(0, -h * 0.86)))} L {f(put(rot(0, h * 0.90)))}"
    return dict(leaf=leaf, veins=veins, rib=rib, R=R, centres=[put(c) for c in centres],
                spot=put(rot(-w * 0.40, -h * 0.20)), spot_r=w * k * 0.27)


def svg(g, *, inverted=False, dot=True, rings=True, label="Crop Guardian"):
    body = PAPER if inverted else GREEN
    line = GREEN if inverted else PAPER
    ring = PAPER if inverted else GREEN
    back = f'<rect width="100" height="100" fill="{GREEN}"/>\n' if inverted else ""
    circles = (
        f'<g fill="none" stroke="{ring}" stroke-width="2" opacity="{0.45 if inverted else 0.3}">'
        + "".join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{g["R"]:.2f}"/>' for x, y in g["centres"])
        + "</g>\n"
    ) if rings else ""
    strokes = "".join(f'<path d="{p}"/>' for p in [g["rib"], *g["veins"]])
    spot = (f'\n<circle cx="{g["spot"][0]:.2f}" cy="{g["spot"][1]:.2f}" r="{g["spot_r"]:.2f}" '
            f'fill="{MARIGOLD}"/>') if dot else ""
    # The veins are clipped to the leaf, so a curve can never escape its edge.
    cid = f"leaf-{'i' if inverted else 'o'}{'r' if rings else 'n'}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" '
            f'aria-label="{label}">\n<title>{label}</title>\n'
            f'<defs><clipPath id="{cid}"><path d="{g["leaf"]}"/></clipPath></defs>\n'
            f'{back}{circles}'
            f'<path d="{g["leaf"]}" fill="{body}"/>\n'
            f'<g clip-path="url(#{cid})" fill="none" stroke="{line}" stroke-width="2.3" '
            f'stroke-linecap="round">{strokes}</g>{spot}\n</svg>\n')


if __name__ == "__main__":
    g = build()
    open("mark.svg", "w").write(svg(g))
    open("mark-inverse.svg", "w").write(svg(g, inverted=True))
    open("mark-small.svg", "w").write(svg(build(r=38, d=27), rings=False))
    open("mark-plain.svg", "w").write(svg(g, dot=False))
