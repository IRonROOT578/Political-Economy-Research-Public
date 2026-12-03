# -*- coding: utf-8 -*-
"""單一席次示意地圖共用繪圖工具（Voronoi 點陣色塊＋手描海岸線／國界＋都會區放大框）。"""
import contextlib
import importlib.util
import io
import math
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402

plt.rcParams["font.family"] = ["Microsoft JhengHei", "Microsoft YaHei", "sans-serif"]


# MAP_ALT=1：畫 top-4 測試圖（正式 top-3 的夾）；正式已是 top-4 的夾（澳洲）不畫。
# top-k 改寫沿用 notes/top4測試/_run_k.py 的 patch（只改記憶體，不改 designs/ 內的模型）。
ALT = os.environ.get("MAP_ALT") == "1"
MAP_K = 4 if ALT else 3   # 腳本自己重算勝者時（複製模型迴圈）用的 k
STATE = {"k": None}
_RUNK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "notes", "top4測試", "_run_k.py")


def _formal_k(src):
    return 4 if re.search(r"^K = 4$", src, flags=re.M) else 3


def _exec_alt(path, modname):
    import types
    src = open(path, encoding="utf-8").read()
    k0 = _formal_k(src)
    if k0 == 4:
        k = "skip"
    else:
        k = 4
        if "_run_k" not in sys.modules:
            spec = importlib.util.spec_from_file_location("_run_k", _RUNK)
            rk = importlib.util.module_from_spec(spec)
            sys.modules["_run_k"] = rk
            spec.loader.exec_module(rk)
        src = sys.modules["_run_k"].patch(src, k)
    m = types.ModuleType(modname)
    m.__file__ = path
    sys.modules[modname] = m
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, path, "exec"), m.__dict__)
    return m, k


