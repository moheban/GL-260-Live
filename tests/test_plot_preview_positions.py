"""Exercise actual legend geometry across display, preview, and export sizes."""

import numpy as np
import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("figure_legend", [False, True])
def test_legend_position_round_trip(app, figure_legend, tmp_path):
    """Transfer a dragged legend through preview and a real SVG export.

    App and temporary-path fixtures isolate figures/files; the boolean selects
    figure or axes legends. Returns None, writes one SVG, and raises on drift.
    """
    figures = []
    legends = []
    for size, dpi in [((8, 4), 100), ((11, 8.5), 150), ((6, 5), 200)]:
        fig = app.Figure(figsize=size, dpi=dpi)
        app.FigureCanvasAgg(fig)
        ax = fig.add_subplot()
        ax.plot([0, 1], [0, 1], label="Trace")
        legend = (fig if figure_legend else ax).legend(
            loc=(0.23, 0.41), bbox_to_anchor=(0.1, 0.2, 0.8, 0.7)
        )
        figures.append(fig)
        legends.append(legend)
    host = object()
    transfer = app.UnifiedApp._transfer_plot_legend_positions

    def position(index):
        """Measure normalized legend corner for an integer figure index.

        Returns two floats after drawing the transient canvas; errors propagate.
        """
        fig = figures[index]
        legend = legends[index]
        fig.canvas.draw()
        bbox = legend.get_window_extent(fig.canvas.get_renderer())
        transform = fig.transFigure if figure_legend else fig.axes[0].transAxes
        return transform.inverted().transform((bbox.x0, bbox.y0))

    original = position(0)
    transfer(host, figures[0], figures[1])
    np.testing.assert_allclose(position(1), original, atol=1e-10)
    legends[1].set_loc((0.62, 0.18))
    moved = position(1)
    transfer(host, figures[1], figures[0])
    transfer(host, figures[0], figures[2])
    np.testing.assert_allclose(position(0), moved, atol=1e-10)
    np.testing.assert_allclose(position(2), moved, atol=1e-10)
    figures[2].savefig(tmp_path / "plot.svg")
    np.testing.assert_allclose(position(2), moved, atol=1e-10)
    assert (tmp_path / "plot.svg").stat().st_size > 100
