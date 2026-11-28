//! The HTML service has no network interface. One private Unix connection owns one job.
//! The same absolute deadline covers admission, translation and native PDF writing.
use axum::body::Bytes;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::UnixStream;
use tokio::time::{Instant, timeout_at};

use crate::{config::Config, pool::Failure};

pub const MAX_REQUEST_BYTES: usize = 4 * 1024 * 1024;

pub enum Output {
    Layout(Bytes),
    Pdf(Bytes),
}

pub async fn layout(config: &Config, body: &[u8], deadline: Instant) -> Result<Output, Failure> {
    let failed = Failure::new(502, "render_failed");
    let path = config.html_socket.as_ref().ok_or(Failure::new(501, "html_not_configured"))?;
    if body.len() > MAX_REQUEST_BYTES {
        return Err(Failure::new(413, "payload_too_large"));
    }
    let exchange = async {
        let mut socket = UnixStream::connect(path).await.map_err(|_| failed.clone())?;
        if socket.read_u8().await.map_err(|_| failed.clone())? != 2 {
            return Err(failed);
        }
        for value in [
            deadline.saturating_duration_since(Instant::now()).as_millis() as u32 + 1,
            config.limits.maximum_pages as u32,
            config.limits.maximum_pixels as u32,
            config.limits.maximum_nodes as u32,
            config.limits.maximum_response_bytes as u32,
            config.worker_heap_mb as u32,
            body.len() as u32,
        ] {
            socket.write_u32(value).await.map_err(|_| failed.clone())?;
        }
        socket.write_all(body).await.map_err(|_| failed.clone())?;
        let status = socket.read_u8().await.map_err(|_| failed.clone())?;
        let refusal = match status {
            0 | 4 => None,
            1 => return Err(Failure::new(400, "invalid_request")),
            2 => Some(Failure::new(422, "invalid_document")),
            3 => Some(Failure::new(422, "limit_exceeded")),
            5 => return Err(Failure::new(504, "render_timeout")),
            _ => return Err(failed),
        };
        if let Some(mut refusal) = refusal {
            // The service says why: every element, property and font it refused, at once.
            let length = socket.read_u32().await.unwrap_or(0) as usize;
            if (1..=4096).contains(&length) {
                let mut reason = vec![0; length];
                if socket.read_exact(&mut reason).await.is_ok() {
                    refusal.detail = Some(String::from_utf8_lossy(&reason).into());
                }
            }
            return Err(refusal);
        }
        let length = socket.read_u32().await.map_err(|_| failed.clone())? as usize;
        let max = if status == 0 { 8 * 1024 * 1024 } else { config.limits.maximum_response_bytes };
        if length == 0 || length > max {
            return Err(Failure::new(422, "limit_exceeded"));
        }
        let mut data = vec![0; length];
        socket.read_exact(&mut data).await.map_err(|_| failed.clone())?;
        if status == 4 && !data.starts_with(b"%PDF-") {
            return Err(failed);
        }
        Ok(if status == 0 { Output::Layout(data.into()) } else { Output::Pdf(data.into()) })
    };
    timeout_at(deadline, exchange).await.map_err(|_| Failure::new(504, "render_timeout"))?
}
