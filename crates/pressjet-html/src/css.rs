//! Style sheets: the at-rules print templates use (`@page` with margin boxes, `@media`,
//! `@font-face`), the cascade, shorthand expansion and CSS values in points.

use std::cell::Cell;
use std::collections::HashMap;

use simplecss::{Element, StyleSheet};

use crate::diagnostics::Diagnostics;

/// What a browser applies before any author rule, as far as print templates rely on it.
pub const USER_AGENT: &str = "
html, body, div, p, h1, h2, h3, h4, h5, h6, ul, ol, li, table, thead, tbody, tfoot, tr, header, footer,
main, section, article, aside, nav, address, blockquote, figure, figcaption, hr, pre, dl, dt, dd, form,
fieldset, legend, details, summary, caption, center { display: block }
head, style, script, title, meta, link, template, noscript { display: none }
li { display: list-item }
table { display: table; border-collapse: separate; border-spacing: 2px }
thead { display: table-header-group }
tbody { display: table-row-group }
tfoot { display: table-footer-group }
tr { display: table-row }
td, th { display: table-cell; padding: 1px }
th { font-weight: bold; text-align: center }
caption { text-align: center }
body { margin: 8px }
p, ul, ol, dl, blockquote, figure, pre { margin-top: 1em; margin-bottom: 1em }
blockquote, figure { margin-left: 40px; margin-right: 40px }
dd { margin-left: 40px }
h1 { font-size: 2em; margin-top: 0.67em; margin-bottom: 0.67em; font-weight: bold }
h2 { font-size: 1.5em; margin-top: 0.83em; margin-bottom: 0.83em; font-weight: bold }
h3 { font-size: 1.17em; margin-top: 1em; margin-bottom: 1em; font-weight: bold }
h4 { margin-top: 1.33em; margin-bottom: 1.33em; font-weight: bold }
h5 { font-size: 0.83em; margin-top: 1.67em; margin-bottom: 1.67em; font-weight: bold }
h6 { font-size: 0.67em; margin-top: 2.33em; margin-bottom: 2.33em; font-weight: bold }
ul, ol { padding-left: 40px }
ul { list-style-type: disc }
ol { list-style-type: decimal }
ul ul { list-style-type: circle; margin-top: 0; margin-bottom: 0 }
ol ol, ol ul, ul ol { margin-top: 0; margin-bottom: 0 }
b, strong, dt { font-weight: bold }
i, em, cite, var, dfn { font-style: italic }
u, ins { text-decoration: underline }
s, strike, del { text-decoration: line-through }
code, kbd, samp, pre, tt { font-family: monospace }
pre { white-space: pre }
small { font-size: 0.83em }
big { font-size: 1.2em }
sub, sup { font-size: 0.83em }
hr { border-top: 1px solid #808080; margin-top: 0.5em; margin-bottom: 0.5em }
center { text-align: center }
";

/// One author or user-agent declaration with where it stands in the cascade.
#[derive(Clone, Debug)]
pub struct Declared {
    pub value: String,
    /// Importance, origin, specificity and order: the later and higher wins.
    pub rank: (bool, u8, [u8; 3], usize),
}

/// A `@page` rule: page size and margins, and the content of its margin boxes.
#[derive(Default, Debug, Clone)]
pub struct PageRule {
    pub declarations: Vec<(String, String)>,
    /// `bottom-left`, `top-center` and so on, each with its declarations.
    pub boxes: Vec<(String, Vec<(String, String)>)>,
}

/// A `@font-face` rule.
#[derive(Default, Debug, Clone)]
pub struct FontFace {
    pub declarations: Vec<(String, String)>,
}

/// A style sheet split into ordinary rules (for simplecss) and the at-rules it does not read.
pub struct Split {
    pub rules: String,
    pub pages: Vec<PageRule>,
    pub fonts: Vec<FontFace>,
}

fn strip_comments(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    let mut rest = text;

    while let Some(start) = rest.find("/*") {
        out.push_str(&rest[..start]);
        rest = rest[start + 2..].find("*/").map_or("", |end| &rest[start + 2 + end + 2..]);
    }

    out.push_str(rest);
    out
}

/// The text inside the block that opens at `open` (a `{`) and the index just after it.
fn block(text: &str, open: usize) -> (&str, usize) {
    let mut depth = 0;

    for (index, character) in text[open..].char_indices() {
        match character {
            '{' => depth += 1,
            '}' => {
                depth -= 1;

                if depth == 0 {
                    return (&text[open + 1..open + index], open + index + 1);
                }
            }
            _ => {}
        }
    }

    (&text[(open + 1).min(text.len())..], text.len())
}

/// `name: value; ...` pairs, with `!important` removed.
pub fn declarations(text: &str) -> Vec<(String, String)> {
    let mut found = Vec::new();
    let mut depth = 0;
    let mut start = 0;
    let bytes = text.as_bytes();

    let mut push = |part: &str| {
        if let Some((name, value)) = part.split_once(':') {
            let name = name.trim().to_ascii_lowercase();
            let value = value.trim();

            if !name.is_empty() && !value.is_empty() {
                found.push((name, value.to_owned()));
            }
        }
    };

    for index in 0..bytes.len() {
        match bytes[index] {
            b'(' => depth += 1,
            b')' => depth -= 1,
            b';' if depth == 0 => {
                push(&text[start..index]);
                start = index + 1;
            }
            _ => {}
        }
    }

    push(&text[start..]);
    found
}

/// Whether a media query list applies to print.
fn for_print(query: &str) -> bool {
    let query = query.to_ascii_lowercase();

    query.split(',').any(|part| {
        let part = part.trim();
        let negated = part.starts_with("not ");
        let print = part.contains("print") || part.contains("all") || !part.contains("screen");

        print != negated
    })
}

/// Separates the at-rules from the ordinary rules of a style sheet.
pub fn split(text: &str, diagnostics: &mut Diagnostics) -> Split {
    let text = strip_comments(text);
    let mut split = Split { rules: String::new(), pages: Vec::new(), fonts: Vec::new() };
    let mut rest = text.as_str();

    while let Some(at) = rest.find('@') {
        split.rules.push_str(&rest[..at]);

        let after = &rest[at + 1..];
        let name: String =
            after.chars().take_while(|c| c.is_ascii_alphanumeric() || *c == '-').collect();
        let open = after.find('{');
        let semicolon = after.find(';');

        // A statement at-rule such as @import or @charset ends at its semicolon.
        if semicolon.is_some_and(|semicolon| open.is_none_or(|open| semicolon < open)) {
            if name != "charset" {
                diagnostics.warn(
                    "ignored_css",
                    format!("@{name} is not read; inline what it imports"),
                    "",
                );
            }

            rest = &after[semicolon.unwrap_or(0) + 1..];
            continue;
        }

        let Some(open) = open else { break };
        let prelude = after[name.len()..open].trim();
        let (inside, end) = block(after, open);

        match name.to_ascii_lowercase().as_str() {
            "media" => {
                if for_print(prelude) {
                    let nested = split_text(inside, diagnostics);

                    split.rules.push_str(&nested.rules);
                    split.pages.extend(nested.pages);
                    split.fonts.extend(nested.fonts);
                }
            }
            "page" => split.pages.push(page_rule(inside)),
            "font-face" => split.fonts.push(FontFace { declarations: declarations(inside) }),
            other => diagnostics.warn(
                "ignored_css",
                format!("@{other} is not supported and is ignored"),
                "",
            ),
        }

        rest = &after[end.min(after.len())..];
    }

    split.rules.push_str(rest);
    split
}

fn split_text(text: &str, diagnostics: &mut Diagnostics) -> Split {
    split(text, diagnostics)
}

fn page_rule(text: &str) -> PageRule {
    let mut rule = PageRule::default();
    let mut plain = String::new();
    let mut rest = text;

    while let Some(at) = rest.find('@') {
        plain.push_str(&rest[..at]);

        let after = &rest[at + 1..];
        let Some(open) = after.find('{') else { break };
        let name = after[..open].trim().to_ascii_lowercase();
        let (inside, end) = block(after, open);

        rule.boxes.push((name, declarations(inside)));
        rest = &after[end.min(after.len())..];
    }

    plain.push_str(rest);
    rule.declarations = declarations(&plain);
    rule
}

/// The longhand properties a declaration sets, with their values.
pub fn expand(name: &str, value: &str) -> Vec<(String, String)> {
    let parts = tokens(value);
    let four = |prefix: &str, suffix: &str| -> Vec<(String, String)> {
        let pick = |index: usize| -> String {
            match (parts.len(), index) {
                (0, _) => String::new(),
                (1, _) => parts[0].clone(),
                (2, 0 | 2) | (3, 0) => parts[0].clone(),
                (2, _) | (3, 1 | 3) => parts[1].clone(),
                (3, _) => parts[2].clone(),
                (_, index) => parts[index].clone(),
            }
        };

        ["top", "right", "bottom", "left"]
            .iter()
            .enumerate()
            .map(|(index, side)| (format!("{prefix}-{side}{suffix}"), pick(index)))
            .collect()
    };

    match name {
        "margin" | "padding" => four(name, ""),
        "border-width" | "border-style" | "border-color" => {
            let kind = &name["border".len()..];

            four("border", kind)
        }
        "border" => ["top", "right", "bottom", "left"]
            .iter()
            .flat_map(|side| expand(&format!("border-{side}"), value))
            .collect(),
        "border-top" | "border-right" | "border-bottom" | "border-left" => {
            let mut width = "medium".to_owned();
            let mut style = "none".to_owned();
            let mut color = "currentcolor".to_owned();

            for part in &parts {
                if is_border_style(part) {
                    style = part.clone();
                } else if is_length(part) || matches!(part.as_str(), "thin" | "medium" | "thick") {
                    width = part.clone();
                } else {
                    color = part.clone();
                }
            }

            vec![
                (format!("{name}-width"), width),
                (format!("{name}-style"), style),
                (format!("{name}-color"), color),
            ]
        }
        "background" => {
            let color = parts.iter().rev().find(|part| !part.contains("url(") && !is_length(part));

            color
                .map(|color| vec![("background-color".to_owned(), color.clone())])
                .unwrap_or_default()
        }
        "font" => font_shorthand(&parts),
        "flex" => {
            let (grow, shrink, basis) =
                match parts.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
                    ["none"] => ("0", "0", "auto"),
                    ["auto"] => ("1", "1", "auto"),
                    ["initial"] => ("0", "1", "auto"),
                    [one]
                        if is_length(one)
                            && !one.chars().all(|c| c.is_ascii_digit() || c == '.') =>
                    {
                        ("1", "1", *one)
                    }
                    [grow] => (*grow, "1", "0"),
                    [grow, other]
                        if is_length(other)
                            && !other.chars().all(|c| c.is_ascii_digit() || c == '.') =>
                    {
                        (*grow, "1", *other)
                    }
                    [grow, shrink] => (*grow, *shrink, "0"),
                    [grow, shrink, basis, ..] => (*grow, *shrink, *basis),
                    [] => ("0", "1", "auto"),
                };

            vec![
                ("flex-grow".into(), grow.into()),
                ("flex-shrink".into(), shrink.into()),
                ("flex-basis".into(), basis.into()),
            ]
        }
        "gap" | "grid-gap" => {
            let row = parts.first().cloned().unwrap_or_default();
            let column = parts.get(1).cloned().unwrap_or_else(|| row.clone());

            vec![("row-gap".into(), row), ("column-gap".into(), column)]
        }
        "list-style" => parts
            .iter()
            .find(|part| list_marker(part).is_some() || *part == "none")
            .map(|kind| vec![("list-style-type".to_owned(), kind.clone())])
            .unwrap_or_default(),
        "text-decoration" | "text-decoration-line" => {
            vec![("text-decoration-line".into(), value.to_owned())]
        }
        "page-break-before" | "page-break-after" | "page-break-inside" => {
            let kind = &name["page-".len()..];
            let value = if value == "always" { "page" } else { value };

            vec![(kind.to_owned(), value.to_owned())]
        }
        "grid-column-gap" => vec![("column-gap".into(), value.into())],
        "grid-row-gap" => vec![("row-gap".into(), value.into())],
        "place-items" => vec![("align-items".into(), parts.first().cloned().unwrap_or_default())],
        _ => vec![(name.to_owned(), value.to_owned())],
    }
}

