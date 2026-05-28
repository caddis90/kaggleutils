"""
plot_utils.py  –  unified plot formatting wrapper for matplotlib, seaborn, and plotly.

Quick start
-----------
from plot_utils import PlotConfig, plot_formatter, CLEAN_THEME, DARK_THEME, PUBLICATION_THEME

# 1. Use a pre-built theme
@plot_formatter(CLEAN_THEME)
def my_chart(df):
    import seaborn as sns
    sns.barplot(data=df, x="month", y="revenue")

# 2. Customise a theme with dataclasses.replace
import dataclasses
cfg = dataclasses.replace(CLEAN_THEME, title="Revenue", figsize=(14, 5))

@plot_formatter(cfg)
def my_chart(df): ...

# 3. Build a config from scratch with keyword args
@plot_formatter(title="Revenue", figsize=(12, 5), palette="Blues_d", show_grid=False)
def my_chart(df): ...

# 4. No arguments – applies sensible defaults
@plot_formatter
def my_chart(df): ...

The decorated function may return:
  - a plotly Figure  → plotly formatting is applied
  - a matplotlib Figure  → matplotlib formatting is applied
  - a matplotlib Axes (or tuple/list containing one) → plt.gcf() is formatted
  - None  → plt.gcf() is formatted
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ─────────────────────────────────────────────────────────────────────────────
# PlotConfig
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class PlotConfig:
    """
    Unified formatting configuration for matplotlib/seaborn and plotly.

    All fields are optional and have sensible defaults.  Only fields you set
    will be applied; unset optional fields (None) are ignored.

    Plotly-specific fields are prefixed with ``plotly_``.
    """

    # ── Figure ────────────────────────────────────────────────────────────────
    figsize: Tuple[float, float] = (10, 6)
    dpi: int = 100
    facecolor: str = "white"
    axes_facecolor: str = "white"

    # ── Style presets (applied as context managers, no permanent side-effects) ─
    style: Optional[str] = None
    """matplotlib style name, e.g. 'ggplot', 'fivethirtyeight', 'dark_background'."""
    seaborn_style: Optional[str] = None
    """seaborn axes style: 'whitegrid' | 'darkgrid' | 'ticks' | 'white' | 'dark'."""
    seaborn_context: Optional[str] = None
    """seaborn scaling context: 'paper' | 'notebook' | 'talk' | 'poster'."""
    font_scale: float = 1.0
    """Scale factor applied together with seaborn_context."""

    # ── Typography ────────────────────────────────────────────────────────────
    font_family: str = "sans-serif"
    title_fontsize: int = 16
    title_fontweight: str = "bold"
    title_color: str = "#1a1a1a"
    title_pad: float = 12.0
    title_loc: str = "center"          # 'left' | 'center' | 'right'
    subtitle_fontsize: int = 12
    subtitle_color: str = "#555555"
    label_fontsize: int = 12
    label_color: str = "#1a1a1a"
    label_pad: float = 8.0
    tick_fontsize: int = 10
    tick_color: str = "#444444"
    legend_fontsize: int = 10
    annotation_fontsize: int = 9

    # ── Titles / labels ───────────────────────────────────────────────────────
    title: Optional[str] = None
    subtitle: Optional[str] = None
    """Italic line placed just below the axes title."""
    suptitle: Optional[str] = None
    """Figure-level super-title (above all subplots)."""
    suptitle_y: float = 1.02
    xlabel: Optional[str] = None
    ylabel: Optional[str] = None

    # ── Axis limits / scale ───────────────────────────────────────────────────
    xlim: Optional[Tuple[float, float]] = None
    ylim: Optional[Tuple[float, float]] = None
    xscale: Optional[str] = None       # 'linear' | 'log' | 'symlog' | 'logit'
    yscale: Optional[str] = None

    # ── Tick formatting ───────────────────────────────────────────────────────
    xtick_rotation: float = 0
    ytick_rotation: float = 0
    xtick_ha: str = "center"           # horizontal alignment for rotated x-tick labels
    xtick_format: Optional[str] = None
    """Python format string for x tick labels, e.g. '{x:,.0f}' or '{x:.1%}'."""
    ytick_format: Optional[str] = None
    """Python format string for y tick labels."""

    # ── Grid ──────────────────────────────────────────────────────────────────
    show_grid: bool = True
    grid_axis: str = "y"               # 'x' | 'y' | 'both'
    grid_color: str = "#e0e0e0"
    grid_linestyle: str = "--"
    grid_linewidth: float = 0.8
    grid_alpha: float = 0.7

    # ── Spines ────────────────────────────────────────────────────────────────
    show_top_spine: bool = False
    show_right_spine: bool = False
    show_bottom_spine: bool = True
    show_left_spine: bool = True
    spine_color: str = "#cccccc"
    spine_linewidth: float = 1.0

    # ── Legend ────────────────────────────────────────────────────────────────
    show_legend: bool = True
    legend_loc: str = "best"
    legend_frameon: bool = True
    legend_framealpha: float = 0.9
    legend_edgecolor: str = "#cccccc"
    legend_title: Optional[str] = None
    legend_title_fontsize: int = 11
    legend_ncol: int = 1
    legend_bbox_to_anchor: Optional[Tuple[float, float]] = None

    # ── Colors / palette ──────────────────────────────────────────────────────
    palette: Optional[str] = None
    """seaborn palette name or any value accepted by sns.color_palette()."""
    color_cycle: Optional[List[str]] = None
    """Explicit list of hex colours for matplotlib's axes.prop_cycle."""

    # ── Annotations ───────────────────────────────────────────────────────────
    footer_text: Optional[str] = None
    """Small text placed at the bottom-right of the figure."""
    footer_color: str = "#999999"
    watermark: Optional[str] = None
    """Diagonal watermark text rendered behind the plot."""
    watermark_alpha: float = 0.08
    watermark_fontsize: int = 40
    watermark_rotation: float = 30

    # ── Layout ────────────────────────────────────────────────────────────────
    tight_layout: bool = True
    layout_rect: Optional[Tuple[float, float, float, float]] = None
    """(left, bottom, right, top) passed to tight_layout(rect=...)."""

    # ── Save ──────────────────────────────────────────────────────────────────
    save_path: Optional[str] = None
    save_format: str = "png"           # 'png' | 'pdf' | 'svg' | 'jpg'
    save_dpi: int = 150
    save_bbox_inches: str = "tight"

    # ─────────────────────────────── PLOTLY ──────────────────────────────────

    plotly_template: str = "plotly_white"
    """Plotly built-in template: 'plotly' | 'plotly_white' | 'plotly_dark' | 'ggplot2' | 'seaborn' | 'simple_white' | 'none'."""
    plotly_height: Optional[int] = None
    plotly_width: Optional[int] = None

    # Plotly title
    plotly_title_x: float = 0.5
    plotly_title_y: Optional[float] = None
    plotly_title_font_size: Optional[int] = None
    plotly_title_font_color: Optional[str] = None

    # Plotly global font
    plotly_font_family: Optional[str] = None
    plotly_font_size: Optional[int] = None
    plotly_font_color: Optional[str] = None

    # Plotly background
    plotly_plot_bgcolor: Optional[str] = None
    plotly_paper_bgcolor: Optional[str] = None

    # Plotly colors
    plotly_colorway: Optional[List[str]] = None

    # Plotly legend
    plotly_showlegend: Optional[bool] = None
    plotly_legend_x: Optional[float] = None
    plotly_legend_y: Optional[float] = None
    plotly_legend_orientation: Optional[str] = None  # 'h' | 'v'

    # Plotly margins
    plotly_margin: Optional[Dict[str, int]] = None
    """Dict with keys l, r, t, b (pixels), e.g. {'l': 40, 'r': 40, 't': 60, 'b': 40}."""

    # Plotly x-axis
    plotly_xaxis_title: Optional[str] = None
    plotly_xaxis_showgrid: Optional[bool] = None
    plotly_xaxis_gridcolor: Optional[str] = None
    plotly_xaxis_tickformat: Optional[str] = None
    plotly_xaxis_type: Optional[str] = None   # 'linear' | 'log' | 'date' | 'category'
    plotly_xaxis_range: Optional[List] = None
    plotly_xaxis_showticklabels: Optional[bool] = None
    plotly_xaxis_tickangle: Optional[float] = None

    # Plotly y-axis
    plotly_yaxis_title: Optional[str] = None
    plotly_yaxis_showgrid: Optional[bool] = None
    plotly_yaxis_gridcolor: Optional[str] = None
    plotly_yaxis_tickformat: Optional[str] = None
    plotly_yaxis_type: Optional[str] = None
    plotly_yaxis_range: Optional[List] = None
    plotly_yaxis_showticklabels: Optional[bool] = None
    plotly_yaxis_tickangle: Optional[float] = None

    # Plotly hover
    plotly_hovermode: Optional[str] = None
    """'x' | 'y' | 'closest' | 'x unified' | 'y unified' | False."""
    plotly_hoverlabel_bgcolor: Optional[str] = None
    plotly_hoverlabel_font_size: Optional[int] = None
    plotly_hoverlabel_font_color: Optional[str] = None


