//! Painting: writing laid-out pages into a PDF with Krilla.
//!
//! Clip the background to the rounded box, paint each border, then paint the node's content
//! and its children. Each paint uses its own opacity.

use krilla::Document as PdfDocument;
use krilla::color::rgb;
use krilla::geom::{Path, PathBuilder, Point, Transform};
use krilla::metadata::Metadata;
use krilla::num::NormalizedF32;
use krilla::page::PageSettings;
use krilla::paint::{Fill, FillRule, LineCap, LineJoin, Stroke, StrokeDash};
use krilla::surface::Surface;
use krilla::text::{GlyphId, KrillaGlyph};

use crate::fonts::fonts;
use crate::layout::paginate::LaidPage;
use crate::layout::style::{
    BOTTOM, BOTTOM_LEFT, BOTTOM_RIGHT, BorderStyle, Color, LEFT, Length, ObjectFit, RIGHT, Style,
    TOP, TOP_LEFT, TOP_RIGHT, TransformStep,
};
use crate::layout::tree::{Kind, Node};

/// The control point distance that makes a cubic curve a quarter circle.
/// The slant of synthesized italics: tan(14°), the oblique angle CSS uses by default.
const SYNTHETIC_SLANT: f32 = 0.25;
const KAPPA: f32 = 4.0 * ((std::f32::consts::SQRT_2 - 1.0) / 3.0);

#[derive(Clone, Copy)]
struct Bounds {
    x: f32,
    y: f32,
    width: f32,
    height: f32,
}

fn fill(color: Color, opacity: f32) -> Fill {
    Fill {
        paint: rgb::Color::new(color.red, color.green, color.blue).into(),
        opacity: NormalizedF32::new(opacity.clamp(0.0, 1.0)).unwrap_or(NormalizedF32::ONE),
        rule: FillRule::NonZero,
    }
}

/// The opacity of a paint: the lower of the color's alpha and the node's opacity.
fn paint_opacity(color: Color, node: &Node) -> f32 {
    color.alpha.min(node.style.opacity.unwrap_or(1.0))
}

fn corner_radii(node: &Node, bounds: Bounds) -> [f32; 4] {
    let limit = 0.5 * bounds.width.min(bounds.height);

    node.style.radius.map(|radius| {
        let points = match radius {
            Length::Points(points) => points,
            Length::Fraction(fraction) => fraction * bounds.width.min(bounds.height),
            Length::Auto => 0.0,
        };

        points.clamp(0.0, limit.max(0.0))
    })
}

/// Appends a closed box whose corners are elliptical arcs of the given radii.
fn add_rounded(builder: &mut PathBuilder, bounds: Bounds, radii: [(f32, f32); 4]) {
    let Bounds { x, y, width, height } = bounds;
    let (right, bottom) = (x + width, y + height);
    let [(tl_x, tl_y), (tr_x, tr_y), (br_x, br_y), (bl_x, bl_y)] = radii;
    let rest = 1.0 - KAPPA;

    builder.move_to(x + tl_x, y);
    builder.line_to(right - tr_x, y);
    builder.cubic_to(right - tr_x * rest, y, right, y + tr_y * rest, right, y + tr_y);
    builder.line_to(right, bottom - br_y);
    builder.cubic_to(
        right,
        bottom - br_y * rest,
        right - br_x * rest,
        bottom,
        right - br_x,
        bottom,
    );
    builder.line_to(x + bl_x, bottom);
    builder.cubic_to(x + bl_x * rest, bottom, x, bottom - bl_y * rest, x, bottom - bl_y);
    builder.line_to(x, y + tl_y);
    builder.cubic_to(x, y + tl_y * rest, x + tl_x * rest, y, x + tl_x, y);
    builder.close();
}

fn rounded_path(bounds: Bounds, radii: [f32; 4]) -> Option<Path> {
    let mut builder = PathBuilder::new();

    add_rounded(&mut builder, bounds, radii.map(|radius| (radius, radius)));

    builder.finish()
}

