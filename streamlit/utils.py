"""
Cart2Insights - Streamlit Utility Functions Module
Contains formatting, metric calculation, and chart styling helpers.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def format_currency(value: float, currency: str = "R$") -> str:
    """Format numeric values as localized currency string."""
    if pd.isna(value):
        return f"{currency} 0.00"
    return f"{currency} {value:,.2f}"


def format_number(value: int) -> str:
    """Format integers with comma thousand separators."""
    if pd.isna(value):
        return "0"
    return f"{int(value):,}"


def format_percentage(value: float) -> str:
    """Format floating point numbers as percentage."""
    if pd.isna(value):
        return "0.0%"
    return f"{value:.1f}%"


def apply_chart_theme(fig, height: int = 380, show_grid: bool = True):
    """Apply consistent styling across all Plotly charts in the dashboard."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=30, b=20),
        font=dict(family="sans-serif", size=12),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    if show_grid:
        fig.update_xaxes(showgrid=True, gridcolor="#f0f2f5")
        fig.update_yaxes(showgrid=True, gridcolor="#f0f2f5")
    return fig
