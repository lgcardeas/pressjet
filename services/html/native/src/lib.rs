//! Layout of consecutive, equal-height print rows with resolved CSS column widths.
//! Coordinates are CSS pixels throughout. Page-edge rows go to the fragmentation engine.
mod dom;

use pyo3::prelude::*;

/// Resolved CSS declarations and the reference geometry of one sample cell.
#[derive(FromPyObject)]
struct ColumnSpec {
    basis: f64,
    grow: f64,
    left: f64,
    right: f64,
    align: f64,
    measured_x: f64,
    measured_width: f64,
}

#[pyclass(frozen)]
struct RowLayout {
    // Content left edge, content width, and horizontal text alignment (0, 0.5, or 1).
    columns: Vec<(f64, f64, f64)>,
}

#[pymethods]
impl RowLayout {
    /// Solve one nowrap flex line with fixed or zero-basis growing columns.
    /// An intrinsic min-width, auto margin or shrink that changes this geometry
    /// invalidates the model. Continue through the general engine in that case.
    #[staticmethod]
    fn solve(x: f64, width: f64, justify: &str, specs: Vec<ColumnSpec>) -> Option<Self> {
        if specs.is_empty() || specs.len() > 32 {
            return None;
        }
        let occupied: f64 = specs.iter().map(|c| c.basis + c.left + c.right).sum();
        let remaining = width - occupied;
        if !remaining.is_finite() || remaining < 0.0 {
            return None;
        }
        let grow: f64 = specs.iter().map(|c| c.grow).sum();
        let spare = remaining * (1.0 - grow.min(1.0));
        let count = specs.len() as f64;
        let (offset, gap) = match justify {
            "normal" | "start" | "flex-start" => (0., 0.),
            "end" | "flex-end" => (spare, 0.),
            "center" => (spare / 2., 0.),
            "space-between" if count > 1. => (0., spare / (count - 1.)),
            "space-between" => (0., 0.),
            "space-around" => (spare / count / 2., spare / count),
            "space-evenly" => (spare / (count + 1.), spare / (count + 1.)),
            _ => return None,
        };
        let mut cursor = x + offset;
        let mut columns = Vec::with_capacity(specs.len());
        for cell in specs {
            let w = cell.basis + remaining * cell.grow / grow.max(1.);
            let left = cursor + cell.left;
            if (left - cell.measured_x).abs() > 1e-8 || (w - cell.measured_width).abs() > 1e-8 {
                return None;
            }
            // Snap mathematically equivalent coordinates to the writer's reference rounding.
            columns.push((cell.measured_x, cell.measured_width, cell.align));
            cursor += cell.left + w + cell.right + gap;
        }
        Some(Self { columns })
    }

    /// Place actual shaped lines. A line that needs wrapping requires full layout.
    fn positions(&self, widths: Vec<f64>) -> Option<Vec<f64>> {
        if widths.len() != self.columns.len() {
            return None;
        }
        self.columns
            .iter()
            .zip(widths)
            .map(|(&(x, w, a), text)| {
                (text.is_finite() && text >= 0.0 && text < w).then_some(x + (w - text) * a)
            })
            .collect()
    }
}

/// Group rows that fit a page. Keep the first and last document rows as guards
/// for their neighbors. At an ambiguous break the compatibility engine lays out
/// the crossing row and decides which decorations survive the break.
#[pyfunction]
fn interior_runs(
    count: usize,
    height: f64,
    first_space: f64,
    page_space: f64,
    top_decoration: f64,
    line_height: f64,
) -> Vec<(usize, usize)> {
    if count > 12000
        || !height.is_finite()
        || height <= 0.0
        || !first_space.is_finite()
        || !page_space.is_finite()
        || !top_decoration.is_finite()
        || !(0.0..height).contains(&top_decoration)
        || !line_height.is_finite()
        || line_height <= 0.0
        || page_space < height * 4.0
    {
        return Vec::new();
    }
    let mut start = 0;
    let mut space = first_space;
    let mut guard = true;
    let mut runs = Vec::new();
    while start < count {
        let fit = ((space / height).floor().max(0.0) as usize).min(count - start);
        let first = start + usize::from(guard);
        let last = (start + fit).min(count - 1);
        if last > first + 1 {
            runs.push((first, last));
        }
        start += fit;
        guard = space - height * fit as f64 >= top_decoration + line_height - 1e-6;
        space = page_space + if guard { top_decoration } else { 0.0 };
    }
    runs
}

/// CSS coordinates of each border box and single-line content box. Accumulate
/// used heights in layout order to preserve the PDF writer's decimal rounding.
#[pyfunction]
fn row_frames(
    start: f64,
    count: usize,
    line: f64,
    padding: (f64, f64),
    border: (f64, f64),
) -> Vec<(f64, f64, f64)> {
    let mut y = start;
    (0..count.min(12000))
        .map(|_| {
            let content = y + padding.0 + border.0;
            let height = (content + line - content) + padding.0 + padding.1 + border.0 + border.1;
            let frame = (y, content, height);
            y += height;
            frame
        })
        .collect()
}

#[pymodule]
fn pressjet_html_layout(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(dom::parse_dom, m)?)?;
    m.add_function(wrap_pyfunction!(row_frames, m)?)?;
    m.add_class::<RowLayout>()?;
    m.add_function(wrap_pyfunction!(interior_runs, m)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mixed_alignment_and_overflow() {
        let layout = RowLayout {
            columns: vec![(2., 40., 0.), (42., 20., 0.5), (62., 30., 1.)],
        };
        assert_eq!(
            layout.positions(vec![12., 8., 6.]),
            Some(vec![2., 48., 86.])
        );
        assert!(layout.positions(vec![42., 8., 6.]).is_none());
    }

    #[test]
    fn growing_columns_match_the_reference_allocation() {
        let column = |basis, grow, right, measured_x, measured_width| ColumnSpec {
            basis,
            grow,
            right,
            measured_x,
            measured_width,
            left: 0.,
            align: 0.,
        };
        let specs = vec![column(0., 1., 10., 20., 60.), column(30., 0., 0., 90., 30.)];
        let line = RowLayout::solve(20., 100., "normal", specs).unwrap();
        assert_eq!(line.positions(vec![55., 16.]), Some(vec![20., 90.]));
        let frozen = vec![column(0., 1., 0., 20., 125.)];
        assert!(RowLayout::solve(20., 100., "normal", frozen).is_none());
    }

    #[test]
    fn partial_first_page_and_trimmed_continuation() {
        assert_eq!(
            interior_runs(24, 10., 39., 97., 3., 6.),
            vec![(1, 3), (4, 13), (13, 22)]
        );
        assert_eq!(interior_runs(8, 10., 0., 100., 0., 8.), vec![(0, 7)]);
        assert!(interior_runs(8, 0., 10., 100., 0., 8.).is_empty());
    }
}