fn font_shorthand(parts: &[String]) -> Vec<(String, String)> {
    let mut found = Vec::new();
    let mut index = 0;

    while index < parts.len() {
        let part = parts[index].as_str();

        if matches!(part, "italic" | "oblique") {
            found.push(("font-style".to_owned(), part.to_owned()));
        } else if matches!(part, "bold" | "bolder" | "lighter") || part.parse::<u16>().is_ok() {
            found.push(("font-weight".to_owned(), part.to_owned()));
        } else if matches!(part, "normal" | "small-caps") {
        } else {
            break;
        }

        index += 1;
    }

    if let Some(size) = parts.get(index) {
        let (size, line_height) =
            size.split_once('/').map_or((size.as_str(), None), |(a, b)| (a, Some(b)));

        found.push(("font-size".to_owned(), size.to_owned()));

        if let Some(line_height) = line_height {
            found.push(("line-height".to_owned(), line_height.to_owned()));
        }

        let family = parts[index + 1..].join(" ");

        if !family.is_empty() {
            found.push(("font-family".to_owned(), family));
        }
    }

    found
}

/// The parts of a value separated by spaces, keeping functions such as `rgb(1, 2, 3)` whole.
pub fn tokens(value: &str) -> Vec<String> {
    let mut parts = Vec::new();
    let mut current = String::new();
    let mut depth = 0;

    for character in value.chars() {
        match character {
            '(' => {
                depth += 1;
                current.push(character);
            }
            ')' => {
                depth -= 1;
                current.push(character);
            }
            ' ' | '\t' | '\n' | '\r' if depth == 0 => {
                if !current.is_empty() {
                    parts.push(std::mem::take(&mut current));
                }
            }
            _ => current.push(character),
        }
    }

    if !current.is_empty() {
        parts.push(current);
    }

    parts
}

