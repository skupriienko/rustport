#![forbid(unsafe_code)]

use std::collections::{BTreeMap, BTreeSet};

use crate::json::JsonValue;

pub mod json {
    use std::collections::BTreeMap;

    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_bool(&self) -> Option<bool> {
            match self {
                JsonValue::Bool(b) => Some(*b),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\x08' => out.push_str("\\b"),
                '\x0c' => out.push_str("\\f"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => {
                    out.push_str(&format!("\\u{:04x}", c as u32));
                }
                c => out.push(c),
            }
        }
        out.push('"');
    }

    pub fn parse_json(input: &str) -> Result<JsonValue, String> {
        let mut parser = Parser {
            bytes: input.as_bytes(),
            pos: 0,
        };
        let val = parser.parse_value()?;
        parser.skip_ws();
        if parser.pos != parser.bytes.len() {
            return Err("Trailing characters after JSON value".to_string());
        }
        Ok(val)
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'n') => self.parse_null(),
                Some(b't') | Some(b'f') => self.parse_bool(),
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'[') => self.parse_array(),
                Some(b'{') => self.parse_object(),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                _ => Err("Unexpected token in JSON".to_string()),
            }
        }

        fn parse_null(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"null") {
                self.pos += 4;
                Ok(JsonValue::Null)
            } else {
                Err("Invalid null".to_string())
            }
        }

        fn parse_bool(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"true") {
                self.pos += 4;
                Ok(JsonValue::Bool(true))
            } else if self.bytes[self.pos..].starts_with(b"false") {
                self.pos += 5;
                Ok(JsonValue::Bool(false))
            } else {
                Err("Invalid bool".to_string())
            }
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while let Some(b) = self.peek() {
                if b.is_ascii_digit() {
                    self.pos += 1;
                } else if matches!(b, b'.' | b'e' | b'E') {
                    is_float = true;
                    self.pos += 1;
                } else if matches!(b, b'+' | b'-') && self.pos > start {
                    let prev = self.bytes[self.pos - 1];
                    if matches!(prev, b'e' | b'E') {
                        self.pos += 1;
                    } else {
                        break;
                    }
                } else {
                    break;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|e| e.to_string())?;
            if !is_float {
                if let Ok(i) = s.parse::<i64>() {
                    return Ok(JsonValue::Int(i));
                }
            }
            let n: f64 = s.parse().map_err(|_| format!("Invalid number: {s}"))?;
            if !n.is_finite() {
                return Err(format!("Non-finite number: {s}"));
            }
            Ok(JsonValue::Float(n))
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            if self.pos + 4 > self.bytes.len() {
                return Err("Invalid \\u escape".to_string());
            }
            let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                .map_err(|e| e.to_string())?;
            let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
            self.pos += 4;
            Ok(code)
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.peek() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            self.pos += 1;
            let mut out = String::new();
            while self.pos < self.bytes.len() {
                let b = self.bytes[self.pos];
                self.pos += 1;
                if b == b'"' {
                    return Ok(out);
                }
                if b == b'\\' {
                    if self.pos >= self.bytes.len() {
                        return Err("Unterminated escape".to_string());
                    }
                    let esc = self.bytes[self.pos];
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\x08'),
                        b'f' => out.push('\x0c'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let code = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes[self.pos..].starts_with(b"\\u") {
                                    self.pos += 2;
                                    let low = self.read_hex4()?;
                                    if !(0xDC00..=0xDFFF).contains(&low) {
                                        return Err("Invalid UTF-16 surrogate pair".to_string());
                                    }
                                    let combined = 0x10000
                                        + (((code as u32 - 0xD800) << 10)
                                            | (low as u32 - 0xDC00));
                                    let ch = char::from_u32(combined)
                                        .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                    out.push(ch);
                                } else {
                                    return Err("Unpaired high surrogate".to_string());
                                }
                            } else {
                                let ch = char::from_u32(code as u32)
                                    .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Unsupported escape".to_string()),
                    }
                } else {
                    let start = self.pos - 1;
                    while self.pos < self.bytes.len() && self.bytes[self.pos] >= 0x80 {
                        self.pos += 1;
                    }
                    let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                        .map_err(|e| e.to_string())?;
                    out.push_str(slice);
                }
            }
            Err("Unterminated string".to_string())
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.pos += 1;
                return Ok(JsonValue::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b']') => {
                        self.pos += 1;
                        return Ok(JsonValue::Array(items));
                    }
                    _ => return Err("Expected ',' or ']' in array".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.pos += 1;
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.peek() != Some(b':') {
                    return Err("Expected ':' in object".to_string());
                }
                self.pos += 1;
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b'}') => {
                        self.pos += 1;
                        return Ok(JsonValue::Object(map));
                    }
                    _ => return Err("Expected ',' or '}' in object".to_string()),
                }
            }
        }
    }
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(true));
    map.insert("result".to_string(), result);
    JsonValue::Object(map)
}

