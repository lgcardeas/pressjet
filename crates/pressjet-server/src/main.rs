//! `pressjet`: the PDF rendering server and its command line.
//!
//! One binary runs in several modes:
//! - `pressjet serve` (the default) is the HTTP server. It authenticates, rate-limits and admits
//!   requests, and hands each job to a worker process.
//! - `pressjet worker` is one of those processes: it renders jobs read from standard input.
//! - `pressjet render` renders a file on this machine without a server.
//! - `pressjet keys new` makes an API key and the key-file line for it.
//! - `pressjet healthcheck` asks the running server for its health, so an image without a shell
//!   can still be probed.

mod config;
mod html;
mod keys;
mod limiter;
mod listener;
mod metrics;
mod pool;
mod protocol;
mod server;
mod worker;

use std::io::{Read, Write};
use std::sync::Arc;
use std::time::Duration;

use pressjet_engine::{Limits, Operation};

use crate::config::{Authentication, Config};
use crate::keys::{KeyRing, Kind};

const VERSION: &str = env!("CARGO_PKG_VERSION");

const HELP: &str = "pressjet: fast PDF rendering

Usage:
  pressjet [serve]                  Run the HTTP server (configured by PRESSJET_* variables)
  pressjet render <file> [options]  Render a document on this machine
      -o, --output <file>           Where to write the result (default: standard output)
      --operation <name>            generate (default), preview, draw, merge or rasterize
  pressjet keys new [options]       Make an API key and the line for the key file
      --id <name>                   The key's name in logs and limits (default: key)
      --publishable                 A browser key limited to allowed origins
  pressjet healthcheck              Exit 0 when the local server answers its health check
  pressjet --version                Print the version

A <file> of '-' reads standard input. A render file is either a document (a node of type
\"document\") or a full request body with \"version\": 1.

Documentation: https://github.com/tonysantana1492/pressjet";

fn main() {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let words: Vec<&str> = arguments.iter().map(String::as_str).collect();

    let code = match words.as_slice() {
        [] | ["serve"] => serve_from_environment(),
        ["worker", value] => match value.parse::<usize>() {
            Ok(heap_mb) if heap_mb > 0 => i32::from(worker::run(Some(heap_mb)).is_err()),
            _ => 2,
        },
        ["worker"] => i32::from(worker::run(None).is_err()),
        ["healthcheck"] => i32::from(!healthy()),
        ["render", rest @ ..] => report(render(rest)),
        ["keys", "new", rest @ ..] => report(new_key(rest)),
        ["--version" | "-V" | "version"] => {
            println!("pressjet {VERSION}");
            0
        }
        ["--help" | "-h" | "help"] => {
            println!("{HELP}");
            0
        }
        _ => {
            eprintln!("{HELP}");
            2
        }
    };

    std::process::exit(code);
}

fn report(result: Result<(), String>) -> i32 {
    match result {
        Ok(()) => 0,
        Err(reason) => {
            eprintln!("pressjet: {reason}");
            1
        }
    }
}

/// The value after `name` in `arguments`, if `name` is present.
fn option<'a>(arguments: &[&'a str], names: &[&str]) -> Result<Option<&'a str>, String> {
    match arguments.iter().position(|argument| names.contains(argument)) {
        None => Ok(None),
        Some(index) => arguments
            .get(index + 1)
            .copied()
            .map(Some)
            .ok_or_else(|| format!("{} needs a value", names[0])),
    }
}

/// Refuses flags the command does not know, so a typo never changes what it does.
fn known_flags(arguments: &[&str], with_value: &[&str], switches: &[&str]) -> Result<(), String> {
    let mut index = 0;

    while index < arguments.len() {
        let argument = arguments[index];

        if with_value.contains(&argument) {
            if arguments.get(index + 1).is_none_or(|value| value.starts_with('-') && *value != "-")
            {
                return Err(format!("{argument} needs a value"));
            }
            index += 2;
        } else if switches.contains(&argument) || argument == "-" || !argument.starts_with('-') {
            index += 1;
        } else {
            return Err(format!("unknown option \"{argument}\"; see pressjet --help"));
        }
    }

    Ok(())
}

