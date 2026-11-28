"""Kiểu biểu đồ thống nhất cho toàn báo cáo."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from config import DIR_FIG, MAU

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
    "grid.linestyle": "-", "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 200,
    "savefig.bbox": "tight", "axes.prop_cycle": matplotlib.cycler(color=[MAU["chinh"], MAU["cam"], MAU["xanh"], MAU["nhan"], MAU["tim"], MAU["xam"], MAU["phu"]]),
})


def vn_number(x, nd=0):
    s = f"{x:,.{nd}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def fmt_trieu(ax, axis="y", nd=0):
    f = mtick.FuncFormatter(lambda v, _: vn_number(v / 1e6, nd))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


def fmt_pct(ax, axis="y", nd=0):
    f = mtick.FuncFormatter(lambda v, _: vn_number(v * 100, nd) + "%")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


def fmt_int(ax, axis="y"):
    f = mtick.FuncFormatter(lambda v, _: vn_number(v, 0))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


def save(fig, name):
    p = DIR_FIG / f"{name}.png"
    fig.savefig(p)
    plt.close(fig)
    return p
