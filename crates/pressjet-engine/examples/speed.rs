//! Times document generation in one process, without a server, to catch layout or pagination
//! changes that slow rendering down.
//!
//! ```text
//! cargo run --release -p pressjet-engine --example speed -- [--runs 15] [request.json ...]
//! ```
//!
//! Without files it times two synthetic documents at 10, 50 and 200 pages: an invoice whose rows
//! repeat a header on each page, and a report of headings and justified paragraphs. Each line
//! printed is `name pages median_ms min_ms ms_per_page`.

use std::time::Instant;

use pressjet_engine::{Limits, Operation, run};
use serde_json::{Value, json};

const LIMITS: Limits = Limits {
    maximum_pages: 2_000,
    maximum_pixels: 24_000_000,
    maximum_nodes: 1_000_000,
    maximum_response_bytes: 1 << 30,
};

fn node(kind: &str, properties: Value, children: Vec<Value>) -> Value {
    json!({ "type": kind, "properties": properties, "children": children })
}

fn text(style: Value, content: &str) -> Value {
    node("text", json!({ "style": style }), vec![json!(content)])
}

fn page(children: Vec<Value>) -> Value {
    let footer = node(
        "text",
        json!({ "fixed": true, "pageNumberText": "Page {pageNumber} of {totalPages}",
                "style": { "position": "absolute", "bottom": 24, "left": 48, "right": 48,
                           "textAlign": "right", "fontSize": 8 } }),
        vec![],
    );
    let mut all = vec![footer];
    all.extend(children);
    let page = node(
        "page",
        json!({ "size": "A4", "style": { "fontFamily": "Archivo", "fontSize": 10, "lineHeight": 1.4,
                                         "padding": 48, "paddingBottom": 60 } }),
        all,
    );

    json!({ "version": 1, "layout": node("document", json!({ "title": "Speed" }), vec![page]) })
}

fn invoice(rows: usize) -> Value {
    let cell = |value: String, width: Option<f32>| {
        let size = width.map_or(json!({ "flex": 1 }), |width| json!({ "width": width }));
        text(size, &value)
    };
    let row = |values: [String; 3], fixed: bool| {
        node(
            "view",
            json!({ "fixed": fixed, "wrap": false,
                    "style": { "flexDirection": "row", "gap": 8, "paddingVertical": 4,
                               "borderBottomWidth": 0.5, "borderBottomColor": "#dddddd" } }),
            vec![
                cell(values[0].clone(), None),
                cell(values[1].clone(), Some(40.0)),
                cell(values[2].clone(), Some(70.0)),
            ],
        )
    };
    let mut table = vec![row(["Item".into(), "Qty".into(), "Price".into()], true)];
    table.extend((0..rows).map(|index| {
        row(
            [
                format!("Freight charge {index}, pallet and handling"),
                "2".into(),
                format!("{index}.50"),
            ],
            false,
        )
    }));

    page(vec![node("view", json!({}), table)])
}

fn report(sections: usize) -> Value {
    let paragraph = "The carrier shall deliver the goods in the condition received, and any claim for \
        loss or damage must be made in writing within nine months of delivery, with the bill of lading \
        and the invoice attached. Charges not paid within thirty days carry interest at the rate stated.";
    let body = (0..sections)
        .flat_map(|index| {
            [
                text(
                    json!({ "fontSize": 12, "fontWeight": "bold", "marginTop": 10 }),
                    &format!("{index}. Terms"),
                ),
                text(
                    json!({ "textAlign": "justify", "marginBottom": 6 }),
                    &format!("{paragraph} {paragraph}"),
                ),
                text(json!({ "textAlign": "justify", "marginBottom": 6 }), paragraph),
            ]
        })
        .collect();

    page(body)
}

fn pages(pdf: &[u8]) -> usize {
    pdf.windows(10).filter(|window| window == b"/Type /Page" || window == b"/Type/Page\n").count()
}

fn time(name: &str, body: &[u8], runs: usize) {
    let mut samples = Vec::with_capacity(runs);
    let mut count = 0;

    for _ in 0..runs + 2 {
        let start = Instant::now();
        let pdf = run(Operation::Generate, body, &LIMITS, None).expect("a PDF");
        samples.push(start.elapsed().as_secs_f64() * 1000.0);
        count = lopdf::Document::load_mem(&pdf)
            .map_or_else(|_| pages(&pdf), |doc| doc.get_pages().len());
    }

    let mut measured = samples.split_off(2);
    measured.sort_by(f64::total_cmp);
    let median = measured[measured.len() / 2];

    println!("{name} {count} {median:.2} {:.2} {:.3}", measured[0], median / count.max(1) as f64);
}

fn main() {
    let mut arguments = std::env::args().skip(1).peekable();
    let mut runs = 15;
    let mut files = Vec::new();

    while let Some(argument) = arguments.next() {
        if argument == "--runs" {
            runs = arguments.next().and_then(|value| value.parse().ok()).expect("--runs <count>");
        } else {
            files.push(argument);
        }
    }

    if files.is_empty() {
        for (rows, sections) in [(330, 12), (1_650, 60), (6_600, 240)] {
            time(
                &format!("invoice-{rows}"),
                &serde_json::to_vec(&invoice(rows)).expect("JSON"),
                runs,
            );
            time(
                &format!("report-{sections}"),
                &serde_json::to_vec(&report(sections)).expect("JSON"),
                runs,
            );
        }
    }

    for file in files {
        let body = std::fs::read(&file).expect("a readable request");
        let name = std::path::Path::new(&file)
            .file_name()
            .map_or(file.clone(), |n| n.to_string_lossy().into());
        time(&name, &body, runs);
    }
}
