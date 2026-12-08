"""Estilo común de figuras (paleta categórica validada, marcas finas, ejes recesivos)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

C = {"blue": "#2a78d6", "orange": "#eb6834", "aqua": "#1baf7a", "yellow": "#eda100",
     "magenta": "#e87ba4", "green": "#008300", "violet": "#6250d6", "red": "#e34948",
     "ink": "#0b0b0b", "ink2": "#52514e", "grid": "#e4e3df", "surface": "#fcfcfb"}
SERIES = [C["blue"], C["orange"], C["aqua"], C["yellow"], C["magenta"], C["green"], C["violet"]]
FOOT = "Elaboración propia asistida por IA (Claude, Anthropic, 2026)"


def apply():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
        "figure.facecolor": "white", "axes.facecolor": "white",
        "font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
        "axes.edgecolor": C["ink2"], "axes.labelcolor": C["ink"], "axes.linewidth": 0.8,
        "xtick.color": C["ink2"], "ytick.color": C["ink2"],
        "axes.grid": True, "grid.color": C["grid"], "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 2.0, "lines.markersize": 6,
        "legend.frameon": False, "legend.fontsize": 10,
        "axes.prop_cycle": matplotlib.cycler(color=SERIES),
        "mathtext.fontset": "dejavusans",
    })


def parity(ax, lo, hi, band=0.2):
    """Diagonal 1:1 con banda ±band."""
    import numpy as np
    x = np.array([lo, hi])
    ax.plot(x, x, color=C["ink2"], lw=1.0, zorder=0)
    ax.fill_between(x, x * (1 - band), x * (1 + band), color=C["grid"], alpha=0.6, zorder=-1, lw=0)


def foot(fig):
    """Nota de autoría bajo la figura (sin chocar con las etiquetas)."""
    fig.text(0.01, -0.07, FOOT, fontsize=8, color=C["ink2"], transform=fig.transFigure)


def logfmt(ax, which="both"):
    """Etiquetas simples (sin notación 10^x) en ejes logarítmicos."""
    from matplotlib.ticker import FuncFormatter, NullFormatter
    f = FuncFormatter(lambda v, _: f"{v:g}")
    if which in ("both", "x"):
        ax.xaxis.set_major_formatter(f); ax.xaxis.set_minor_formatter(NullFormatter())
    if which in ("both", "y"):
        ax.yaxis.set_major_formatter(f); ax.yaxis.set_minor_formatter(NullFormatter())