fn polygon(points: &[(f32, f32)]) -> Option<Path> {
    let mut builder = PathBuilder::new();
    let (first, rest) = points.split_first()?;

    builder.move_to(first.0, first.1);

    for point in rest {
        builder.line_to(point.0, point.1);
    }

    builder.close();
    builder.finish()
}

fn paint_background(surface: &mut Surface, node: &Node, bounds: Bounds) {
    let Some(color) = node.style.background else { return };
    let Some(path) = rounded_path(bounds, corner_radii(node, bounds)) else { return };

    surface.set_stroke(None);
    surface.set_fill(Some(fill(color, paint_opacity(color, node))));
    surface.draw_path(&path);
}

/// The band between the outer edge of the box and the inner edge of its borders.
fn border_ring(bounds: Bounds, radii: [f32; 4], widths: [f32; 4]) -> Option<Path> {
    let mut builder = PathBuilder::new();

    add_rounded(&mut builder, bounds, radii.map(|radius| (radius, radius)));

    let inner = Bounds {
        x: bounds.x + widths[LEFT],
        y: bounds.y + widths[TOP],
        width: bounds.width - widths[LEFT] - widths[RIGHT],
        height: bounds.height - widths[TOP] - widths[BOTTOM],
    };

    if inner.width > 0.0 && inner.height > 0.0 {
        let shrink = |radius: f32, horizontal: usize, vertical: usize| {
            ((radius - widths[horizontal]).max(0.0), (radius - widths[vertical]).max(0.0))
        };

        add_rounded(
            &mut builder,
            inner,
            [
                shrink(radii[TOP_LEFT], LEFT, TOP),
                shrink(radii[TOP_RIGHT], RIGHT, TOP),
                shrink(radii[BOTTOM_RIGHT], RIGHT, BOTTOM),
                shrink(radii[BOTTOM_LEFT], LEFT, BOTTOM),
            ],
        );
    }

    builder.finish()
}

/// The outer edge of one side, from the middle of one corner to the middle of the next.
fn side_edge(side: usize, bounds: Bounds, radii: [f32; 4]) -> Option<Path> {
    let Bounds { x, y, width, height } = bounds;
    let (right, bottom) = (x + width, y + height);
    let rest = 1.0 - KAPPA;
    let [tl, tr, br, bl] = radii;
    let mut builder = PathBuilder::new();

    match side {
        TOP => {
            builder.move_to(x, y + tl);
            builder.cubic_to(x, y + tl * rest, x + tl * rest, y, x + tl, y);
            builder.line_to(right - tr, y);
            builder.cubic_to(right - tr * rest, y, right, y + tr * rest, right, y + tr);
        }
        RIGHT => {
            builder.move_to(right - tr, y);
            builder.cubic_to(right - tr * rest, y, right, y + tr * rest, right, y + tr);
            builder.line_to(right, bottom - br);
            builder.cubic_to(
                right,
                bottom - br * rest,
                right - br * rest,
                bottom,
                right - br,
                bottom,
            );
        }
        BOTTOM => {
            builder.move_to(right, bottom - br);
            builder.cubic_to(
                right,
                bottom - br * rest,
                right - br * rest,
                bottom,
                right - br,
                bottom,
            );
            builder.line_to(x + bl, bottom);
            builder.cubic_to(x + bl * rest, bottom, x, bottom - bl * rest, x, bottom - bl);
        }
        _ => {
            builder.move_to(x + bl, bottom);
            builder.cubic_to(x + bl * rest, bottom, x, bottom - bl * rest, x, bottom - bl);
            builder.line_to(x, y + tl);
            builder.cubic_to(x, y + tl * rest, x + tl * rest, y, x + tl, y);
        }
    }

    builder.finish()
}

