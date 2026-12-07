#![forbid(unsafe_code)]

use std::io::{self, BufRead, Write};
use std::process::ExitCode;

use rustport_ffi_core::json::parse_json;
use rustport_ffi_core::{dispatch_request, err_response};

fn run_worker() -> io::Result<()> {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = io::BufWriter::new(stdout.lock());

    for line in stdin.lock().lines() {
        let raw = line?;
        let trimmed = raw.trim();
        if trimmed.is_empty() {
            continue;
        }
        let resp = match parse_json(trimmed) {
            Ok(req) => dispatch_request(&req),
            Err(err) => err_response(&err),
        };
        writeln!(out, "{}", resp.to_json_string())?;
        out.flush()?;
    }
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("--version") => {
            println!("rustport-ffi-worker {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        Some("--worker") => match run_worker() {
            Ok(()) => ExitCode::SUCCESS,
            Err(err) => {
                eprintln!("rustport-ffi-worker error: {err}");
                ExitCode::FAILURE
            }
        },
        _ => {
            eprintln!("Usage: rustport-ffi-worker [--version | --worker]");
            ExitCode::from(2)
        }
    }
}
