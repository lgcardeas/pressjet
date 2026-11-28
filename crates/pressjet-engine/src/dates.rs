//! Timestamps as callers write them: ISO 8601, with or without a time and an offset.

use time::format_description::well_known::{Iso8601, Rfc2822, Rfc3339};
use time::macros::format_description;
use time::{Date, OffsetDateTime, PrimitiveDateTime, UtcOffset};

/// Parses a timestamp and returns it in UTC. A value without an offset is read as UTC.
pub fn parse(text: &str) -> Option<OffsetDateTime> {
    let text = text.trim();

    let parsed = OffsetDateTime::parse(text, &Rfc3339)
        .or_else(|_| OffsetDateTime::parse(text, &Iso8601::DEFAULT))
        .or_else(|_| OffsetDateTime::parse(text, &Rfc2822))
        .or_else(|_| {
            PrimitiveDateTime::parse(text, &Iso8601::DEFAULT).map(PrimitiveDateTime::assume_utc)
        })
        .or_else(|_| {
            Date::parse(text, format_description!("[year]-[month]-[day]"))
                .map(|date| date.midnight().assume_utc())
        });

    parsed.ok().map(|moment| moment.to_offset(UtcOffset::UTC))
}

/// The PDF date form of a UTC moment: `D:YYYYMMDDHHmmSSZ`.
pub fn pdf_date(moment: OffsetDateTime) -> String {
    format!(
        "D:{:04}{:02}{:02}{:02}{:02}{:02}Z",
        moment.year(),
        u8::from(moment.month()),
        moment.day(),
        moment.hour(),
        moment.minute(),
        moment.second()
    )
}