/// The part of the box one side's border may paint: bounded by the side itself and by the
/// diagonals that divide each corner between its two borders.
fn side_wedge(side: usize, bounds: Bounds, widths: [f32; 4]) -> Option<Path> {
    let Bounds { x, y, width, height } = bounds;
    let (right, bottom) = (x + width, y + height);
    let [top_width, right_width, bottom_width, left_width] = widths;

    // The two outer corners of the side, clockwise, each with the direction of its diagonal.
    let (start, end, from_start, from_end) = match side {
        TOP => ((x, y), (right, y), (left_width, top_width), (-right_width, top_width)),
        RIGHT => {
            ((right, y), (right, bottom), (-right_width, top_width), (-right_width, -bottom_width))
        }
        BOTTOM => (
            (right, bottom),
            (x, bottom),
            (-right_width, -bottom_width),
            (left_width, -bottom_width),
        ),
        _ => ((x, bottom), (x, y), (left_width, -bottom_width), (left_width, top_width)),
    };

    let determinant = from_end.0 * from_start.1 - from_start.0 * from_end.1;

    if determinant.abs() > 1e-6 {
        // The diagonals meet: the side owns the triangle up to that point.
        let (dx, dy) = (end.0 - start.0, end.1 - start.1);
        let along = (from_end.0 * dy - from_end.1 * dx) / determinant;

        return polygon(&[
            start,
            end,
            (start.0 + from_start.0 * along, start.1 + from_start.1 * along),
        ]);
    }

    // Parallel diagonals, as when the neighbouring sides have no border: a band across the box.
    let reach = (width + height) / from_start.0.hypot(from_start.1).max(1e-6);

    polygon(&[
        start,
        end,
        (end.0 + from_end.0 * reach, end.1 + from_end.1 * reach),
        (start.0 + from_start.0 * reach, start.1 + from_start.1 * reach),
    ])
}

/// The share of the box on one side's edge, so a border never paints over the opposite one:
/// the box is divided between facing sides in proportion to their border widths.
fn side_share(side: usize, bounds: Bounds, widths: [f32; 4]) -> Option<Path> {
    let Bounds { x, y, width, height } = bounds;
    let facing = widths[(side + 2) % 4];
    let fraction = widths[side] / (widths[side] + facing);

    let (left, top, right, bottom) = match side {
        TOP => (x, y, x + width, y + height * fraction),
        RIGHT => (x + width * (1.0 - fraction), y, x + width, y + height),
        BOTTOM => (x, y + height * (1.0 - fraction), x + width, y + height),
        _ => (x, y, x + width * fraction, y + height),
    };

    polygon(&[(left, top), (right, top), (right, bottom), (left, bottom)])
}

