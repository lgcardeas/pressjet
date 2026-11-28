//! Read explicitly nested print markup with the HTML5 tokenizer. Anything needing
//! HTML tree repair, foreign content or implicit elements goes to the full parser.
use std::cell::RefCell;

use html5ever::tokenizer::states::RawKind;
use html5ever::tokenizer::{
    BufferQueue, TagKind, Token, TokenSink, TokenSinkResult, Tokenizer, TokenizerOpts,
};
use html5ever::LocalName;
use pyo3::{prelude::*, types::PyDict};

#[derive(Default)]
struct Nesting {
    stack: Vec<LocalName>,
    doctype: bool,
    html: bool,
    head: bool,
    body: bool,
}

impl Nesting {
    fn accepts(&self, name: &str) -> bool {
        let parent = self.stack.last().map(|n| &**n);
        match (parent, name) {
            (None, "html") => self.doctype && !self.html,
            (Some("html"), "head") => !self.head && !self.body,
            (Some("html"), "body") => self.head && !self.body,
            (Some("head"), "meta" | "title" | "style") => true,
            (Some("body" | "div"), "div" | "b" | "span" | "strong" | "br") => true,
            (Some("b" | "span" | "strong"), "br") => true,
            _ => false,
        }
    }
}

struct Sink<'py> {
    builder: &'py Bound<'py, PyAny>,
    state: RefCell<Option<Nesting>>,
    error: RefCell<Option<PyErr>>,
}

impl Sink<'_> {
    fn consume(&self, state: &mut Nesting, token: Token) -> PyResult<Option<TokenSinkResult<()>>> {
        match token {
            Token::DoctypeToken(d)
                if !state.doctype
                    && d.name.as_deref() == Some("html")
                    && !d.force_quirks
                    && d.public_id.is_none()
                    && d.system_id.is_none() =>
            {
                state.doctype = true;
            }
            Token::TagToken(tag) if tag.kind == TagKind::StartTag => {
                let name = &*tag.name;
                let void = matches!(name, "meta" | "br");
                if !state.accepts(name)
                    || state.stack.len() > 32
                    || tag.had_duplicate_attributes
                    || (tag.self_closing && !void)
                {
                    return Ok(None);
                }
                let attrs = PyDict::new(self.builder.py());
                for attr in &tag.attrs {
                    attrs.set_item(&*attr.name.local, &*attr.value)?;
                }
                self.builder.call_method1("start", (name, attrs))?;
                state.html |= name == "html";
                state.head |= name == "head";
                state.body |= name == "body";
                if void {
                    self.builder.call_method1("end", (name,))?;
                } else {
                    let raw = match name {
                        "title" => Some(RawKind::Rcdata),
                        "style" => Some(RawKind::Rawtext),
                        _ => None,
                    };
                    state.stack.push(tag.name);
                    if let Some(kind) = raw {
                        return Ok(Some(TokenSinkResult::RawData(kind)));
                    }
                }
            }
            Token::TagToken(tag)
                if tag.kind == TagKind::EndTag
                    && state.stack.last() == Some(&tag.name)
                    && !tag.self_closing
                    && tag.attrs.is_empty() =>
            {
                self.builder.call_method1("end", (&*tag.name,))?;
                state.stack.pop();
            }
            Token::CharacterTokens(text) => {
                let parent = state.stack.last().map(|n| &**n);
                if matches!(parent, None | Some("html"))
                    || (parent == Some("head")
                        && !text
                            .bytes()
                            .all(|b| matches!(b, b' ' | b'\t' | b'\n' | b'\x0c' | b'\r')))
                {
                    return Ok(None);
                }
                self.builder.call_method1("data", (&*text,))?;
            }
            Token::EOFToken if state.body && state.stack.is_empty() => {}
            _ => return Ok(None),
        }
        Ok(Some(TokenSinkResult::Continue))
    }
}

impl TokenSink for Sink<'_> {
    type Handle = ();
    fn process_token(&self, token: Token, _: u64) -> TokenSinkResult<()> {
        let mut slot = self.state.borrow_mut();
        if let Some(state) = slot.as_mut() {
            match self.consume(state, token) {
                Ok(Some(action)) => return action,
                Ok(None) => {}
                Err(error) => *self.error.borrow_mut() = Some(error),
            }
            *slot = None;
        }
        TokenSinkResult::Continue
    }
}

#[pyfunction]
pub fn parse_dom(source: &str, builder: &Bound<'_, PyAny>) -> PyResult<Option<Py<PyAny>>> {
    if source.len() > 262144 || !source.starts_with("<!doctype html>") {
        return Ok(None);
    }
    let sink = Sink {
        builder,
        state: RefCell::new(Some(Nesting::default())),
        error: RefCell::default(),
    };
    let tokenizer = Tokenizer::new(sink, TokenizerOpts::default());
    let input = BufferQueue::default();
    input.push_back(source.into());
    let _ = tokenizer.feed(&input);
    tokenizer.end();
    if let Some(err) = tokenizer.sink.error.into_inner() {
        return Err(err);
    }
    if tokenizer.sink.state.into_inner().is_none() {
        return Ok(None);
    }
    Ok(Some(builder.call_method0("close")?.unbind()))
}
