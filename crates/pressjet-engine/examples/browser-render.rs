//! A WASI command for the static playground. The host supplies a JSON request on stdin.
use std::io::{self, Read, Write};

use pressjet_engine::{Limits, Operation, run};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut request = Vec::new();
    io::stdin().take(2_097_153).read_to_end(&mut request)?;
    if request.len() > 2_097_152 {
        return Err("Playground request exceeds 2 MiB".into());
    }
    let pdf = run(Operation::Generate, &request, &Limits::default(), None)?;
    io::stdout().write_all(&pdf)?;
    Ok(())
}