pub fn err_response(msg: &str) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(false));
    map.insert("error".to_string(), JsonValue::Str(msg.to_string()));
    JsonValue::Object(map)
}

fn round_scale(x: f64, scale: f64) -> f64 {
    if !x.is_finite() || x == 0.0 {
        return 0.0;
    }
    let sign = if x < 0.0 { -1.0 } else { 1.0 };
    let val = (x.abs() * scale + 0.5).floor() / scale;
    let out = sign * val;
    if out == 0.0 { 0.0 } else { out }
}

fn count_occurrences(haystack: &str, patterns: &[&str]) -> i64 {
    let mut count = 0_i64;
    for pat in patterns {
        count += haystack.matches(pat).count() as i64;
    }
    count
}

fn analyze_python_source(source: &str) -> (i64, i64, i64, i64, i64, f64, String) {
    let mut loop_stack: Vec<usize> = Vec::new();
    let mut loop_depth_max = 0_i64;
    let mut nested_loop_count = 0_i64;

    for raw_line in source.lines() {
        let trimmed = raw_line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            continue;
        }
        let indent = raw_line.len() - raw_line.trim_start_matches(' ').len();
        while let Some(&top) = loop_stack.last() {
            if indent <= top {
                loop_stack.pop();
            } else {
                break;
            }
        }
        if trimmed.starts_with("for ") || trimmed.starts_with("while ") {
            loop_stack.push(indent);
            let depth = loop_stack.len() as i64;
            if depth > loop_depth_max {
                loop_depth_max = depth;
            }
            if depth >= 2 {
                nested_loop_count += 1;
            }
        }
    }

    let numeric_byte_ops = count_occurrences(
        source,
        &[
            "bytearray",
            "bytes(",
            "struct.",
            "math.",
            "sum(",
            "range(",
            "float(",
            "int(",
            " << ",
            " >> ",
        ],
    );
    let dynamic_hazards = count_occurrences(
        source,
        &[
            "eval(",
            "exec(",
            "getattr(",
            "setattr(",
            "globals(",
            "locals(",
            "isinstance(",
        ],
    );
    let borrow_blockers = count_occurrences(
        source,
        &[
            "global ",
            "nonlocal ",
            "ctypes",
            "threading.Lock",
        ],
    );

    let raw_score = (nested_loop_count as f64) * 25.0
        + (numeric_byte_ops as f64) * 8.0
        - (dynamic_hazards as f64) * 6.0
        - (borrow_blockers as f64) * 10.0;
    let clamped = raw_score.clamp(0.0, 100.0);
    let score = round_scale(clamped, 100.0);
    let verdict = if score >= 50.0 {
        "port_now"
    } else if score >= 20.0 {
        "evaluate"
    } else {
        "keep_python"
    }
    .to_string();

    (
        loop_depth_max,
        nested_loop_count,
        numeric_byte_ops,
        dynamic_hazards,
        borrow_blockers,
        score,
        verdict,
    )
}

pub fn rank_python_hotspots(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let mut rows: Vec<(f64, String, i64, i64, i64, i64, i64, String)> = Vec::new();
    if let Some(arr) = payload.get("sources").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let name = obj
                    .get("name")
                    .or_else(|| obj.get("path"))
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let source = obj.get("source").and_then(|v| v.as_str()).unwrap_or("");
                let (max_d, nested, num_ops, dyn_h, blockers, score, verdict) =
                    analyze_python_source(source);
                rows.push((score, name, max_d, nested, num_ops, dyn_h, blockers, verdict));
            }
        }
    }

    rows.sort_by(|a, b| {
        b.0.partial_cmp(&a.0)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.1.cmp(&b.1))
    });

    let top_candidate = rows.first().map(|r| JsonValue::Str(r.1.clone())).unwrap_or(JsonValue::Null);
    let hotspots: Vec<JsonValue> = rows
        .iter()
        .map(|(score, name, max_d, nested, num_ops, dyn_h, blockers, verdict)| {
            let mut m = BTreeMap::new();
            m.insert("name".to_string(), JsonValue::Str(name.clone()));
            m.insert("migration_score".to_string(), JsonValue::Float(*score));
            m.insert("loop_depth_max".to_string(), JsonValue::Int(*max_d));
            m.insert("nested_loop_count".to_string(), JsonValue::Int(*nested));
            m.insert("numeric_byte_ops".to_string(), JsonValue::Int(*num_ops));
            m.insert("dynamic_hazards".to_string(), JsonValue::Int(*dyn_h));
            m.insert("borrow_blockers".to_string(), JsonValue::Int(*blockers));
            m.insert("verdict".to_string(), JsonValue::Str(verdict.clone()));
            JsonValue::Object(m)
        })
        .collect();

    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(true));
    out.insert("file_count".to_string(), JsonValue::Int(hotspots.len() as i64));
    out.insert("top_candidate".to_string(), top_candidate);
    out.insert("hotspots".to_string(), JsonValue::Array(hotspots));
    JsonValue::Object(out)
}

