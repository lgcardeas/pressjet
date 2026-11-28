//! Worker mode: reads job frames from standard input and writes result frames to standard output,
//! one job at a time, until the parent closes the stream.

use std::io::{self, BufReader, BufWriter};

use pressjet_engine::{Error, ErrorKind, run as render};

use crate::protocol::{read_job, write_result};

/// Caps the memory one worker may allocate, so a hostile document ends its own process only.
#[allow(unsafe_code)]
fn limit_memory(megabytes: usize) -> io::Result<()> {
    let bytes = (megabytes as libc::rlim_t).saturating_mul(1024 * 1024);
    let limit = libc::rlimit { rlim_cur: bytes, rlim_max: bytes };

    // SAFETY: `setrlimit` only reads the struct it is given; a failure leaves the process as it was.
    if unsafe { libc::setrlimit(libc::RLIMIT_DATA, &limit) } != 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(())
}

pub fn run(heap_mb: Option<usize>) -> io::Result<()> {
    if let Some(megabytes) = heap_mb {
        limit_memory(megabytes)?;
    }

    let mut input = BufReader::with_capacity(1 << 16, io::stdin().lock());
    let mut output = BufWriter::with_capacity(1 << 16, io::stdout().lock());

    while let Some(job) = read_job(&mut input)? {
        let limit = job.limits.maximum_response_bytes;

        let result =
            render(job.operation, &job.body, &job.limits, job.signer.as_ref()).and_then(|bytes| {
                if bytes.len() > limit {
                    Err(Error {
                        kind: ErrorKind::Limit,
                        message: "Output byte budget exceeded".to_string(),
                    })
                } else {
                    Ok(bytes)
                }
            });

        write_result(&mut output, &result)?;
    }

    Ok(())
}