# ─────────────────────────────────────────────────────────────────────────────
# PlotFormatter
# ─────────────────────────────────────────────────────────────────────────────

class PlotFormatter:
    """Applies a PlotConfig to a matplotlib or plotly figure."""

    def __init__(self, config: PlotConfig) -> None:
        self.cfg = config

    # ── Context managers for the "pre" phase ─────────────────────────────────

    def _context_stack(self) -> contextlib.ExitStack:
        """
        Returns an ExitStack with all style/theme contexts entered.
        Call inside a ``with`` block that wraps the user's plot function.
        """
        stack = contextlib.ExitStack()
        cfg = self.cfg

        if cfg.style:
            try:
                import matplotlib.pyplot as plt
                stack.enter_context(plt.style.context(cfg.style))
            except Exception:
                pass

        # Build rc dict for font + color cycle
        rc: Dict[str, Any] = {}
        if cfg.font_family:
            rc["font.family"] = cfg.font_family
        if cfg.color_cycle:
            import matplotlib as mpl
            rc["axes.prop_cycle"] = mpl.cycler(color=cfg.color_cycle)
        if rc:
            import matplotlib.pyplot as plt
            stack.enter_context(plt.rc_context(rc))

        try:
            import seaborn as sns
            if cfg.seaborn_style:
                stack.enter_context(sns.axes_style(cfg.seaborn_style))
            if cfg.seaborn_context:
                stack.enter_context(
                    sns.plotting_context(cfg.seaborn_context, font_scale=cfg.font_scale)
                )
            if cfg.palette:
                stack.enter_context(sns.color_palette(cfg.palette))
        except ImportError:
            pass

        return stack

    # ── Matplotlib post-formatting ────────────────────────────────────────────

    def apply_matplotlib(self, fig=None) -> Any:
        import matplotlib.pyplot as plt
        import matplotlib.ticker as ticker

        cfg = self.cfg

        if fig is None:
            fig = plt.gcf()

        fig.set_size_inches(cfg.figsize)
        fig.set_dpi(cfg.dpi)
        fig.patch.set_facecolor(cfg.facecolor)

        if cfg.suptitle:
            fig.suptitle(
                cfg.suptitle,
                fontsize=cfg.title_fontsize + 2,
                fontweight=cfg.title_fontweight,
                y=cfg.suptitle_y,
            )

        for ax in fig.get_axes():
            ax.set_facecolor(cfg.axes_facecolor)

            # Title & subtitle
            if cfg.title:
                ax.set_title(
                    cfg.title,
                    fontsize=cfg.title_fontsize,
                    fontweight=cfg.title_fontweight,
                    color=cfg.title_color,
                    pad=cfg.title_pad,
                    loc=cfg.title_loc,
                )
            if cfg.subtitle:
                ax.text(
                    0.5, 1.01, cfg.subtitle,
                    transform=ax.transAxes,
                    fontsize=cfg.subtitle_fontsize,
                    color=cfg.subtitle_color,
                    ha="center", va="bottom", style="italic",
                )

            # Axis labels
            if cfg.xlabel is not None:
                ax.set_xlabel(
                    cfg.xlabel,
                    fontsize=cfg.label_fontsize,
                    color=cfg.label_color,
                    labelpad=cfg.label_pad,
                )
            if cfg.ylabel is not None:
                ax.set_ylabel(
                    cfg.ylabel,
                    fontsize=cfg.label_fontsize,
                    color=cfg.label_color,
                    labelpad=cfg.label_pad,
                )

            # Limits & scale
            if cfg.xlim:
                ax.set_xlim(cfg.xlim)
            if cfg.ylim:
                ax.set_ylim(cfg.ylim)
            if cfg.xscale:
                ax.set_xscale(cfg.xscale)
            if cfg.yscale:
                ax.set_yscale(cfg.yscale)

            # Ticks
            ax.tick_params(axis="both", labelsize=cfg.tick_fontsize, colors=cfg.tick_color)
            ax.tick_params(axis="x", rotation=cfg.xtick_rotation)
            ax.tick_params(axis="y", rotation=cfg.ytick_rotation)
            if cfg.xtick_rotation != 0:
                for label in ax.get_xticklabels():
                    label.set_ha(cfg.xtick_ha)

            if cfg.xtick_format:
                ax.xaxis.set_major_formatter(ticker.StrMethodFormatter(cfg.xtick_format))
            if cfg.ytick_format:
                ax.yaxis.set_major_formatter(ticker.StrMethodFormatter(cfg.ytick_format))

            # Grid
            if cfg.show_grid:
                ax.grid(
                    True,
                    axis=cfg.grid_axis,
                    color=cfg.grid_color,
                    linestyle=cfg.grid_linestyle,
                    linewidth=cfg.grid_linewidth,
                    alpha=cfg.grid_alpha,
                )
                ax.set_axisbelow(True)
            else:
                ax.grid(False)

            # Spines
            for side, visible in (
                ("top", cfg.show_top_spine),
                ("right", cfg.show_right_spine),
                ("bottom", cfg.show_bottom_spine),
                ("left", cfg.show_left_spine),
            ):
                ax.spines[side].set_visible(visible)
                if visible:
                    ax.spines[side].set_color(cfg.spine_color)
                    ax.spines[side].set_linewidth(cfg.spine_linewidth)

            # Legend
            legend = ax.get_legend()
            if legend:
                if not cfg.show_legend:
                    legend.remove()
                else:
                    legend_kw: Dict[str, Any] = {
                        "loc": cfg.legend_loc,
                        "fontsize": cfg.legend_fontsize,
                        "frameon": cfg.legend_frameon,
                        "framealpha": cfg.legend_framealpha,
                        "edgecolor": cfg.legend_edgecolor,
                        "ncol": cfg.legend_ncol,
                    }
                    if cfg.legend_bbox_to_anchor:
                        legend_kw["bbox_to_anchor"] = cfg.legend_bbox_to_anchor
                    if cfg.legend_title:
                        legend_kw["title"] = cfg.legend_title
                        legend_kw["title_fontsize"] = cfg.legend_title_fontsize
                    ax.legend(**legend_kw)

            # Watermark
            if cfg.watermark:
                ax.text(
                    0.5, 0.5, cfg.watermark,
                    transform=ax.transAxes,
                    fontsize=cfg.watermark_fontsize,
                    color="gray",
                    alpha=cfg.watermark_alpha,
                    ha="center", va="center",
                    rotation=cfg.watermark_rotation,
                    fontweight="bold",
                    zorder=0,
                )

        # Footer
        if cfg.footer_text:
            fig.text(
                0.99, 0.01, cfg.footer_text,
                ha="right", va="bottom",
                fontsize=cfg.annotation_fontsize,
                color=cfg.footer_color,
                transform=fig.transFigure,
            )

        # Layout
        if cfg.tight_layout:
            try:
                fig.tight_layout(rect=cfg.layout_rect) if cfg.layout_rect else fig.tight_layout()
            except Exception:
                pass

        # Save
        if cfg.save_path:
            fig.savefig(
                cfg.save_path,
                format=cfg.save_format,
                dpi=cfg.save_dpi,
                bbox_inches=cfg.save_bbox_inches,
            )

        return fig

    # ── Plotly post-formatting ────────────────────────────────────────────────

    def apply_plotly(self, fig) -> Any:
        cfg = self.cfg
        layout: Dict[str, Any] = {"template": cfg.plotly_template}

        # Title
        if cfg.title:
            title_dict: Dict[str, Any] = {"text": cfg.title, "x": cfg.plotly_title_x}
            if cfg.plotly_title_y is not None:
                title_dict["y"] = cfg.plotly_title_y
            title_font: Dict[str, Any] = {}
            if cfg.plotly_title_font_size:
                title_font["size"] = cfg.plotly_title_font_size
            if cfg.plotly_title_font_color:
                title_font["color"] = cfg.plotly_title_font_color
            if title_font:
                title_dict["font"] = title_font
            layout["title"] = title_dict

        # Dimensions
        if cfg.plotly_height is not None:
            layout["height"] = cfg.plotly_height
        if cfg.plotly_width is not None:
            layout["width"] = cfg.plotly_width
        if cfg.plotly_margin is not None:
            layout["margin"] = cfg.plotly_margin

        # Global font
        font: Dict[str, Any] = {}
        for attr, key in (
            ("plotly_font_family", "family"),
            ("plotly_font_size", "size"),
            ("plotly_font_color", "color"),
        ):
            val = getattr(cfg, attr)
            if val is not None:
                font[key] = val
        if font:
            layout["font"] = font

        # Background
        if cfg.plotly_plot_bgcolor is not None:
            layout["plot_bgcolor"] = cfg.plotly_plot_bgcolor
        if cfg.plotly_paper_bgcolor is not None:
            layout["paper_bgcolor"] = cfg.plotly_paper_bgcolor

        # Color sequence
        if cfg.plotly_colorway is not None:
            layout["colorway"] = cfg.plotly_colorway

        # Legend
        if cfg.plotly_showlegend is not None:
            layout["showlegend"] = cfg.plotly_showlegend
        legend_dict: Dict[str, Any] = {}
        for attr, key in (
            ("plotly_legend_x", "x"),
            ("plotly_legend_y", "y"),
            ("plotly_legend_orientation", "orientation"),
        ):
            val = getattr(cfg, attr)
            if val is not None:
                legend_dict[key] = val
        if legend_dict:
            layout["legend"] = legend_dict

        # Hover
        if cfg.plotly_hovermode is not None:
            layout["hovermode"] = cfg.plotly_hovermode
        hoverlabel: Dict[str, Any] = {}
        if cfg.plotly_hoverlabel_bgcolor is not None:
            hoverlabel["bgcolor"] = cfg.plotly_hoverlabel_bgcolor
        hover_font: Dict[str, Any] = {}
        if cfg.plotly_hoverlabel_font_size is not None:
            hover_font["size"] = cfg.plotly_hoverlabel_font_size
        if cfg.plotly_hoverlabel_font_color is not None:
            hover_font["color"] = cfg.plotly_hoverlabel_font_color
        if hover_font:
            hoverlabel["font"] = hover_font
        if hoverlabel:
            layout["hoverlabel"] = hoverlabel

        # X axis
        xaxis: Dict[str, Any] = {}
        x_title = cfg.plotly_xaxis_title or cfg.xlabel
        if x_title:
            xaxis["title"] = x_title
        for attr, key in (
            ("plotly_xaxis_showgrid", "showgrid"),
            ("plotly_xaxis_gridcolor", "gridcolor"),
            ("plotly_xaxis_tickformat", "tickformat"),
            ("plotly_xaxis_type", "type"),
            ("plotly_xaxis_range", "range"),
            ("plotly_xaxis_showticklabels", "showticklabels"),
            ("plotly_xaxis_tickangle", "tickangle"),
        ):
            val = getattr(cfg, attr)
            if val is not None:
                xaxis[key] = val
        if xaxis:
            layout["xaxis"] = xaxis

        # Y axis
        yaxis: Dict[str, Any] = {}
        y_title = cfg.plotly_yaxis_title or cfg.ylabel
        if y_title:
            yaxis["title"] = y_title
        for attr, key in (
            ("plotly_yaxis_showgrid", "showgrid"),
            ("plotly_yaxis_gridcolor", "gridcolor"),
            ("plotly_yaxis_tickformat", "tickformat"),
            ("plotly_yaxis_type", "type"),
            ("plotly_yaxis_range", "range"),
            ("plotly_yaxis_showticklabels", "showticklabels"),
            ("plotly_yaxis_tickangle", "tickangle"),
        ):
            val = getattr(cfg, attr)
            if val is not None:
                yaxis[key] = val
        if yaxis:
            layout["yaxis"] = yaxis

        fig.update_layout(**layout)

        if cfg.save_path:
            try:
                fig.write_image(cfg.save_path)
            except Exception as exc:
                import warnings
                warnings.warn(f"plot_formatter: could not save plotly figure – {exc}")

        return fig

    # ── Dispatcher ───────────────────────────────────────────────────────────

    def apply(self, result: Any) -> Any:
        """Detect return type and route to the correct formatter."""
        # Plotly
        try:
            import plotly.basedatatypes as _pbt
            if isinstance(result, _pbt.BaseFigure):
                return self.apply_plotly(result)
        except ImportError:
            pass

        # Matplotlib Figure
        try:
            import matplotlib.figure as _mfig
            if isinstance(result, _mfig.Figure):
                return self.apply_matplotlib(fig=result)
        except ImportError:
            pass

        # Matplotlib Axes or tuple/list (e.g. fig, ax = plt.subplots())
        try:
            import matplotlib.axes as _maxes
            if isinstance(result, _maxes.Axes):
                import matplotlib.pyplot as plt
                return self.apply_matplotlib(fig=plt.gcf())
            if isinstance(result, (tuple, list)):
                for item in result:
                    if isinstance(item, _maxes.Axes):
                        import matplotlib.pyplot as plt
                        return self.apply_matplotlib(fig=plt.gcf())
        except ImportError:
            pass

        # Fallback: apply to current matplotlib figure
        try:
            import matplotlib.pyplot as plt
            return self.apply_matplotlib(fig=plt.gcf())
        except Exception:
            return result


