//! PDF417 (ISO/IEC 15438): byte compaction, Reed-Solomon error correction over GF(929), and the
//! row indicators that let a reader find rows, columns and the correction level.

use super::Symbol;
use super::patterns::PATTERNS;

const START: u32 = 0b1_1111_1110_1010_1000;
const STOP: u32 = 0b11_1111_1010_0010_1001;
const LATCH_BYTE: u16 = 901;
const LATCH_BYTE_SIX: u16 = 924;
const PADDING: u16 = 900;
const MODULUS: u32 = 929;
/// ISO/IEC 15438 allows at most 928 codewords in a symbol, correction included.
const MAX_CODEWORDS: u32 = 928;
/// A PDF417 row is three modules tall, the height ISO/IEC 15438 recommends.
pub const ROW_HEIGHT: u32 = 3;

/// The data codewords of `data` in byte compaction: a latch, then six bytes as five base-900
/// codewords, then the bytes left over one per codeword.
fn compact(data: &[u8]) -> Vec<u16> {
    let mut codewords =
        vec![0, if data.len().is_multiple_of(6) { LATCH_BYTE_SIX } else { LATCH_BYTE }];
    let (chunks, remainder) = data.as_chunks::<6>();

    for chunk in chunks {
        let mut value = chunk.iter().fold(0u64, |value, byte| (value << 8) + u64::from(*byte));
        let mut five = [0u16; 5];

        for slot in five.iter_mut().rev() {
            *slot = (value % 900) as u16;
            value /= 900;
        }

        codewords.extend(five);
    }

    codewords.extend(remainder.iter().map(|byte| u16::from(*byte)));
    codewords
}

/// The level ISO/IEC 15438 recommends for this many data codewords.
fn recommended_level(data: usize) -> u8 {
    match data {
        0..=40 => 2,
        41..=160 => 3,
        161..=320 => 4,
        321..=863 => 5,
        _ => 6,
    }
}

/// The coefficients of the generator polynomial for `count` correction codewords, lowest
/// first: the product of (x - 3^j) for j from 1 to `count`, modulo 929.
fn generator(count: usize) -> Vec<u32> {
    let mut coefficients = vec![1u32];
    let mut root = 1u32;

    for _ in 0..count {
        root = root * 3 % MODULUS;

        let mut next = vec![0u32; coefficients.len() + 1];

        for (index, coefficient) in coefficients.iter().enumerate() {
            next[index + 1] = (next[index + 1] + coefficient) % MODULUS;
            next[index] = (next[index] + MODULUS - root * coefficient % MODULUS) % MODULUS;
        }

        coefficients = next;
    }

    coefficients.truncate(count);
    coefficients
}

/// The correction codewords of `data`.
fn correction(data: &[u16], count: usize) -> Vec<u16> {
    let factors = generator(count);
    let mut ecc = vec![0u32; count];

    for codeword in data {
        let t = (u32::from(*codeword) + ecc[0]) % MODULUS;

        for index in (0..count).rev() {
            let factor = t * factors[index] % MODULUS;
            let carried = if index > 0 { ecc[count - index] } else { 0 };

            ecc[count - 1 - index] = (carried + MODULUS - factor) % MODULUS;
        }
    }

    ecc.into_iter().map(|value| if value == 0 { 0 } else { (MODULUS - value) as u16 }).collect()
}