/// Borders on a box with square corners. Facing borders wider than the box share it in
/// proportion to their widths, as the rounded painting does.
fn paint_square_borders(surface: &mut Surface, node: &Node, bounds: Bounds, widths: [f32; 4]) {
    let Bounds { x, y, width, height } = bounds;
    let (right, bottom) = (x + width, y + height);
    let fit = |near: f32, far: f32, room: f32| {
        if near + far > room && near + far > 0.0 {
            (near * room / (near + far), far * room / (near + far))
        } else {
            (near, far)
        }
    };
    let (top, below) = fit(widths[TOP], widths[BOTTOM], height);
    let (left, side) = fit(widths[LEFT], widths[RIGHT], width);
    let inner = (x + left, y + top, right - side, bottom - below);

    for edge in [TOP, RIGHT, BOTTOM, LEFT] {
        if widths[edge] <= 0.0 {
            continue;
        }

        let style = node.style.border_style[edge];
        let color = node.style.border_color[edge];
        let paint = fill(color, paint_opacity(color, node));

        if style == BorderStyle::Solid {
            let corners = match edge {
                TOP => [(x, y), (right, y), (inner.2, inner.1), (inner.0, inner.1)],
                RIGHT => [(right, y), (right, bottom), (inner.2, inner.3), (inner.2, inner.1)],
                BOTTOM => [(right, bottom), (x, bottom), (inner.0, inner.3), (inner.2, inner.3)],
                _ => [(x, bottom), (x, y), (inner.0, inner.1), (inner.0, inner.3)],
            };

            if let Some(path) = polygon(&corners) {
                surface.set_fill(Some(paint));
                surface.draw_path(&path);
            }

            continue;
        }

        // Dashes and dots run along the middle of the side, from corner to corner.
        let band = [top, side, below, left][edge];
        let (start, end) = match edge {
            TOP => ((x, y + band / 2.0), (right, y + band / 2.0)),
            RIGHT => ((right - band / 2.0, y), (right - band / 2.0, bottom)),
            BOTTOM => ((right, bottom - band / 2.0), (x, bottom - band / 2.0)),
            _ => ((x + band / 2.0, bottom), (x + band / 2.0, y)),
        };
        let mut builder = PathBuilder::new();

        builder.move_to(start.0, start.1);
        builder.line_to(end.0, end.1);

        let Some(path) = builder.finish() else { continue };
        let dash = if style == BorderStyle::Dashed { band * 2.0 } else { band };
        let cap = if style == BorderStyle::Dotted { LineCap::Round } else { LineCap::Butt };
        let gap = if style == BorderStyle::Dotted { band * 2.0 } else { band * 1.2 };

        surface.set_fill(None);
        surface.set_stroke(Some(Stroke {
            paint: paint.paint,
            width: band,
            miter_limit: 10.0,
            line_cap: cap,
            line_join: LineJoin::Miter,
            opacity: paint.opacity,
            dash: Some(StrokeDash {
                array: if style == BorderStyle::Dotted { vec![0.0, gap] } else { vec![dash, gap] },
                offset: if style == BorderStyle::Dotted { -band / 2.0 } else { 0.0 },
            }),
        }));
        surface.draw_path(&path);
        surface.set_stroke(None);
    }
}

fn paint_borders(surface: &mut Surface, node: &Node, bounds: Bounds) {
    let widths = node.frame.border;

    if widths.iter().all(|width| *width <= 0.0) {
        return;
    }

    let style = &node.style;
    let radii = corner_radii(node, bounds);

    surface.set_stroke(None);

    // Square corners: each side is its own trapezoid, mitred where it meets a neighbouring border,
    // so nothing is clipped and a side without a border paints nothing at all.
    if radii == [0.0; 4] {
        paint_square_borders(surface, node, bounds, widths);

        return;
    }

    let Some(ring) = border_ring(bounds, radii, widths) else { return };
    let drawn: Vec<usize> =
        [TOP, RIGHT, BOTTOM, LEFT].into_iter().filter(|side| widths[*side] > 0.0).collect();
    let one_paint = drawn.iter().all(|side| {
        style.border_style[*side] == BorderStyle::Solid
            && style.border_color[*side] == style.border_color[drawn[0]]
    });

    if one_paint {
        // The ring is exactly the border area, whatever the widths: fill it without a clip.
        let color = style.border_color[drawn[0]];
        let mut ring_fill = fill(color, paint_opacity(color, node));

        ring_fill.rule = FillRule::EvenOdd;
        surface.set_fill(Some(ring_fill));
        surface.draw_path(&ring);

        return;
    }

    for side in [TOP, RIGHT, BOTTOM, LEFT] {
        if widths[side] <= 0.0 {
            continue;
        }

        let Some(wedge) = side_wedge(side, bounds, widths) else { continue };
        let Some(share) = side_share(side, bounds, widths) else { continue };
        let color = style.border_color[side];
        let opacity = paint_opacity(color, node);

        surface.push_clip_path(&ring, &FillRule::EvenOdd);
        surface.push_clip_path(&share, &FillRule::NonZero);
        surface.push_clip_path(&wedge, &FillRule::NonZero);

        match style.border_style[side] {
            BorderStyle::Solid => {
                surface.set_fill(Some(fill(color, opacity)));
                surface.draw_path(&wedge);
            }
            dashed => {
                let dash =
                    if dashed == BorderStyle::Dashed { widths[side] * 2.0 } else { widths[side] };

                if let Some(edge) = side_edge(side, bounds, radii) {
                    let paint = fill(color, opacity);

                    surface.set_fill(None);
                    surface.set_stroke(Some(Stroke {
                        paint: paint.paint,
                        width: widths[side] * 2.0,
                        miter_limit: 10.0,
                        line_cap: LineCap::Butt,
                        line_join: LineJoin::Miter,
                        opacity: paint.opacity,
                        dash: Some(StrokeDash {
                            array: vec![dash, widths[side] * 1.2],
                            offset: 0.0,
                        }),
                    }));
                    surface.draw_path(&edge);
                    surface.set_stroke(None);
                }
            }
        }

        surface.pop();
        surface.pop();
        surface.pop();
    }
}

