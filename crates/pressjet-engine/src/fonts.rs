//! The embedded fonts and how a family and weight resolve to one face.
//!
//! The engine embeds Archivo. Helvetica, Courier and Times-Roman use embedded Liberation
//! faces with line metrics fixed for each standard font. DejaVu Sans is embedded for the
//! characters those lack: arrows, mathematical and technical symbols, check marks, box drawing.

use std::sync::{Arc, OnceLock};

use krilla::text::Font;
use rustybuzz::{Direction, GlyphBuffer, UnicodeBuffer};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Family {
    Archivo,
    Helvetica,
    Courier,
    Times,
    /// The face for symbols. No style can name it: it only stands in for missing characters.
    Symbols,
}

impl Family {
    pub fn from_name(name: &str) -> Option<Family> {
        Some(match name {
            "Archivo" => Family::Archivo,
            "Helvetica" => Family::Helvetica,
            "Courier" => Family::Courier,
            "Times-Roman" => Family::Times,
            _ => return None,
        })
    }
}

pub struct Face {
    pub shaper: rustybuzz::Face<'static>,
    pub font: Font,
    pub units_per_em: f32,
    /// Distances from the baseline as fractions of the font size; the descent is negative.
    pub ascent: f32,
    pub descent: f32,
    pub line_gap: f32,
    /// Which ASCII characters the face has a glyph for, looked up once when it loads.
    ascii: [bool; 128],
}

impl Face {
    /// Whether the face has a glyph for the character.
    pub fn covers(&self, character: char) -> bool {
        match self.ascii.get(character as usize) {
            Some(covered) => *covered,
            None => self.shaper.glyph_index(character).is_some(),
        }
    }
}

struct Source {
    family: Family,
    weight: f32,
    data: &'static [u8],
    /// Standard font ascent, descent and line gap, in thousandths of an em.
    standard_metrics: Option<(f32, f32)>,
}

const SOURCES: [Source; 9] = [
    Source {
        family: Family::Archivo,
        weight: 400.0,
        data: include_bytes!("../fonts/Archivo_400Regular.ttf"),
        standard_metrics: None,
    },
    Source {
        family: Family::Archivo,
        weight: 600.0,
        data: include_bytes!("../fonts/Archivo_600SemiBold.ttf"),
        standard_metrics: None,
    },
    Source {
        family: Family::Helvetica,
        weight: 400.0,
        data: include_bytes!("../fonts/LiberationSans-Regular.ttf"),
        standard_metrics: Some((900.0, -200.0)),
    },
    Source {
        family: Family::Helvetica,
        weight: 700.0,
        data: include_bytes!("../fonts/LiberationSans-Bold.ttf"),
        standard_metrics: Some((900.0, -200.0)),
    },
    Source {
        family: Family::Courier,
        weight: 400.0,
        data: include_bytes!("../fonts/LiberationMono-Regular.ttf"),
        standard_metrics: Some((900.0, -230.0)),
    },
    Source {
        family: Family::Courier,
        weight: 700.0,
        data: include_bytes!("../fonts/LiberationMono-Bold.ttf"),
        standard_metrics: Some((900.0, -230.0)),
    },
    Source {
        family: Family::Times,
        weight: 400.0,
        data: include_bytes!("../fonts/LiberationSerif-Regular.ttf"),
        standard_metrics: Some((900.0, -220.0)),
    },
    Source {
        family: Family::Times,
        weight: 700.0,
        data: include_bytes!("../fonts/LiberationSerif-Bold.ttf"),
        standard_metrics: Some((900.0, -220.0)),
    },
    // Given the line metrics of Helvetica, so a symbol never makes its line taller.
    Source {
        family: Family::Symbols,
        weight: 400.0,
        data: include_bytes!("../fonts/DejaVuSans.ttf"),
        standard_metrics: Some((900.0, -200.0)),
    },
];

/// An index into the loaded faces.
pub type FaceId = usize;