/// Encodes `data` as a PDF417 symbol. `level` is the correction level (0 to 8), recommended by
/// the data size when absent. `columns` fixes the data columns; otherwise they are chosen so the
/// symbol's width over height is closest to `aspect`.
pub fn encode(
    data: &[u8],
    level: Option<u8>,
    columns: Option<u8>,
    aspect: f32,
) -> Result<Symbol, String> {
    let mut codewords = compact(data);
    let level = level.unwrap_or_else(|| recommended_level(codewords.len())).min(8);
    let count = 1usize << (level + 1);
    let needed = codewords.len() + count;
    let shape = |columns: u32| {
        let rows = needed.div_ceil(columns as usize).max(3) as u32;

        (rows <= 90 && columns * rows <= MAX_CODEWORDS).then_some((columns, rows))
    };
    let (columns, rows) = match columns {
        Some(columns) => shape(u32::from(columns.clamp(1, 30))),
        None => (1..=30).filter_map(shape).min_by(|a, b| {
            let off = |(columns, rows): (u32, u32)| {
                let ratio = (17 * columns + 69) as f32 / (rows * ROW_HEIGHT) as f32;

                (ratio / aspect).ln().abs()
            };

            off(*a).total_cmp(&off(*b))
        }),
    }
    .ok_or("the value is too long for a PDF417 symbol")?;

    let data_count = (columns * rows) as usize - count;

    codewords.resize(data_count, PADDING);
    codewords[0] = data_count as u16;

    let ecc = correction(&codewords, count);

    codewords.extend(ecc);

    let width = 17 * columns + 69;
    let mut dark = Vec::with_capacity((width * rows) as usize);
    let push = |dark: &mut Vec<bool>, bits: u32, length: u32| {
        dark.extend((0..length).rev().map(|bit| bits >> bit & 1 == 1));
    };
    let pattern = |cluster: u32, codeword: u32| {
        (1 << 16) | u32::from(PATTERNS[(cluster * 929 + codeword) as usize])
    };
    let (rows_value, columns_value, level_value) =
        ((rows - 1) / 3, columns - 1, u32::from(level) * 3 + (rows - 1) % 3);

    for row in 0..rows {
        let cluster = row % 3;
        let base = (row / 3) * 30;
        let (left, right) = match cluster {
            0 => (rows_value, columns_value),
            1 => (level_value, rows_value),
            _ => (columns_value, level_value),
        };

        push(&mut dark, START, 17);
        push(&mut dark, pattern(cluster, base + left), 17);

        for column in 0..columns {
            push(
                &mut dark,
                pattern(cluster, u32::from(codewords[(row * columns + column) as usize])),
                17,
            );
        }

        push(&mut dark, pattern(cluster, base + right), 17);
        push(&mut dark, STOP, 18);
    }

    Ok(Symbol { columns: width, rows, row_height: ROW_HEIGHT, quiet: 2, dark, linear: false })
}

#[cfg(test)]
mod tests {
    use super::{correction, encode, generator};

    #[test]
    fn the_generator_matches_the_standard_coefficients() {
        assert_eq!(generator(2), [27, 917]);
        assert_eq!(generator(4), [522, 568, 723, 809]);
    }

    #[test]
    fn correction_matches_a_known_symbol() {
        // Data and level 0 correction from the reference encoder's test vectors.
        let data = [16, 902, 1, 278, 827, 900, 295, 902, 2, 326, 823, 544, 900, 149, 900, 900];

        assert_eq!(correction(&data, 2), [156, 765]);
    }

    #[test]
    fn symbols_have_whole_rows_and_the_asked_shape() {
        let wide =
            encode(b"https://verify.example/KY-2026-0001", None, None, 4.0).expect("a symbol");
        let tall =
            encode(b"https://verify.example/KY-2026-0001", None, None, 0.5).expect("a symbol");

        assert_eq!(wide.dark.len(), (wide.columns * wide.rows) as usize);
        assert!(
            wide.columns as f32 / (wide.rows * 3) as f32
                > tall.columns as f32 / (tall.rows * 3) as f32
        );
        assert!(encode(&vec![7u8; 5000], None, None, 3.0).is_err());

        // A symbol holds at most 928 codewords: 1,033 bytes at the recommended level.
        let largest = encode(&[7u8; 1033], None, None, 3.0).expect("the largest symbol");

        assert!((largest.columns - 69) / 17 * largest.rows <= 928);
        assert!(encode(&[7u8; 1034], None, None, 3.0).is_err());
    }
}
