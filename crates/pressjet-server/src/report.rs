//! The layout report as text: one line per problem and one for its fix, short enough for a
//! terminal and for the context of an AI agent.

use serde_json::Value;

fn count(report: &Value, severity: &str) -> usize {
    report["diagnostics"]
        .as_array()
        .map_or(0, |entries| entries.iter().filter(|entry| entry["severity"] == severity).count())
}

fn plural(count: usize, word: &str) -> String {
    if count == 1 { format!("1 {word}") } else { format!("{count} {word}s") }
}

/// Writes the report of `subject` (a file name) as text.
pub fn text(report: &Value, subject: &str) -> String {
    let pages = report["pageCount"].as_u64().unwrap_or(0) as usize;
    let errors = count(report, "error");
    let warnings = count(report, "warning");
    let dropped = report["dropped"].as_u64().unwrap_or(0);

    let rendered = if pages == 0 { "not rendered".to_owned() } else { plural(pages, "page") };
    let problems = match (errors, warnings) {
        (0, 0) => "no layout problems".to_owned(),
        (errors, 0) => plural(errors, "error"),
        (0, warnings) => plural(warnings, "warning"),
        (errors, warnings) => {
            format!("{}, {}", plural(errors, "error"), plural(warnings, "warning"))
        }
    };

    let mut lines = vec![format!("{subject}: {rendered}, {problems}")];

    for entry in report["diagnostics"].as_array().into_iter().flatten() {
        let field = |name: &str| entry[name].as_str().unwrap_or_default();
        let place = match field("pointer") {
            "" => "the document".to_owned(),
            pointer => pointer.to_owned(),
        };
        let page = entry["page"].as_u64().map_or(String::new(), |page| format!(" (page {page})"));

        lines.push(format!(
            "{} {} at {place}{page}: {}",
            field("severity"),
            field("code"),
            field("message")
        ));
        lines.push(format!("  fix: {}", field("fix")));
    }

    if dropped > 0 {
        lines.push(format!("and {dropped} more not listed"));
    }

    lines.join("\n")
}

/// The longest piece of a line the summary prints.
const SHOWN_CHARACTERS: usize = 90;

fn shortened(line: &str) -> String {
    if line.chars().count() <= SHOWN_CHARACTERS {
        return line.to_owned();
    }

    let kept: String = line.chars().take(SHOWN_CHARACTERS - 1).collect();

    format!("{kept}…")
}

fn page_line(number: usize, lines: &[String]) -> String {
    match lines {
        [] => format!("page {number}: no text"),
        [only] => format!("page {number} (1 line): {}", shortened(only)),
        [first, .., last] => format!(
            "page {number} ({} lines): {} … {}",
            lines.len(),
            shortened(first),
            shortened(last)
        ),
    }
}

/// The first and last line of each page, enough to see that the content, the page numbers and a
/// repeated header landed where they belong. Long documents show their first and last pages.
pub fn outline(pages: &[Vec<String>]) -> String {
    const EACH_END: usize = 2;

    let mut lines = Vec::new();

    for (index, page) in pages.iter().enumerate() {
        let number = index + 1;

        if pages.len() > EACH_END * 2 + 1 && index == EACH_END {
            lines.push(format!("… pages {} to {} not shown", number, pages.len() - EACH_END));
        }

        if pages.len() <= EACH_END * 2 + 1 || index < EACH_END || index >= pages.len() - EACH_END {
            lines.push(page_line(number, page));
        }
    }

    lines.join("\n")
}

/// Every line of every page, for `render --text`.
pub fn full_text(pages: &[Vec<String>]) -> String {
    let mut text = Vec::new();

    for (index, page) in pages.iter().enumerate() {
        text.push(format!("--- page {} ---", index + 1));
        text.extend(page.iter().cloned());
    }

    text.join("\n")
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::text;

    #[test]
    fn a_clean_report_is_one_line() {
        let report = json!({ "ok": true, "pageCount": 3, "pages": [], "diagnostics": [] });

        assert_eq!(text(&report, "out.pdf"), "out.pdf: 3 pages, no layout problems");
    }

    #[test]
    fn each_problem_names_its_place_and_its_fix() {
        let report = json!({
            "ok": false,
            "pageCount": 1,
            "pages": [],
            "dropped": 2,
            "diagnostics": [
                { "code": "missing_glyph", "severity": "error", "pointer": "/children/0", "page": 1,
                  "message": "1 character(s) have no glyph", "fix": "Replace them." },
                { "code": "ignored_value", "severity": "warning", "pointer": "",
                  "message": "ignored", "fix": "Use row." }
            ]
        });

        assert_eq!(
            text(&report, "doc.json"),
            "doc.json: 1 page, 1 error, 1 warning\n\
             error missing_glyph at /children/0 (page 1): 1 character(s) have no glyph\n  fix: Replace them.\n\
             warning ignored_value at the document: ignored\n  fix: Use row.\n\
             and 2 more not listed"
        );
    }
    #[test]
    fn the_outline_shows_the_first_and_last_line_of_each_page() {
        let pages: Vec<Vec<String>> = vec![
            vec!["Invoice INV-1 | Northwind".into(), "Item | Qty".into(), "Page 1 of 2".into()],
            vec!["Item | Qty".into()],
        ];

        assert_eq!(
            super::outline(&pages),
            "page 1 (3 lines): Invoice INV-1 | Northwind … Page 1 of 2\npage 2 (1 line): Item | Qty"
        );
    }

    #[test]
    fn a_long_document_shows_its_ends() {
        let pages: Vec<Vec<String>> = (1..=200).map(|page| vec![format!("Slip {page}")]).collect();
        let outline = super::outline(&pages);

        assert_eq!(outline.lines().count(), 5);
        assert!(outline.contains("… pages 3 to 198 not shown"));
        assert!(outline.ends_with("page 200 (1 line): Slip 200"));
    }
}
