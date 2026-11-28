//! The layout report as text: one line per problem and one for its fix, short enough for a
//! terminal and for the context of an AI agent.

use serde_json::Value;

fn count(report: &Value, severity: &str) -> usize {
    report["diagnostics"]
        .as_array()
        .map_or(0, |entries| entries.iter().filter(|entry| entry["severity"] == severity).count())
}

fn plural(count: usize, word: &str) -> String {
    if count == 1 {
        format!("1 {word}")
    } else {
        format!("{count} {word}s")
    }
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
}