fn is_border_style(value: &str) -> bool {
    matches!(
        value,
        "none"
            | "hidden"
            | "solid"
            | "dashed"
            | "dotted"
            | "double"
            | "groove"
            | "ridge"
            | "inset"
            | "outset"
    )
}

fn is_length(value: &str) -> bool {
    value.starts_with(|c: char| c.is_ascii_digit() || c == '.' || c == '-') || value == "auto"
}

/// The marker text of a list item, for a `list-style-type` and the item's number.
pub fn list_marker(kind: &str) -> Option<fn(usize) -> String> {
    Some(match kind {
        "disc" => |_| "\u{2022}".to_owned(),
        "circle" => |_| "\u{25E6}".to_owned(),
        "square" => |_| "\u{25AA}".to_owned(),
        "decimal" => |number| format!("{number}."),
        "decimal-leading-zero" => |number| format!("{number:02}."),
        "lower-alpha" | "lower-latin" => |number| format!("{}.", alphabetic(number, b'a')),
        "upper-alpha" | "upper-latin" => |number| format!("{}.", alphabetic(number, b'A')),
        "lower-roman" => |number| format!("{}.", roman(number).to_lowercase()),
        "upper-roman" => |number| format!("{}.", roman(number)),
        _ => return None,
    })
}

fn alphabetic(mut number: usize, base: u8) -> String {
    let mut letters = Vec::new();

    while number > 0 {
        number -= 1;
        letters.push((base + (number % 26) as u8) as char);
        number /= 26;
    }

    letters.iter().rev().collect()
}