/// The arguments that are neither options nor their values.
fn positional<'a>(arguments: &[&'a str], with_value: &[&str]) -> Vec<&'a str> {
    let mut found = Vec::new();
    let mut index = 0;

    while index < arguments.len() {
        if with_value.contains(&arguments[index]) {
            index += 2;
        } else {
            if arguments[index] == "-" || !arguments[index].starts_with('-') {
                found.push(arguments[index]);
            }

            index += 1;
        }
    }

    found
}

fn render(arguments: &[&str]) -> Result<(), String> {
    const WITH_VALUE: [&str; 3] = ["-o", "--output", "--operation"];

    known_flags(arguments, &WITH_VALUE, &[])?;

    let inputs = positional(arguments, &WITH_VALUE);
    let [input] = inputs.as_slice() else {
        return Err("render needs exactly one file; see pressjet --help".into());
    };
    let output = option(arguments, &["-o", "--output"])?;
    let name = option(arguments, &["--operation"])?.unwrap_or("generate");
    let operation = Operation::ALL
        .into_iter()
        .find(|operation| {
            keys::operation_name(*operation) == name
                && !matches!(operation, Operation::Sign | Operation::Html)
        })
        .ok_or_else(|| format!("unknown operation \"{name}\""))?;

    let mut text = Vec::new();

    if *input == "-" {
        std::io::stdin().read_to_end(&mut text).map_err(|error| error.to_string())?;
    } else {
        text = std::fs::read(input).map_err(|error| format!("cannot read {input}: {error}"))?;
    }

    let value: serde_json::Value =
        serde_json::from_slice(&text).map_err(|error| format!("{input} is not JSON: {error}"))?;

    // A bare document becomes the layout of a request body.
    let body = if value.get("version").is_some() {
        text
    } else {
        serde_json::json!({ "version": 1, "layout": value }).to_string().into_bytes()
    };

    let limits = Limits { maximum_pages: 2_000, maximum_nodes: 500_000, ..Limits::default() };
    let bytes =
        pressjet_engine::run(operation, &body, &limits, None).map_err(|error| error.message)?;

    match output {
        Some(path) => {
            std::fs::write(path, &bytes).map_err(|error| format!("cannot write {path}: {error}"))
        }
        None => std::io::stdout().write_all(&bytes).map_err(|error| error.to_string()),
    }
}

fn new_key(arguments: &[&str]) -> Result<(), String> {
    known_flags(arguments, &["--id"], &["--publishable"])?;

    if !positional(arguments, &["--id"]).is_empty() {
        return Err("keys new takes only options; see pressjet --help".into());
    }

    let id = option(arguments, &["--id"])?.unwrap_or("key");
    let kind = if arguments.contains(&"--publishable") { Kind::Publishable } else { Kind::Secret };
    let (secret, entry) = keys::generate(kind, id)?;

    // The entry is checked the way the server will read it before it is shown.
    KeyRing::parse(&format!("{{\"keys\":[{entry}]}}"))?;

    println!("API key (shown once; give it to the client):\n  {secret}\n");
    println!("Key file entry (add it to the \"keys\" list of PRESSJET_API_KEYS_FILE):\n  {entry}");

    if kind == Kind::Publishable {
        println!("\nReplace https://app.example.com with the origins that may use this key.");
    }

    Ok(())
}

