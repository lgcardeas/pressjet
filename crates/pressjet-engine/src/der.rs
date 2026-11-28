//! The small part of DER the signature needs: writing tag-length-value items and walking them.

/// Universal tags.
pub const INTEGER: u8 = 0x02;
pub const OCTET_STRING: u8 = 0x04;
pub const NULL: u8 = 0x05;
pub const OBJECT_IDENTIFIER: u8 = 0x06;
pub const SEQUENCE: u8 = 0x30;
pub const SET: u8 = 0x31;
/// Constructed, context-specific tag zero.
pub const CONTEXT_0: u8 = 0xa0;

pub fn item(tag: u8, content: &[u8]) -> Vec<u8> {
    let length = content.len();
    let mut encoded = Vec::with_capacity(length + 6);

    encoded.push(tag);

    if length < 0x80 {
        encoded.push(length as u8);
    } else {
        let bytes = length.to_be_bytes();
        let significant =
            &bytes[bytes.iter().position(|byte| *byte != 0).unwrap_or(bytes.len() - 1)..];

        encoded.push(0x80 | significant.len() as u8);
        encoded.extend_from_slice(significant);
    }

    encoded.extend_from_slice(content);

    encoded
}

pub fn sequence(items: &[&[u8]]) -> Vec<u8> {
    item(SEQUENCE, &items.concat())
}

/// An object identifier written as dotted numbers.
pub fn oid(dotted: &str) -> Vec<u8> {
    let arcs: Vec<u64> = dotted.split('.').filter_map(|arc| arc.parse().ok()).collect();
    let mut content = vec![(arcs[0] * 40 + arcs[1]) as u8];

    for arc in &arcs[2..] {
        let mut groups = vec![(arc & 0x7f) as u8];
        let mut rest = arc >> 7;

        while rest > 0 {
            groups.push(0x80 | (rest & 0x7f) as u8);
            rest >>= 7;
        }

        groups.reverse();
        content.extend_from_slice(&groups);
    }

    item(OBJECT_IDENTIFIER, &content)
}

pub struct Item<'a> {
    pub tag: u8,
    pub content: &'a [u8],
    /// The item with its tag and length.
    pub whole: &'a [u8],
}

/// Reads the item at the start of `input` and returns it with what follows it.
pub fn read(input: &[u8]) -> Option<(Item<'_>, &[u8])> {
    let tag = *input.first()?;
    let first = *input.get(1)?;

    let (length, header) = if first < 0x80 {
        (usize::from(first), 2)
    } else {
        let count = usize::from(first & 0x7f);

        if count == 0 || count > 4 {
            return None;
        }

        let bytes = input.get(2..2 + count)?;

        (bytes.iter().fold(0usize, |length, byte| (length << 8) | usize::from(*byte)), 2 + count)
    };

    let end = header.checked_add(length)?;
    let whole = input.get(..end)?;

    Some((Item { tag, content: &whole[header..], whole }, &input[end..]))
}

#[cfg(test)]
mod tests {
    use super::{INTEGER, SEQUENCE, item, oid, read, sequence};

    #[test]
    fn writes_short_and_long_lengths() {
        assert_eq!(item(INTEGER, &[1]), [0x02, 0x01, 0x01]);
        assert_eq!(item(INTEGER, &[0u8; 200])[..3], [0x02, 0x81, 200]);
        assert_eq!(item(INTEGER, &[0u8; 300])[..4], [0x02, 0x82, 0x01, 0x2c]);
    }

    #[test]
    fn encodes_object_identifiers() {
        // sha256: 2.16.840.1.101.3.4.2.1
        assert_eq!(
            oid("2.16.840.1.101.3.4.2.1"),
            [0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01]
        );
    }

    #[test]
    fn reads_back_what_it_writes_and_refuses_truncated_input() {
        let encoded = sequence(&[&item(INTEGER, &[7]), &item(INTEGER, &[0u8; 300])]);
        let (outer, rest) = read(&encoded).expect("a sequence");

        assert_eq!((outer.tag, rest.len(), outer.whole.len()), (SEQUENCE, 0, encoded.len()));

        let (first, rest) = read(outer.content).expect("an integer");
        let (second, rest) = read(rest).expect("an integer");

        assert_eq!((first.content, second.content.len(), rest.len()), (&[7u8][..], 300, 0));
        assert!(read(&encoded[..encoded.len() - 1]).is_none());
    }
}