fn roman(mut number: usize) -> String {
    let table = [
        (1000, "M"),
        (900, "CM"),
        (500, "D"),
        (400, "CD"),
        (100, "C"),
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    ];
    let mut text = String::new();

    for (value, numeral) in table {
        while number >= value {
            text.push_str(numeral);
            number -= value;
        }
    }

    text
}

/// A length resolved to points, or a percentage of the containing block, or `auto`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Length {
    Points(f32),
    Percent(f32),
    Auto,
}

/// Reads a CSS length against the element's font size and the root font size (both in points).
pub fn length(value: &str, font_size: f32, root_font_size: f32) -> Option<Length> {
    let value = value.trim().to_ascii_lowercase();

    if value == "auto" {
        return Some(Length::Auto);
    }

    let split = value
        .find(|c: char| !(c.is_ascii_digit() || c == '.' || c == '-' || c == '+' || c == 'e'))
        .unwrap_or(value.len());
    // "1e3em" is rare; a unit that starts with e is em or ex.
    let split = if value[..split].ends_with('e') { split - 1 } else { split };
    let number: f32 = value[..split].parse().ok()?;
    let unit = &value[split..];

    if !number.is_finite() {
        return None;
    }

    Some(match unit {
        "" if number == 0.0 => Length::Points(0.0),
        "px" => Length::Points(number * 0.75),
        "pt" => Length::Points(number),
        "pc" => Length::Points(number * 12.0),
        "in" => Length::Points(number * 72.0),
        "cm" => Length::Points(number * 72.0 / 2.54),
        "mm" => Length::Points(number * 72.0 / 25.4),
        "q" => Length::Points(number * 72.0 / 101.6),
        "em" => Length::Points(number * font_size),
        "rem" => Length::Points(number * root_font_size),
        "ex" | "ch" => Length::Points(number * font_size * 0.5),
        "%" => Length::Percent(number),
        _ => return None,
    })
}