fn paint_text(surface: &mut Surface, node: &Node, bounds: Bounds) {
    let Some(text) = node.text.as_ref() else { return };

    if node.lines.is_empty() {
        return;
    }

    let shaped = text.shaped();
    let fonts = fonts();
    let frame = &node.frame;
    let origin_x = bounds.x + frame.padding[LEFT] + frame.border[LEFT];
    let origin_y = bounds.y + frame.padding[TOP] + frame.border[TOP];

    surface.set_stroke(None);

    for line in &node.lines {
        let baseline = origin_y + line.y + line.ascent;
        let mut pen = origin_x + line.x;

        for run in &shaped.runs {
            let start = run.glyphs.start.max(line.glyphs.start);
            let end = run.glyphs.end.min(line.glyphs.end);

            if start >= end {
                continue;
            }

            let span = &shaped.spans[run.span];
            let face = fonts.face(run.face);
            let run_start = pen;
            let mut glyphs = Vec::with_capacity(end - start);

            for glyph in &shaped.glyphs[start..end] {
                let stretch = if glyph.whitespace { line.space_stretch } else { 0.0 };
                let advance = glyph.advance + stretch;
                let range = glyph.start as usize..glyph.end as usize;
                let control =
                    shaped.text[range.clone()].chars().next().is_none_or(char::is_control);

                pen += advance;

                // A line break has no shape of its own; drawing it would show the missing-glyph box.
                let id = if control {
                    face.shaper().glyph_index(' ').map_or(0, |id| u32::from(id.0))
                } else {
                    u32::from(glyph.id)
                };

                glyphs.push(KrillaGlyph::new(
                    GlyphId::new(id),
                    advance / span.size,
                    glyph.x_offset / span.size,
                    glyph.y_offset / span.size,
                    0.0,
                    range,
                    None,
                ));
            }

            if let Some(background) = span.background
                && let Some(path) = polygon(&[
                    (run_start, origin_y + line.y),
                    (pen, origin_y + line.y),
                    (pen, origin_y + line.y + line.height),
                    (run_start, origin_y + line.y + line.height),
                ])
            {
                surface.set_fill(Some(fill(background, background.alpha)));
                surface.draw_path(&path);
            }

            let ink = fill(span.color, span.opacity.unwrap_or(span.color.alpha));

            surface.set_fill(Some(ink.clone()));

            if span.slanted {
                // A family without an italic face is slanted about the baseline, as CSS
                // synthesizes an oblique face.
                surface.push_transform(&Transform::from_row(
                    1.0,
                    0.0,
                    -SYNTHETIC_SLANT,
                    1.0,
                    SYNTHETIC_SLANT * baseline,
                    0.0,
                ));
            }

            surface.draw_glyphs(
                Point::from_xy(run_start, baseline),
                &glyphs,
                face.font.clone(),
                &shaped.text,
                span.size,
                false,
            );

            if span.slanted {
                surface.pop();
            }

            let decorations = [
                (span.decoration.underline, face.underline),
                (span.decoration.line_through, face.strikeout),
            ];

            for (drawn, (position, thickness)) in decorations {
                let top = baseline - (position + thickness / 2.0) * span.size;

                if drawn
                    && let Some(path) = polygon(&[
                        (run_start, top),
                        (pen, top),
                        (pen, top + thickness * span.size),
                        (run_start, top + thickness * span.size),
                    ])
                {
                    surface.set_fill(Some(ink.clone()));
                    surface.draw_path(&path);
                }
            }
        }
    }
}