/// The regular and bold faces the flow drawing uses.
pub const ARCHIVO_REGULAR: FaceId = 0;
pub const ARCHIVO_SEMIBOLD: FaceId = 1;
/// The faces tried, in this order, for a character missing from the selected face: Liberation
/// Sans, then DejaVu Sans for symbols.
const FALLBACKS: [FaceId; 2] = [2, 8];

pub struct Fonts {
    faces: Vec<Face>,
}

static FONTS: OnceLock<Fonts> = OnceLock::new();

pub fn fonts() -> &'static Fonts {
    FONTS.get_or_init(|| Fonts {
        faces: SOURCES
            .iter()
            .map(|source| {
                let shaper =
                    rustybuzz::Face::from_slice(source.data, 0).expect("embedded fonts parse");
                let units_per_em = shaper.units_per_em() as f32;

                let (ascent, descent, line_gap) = match source.standard_metrics {
                    Some((ascent, descent)) => (ascent / 1000.0, descent / 1000.0, 0.0),
                    None => {
                        let table = shaper.tables().hhea;

                        (
                            f32::from(table.ascender) / units_per_em,
                            f32::from(table.descender) / units_per_em,
                            f32::from(table.line_gap) / units_per_em,
                        )
                    }
                };

                let data: Arc<dyn AsRef<[u8]> + Send + Sync> = Arc::new(source.data);
                let font = Font::new(data.into(), 0).expect("embedded fonts load");

                let ascii = std::array::from_fn(|code| {
                    char::from_u32(code as u32)
                        .is_some_and(|character| shaper.glyph_index(character).is_some())
                });

                Face { shaper, font, units_per_em, ascent, descent, line_gap, ascii }
            })
            .collect(),
    })
}

impl Fonts {
    pub fn face(&self, id: FaceId) -> &Face {
        &self.faces[id]
    }

    /// The face that draws `character` for text set in `face`: that face when it has the glyph,
    /// or else the first fallback that has it. `None` when no embedded face can draw it.
    pub fn face_for(&self, face: FaceId, character: char) -> Option<FaceId> {
        std::iter::once(face)
            .chain(FALLBACKS)
            .find(|candidate| self.faces[*candidate].covers(character))
    }

    /// The weight the face was registered with.
    pub fn weight(&self, id: FaceId) -> f32 {
        SOURCES[id].weight
    }

    /// Shapes left-to-right text in one face.
    pub fn shape(&self, face_id: FaceId, text: &str) -> GlyphBuffer {
        let mut buffer = UnicodeBuffer::new();

        buffer.push_str(text);
        buffer.set_direction(Direction::LeftToRight);

        rustybuzz::shape(&self.faces[face_id].shaper, &[], buffer)
    }

    /// Selects a registered weight using the CSS fallback rules.
    pub fn resolve(&self, family: Family, weight: f32) -> FaceId {
        let candidates: Vec<(FaceId, f32)> = SOURCES
            .iter()
            .enumerate()
            .filter(|(_, source)| source.family == family)
            .map(|(id, source)| (id, source.weight))
            .collect();

        if let Some((id, _)) = candidates.iter().find(|(_, candidate)| *candidate == weight) {
            return *id;
        }

        let lighter = candidates.iter().rfind(|(_, candidate)| *candidate < weight);
        let heavier = candidates.iter().find(|(_, candidate)| *candidate > weight);

        let chosen = if (400.0..=500.0).contains(&weight) {
            candidates
                .iter()
                .find(|(_, candidate)| *candidate >= weight && *candidate <= 500.0)
                .or(lighter)
                .or_else(|| candidates.iter().find(|(_, candidate)| *candidate > 500.0))
        } else if weight < 400.0 {
            lighter.or(heavier)
        } else {
            heavier.or(lighter)
        };

        chosen.or(candidates.first()).map_or(FALLBACKS[0], |(id, _)| *id)
    }
}