/// A legacy table-cell width is a non-negative pixel count or percentage.
pub fn cell_width_hint(value: &str) -> Option<Length> {
    let value = value.trim();
    let percent = value.strip_suffix('%');
    let amount = percent.unwrap_or(value);
    let amount = amount.trim();
    if !amount.bytes().all(|byte| byte.is_ascii_digit() || byte == b'.') {
        return None;
    }
    let amount = amount.parse::<f32>().ok()?;
    if !amount.is_finite() {
        return None;
    }
    Some(if percent.is_some() { Length::Percent(amount) } else { Length::Points(amount * 0.75) })
}

/// The element interface simplecss matches selectors against.
#[derive(Clone)]
pub struct Matched<'a> {
    pub index: usize,
    pub elements: &'a [crate::dom::Element],
}

impl Element for Matched<'_> {
    fn parent_element(&self) -> Option<Self> {
        self.elements[self.index].parent.map(|index| Matched { index, elements: self.elements })
    }

    fn prev_sibling_element(&self) -> Option<Self> {
        self.elements[self.index].previous.map(|index| Matched { index, elements: self.elements })
    }

    fn has_local_name(&self, name: &str) -> bool {
        self.elements[self.index].name.eq_ignore_ascii_case(name)
    }

    fn attribute_matches(&self, name: &str, operator: simplecss::AttributeOperator<'_>) -> bool {
        self.elements[self.index].attribute(name).is_some_and(|value| operator.matches(value))
    }

    fn pseudo_class_matches(&self, class: simplecss::PseudoClass<'_>) -> bool {
        match class {
            simplecss::PseudoClass::FirstChild => self.elements[self.index].previous.is_none(),
            simplecss::PseudoClass::Lang(lang) => self.elements[self.index]
                .attribute("lang")
                .is_some_and(|value| value.starts_with(lang)),
            _ => false,
        }
    }
}

/// The element candidates for the rightmost part of a selector.
pub struct ElementIndex<'a> {
    elements: &'a [crate::dom::Element],
    all: Vec<usize>,
    tags: HashMap<&'a str, Vec<usize>>,
    ids: HashMap<&'a str, Vec<usize>>,
    classes: HashMap<&'a str, Vec<usize>>,
}

impl<'a> ElementIndex<'a> {
    pub fn new(elements: &'a [crate::dom::Element]) -> Self {
        let mut index = Self {
            elements,
            all: Vec::new(),
            tags: HashMap::new(),
            ids: HashMap::new(),
            classes: HashMap::new(),
        };

        for (i, element) in elements.iter().enumerate().filter(|(_, e)| !e.name.is_empty()) {
            index.all.push(i);
            index.tags.entry(element.name.as_str()).or_default().push(i);
            if let Some(id) = element.attribute("id") {
                index.ids.entry(id).or_default().push(i);
            }
            if let Some(classes) = element.attribute("class") {
                // Use the same separator as simplecss's Contains operator.
                for class in classes.split(' ') {
                    let matches = index.classes.entry(class).or_default();
                    if matches.last() != Some(&i) {
                        matches.push(i);
                    }
                }
            }
        }

        index
    }

    fn candidates(&self, selector: &simplecss::Selector<'_>) -> &[usize] {
        let probe = CandidateProbe { index: self, matches: Cell::new(self.all.as_slice()) };
        let _ = selector.matches(&probe);
        probe.matches.get()
    }
}