# ─────────────────────────────────────────────────────────────────────────────
# plot_formatter decorator
# ─────────────────────────────────────────────────────────────────────────────

def plot_formatter(config_or_func=None, **kwargs):
    """
    Decorator that applies PlotConfig formatting to any plot function.

    Three call signatures are supported:

    .. code-block:: python

        # 1. Pass a PlotConfig object
        @plot_formatter(cfg)
        def my_chart(df): ...

        # 2. Pass keyword args directly (builds a PlotConfig internally)
        @plot_formatter(title="Sales", figsize=(14, 5), show_grid=False)
        def my_chart(df): ...

        # 3. No arguments – uses all PlotConfig defaults
        @plot_formatter
        def my_chart(df): ...
    """

    def _make_wrapper(func: Callable, cfg: PlotConfig) -> Callable:
        formatter = PlotFormatter(cfg)

        @functools.wraps(func)
        def wrapper(*args, **kw):
            with formatter._context_stack():
                result = func(*args, **kw)
            return formatter.apply(result)

        return wrapper

    # ── Signature: @plot_formatter  (no call, no parens) ─────────────────────
    if callable(config_or_func):
        return _make_wrapper(config_or_func, PlotConfig())

    # ── Resolve config ────────────────────────────────────────────────────────
    if isinstance(config_or_func, PlotConfig):
        cfg = dataclasses.replace(config_or_func, **kwargs) if kwargs else config_or_func
    elif config_or_func is None:
        cfg = PlotConfig(**kwargs)
    else:
        raise TypeError(
            f"plot_formatter: expected a PlotConfig or keyword args, "
            f"got {type(config_or_func).__name__}"
        )

    def decorator(func: Callable) -> Callable:
        return _make_wrapper(func, cfg)

    return decorator


