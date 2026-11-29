//! Barcodes drawn as vectors: QR, PDF417, Data Matrix and Code 128. A symbol is a grid of dark
//! and light modules; painting turns runs of dark modules into rectangles, so a code stays sharp
//! at any size and print resolution.

mod patterns;
pub mod pdf417;

use datamatrix::{DataMatrix, SymbolList};
use qrcode::{Color, EcLevel, QrCode};

/// The symbologies a `barcode` node may name.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Format {
    Qr,
    Pdf417,
    DataMatrix,
    Code128,
}

impl Format {
    pub fn from_name(name: &str) -> Option<Format> {
        Some(match name {
            "qr" => Format::Qr,
            "pdf417" => Format::Pdf417,
            "datamatrix" => Format::DataMatrix,
            "code128" => Format::Code128,
            _ => return None,
        })
    }
}

/// How to encode a value: the symbology, its correction level, and for PDF417 the columns or
/// the shape the symbol should approach.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Spec {
    pub format: Format,
    /// QR: 0 to 3 for L, M, Q, H. PDF417: 0 to 8.
    pub level: Option<u8>,
    pub columns: Option<u8>,
    /// Width over height the symbol should approach (PDF417).
    pub aspect: f32,
}

/// A grid of modules, row by row. A linear code has one row, stretched to the node's height.
#[derive(Clone, Debug)]
pub struct Symbol {
    pub columns: u32,
    pub rows: u32,
    /// Modules each row is tall (3 for PDF417).
    pub row_height: u32,
    /// Light modules required on every side.
    pub quiet: u32,
    pub dark: Vec<bool>,
    pub linear: bool,
}

impl Symbol {
    /// Width over height of the symbol and its quiet zone, or `None` for a linear code, whose
    /// height is free.
    pub fn ratio(&self) -> Option<f32> {
        (!self.linear).then(|| {
            (self.columns + 2 * self.quiet) as f32
                / (self.rows * self.row_height + 2 * self.quiet) as f32
        })
    }

    /// How the symbol fills a box: the module width and height, and the offset of the first
    /// module from the box's top left corner. A two-dimensional code keeps square modules and is
    /// centred; a linear code takes the box's width and height.
    pub fn fit(&self, width: f32, height: f32) -> (f32, f32, f32, f32) {
        let across = (self.columns + 2 * self.quiet) as f32;

        if self.linear {
            let module = width / across;

            return (module, height, module * self.quiet as f32, 0.0);
        }

        let down = (self.rows * self.row_height + 2 * self.quiet) as f32;
        let module = (width / across).min(height / down);
        let left = (width - module * across) / 2.0 + module * self.quiet as f32;
        let top = (height - module * down) / 2.0 + module * self.quiet as f32;

        (module, module * self.row_height as f32, left, top)
    }

    /// Runs of dark modules: row, first column and length.
    pub fn runs(&self) -> impl Iterator<Item = (u32, u32, u32)> + '_ {
        (0..self.rows).flat_map(move |row| {
            let line =
                &self.dark[(row * self.columns) as usize..((row + 1) * self.columns) as usize];
            let mut runs = Vec::new();
            let mut start = None;

            for (column, dark) in line.iter().enumerate() {
                match (dark, start) {
                    (true, None) => start = Some(column as u32),
                    (false, Some(first)) => {
                        runs.push((row, first, column as u32 - first));
                        start = None;
                    }
                    _ => {}
                }
            }

            if let Some(first) = start {
                runs.push((row, first, self.columns - first));
            }

            runs
        })
    }
}

/// Encodes `value` as `spec` asks. The reason names what the value cannot hold.
pub fn encode(spec: &Spec, value: &str) -> Result<Symbol, String> {
    match spec.format {
        Format::Qr => {
            let level = match spec.level.unwrap_or(1) {
                0 => EcLevel::L,
                1 => EcLevel::M,
                2 => EcLevel::Q,
                _ => EcLevel::H,
            };
            let code = QrCode::with_error_correction_level(value.as_bytes(), level)
                .map_err(|_| "the value is too long for a QR code")?;
            let width = code.width() as u32;
            let dark = code.to_colors().into_iter().map(|color| color == Color::Dark).collect();

            Ok(Symbol { columns: width, rows: width, row_height: 1, quiet: 4, dark, linear: false })
        }
        Format::Pdf417 => pdf417::encode(value.as_bytes(), spec.level, spec.columns, spec.aspect),
        Format::DataMatrix => {
            let code = DataMatrix::encode(value.as_bytes(), SymbolList::default())
                .map_err(|_| "the value is too long for a Data Matrix code")?;
            let bitmap = code.bitmap();
            let (columns, rows) = (bitmap.width() as u32, bitmap.height() as u32);
            let mut dark = vec![false; (columns * rows) as usize];

            for (x, y) in bitmap.pixels() {
                dark[y * columns as usize + x] = true;
            }

            Ok(Symbol { columns, rows, row_height: 1, quiet: 1, dark, linear: false })
        }
        Format::Code128 => {
            if !value.chars().all(|character| (' '..='~').contains(&character)) {
                return Err("Code 128 holds printable ASCII only".into());
            }

            let bars = barcoders::sym::code128::Code128::new(format!("\u{0181}{value}"))
                .map_err(|_| "the value cannot be written in Code 128")?
                .encode();
            let dark: Vec<bool> = bars.into_iter().map(|bar| bar == 1).collect();

            Ok(Symbol {
                columns: dark.len() as u32,
                rows: 1,
                row_height: 1,
                quiet: 10,
                dark,
                linear: true,
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Format, Spec, encode};

    fn spec(format: Format) -> Spec {
        Spec { format, level: None, columns: None, aspect: 3.0 }
    }

    #[test]
    fn every_format_encodes_and_reports_its_shape() {
        for format in [Format::Qr, Format::Pdf417, Format::DataMatrix, Format::Code128] {
            let symbol = encode(&spec(format), "OH-2026-0417").expect("a symbol");

            assert_eq!(symbol.dark.len(), (symbol.columns * symbol.rows) as usize);
            assert!(symbol.dark.iter().any(|dark| *dark));
            assert_eq!(symbol.linear, format == Format::Code128);
        }

        assert_eq!(encode(&spec(Format::Qr), "x").expect("a QR code").ratio(), Some(1.0));
        assert!(encode(&spec(Format::Code128), "café").is_err());
    }

    #[test]
    fn runs_cover_exactly_the_dark_modules() {
        let symbol = encode(&spec(Format::Qr), "https://example.com").expect("a QR code");
        let covered: u32 = symbol.runs().map(|(_, _, length)| length).sum();

        assert_eq!(covered as usize, symbol.dark.iter().filter(|dark| **dark).count());
    }
}
