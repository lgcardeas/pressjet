//! A WASI command for the static playground. The host supplies a JSON request on stdin.
use std::io::{self, Read, Write};

use pressjet_engine::{Limits, Operation, run};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut request = Vec::new();
    io::stdin().take(2_097_153).read_to_end(&mut request)?;
    if request.len() > 2_097_152 {
        return Err("Playground request exceeds 2 MiB".into());
    }
    // The 200-page operations sample uses a table and chart on every page.
    let limits = Limits {
        maximum_nodes: 20_000,
        ..Limits::default()
    };
    let pdf = run(Operation::Generate, &request, &limits, None)?;
    io::stdout().write_all(&pdf)?;
    Ok(())
}
