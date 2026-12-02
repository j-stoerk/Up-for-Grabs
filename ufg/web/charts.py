"""Plot coordinates made exclusively from public samples and published scores."""

import math
from functools import lru_cache
from io import BytesIO
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont


def number(value):
    if isinstance(value, (float, int)) and math.isfinite(value):
        return f"{value:.4g}"
    return "—"


def points(value):
    """Leaderboard points: whole numbers, one decimal only when it matters."""
    if isinstance(value, (float, int)) and math.isfinite(value):
        return f"{value:,.1f}".removesuffix(".0")
    return "—"


def tick(value, low=None, high=None, log=False):
    """A short axis label that fits the 30-unit margin. Values within a millionth of the axis
    span count as zero; log axes show the real value rather than its logarithm."""
    if not math.isfinite(value):
        return "—"
    if low is not None and high is not None and abs(value) < 1e-6 * max(abs(high - low), 1e-300):
        value = 0.0
    if log:
        value = 10 ** value
    magnitude = abs(value)
    if magnitude == 0:
        text = "0"
    elif magnitude >= 1e9:
        text = f"{value / 1e9:.3g}G"
    elif magnitude >= 1e6:
        text = f"{value / 1e6:.3g}M"
    elif magnitude >= 1e4:
        text = f"{value / 1e3:.3g}k"
    elif magnitude >= 100:
        text = f"{value:.0f}"
    elif magnitude >= .01:
        text = f"{value:.3g}" if magnitude >= 1 else f"{value:.2g}"
    else:
        mantissa, exponent = f"{value:.0e}".split("e")
        text = f"{mantissa}e{int(exponent)}"
    return text.replace("-", "−")


def scale(values, start, end):
    lo, hi = min(values), max(values)
    if hi == lo:
        return [(start + end) / 2] * len(values)
    return [round(start + (v - lo) / (hi - lo) * (end - start), 1) for v in values]


def preview_chart(preview, log_axes=False, dots=False):
    raw = [(r["x"], r["observed"], r["predicted"]) for r in preview.get("points", [])]
    rows = sorted(r for r in raw if all(math.isfinite(v) for v in r)
                  and (not log_axes or min(r) > 0))
    if not rows:
        return {}
    if log_axes:
        rows = [tuple(math.log10(v) for v in r) for r in rows]
    xs, ys, ps = zip(*rows)
    x = scale(xs, 37, 488)
    height = scale(ys + ps, 165, 12)
    observed, pred = height[:len(x)], height[len(x):]
    return {
        "points": list(zip(x, observed)), "dots": dots,
        "residuals": list(zip(x, observed, pred)),
        "curve": list(zip(x, pred)) if dots else " ".join(f"{a},{b}" for a, b in zip(x, pred)),
        "xmin": tick(min(xs), min(xs), max(xs), log_axes), "xmax": tick(max(xs), min(xs), max(xs), log_axes),
        "ymin": tick(min(ys + ps), min(ys + ps), max(ys + ps), log_axes), "ymax": tick(max(ys + ps), min(ys + ps), max(ys + ps), log_axes),
        "log_axes": log_axes,
    }


def story_chart(preview, log_axes=False, dots=False):
    """Put all public curves and the reported measurement band on the same axes.

    With several input variables a prediction is not a function of the plotted axis,
    so predictions are returned as points instead of polylines."""
    series = []
    for row in preview.get("points", []):
        x, y, prediction = row["x"], row["observed"], row["predicted"]
        model, theory = row.get("black_box"), row.get("theory")
        sigma = row.get("sigma_dex")
        if any(not math.isfinite(v) or (log_axes and v <= 0)
               for v in (x, y, prediction, model, theory) if v is not None):
            continue
        if log_axes:
            x, y, prediction = map(math.log10, (x, y, prediction))
            model = math.log10(model) if model is not None else None
            theory = math.log10(theory) if theory is not None else None
        band = (y - sigma, y + sigma) if log_axes and sigma is not None else (y, y)
        series.append((x, y, prediction, model, theory, *band))
    if not series:
        return {}
    series.sort(key=lambda r:r[0])
    xmin, xmax = series[0][0], series[-1][0]
    ys = [v for row in series for v in row[1:] if v is not None]
    ymin, ymax = min(ys), max(ys)
    def coord(value, lo, hi, start, end):
        return round((start + end)/2 if hi == lo else start + (value-lo)*(end-start)/(hi-lo), 1)
    xs = [coord(r[0], xmin, xmax, 37, 488) for r in series]
    def curve(index):
        return [(x, coord(row[index], ymin, ymax, 165, 12)) for x,row in zip(xs,series) if row[index] is not None]
    def pairs(points):
        return points if dots else " ".join(f"{x},{y}" for x,y in points)
    return {"points": curve(1), "curve": pairs(curve(2)), "model": pairs(curve(3)),
            "theory": pairs(curve(4)), "dots": dots, "band": " ".join(f"{x},{y}" for x, y in curve(6) + curve(5)[::-1]) if log_axes and not dots else "",
            "xmin":tick(xmin, xmin, xmax, log_axes), "xmax":tick(xmax, xmin, xmax, log_axes),
            "ymin":tick(ymin, ymin, ymax, log_axes), "ymax":tick(ymax, ymin, ymax, log_axes),
            "log_axes":log_axes}


def sparkline(values):
    vals = [v for v in (values or []) if isinstance(v, (int, float)) and math.isfinite(v)]
    if len(vals) < 2:
        return ""
    x = scale(range(len(vals)), 1, 69)
    return " ".join(f"{a},{b}" for a, b in zip(x, scale(vals, 20, 2)))


def submission_plots(submissions):
    rows = [r for r in reversed(submissions) if isinstance(r.get("score"), (float, int))]
    points = [(r["complexity"], r["score"]) for r in rows if isinstance(r.get("complexity"), int)]
    pareto = []
    if points:
        cs, scores = zip(*points)
        pareto = list(zip(scale(cs, 12, 228), scale(scores, 76, 8)))
    return sparkline([r["score"] for r in rows]), pareto


@lru_cache(maxsize=64)
def share_card(title, subtitle, stat):
    card = Image.new("RGB", (1200, 630), "#f8f8f6")
    draw = ImageDraw.Draw(card)
    for x in range(60, 1200, 90):
        draw.line((x, 0, x, 630), fill="#e9e9e5")
    draw.rectangle((60, 62, 92, 94), fill="#202020")
    draw.line((67, 78, 85, 78), fill="white", width=2)
    draw.line((76, 69, 76, 87), fill="white", width=2)
    draw.text((110, 56), "Up for Grabs", font=ImageFont.load_default(size=34), fill="#151515")
    draw.text((60, 155), subtitle[:70], font=ImageFont.load_default(size=26), fill="#444444")
    draw.multiline_text((56, 220), "\n".join(wrap(title[:100], 29)[:3]),
                        font=ImageFont.load_default(size=64), fill="#151515", spacing=4)
    draw.line((60, 515, 1140, 515), fill="#bcbcb8")
    draw.text((60, 542), stat[:70], font=ImageFont.load_default(size=33), fill="#333333")
    data = BytesIO()
    card.save(data, format="PNG")
    return data.getvalue()