pub fn estimate_ffi_breakeven(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let py_us = payload
        .get("python_call_us")
        .and_then(|v| v.as_f64())
        .unwrap_or(0.0)
        .max(0.0);
    let rust_us = payload
        .get("rust_call_us")
        .and_then(|v| v.as_f64())
        .unwrap_or(0.0)
        .max(0.0);
    let ipc_us = payload
        .get("ipc_overhead_us")
        .and_then(|v| v.as_f64())
        .unwrap_or(35.0)
        .max(0.0);
    let calls = payload
        .get("calls_per_batch")
        .and_then(|v| v.as_i64())
        .unwrap_or(1)
        .max(1);

    let py_total = py_us * (calls as f64);
    let rust_total = ipc_us + rust_us * (calls as f64);
    let net_gain = py_total - rust_total;
    let net_gain_rounded = round_scale(net_gain, 10000.0);
    let speedup = if rust_total > 0.0 {
        round_scale(py_total / rust_total, 10000.0)
    } else {
        0.0
    };
    let breakeven_calls = if py_us - rust_us > 1e-9 {
        let diff = py_us - rust_us;
        let ratio = (ipc_us / diff).floor();
        if ratio >= 1_000_000_000.0 {
            Some(1_000_000_000)
        } else {
            Some((ratio as i64 + 1).max(1))
        }
    } else {
        None
    };
    let profitable = net_gain_rounded > 0.0;
    let rec = if profitable {
        "port_profitable"
    } else {
        "ipc_bound_keep_python"
    };

    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(profitable));
    out.insert("profitable".to_string(), JsonValue::Bool(profitable));
    out.insert("py_total_us".to_string(), JsonValue::Float(round_scale(py_total, 10000.0)));
    out.insert("rust_total_us".to_string(), JsonValue::Float(round_scale(rust_total, 10000.0)));
    out.insert("net_gain_us".to_string(), JsonValue::Float(net_gain_rounded));
    out.insert("speedup".to_string(), JsonValue::Float(speedup));
    out.insert(
        "breakeven_calls".to_string(),
        match breakeven_calls {
            Some(n) => JsonValue::Int(n),
            None => JsonValue::Null,
        },
    );
    out.insert("recommendation".to_string(), JsonValue::Str(rec.to_string()));
    JsonValue::Object(out)
}