/// Collects a necessary tag, id or class using the same matcher as the full cascade.
/// Returning no relative elements stops the probe after the rightmost compound.
struct CandidateProbe<'a, 'dom> {
    index: &'a ElementIndex<'dom>,
    matches: Cell<&'a [usize]>,
}

impl<'a> CandidateProbe<'a, '_> {
    fn narrow(&self, entries: Option<&'a Vec<usize>>) -> bool {
        let matches = entries.map_or(&[][..], Vec::as_slice);
        if matches.len() < self.matches.get().len() {
            self.matches.set(matches);
        }
        !matches.is_empty()
    }
}

impl Element for CandidateProbe<'_, '_> {
    fn parent_element(&self) -> Option<Self> {
        None
    }

    fn prev_sibling_element(&self) -> Option<Self> {
        None
    }

    fn has_local_name(&self, name: &str) -> bool {
        self.narrow(self.index.tags.get(name.to_ascii_lowercase().as_str()))
    }

    fn attribute_matches(&self, name: &str, operator: simplecss::AttributeOperator<'_>) -> bool {
        use simplecss::AttributeOperator::{Contains, Matches};
        match (name, operator) {
            ("id", Matches(id)) => self.narrow(self.index.ids.get(id)),
            ("class", Contains(class)) => self.narrow(self.index.classes.get(class)),
            _ => true,
        }
    }

    fn pseudo_class_matches(&self, _: simplecss::PseudoClass<'_>) -> bool {
        true
    }
}

/// Applies a style sheet: `declared[index]` gets each longhand set on that element.
pub fn cascade(
    sheet: &StyleSheet<'_>,
    origin: u8,
    index: &ElementIndex<'_>,
    declared: &mut [HashMap<String, Declared>],
    order: &mut usize,
) {
    for rule in &sheet.rules {
        let specificity = rule.selector.specificity();

        for &i in index.candidates(&rule.selector) {
            if !rule.selector.matches(&Matched { index: i, elements: index.elements }) {
                continue;
            }

            for declaration in &rule.declarations {
                *order += 1;

                for (name, value) in
                    expand(&declaration.name.to_ascii_lowercase(), declaration.value.trim())
                {
                    let rank = (declaration.important, origin, specificity, *order);

                    if declared[i].get(&name).is_none_or(|existing| existing.rank <= rank) {
                        declared[i].insert(name, Declared { value, rank });
                    }
                }
            }
        }
    }
}

/// Applies an element's `style` attribute, which outranks every rule but an important one.
pub fn inline(text: &str, declared: &mut HashMap<String, Declared>, order: &mut usize) {
    for (name, value) in declarations(text) {
        let (value, important) = match value.strip_suffix("!important") {
            Some(value) => (value.trim().to_owned(), true),
            None => (value, false),
        };

        *order += 1;

        for (name, value) in expand(&name, &value) {
            let rank = (important, 2, [255, 255, 255], *order);

            if declared.get(&name).is_none_or(|existing| existing.rank <= rank) {
                declared.insert(name, Declared { value, rank });
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{ElementIndex, Matched};

    #[test]
    fn indexed_selectors_match_the_same_elements_as_a_full_scan() {
        let (elements, _) = crate::dom::parse(
            "<main id='doc'><p class='note note active'>A</p><p id='same' class='note' lang='en'>B</p>
             <section id='same'><p data-pj-n0='' class='summary'>C</p></section></main>",
        );
        let index = ElementIndex::new(&elements);

        for source in [
            "*",
            "MAIN",
            "#same",
            ".note",
            ".note.active",
            ".absent",
            ".note > p",
            "#doc p",
            "main > .note",
            ".note + p",
            ".note + section p",
            "[lang|=en]",
            "P:first-child",
            "p[data-pj-n0]",
            "[class~=note]",
            "[id=same]",
        ] {
            let selector = simplecss::Selector::parse(source).expect("valid selector");
            let matches = |index| selector.matches(&Matched { index, elements: &elements });
            let from_index: Vec<_> =
                index.candidates(&selector).iter().copied().filter(|&i| matches(i)).collect();
            let full_scan: Vec<_> = (1..elements.len()).filter(|&i| matches(i)).collect();
            assert_eq!(from_index, full_scan, "{source}");
        }
    }
}