/// Asks the server on this machine for its health over plain HTTP.
fn healthy() -> bool {
    use std::net::TcpStream;

    let port = config::port().unwrap_or(config::DEFAULT_PORT);
    // A server listening on every address answers on loopback; one bound to a single address
    // answers only there.
    let host = std::env::var("PRESSJET_HOST")
        .ok()
        .and_then(|host| host.parse::<std::net::IpAddr>().ok())
        .filter(|address| !address.is_unspecified())
        .unwrap_or(std::net::IpAddr::from([127, 0, 0, 1]));
    let timeout = Duration::from_secs(5);

    let Ok(mut stream) = TcpStream::connect_timeout(&(host, port).into(), timeout) else {
        return false;
    };

    let _ = stream.set_read_timeout(Some(timeout));
    let _ = stream.set_write_timeout(Some(timeout));

    if stream
        .write_all(b"GET /health HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
        .is_err()
    {
        return false;
    }

    let mut status = [0u8; 12];

    stream.read_exact(&mut status).is_ok() && status.ends_with(b"200")
}

fn serve_from_environment() -> i32 {
    let config = match config::read() {
        Ok(config) => Arc::new(config),
        Err(reason) => {
            eprintln!("pressjet: {reason}");
            return 1;
        }
    };

    let keys = match &config.authentication {
        Authentication::Single { key, rate_limit } => KeyRing::single(key, *rate_limit),
        Authentication::File(path) => match KeyRing::read(path) {
            Ok(ring) => ring,
            Err(reason) => {
                eprintln!("pressjet: {reason}");
                return 1;
            }
        },
        Authentication::Disabled { .. } => KeyRing::default(),
    };

    let runtime = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .enable_all()
        .build()
        .expect("the runtime starts");

    match runtime.block_on(serve(config, keys)) {
        Ok(()) => 0,
        Err(reason) => {
            eprintln!("pressjet stopped: {reason}");
            1
        }
    }
}

async fn stop_signal() {
    let mut terminate = tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
        .expect("the terminate signal can be observed");

    tokio::select! {
        _ = tokio::signal::ctrl_c() => {}
        _ = terminate.recv() => {}
    }
}

/// Re-reads the key file when it changes, so keys rotate without a restart. A file that no
/// longer parses leaves the previous keys in place.
async fn watch_keys(app: Arc<server::App>, path: std::path::PathBuf) {
    // Refresh on the first tick too: rotation can occur after startup reads the file.
    let mut last = None;
    let mut ticks = tokio::time::interval(Duration::from_secs(5));

    loop {
        ticks.tick().await;

        match KeyRing::changed(&path, &mut last) {
            Ok(None) => continue,
            Ok(Some(ring)) => {
                eprintln!("pressjet: reloaded {} key(s)", ring.len());
                *app.keys.write().expect("key ring") = Arc::new(ring);
            }
            Err(reason) => eprintln!("pressjet: kept the previous keys: {reason}"),
        }
    }
}

async fn serve(config: Arc<Config>, keys: KeyRing) -> std::io::Result<()> {
    let pool = pool::Pool::new(config.clone())?;

    pool.warm();

    let listener = tokio::net::TcpListener::bind((config.host.as_str(), config.port)).await?;
    let key_count = keys.len();
    let app = Arc::new(server::App::new(config.clone(), pool.clone(), keys));

    if let Authentication::File(path) = &config.authentication {
        tokio::spawn(watch_keys(app.clone(), path.clone()));
    }

    if matches!(config.authentication, Authentication::Disabled { .. }) {
        eprintln!("pressjet: authentication is disabled; keep this server off public networks");
    }

    // With port 0 the system picks a free port; this line is how a test harness learns it.
    eprintln!(
        "pressjet {VERSION} listening on {} with {} worker(s) and {key_count} key(s)",
        listener.local_addr()?,
        config.workers
    );

    let limits = listener::Limits {
        maximum_connections: config.maximum_connections,
        header_timeout: config.header_timeout,
        write_timeout: config.write_timeout,
    };

    listener::serve(listener, server::router(app), limits, stop_signal()).await?;
    pool.close();

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn missing_option_values_are_refused_before_io() {
        assert!(render(&["missing.json", "-o", "--operation", "generate"])
            .unwrap_err()
            .contains("needs a value"));
        assert!(new_key(&["--id", "--publishable"]).unwrap_err().contains("needs a value"));
    }
}