/// Sizes and positions an image inside its content box.
fn object_fit(node: &Node, container: (f32, f32), image: (f32, f32)) -> (f32, f32, f32, f32) {
    let (cw, ch) = container;
    let (iw, ih) = image;
    let [px, py] = node.style.object_position;

    let fraction = |position: Option<Length>| match position {
        Some(Length::Fraction(fraction)) => fraction,
        _ => 0.5,
    };

    let points = |position: Option<Length>| match position {
        Some(Length::Points(points)) => Some(points),
        _ => None,
    };

    let contain = || {
        if cw / ch > iw / ih {
            let width = ch * iw / ih;

            (
                width,
                ch,
                points(px).unwrap_or((cw - width) * fraction(px)),
                points(py).unwrap_or(0.0),
            )
        } else {
            let height = cw * ih / iw;

            (
                cw,
                height,
                points(px).unwrap_or(0.0),
                points(py).unwrap_or((ch - height) * fraction(py)),
            )
        }
    };

    let none = || {
        (
            iw,
            ih,
            points(px).unwrap_or((cw - iw) * fraction(px)),
            points(py).unwrap_or((ch - ih) * fraction(py)),
        )
    };

    match node.style.object_fit {
        ObjectFit::Contain => contain(),
        ObjectFit::Cover => {
            if cw / ch > iw / ih {
                let height = cw * ih / iw;

                (
                    cw,
                    height,
                    points(px).unwrap_or(0.0),
                    points(py).unwrap_or((ch - height) * fraction(py)),
                )
            } else {
                let width = ch * iw / ih;

                (
                    width,
                    ch,
                    points(px).unwrap_or((cw - width) * fraction(px)),
                    points(py).unwrap_or(0.0),
                )
            }
        }
        ObjectFit::None => none(),
        ObjectFit::ScaleDown => {
            let (contained, natural) = (contain(), none());

            if contained.0 < natural.0 { contained } else { natural }
        }
        ObjectFit::Fill => (cw, ch, points(px).unwrap_or(0.0), points(py).unwrap_or(0.0)),
    }
}

fn paint_image(surface: &mut Surface, node: &Node, bounds: Bounds) {
    let Some(picture) = node.picture.as_ref() else { return };
    let frame = &node.frame;
    let x = bounds.x + frame.padding[LEFT] + frame.border[LEFT];
    let y = bounds.y + frame.padding[TOP] + frame.border[TOP];
    let container_width = bounds.width
        - frame.padding[LEFT]
        - frame.padding[RIGHT]
        - frame.border[LEFT]
        - frame.border[RIGHT];
    let container_height = bounds.height
        - frame.padding[TOP]
        - frame.padding[BOTTOM]
        - frame.border[TOP]
        - frame.border[BOTTOM];

    if container_width <= 0.0 || container_height <= 0.0 {
        return;
    }

    let (width, height, x_offset, y_offset) =
        object_fit(node, (container_width, container_height), (picture.width, picture.height));
    let Some((transform, size)) = picture.placement(x + x_offset, y + y_offset, width, height)
    else {
        return;
    };
    let Some(clip) = rounded_path(bounds, corner_radii(node, bounds)) else { return };
    let opacity = node.style.opacity.unwrap_or(1.0).clamp(0.0, 1.0);

    surface.push_clip_path(&clip, &FillRule::NonZero);
    surface.push_transform(&transform);

    if opacity < 1.0 {
        surface.push_opacity(NormalizedF32::new(opacity).unwrap_or(NormalizedF32::ONE));
        surface.draw_image(picture.image.clone(), size);
        surface.pop();
    } else {
        surface.draw_image(picture.image.clone(), size);
    }

    surface.pop();
    surface.pop();
}

