//! The document as html5ever parses it, flattened into a list of elements.

use html5ever::tendril::TendrilSink;
use html5ever::tree_builder::Quirks;
use html5ever::{ParseOpts, parse_document};
use markup5ever_rcdom::{Handle, NodeData, RcDom};

/// A child of an element: another element, by index, or text.
#[derive(Clone, Debug)]
pub enum Child {
    Element(usize),
    Text(String),
}

#[derive(Clone, Debug, Default)]
pub struct Element {
    /// The tag name in lower case; empty for the document itself.
    pub name: String,
    pub attributes: Vec<(String, String)>,
    pub parent: Option<usize>,
    /// The previous sibling that is an element.
    pub previous: Option<usize>,
    pub children: Vec<Child>,
}

impl Element {
    pub fn attribute(&self, name: &str) -> Option<&str> {
        self.attributes
            .iter()
            .find(|(key, _)| key.eq_ignore_ascii_case(name))
            .map(|(_, value)| value.as_str())
    }
}

/// Parses HTML the way a browser does and lists its elements; element 0 is the document.
pub fn parse(html: &str) -> (Vec<Element>, bool) {
    let dom = parse_document(RcDom::default(), ParseOpts::default())
        .from_utf8()
        .read_from(&mut html.as_bytes());
    let mut elements = vec![Element::default()];
    let mut quirks = false;

    if let Ok(dom) = dom {
        quirks = dom.quirks_mode.get() == Quirks;
        let children: Vec<Handle> = dom.document.children.borrow().clone();

        for child in children {
            visit(&child, 0, &mut elements);
        }
    }

    (elements, quirks)
}

fn visit(handle: &Handle, parent: usize, elements: &mut Vec<Element>) {
    match &handle.data {
        NodeData::Text { contents } => {
            let text = contents.borrow().to_string();

            elements[parent].children.push(Child::Text(text));
        }
        NodeData::Element { name, attrs, .. } => {
            let index = elements.len();
            let previous = elements[parent].children.iter().rev().find_map(|child| match child {
                Child::Element(index) => Some(*index),
                Child::Text(_) => None,
            });
            let attributes = attrs
                .borrow()
                .iter()
                .map(|attribute| (attribute.name.local.to_string(), attribute.value.to_string()))
                .collect();

            elements.push(Element {
                name: name.local.to_string().to_ascii_lowercase(),
                attributes,
                parent: Some(parent),
                previous,
                children: Vec::new(),
            });
            elements[parent].children.push(Child::Element(index));

            let children: Vec<Handle> = handle.children.borrow().clone();

            for child in children {
                visit(&child, index, elements);
            }
        }
        _ => {}
    }
}