pub fn scaffold_safe_rust_worker(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let crate_name = payload
        .get("crate_name")
        .and_then(|v| v.as_str())
        .unwrap_or("safe_worker_core")
        .trim()
        .to_string();
    let bin_name = payload
        .get("bin_name")
        .and_then(|v| v.as_str())
        .unwrap_or("safe-worker")
        .trim()
        .to_string();

    let mut ops_set: BTreeSet<String> = BTreeSet::new();
    if let Some(arr) = payload.get("ops").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(s) = item.as_str() {
                let t = s.trim();
                if !t.is_empty() {
                    ops_set.insert(t.to_string());
                }
            }
        }
    }
    if ops_set.is_empty() {
        ops_set.insert("compute".to_string());
    }
    let ops: Vec<String> = ops_set.into_iter().collect();

    let ok = !crate_name.is_empty() && !bin_name.is_empty();
    let cargo_toml = format!(
        "[package]\nname = \"{crate_name}\"\nversion = \"1.0.0\"\nedition = \"2021\"\n\n[lib]\nname = \"{crate_name}\"\npath = \"src/lib.rs\"\n\n[[bin]]\nname = \"{bin_name}\"\npath = \"src/main.rs\"\n\n[dependencies]\n"
    );
    let main_rs = format!(
        "#![forbid(unsafe_code)]\n\nuse std::io::{{self, BufRead, Write}};\nuse {crate_name}::dispatch;\n\nfn main() -> io::Result<()> {{\n    let mut out = io::BufWriter::new(io::stdout().lock());\n    for line in io::stdin().lock().lines() {{\n        let raw = line?;\n        let resp = dispatch(raw.trim());\n        writeln!(out, \"{{resp}}\")?;\n        out.flush()?;\n    }}\n    Ok(())\n}}\n"
    );

    let mut arms = String::new();
    let mut py_fns = String::new();
    for op in &ops {
        arms.push_str(&format!("        \"{op}\" => \"{{\\\"ok\\\":true,\\\"op\\\":\\\"{op}\\\"}}\".to_string(),\n"));
        py_fns.push_str(&format!("def {op}(payload: dict[str, object]) -> dict[str, object]:\n    return {{\"ok\": True, \"op\": \"{op}\", \"payload\": dict(payload)}}\n\n"));
    }

    let lib_rs = format!(
        "#![forbid(unsafe_code)]\n\npub fn dispatch(op: &str) -> String {{\n    match op {{\n{arms}        _ => \"{{\\\"ok\\\":false}}\".to_string(),\n    }}\n}}\n"
    );
    let fallback_py = format!(
        "\"\"\"Pure-Python fallback parity module.\"\"\"\nfrom __future__ import annotations\n\n{py_fns}"
    );

    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(ok));
    out.insert("crate_name".to_string(), JsonValue::Str(crate_name));
    out.insert("bin_name".to_string(), JsonValue::Str(bin_name));
    out.insert(
        "ops".to_string(),
        JsonValue::Array(ops.into_iter().map(JsonValue::Str).collect()),
    );
    out.insert("cargo_toml".to_string(), JsonValue::Str(cargo_toml));
    out.insert("main_rs".to_string(), JsonValue::Str(main_rs));
    out.insert("lib_rs".to_string(), JsonValue::Str(lib_rs));
    out.insert("fallback_py".to_string(), JsonValue::Str(fallback_py));
    JsonValue::Object(out)
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(obj) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let Some(op) = obj.get("op").and_then(|v| v.as_str()) else {
        return err_response("Missing 'op' field");
    };
    let empty = BTreeMap::new();
    let payload = obj
        .get("payload")
        .and_then(|v| v.as_object())
        .unwrap_or(&empty);

    match op {
        "ping" => {
            let mut m = BTreeMap::new();
            m.insert("pong".to_string(), JsonValue::Bool(true));
            m.insert("forbid_unsafe".to_string(), JsonValue::Bool(true));
            m.insert(
                "version".to_string(),
                JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()),
            );
            ok_response(JsonValue::Object(m))
        }
        "rank_python_hotspots" => ok_response(rank_python_hotspots(payload)),
        "estimate_ffi_breakeven" => ok_response(estimate_ffi_breakeven(payload)),
        "scaffold_safe_rust_worker" => ok_response(scaffold_safe_rust_worker(payload)),
        _ => err_response(&format!("Unknown op '{op}'")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_hotspots_and_breakeven() {
        let raw = r#"{"op":"rank_python_hotspots","payload":{"sources":[{"name":"hot.py","source":"for i in range(10):\n    for j in range(10):\n        x = sum([i, j])\n"},{"name":"dyn.py","source":"x = eval('1+1')\n"}]}}"#;
        let req = json::parse_json(raw).expect("valid json");
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("top_candidate").unwrap().as_str(), Some("hot.py"));

        let raw_be = r#"{"op":"estimate_ffi_breakeven","payload":{"python_call_us":120.0,"rust_call_us":5.0,"ipc_overhead_us":35.0,"calls_per_batch":1}}"#;
        let req_be = json::parse_json(raw_be).expect("valid json");
        let resp_be = dispatch_request(&req_be);
        let res_be = resp_be.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res_be.get("profitable").unwrap().as_bool(), Some(true));
    }

    #[test]
    fn test_scaffold() {
        let raw = r#"{"op":"scaffold_safe_rust_worker","payload":{"crate_name":"demo_core","bin_name":"demo-worker","ops":["parse","score"]}}"#;
        let req = json::parse_json(raw).expect("valid json");
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("ok").unwrap().as_bool(), Some(true));
        assert!(res.get("lib_rs").unwrap().as_str().unwrap().contains("#![forbid(unsafe_code)]"));
    }
}
