//! A WASI command for the static playground. The host supplies a JSON request on stdin.
use std::io::{self, Read, Write};

use pressjet_engine::{Limits, Operation, run};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    const MAX_REQUEST_BYTES: usize = 4 * 1024 * 1024;
    let mut request = Vec::new();
    io::stdin().take((MAX_REQUEST_BYTES + 1) as u64).read_to_end(&mut request)?;
    if request.len() > MAX_REQUEST_BYTES {
        return Err("Playground request exceeds 4 MiB".into());
    }
    // The 200-page batch renders an itemized invoice on every page.
    let limits = Limits { maximum_nodes: 25_000, ..Limits::default() };
    let pdf = run(Operation::Generate, &request, &limits, None)?;
    io::stdout().write_all(&pdf)?;
    Ok(())
}