def load_model(designs_dir, folder, name, modname):
    for k in [k for k in sys.modules if k in ("生態模型", "政黨單位", "近期大選推估", modname)]:
        del sys.modules[k]
    sys.path[:] = [x for x in sys.path if "designs" not in x]
    base = os.path.join(designs_dir, folder)
    sys.path.insert(0, base)
    path = os.path.join(base, name)
    if ALT:
        for dep in ("生態模型", "政黨單位"):
            dp = os.path.join(base, f"{dep}.py")
            if f"{dep}.py" != name and os.path.exists(dp):
                _exec_alt(dp, dep)
        m, STATE["k"] = _exec_alt(path, modname)
        return m
    spec = importlib.util.spec_from_file_location(modname, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[modname] = m
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(m)
    return m


def spread(pts, step):
    seen, res = {}, []
    for la, lo, win in pts:
        key = (round(la / step), round(lo / step))
        k = seen.get(key, 0)
        seen[key] = k + 1
        if k:
            ang, r = k * 2.4, step * 0.9 * math.sqrt(k)
            la, lo = la + r * math.sin(ang), lo + r * math.cos(ang)
        res.append((la, lo, win))
    return res


def blocks(ax, pts, polys, xlim, ylim, lat0, res, colors, xscale=None):
    xs = np.linspace(*xlim, res[0])
    ys = np.linspace(*ylim, res[1])
    X, Y = np.meshgrid(xs, ys)
    k = xscale if xscale is not None else math.cos(math.radians(lat0))
    P = np.array([(lo, la) for la, lo, _ in pts])
    lab = np.empty(X.shape, int)
    best = np.full(X.shape, np.inf)
    for j, (px, py) in enumerate(P):
        d = ((X - px) * k) ** 2 + (Y - py) ** 2
        mask = d < best
        best[mask] = d[mask]
        lab[mask] = j
    inside = np.zeros(X.shape, bool)
    flat = np.column_stack([X.ravel(), Y.ravel()])
    for poly in polys:
        inside |= Path([(lo, la) for la, lo in poly]).contains_points(flat).reshape(X.shape)
    cols = np.array([to_rgb(colors.get(w, "#888888")) for _, _, w in pts])
    img = np.ones(X.shape + (3,))
    img[inside] = cols[lab[inside]]
    edge = np.zeros(X.shape, bool)
    edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    edge[1:, :] |= lab[1:, :] != lab[:-1, :]
    img[edge & inside] = (1, 1, 1)
    ax.imshow(img, origin="lower", extent=(*xlim, *ylim), interpolation="nearest", zorder=1)
    for poly in polys:
        ax.add_patch(Polygon([(lo, la) for la, lo in poly], closed=True, fill=False, ec="#6B736B", lw=0.8, zorder=2))


def interleave_counts(d):
    """將 {政黨: 席數} 依比例均勻穿插展開，避免螺旋排列時單一政黨全擠在內圈或外圈。"""
    items = [(p, n) for p, n in sorted(d.items(), key=lambda x: (-x[1], x[0])) if n > 0]
    total = sum(n for _, n in items)
    if not total:
        return []
    seq = []
    for p, n in items:
        for i in range(n):
            seq.append(((i + 0.5) / n, p))
    seq.sort(key=lambda x: x[0])
    return [p for _, p in seq]


# 兩夾共用同一模型時，地圖複製到另一夾
MIRROR = {"一院議會制": "一院總統制"}
MIRROR_COUNTRIES = ("智利", "秘魯", "台灣")


def figure(title, pts, polys, xlim, ylim, lat0, colors, inset, note, path,
           step=0.10, legend_loc="upper right", figsize=(9.6, 8.8), count_pts=None,
           xscale=None, islands=(), extra_insets=(), main_res=(900, 860), inset_res=(520, 420),
           legend_fs=10, legend_ncol=None):
    skip = STATE["k"] == "skip"
    if STATE["k"] and not skip:   # top-k 對照圖是測試，輸出到 notes/top4測試/<國>（或 <國>-<夾>）/
        parts = os.path.normpath(path).split(os.sep)
        i = parts.index("單一席次地圖")
        country, folder = parts[i - 2], parts[i - 1]
        t4 = os.path.join(os.sep.join(parts[:i - 2]) or ".", "..", "notes", "top4測試")
        sub = country if os.path.isdir(os.path.join(t4, country)) else f"{country}-{folder}"
        path = os.path.join(t4, sub, parts[-1].replace("-塊.png", f"-top{STATE['k']}-塊.png"))
        title = f"{title}（top-{STATE['k']} 測試）"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    k = xscale if xscale is not None else math.cos(math.radians(lat0))
    fig, ax = plt.subplots(figsize=figsize)
    shown = [p for p in pts if xlim[0] < p[1] < xlim[1] and ylim[0] < p[0] < ylim[1]]
    placed = spread(shown, step)
    blocks(ax, placed, polys, xlim, ylim, lat0, main_res, colors, xscale=xscale)
    if inset:
        ix, iy, _istep, ilabel, ipos = inset[:5]
        ax.add_patch(Rectangle((ix[0], iy[0]), ix[1] - ix[0], iy[1] - iy[0],
                               fill=False, ec="#555", lw=0.8, ls="--", zorder=3))
        sub = [p for p in placed if ix[0] < p[1] < ix[1] and iy[0] < p[0] < iy[1]]
        ins = fig.add_axes(ipos)
        if placed:
            blocks(ins, placed, polys, ix, iy, lat0, inset_res, colors, xscale=xscale)
        ins.set_xlim(*ix)
        ins.set_ylim(*iy)
        ins.set_aspect(1 / k)
        ins.set_xticks([])
        ins.set_yticks([])
        ins.set_title(f"{ilabel}放大（{len(sub)} 區）", fontsize=10.5)
    for ex_pts, ex_polys, ex_xlim, ex_ylim, ex_lat0, ex_step, ex_label, ex_pos in extra_insets:
        ins2 = fig.add_axes(ex_pos)
        if ex_pts:
            blocks(ins2, spread(ex_pts, ex_step), ex_polys, ex_xlim, ex_ylim, ex_lat0, (450, 260), colors)
        ins2.set_xlim(*ex_xlim)
        ins2.set_ylim(*ex_ylim)
        ins2.set_aspect(1 / math.cos(math.radians(ex_lat0)))
        ins2.set_xticks([])
        ins2.set_yticks([])
        ins2.set_title(f"{ex_label}（{len(ex_pts)} 區）", fontsize=10)
    for name, poly, ixl, iyl, pos, win in islands:
        a = fig.add_axes(pos)
        a.add_patch(Polygon([(lo, la) for la, lo in poly], closed=True, fc=colors.get(win, "#888"), ec="#6B736B", lw=0.8))
        a.set_xlim(*ixl)
        a.set_ylim(*iyl)
        a.set_aspect(1 / math.cos(math.radians((iyl[0] + iyl[1]) / 2)))
        a.set_xticks([])
        a.set_yticks([])
        a.set_title(name, fontsize=10)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect(1 / k)
    ax.axis("off")
    ax.set_title(title, fontsize=15, pad=12)
    cnt = {}
    for _, _, w in (count_pts or pts):
        cnt[w] = cnt.get(w, 0) + 1
    hand = [plt.Line2D([], [], marker="s", ls="", ms=11, mfc=colors.get(p, "#888"), mec="white", label=f"{p} {n}")
            for p, n in sorted(cnt.items(), key=lambda x: -x[1])]
    ncol = legend_ncol if legend_ncol is not None else (1 if len(hand) <= 9 else 2)
    ax.legend(handles=hand, loc=legend_loc, fontsize=legend_fs, frameon=False, ncol=ncol)
    fig.text(0.5, 0.03, note, ha="center", fontsize=9, color="#555", wrap=True)
    if skip:
        plt.close(fig)
        return cnt
    fig.savefig(path, dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    parts = os.path.normpath(path).split(os.sep)
    if not STATE["k"] and "單一席次地圖" in parts:
        i = parts.index("單一席次地圖")
        if parts[i - 2] in MIRROR_COUNTRIES and parts[i - 1] in MIRROR:
            twin = os.sep.join(parts[:i - 1] + [MIRROR[parts[i - 1]]] + parts[i:])
            os.makedirs(os.path.dirname(twin), exist_ok=True)
            import shutil
            shutil.copyfile(path, twin)
    return cnt


def part_centroid(part, lon_idx=2, lat_idx=3, w_idx=4):
    la = lo = w = 0.0
    for u in part:
        wt = u[w_idx] or 1
        lo += u[lon_idx] * wt
        la += u[lat_idx] * wt
        w += wt
    return la / w, lo / w