/// The node's `transform` as one matrix `[a, b, c, d, e, f]` on the page, about its origin.
fn transform_matrix(style: &Style, bounds: Bounds) -> Option<Transform> {
    if style.transform.is_empty() {
        return None;
    }

    let resolve = |length: Length, size: f32| match length {
        Length::Points(points) => points,
        Length::Fraction(fraction) => fraction * size,
        Length::Auto => size / 2.0,
    };
    let multiply = |m: [f32; 6], n: [f32; 6]| {
        [
            m[0] * n[0] + m[2] * n[1],
            m[1] * n[0] + m[3] * n[1],
            m[0] * n[2] + m[2] * n[3],
            m[1] * n[2] + m[3] * n[3],
            m[0] * n[4] + m[2] * n[5] + m[4],
            m[1] * n[4] + m[3] * n[5] + m[5],
        ]
    };
    let origin_x = bounds.x + resolve(style.transform_origin[0], bounds.width);
    let origin_y = bounds.y + resolve(style.transform_origin[1], bounds.height);
    let mut matrix = [1.0, 0.0, 0.0, 1.0, origin_x, origin_y];

    for step in &style.transform {
        let next = match *step {
            TransformStep::Rotate(angle) => {
                let (sin, cos) = angle.sin_cos();
                [cos, sin, -sin, cos, 0.0, 0.0]
            }
            TransformStep::Scale(x, y) => [x, 0.0, 0.0, y, 0.0, 0.0],
            TransformStep::Translate(x, y) => {
                [1.0, 0.0, 0.0, 1.0, resolve(x, bounds.width), resolve(y, bounds.height)]
            }
            TransformStep::Skew(x, y) => [1.0, y.tan(), x.tan(), 1.0, 0.0, 0.0],
        };

        matrix = multiply(matrix, next);
    }

    matrix = multiply(matrix, [1.0, 0.0, 0.0, 1.0, -origin_x, -origin_y]);

    let [a, b, c, d, e, f] = matrix;

    Some(Transform::from_row(a, b, c, d, e, f))
}

fn paint_node(surface: &mut Surface, node: &Node, parent_x: f32, parent_y: f32) {
    let bounds = Bounds {
        x: parent_x + node.frame.left,
        y: parent_y + node.frame.top,
        width: node.frame.width,
        height: node.frame.height,
    };
    let transform = transform_matrix(&node.style, bounds);

    if let Some(transform) = &transform {
        surface.push_transform(transform);
    }

    if bounds.width > 0.0 && bounds.height > 0.0 {
        paint_background(surface, node, bounds);
        paint_borders(surface, node, bounds);
    }

    match node.kind {
        Kind::Text => paint_text(surface, node, bounds),
        Kind::Image => paint_image(surface, node, bounds),
        Kind::Page | Kind::View => {
            let mut children: Vec<&Node> = node.children.iter().collect();

            // Children are painted in the order they were written, whatever order layout used.
            children.sort_by_key(|child| child.paint_index);

            for child in children {
                paint_node(surface, child, bounds.x, bounds.y);
            }
        }
    }

    if transform.is_some() {
        surface.pop();
    }
}

/// Writes the pages as one PDF document.
pub fn write(
    title: Option<String>,
    author: Option<String>,
    pages: &[LaidPage],
) -> Result<Vec<u8>, String> {
    let mut document = PdfDocument::new();

    for page in pages {
        let settings = PageSettings::from_wh(page.width, page.height).ok_or("Invalid page size")?;
        let mut pdf_page = document.start_page_with(settings);
        let mut surface = pdf_page.surface();

        paint_node(&mut surface, &page.node, 0.0, 0.0);
        surface.finish();
        pdf_page.finish();
    }

    let mut metadata = Metadata::new().producer(format!("Pressjet {}", env!("CARGO_PKG_VERSION")));

    if let Some(title) = title {
        metadata = metadata.title(title);
    }

    if let Some(author) = author {
        metadata = metadata.authors(vec![author]);
    }

    document.set_metadata(metadata);
    document.finish().map_err(|_| "The PDF could not be written".to_string())
}