# ─────────────────────────────────────────────────────────────────────────────
# Pre-built themes
# ─────────────────────────────────────────────────────────────────────────────

CLEAN_THEME = PlotConfig(
    seaborn_style="whitegrid",
    show_top_spine=False,
    show_right_spine=False,
    grid_color="#eeeeee",
    grid_linestyle="-",
    grid_alpha=0.9,
    facecolor="white",
    axes_facecolor="white",
    plotly_template="plotly_white",
)
"""Clean white background with subtle horizontal gridlines."""

DARK_THEME = PlotConfig(
    style="dark_background",
    facecolor="#1e1e1e",
    axes_facecolor="#2d2d2d",
    title_color="#ffffff",
    label_color="#cccccc",
    tick_color="#aaaaaa",
    grid_color="#444444",
    spine_color="#555555",
    footer_color="#777777",
    plotly_template="plotly_dark",
    plotly_plot_bgcolor="#2d2d2d",
    plotly_paper_bgcolor="#1e1e1e",
)
"""Dark theme for presentations or dashboards."""

PUBLICATION_THEME = PlotConfig(
    figsize=(7, 4.5),
    dpi=150,
    font_family="serif",
    seaborn_style="ticks",
    seaborn_context="paper",
    font_scale=1.1,
    title_fontsize=13,
    label_fontsize=11,
    tick_fontsize=9,
    legend_fontsize=9,
    show_grid=False,
    show_top_spine=False,
    show_right_spine=False,
    spine_color="#333333",
    tight_layout=True,
    plotly_template="simple_white",
)
"""Compact serif layout suited for academic papers and reports."""

MINIMAL_THEME = PlotConfig(
    show_grid=False,
    show_top_spine=False,
    show_right_spine=False,
    show_left_spine=False,
    show_bottom_spine=False,
    facecolor="white",
    axes_facecolor="white",
    seaborn_style="white",
    plotly_template="none",
)
"""No spines, no grid – maximum whitespace."""

PRESENTATION_THEME = PlotConfig(
    figsize=(14, 7),
    dpi=100,
    seaborn_context="talk",
    font_scale=1.2,
    title_fontsize=22,
    label_fontsize=16,
    tick_fontsize=13,
    legend_fontsize=13,
    show_top_spine=False,
    show_right_spine=False,
    grid_color="#dddddd",
    plotly_template="plotly_white",
    plotly_height=500,
    plotly_width=1000,
)
"""Large fonts and generous figure size for slides and presentations."""
