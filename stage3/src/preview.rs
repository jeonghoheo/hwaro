// MCP result image previews (design agent-loop-plan §2.2):
//   - attach: "full" = original PNG bytes, "small" = max side 512px integer box average, "none" = off
//   - source: contact_sheet path when present, else the first sorted frame_*.png in frames_dir
//   - deterministic (integer arithmetic only), standard base64 with no line breaks for content blocks
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

pub const SMALL_MAX_SIDE: u32 = 512;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AttachMode {
    Full,
    Small,
    None,
}

impl AttachMode {
    pub fn parse(s: &str) -> Result<AttachMode, String> {
        match s {
            "full" => Ok(AttachMode::Full),
            "small" => Ok(AttachMode::Small),
            "none" => Ok(AttachMode::None),
            other => Err(format!("attach must be full|small|none (got {other})")),
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            AttachMode::Full => "full",
            AttachMode::Small => "small",
            AttachMode::None => "none",
        }
    }
}

pub fn base64_encode(bytes: &[u8]) -> String {
    const TABLE: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity((bytes.len() + 2) / 3 * 4);
    let mut i = 0usize;
    while i + 3 <= bytes.len() {
        let n = ((bytes[i] as u32) << 16) | ((bytes[i + 1] as u32) << 8) | bytes[i + 2] as u32;
        out.push(TABLE[((n >> 18) & 63) as usize] as char);
        out.push(TABLE[((n >> 12) & 63) as usize] as char);
        out.push(TABLE[((n >> 6) & 63) as usize] as char);
        out.push(TABLE[(n & 63) as usize] as char);
        i += 3;
    }
    let rem = bytes.len() - i;
    if rem == 1 {
        let n = (bytes[i] as u32) << 16;
        out.push(TABLE[((n >> 18) & 63) as usize] as char);
        out.push(TABLE[((n >> 12) & 63) as usize] as char);
        out.push('=');
        out.push('=');
    } else if rem == 2 {
        let n = ((bytes[i] as u32) << 16) | ((bytes[i + 1] as u32) << 8);
        out.push(TABLE[((n >> 18) & 63) as usize] as char);
        out.push(TABLE[((n >> 12) & 63) as usize] as char);
        out.push(TABLE[((n >> 6) & 63) as usize] as char);
        out.push('=');
    }
    out
}

fn png_dims(bytes: &[u8]) -> Result<(u32, u32), String> {
    if bytes.len() < 24 || &bytes[0..8] != b"\x89PNG\r\n\x1a\n" || &bytes[12..16] != b"IHDR" {
        return Err("attach: source is not a PNG".to_string());
    }
    let w = u32::from_be_bytes([bytes[16], bytes[17], bytes[18], bytes[19]]);
    let h = u32::from_be_bytes([bytes[20], bytes[21], bytes[22], bytes[23]]);
    if w == 0 || h == 0 {
        return Err("attach: source PNG is empty".to_string());
    }
    Ok((w, h))
}

/// Target dimensions for the 512px preview: the longer side is capped at SMALL_MAX_SIDE, the other
/// side scales by the same ratio (rounded, at least 1).
pub fn small_dims(w: u32, h: u32) -> (u32, u32) {
    let m = w.max(h);
    if m <= SMALL_MAX_SIDE {
        return (w, h);
    }
    if w >= h {
        let nh = ((h as u64 * SMALL_MAX_SIDE as u64 + (w as u64) / 2) / w as u64).max(1) as u32;
        (SMALL_MAX_SIDE, nh)
    } else {
        let nw = ((w as u64 * SMALL_MAX_SIDE as u64 + (h as u64) / 2) / h as u64).max(1) as u32;
        (nw, SMALL_MAX_SIDE)
    }
}

/// Deterministic integer box average: each destination pixel is the rounded mean of the source
/// box [floor(dx*w/nw), floor((dx+1)*w/nw)) x the same in y.
pub fn box_average(w: u32, h: u32, rgba: &[u8], nw: u32, nh: u32) -> Vec<u8> {
    let mut out = vec![0u8; (nw as usize) * (nh as usize) * 4];
    for dy in 0..nh {
        let y0 = (dy as u64 * h as u64) / nh as u64;
        let mut y1 = ((dy as u64 + 1) * h as u64) / nh as u64;
        if y1 <= y0 {
            y1 = y0 + 1;
        }
        let y1 = y1.min(h as u64);
        for dx in 0..nw {
            let x0 = (dx as u64 * w as u64) / nw as u64;
            let mut x1 = ((dx as u64 + 1) * w as u64) / nw as u64;
            if x1 <= x0 {
                x1 = x0 + 1;
            }
            let x1 = x1.min(w as u64);
            let mut sums = [0u64; 4];
            let mut count = 0u64;
            for sy in y0..y1 {
                for sx in x0..x1 {
                    let i = ((sy * w as u64 + sx) * 4) as usize;
                    sums[0] += rgba[i] as u64;
                    sums[1] += rgba[i + 1] as u64;
                    sums[2] += rgba[i + 2] as u64;
                    sums[3] += rgba[i + 3] as u64;
                    count += 1;
                }
            }
            let di = ((dy as usize) * nw as usize + dx as usize) * 4;
            for c in 0..4 {
                out[di + c] = ((sums[c] + count / 2) / count) as u8;
            }
        }
    }
    out
}

fn encode_png_mem(w: u32, h: u32, rgba: &[u8]) -> Result<Vec<u8>, String> {
    let mut out = Vec::new();
    {
        let mut enc = png::Encoder::new(&mut out, w, h);
        enc.set_color(png::ColorType::Rgba);
        enc.set_depth(png::BitDepth::Eight);
        let mut writer = enc.write_header().map_err(|e| format!("attach: png header: {e}"))?;
        writer.write_image_data(rgba).map_err(|e| format!("attach: png data: {e}"))?;
        writer.finish().map_err(|e| format!("attach: png finish: {e}"))?;
    }
    Ok(out)
}

fn pick_source(payload: &Value) -> Option<(String, PathBuf)> {
    if let Some(p) = payload
        .get("contact_sheet")
        .and_then(|c| c.get("path"))
        .and_then(|v| v.as_str())
    {
        let path = PathBuf::from(p);
        if !p.is_empty() && path.is_file() {
            return Some(("contact_sheet".to_string(), path));
        }
    }
    let dir = payload
        .get("frames_dir")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
        .or_else(|| payload.get("artifacts_dir").and_then(|v| v.as_str()))
        .unwrap_or("");
    if dir.is_empty() {
        return None;
    }
    let rd = std::fs::read_dir(dir).ok()?;
    let mut names: Vec<String> = rd
        .flatten()
        .filter_map(|e| {
            let n = e.file_name().to_string_lossy().into_owned();
            (n.starts_with("frame_") && n.ends_with(".png")).then_some(n)
        })
        .collect();
    names.sort();
    let first = names.into_iter().next()?;
    Some(("frame".to_string(), Path::new(dir).join(first)))
}

/// Produce the attach metadata and (when attached) PNG bytes for a done job payload.
pub fn attach(mode: AttachMode, payload: &Value) -> Result<(Value, Option<Vec<u8>>), String> {
    if mode == AttachMode::None {
        return Ok((
            json!({"mode": "none", "attached": false, "reason": "attach disabled"}),
            None,
        ));
    }
    let Some((source, path)) = pick_source(payload) else {
        return Ok((
            json!({"mode": mode.as_str(), "attached": false, "reason": "no preview image"}),
            None,
        ));
    };
    let path_str = path.to_string_lossy().into_owned();
    let bytes = match std::fs::read(&path) {
        Ok(b) => b,
        Err(_) => {
            return Ok((
                json!({"mode": mode.as_str(), "attached": false, "reason": "no preview image"}),
                None,
            ))
        }
    };
    let (sw, sh) = png_dims(&bytes)?;
    match mode {
        AttachMode::Full => Ok((
            json!({
                "mode": "full",
                "attached": true,
                "source": source,
                "path": path_str,
                "width": sw,
                "height": sh,
                "bytes": bytes.len(),
                "source_width": sw,
                "source_height": sh,
                "scaled": false,
            }),
            Some(bytes),
        )),
        AttachMode::Small => {
            let (nw, nh) = small_dims(sw, sh);
            if nw == sw && nh == sh {
                return Ok((
                    json!({
                        "mode": "small",
                        "attached": true,
                        "source": source,
                        "path": path_str,
                        "width": sw,
                        "height": sh,
                        "bytes": bytes.len(),
                        "source_width": sw,
                        "source_height": sh,
                        "scaled": false,
                    }),
                    Some(bytes),
                ));
            }
            let (_, _, rgba) = crate::engine::decode_png(&bytes, &path_str)?;
            let scaled = box_average(sw, sh, &rgba, nw, nh);
            let png = encode_png_mem(nw, nh, &scaled)?;
            Ok((
                json!({
                    "mode": "small",
                    "attached": true,
                    "source": source,
                    "path": path_str,
                    "width": nw,
                    "height": nh,
                    "bytes": png.len(),
                    "source_width": sw,
                    "source_height": sh,
                    "scaled": true,
                }),
                Some(png),
            ))
        }
        AttachMode::None => unreachable!(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_png(w: u32, h: u32, px: &[u8]) -> Vec<u8> {
        encode_png_mem(w, h, px).unwrap()
    }

    #[test]
    fn base64_standard_no_linebreaks() {
        assert_eq!(base64_encode(b""), "");
        assert_eq!(base64_encode(b"f"), "Zg==");
        assert_eq!(base64_encode(b"fo"), "Zm8=");
        assert_eq!(base64_encode(b"foo"), "Zm9v");
        assert_eq!(base64_encode(b"foobar"), "Zm9vYmFy");
        let all: Vec<u8> = (0..=255u8).collect();
        let enc = base64_encode(&all);
        assert_eq!(enc.len(), 344);
        assert!(!enc.contains('\n') && !enc.contains(' '));
        assert!(enc.starts_with("AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8gISIjJCUmJygpKissLS4v"));
    }

    #[test]
    fn png_dims_and_small_dims() {
        let png = sample_png(3, 2, &[0u8; 3 * 2 * 4]);
        assert_eq!(png_dims(&png), Ok((3, 2)));
        assert_eq!(png_dims(b"not a png"), Err("attach: source is not a PNG".to_string()));
        assert_eq!(small_dims(640, 360), (512, 288));
        assert_eq!(small_dims(360, 640), (288, 512));
        assert_eq!(small_dims(512, 512), (512, 512));
        assert_eq!(small_dims(300, 200), (300, 200));
        assert_eq!(small_dims(1024, 100), (512, 50));
        assert_eq!(small_dims(100, 1024), (50, 512));
        assert_eq!(small_dims(4096, 1), (512, 1));
    }

    #[test]
    fn box_average_integer_scale_and_alpha() {
        // 4x2 -> 2x1: each dest pixel averages a 2x2 block
        let mut src = vec![0u8; 4 * 2 * 4];
        for y in 0..2 {
            for x in 0..4 {
                let i = (y * 4 + x) * 4;
                src[i] = (x * 10) as u8;
                src[i + 1] = (y * 100) as u8;
                src[i + 2] = 20;
                src[i + 3] = if x < 2 { 0 } else { 255 };
            }
        }
        let out = box_average(4, 2, &src, 2, 1);
        assert_eq!(out.len(), 8);
        // left block x=0,1: r=(0+10)/2=5, g=50, b=20, a=0
        assert_eq!(&out[0..4], &[5, 50, 20, 0]);
        // right block x=2,3: r=25, g=50, b=20, a=255
        assert_eq!(&out[4..8], &[25, 50, 20, 255]);
        // rounding half up: values 1 and 2 -> mean 2
        let src2 = vec![1u8, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2];
        // 2x2 where block has four values 1,1,2,2 -> mean 1.5 -> 2
        let mut px = vec![0u8; 2 * 2 * 4];
        px[0] = 1;
        px[4] = 1;
        px[8] = 2;
        px[12] = 3;
        let one = box_average(2, 2, &px, 1, 1);
        assert_eq!(&one[0..4], &[2, 0, 0, 0]);
        let _ = src2;
    }

    #[test]
    fn attach_none_full_small_and_reuse() {
        let dir = std::env::temp_dir().join(format!("hwaro-preview-test-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        // 600x100 image with a solid colour: small must cap the long side at 512 and average exactly
        let (w, h) = (600u32, 100u32);
        let rgba: Vec<u8> = (0..w * h).flat_map(|_| [10u8, 20, 30, 255]).collect();
        let png = sample_png(w, h, &rgba);
        std::fs::write(dir.join("frame_0000.png"), &png).unwrap();
        let payload = json!({"frames_dir": dir.to_string_lossy(), "artifacts_dir": dir.to_string_lossy()});

        let (meta, bytes) = attach(AttachMode::None, &payload).unwrap();
        assert_eq!(meta.get("mode").and_then(|v| v.as_str()), Some("none"));
        assert_eq!(meta.get("attached").and_then(|v| v.as_bool()), Some(false));
        assert_eq!(meta.get("reason").and_then(|v| v.as_str()), Some("attach disabled"));
        assert!(bytes.is_none());

        let (meta, bytes) = attach(AttachMode::Full, &payload).unwrap();
        assert_eq!(meta.get("mode").and_then(|v| v.as_str()), Some("full"));
        assert_eq!(meta.get("attached").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(meta.get("source").and_then(|v| v.as_str()), Some("frame"));
        assert_eq!(meta.get("scaled").and_then(|v| v.as_bool()), Some(false));
        assert_eq!(meta.get("width").and_then(|v| v.as_u64()), Some(600));
        assert_eq!(meta.get("height").and_then(|v| v.as_u64()), Some(100));
        assert_eq!(bytes.as_deref(), Some(png.as_slice()));

        let (meta, bytes) = attach(AttachMode::Small, &payload).unwrap();
        assert_eq!(meta.get("mode").and_then(|v| v.as_str()), Some("small"));
        assert_eq!(meta.get("attached").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(meta.get("scaled").and_then(|v| v.as_bool()), Some(true));
        assert_eq!(meta.get("width").and_then(|v| v.as_u64()), Some(512));
        assert_eq!(meta.get("height").and_then(|v| v.as_u64()), Some(85));
        assert_eq!(meta.get("source_width").and_then(|v| v.as_u64()), Some(600));
        assert_eq!(meta.get("source_height").and_then(|v| v.as_u64()), Some(100));
        let small = bytes.unwrap();
        assert_eq!(meta.get("bytes").and_then(|v| v.as_u64()), Some(small.len() as u64));
        let (sw, sh, spx) = crate::engine::decode_png(&small, "small").unwrap();
        assert_eq!((sw, sh), (512, 85));
        assert!(spx.chunks_exact(4).all(|p| p == [10, 20, 30, 255]));
        // deterministic: second call produces identical bytes
        let (_, bytes2) = attach(AttachMode::Small, &payload).unwrap();
        assert_eq!(bytes2.as_deref(), Some(small.as_slice()));

        // <=512 original is reused byte-for-byte
        std::fs::write(dir.join("frame_0000.png"), sample_png(4, 2, &[0u8; 4 * 2 * 4])).unwrap();
        let small_png = std::fs::read(dir.join("frame_0000.png")).unwrap();
        let (meta, bytes) = attach(AttachMode::Small, &payload).unwrap();
        assert_eq!(meta.get("scaled").and_then(|v| v.as_bool()), Some(false));
        assert_eq!(meta.get("width").and_then(|v| v.as_u64()), Some(4));
        assert_eq!(bytes.as_deref(), Some(small_png.as_slice()));

        // missing image -> attached false reason no preview image
        let empty = std::env::temp_dir().join(format!("hwaro-preview-empty-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&empty);
        std::fs::create_dir_all(&empty).unwrap();
        let (meta, bytes) = attach(AttachMode::Small, &json!({"frames_dir": empty.to_string_lossy()})).unwrap();
        assert_eq!(meta.get("attached").and_then(|v| v.as_bool()), Some(false));
        assert_eq!(meta.get("reason").and_then(|v| v.as_str()), Some("no preview image"));
        assert!(bytes.is_none());
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&empty);
    }

    #[test]
    fn attach_parse_mode() {
        assert_eq!(AttachMode::parse("full"), Ok(AttachMode::Full));
        assert_eq!(AttachMode::parse("small"), Ok(AttachMode::Small));
        assert_eq!(AttachMode::parse("none"), Ok(AttachMode::None));
        assert!(AttachMode::parse("HUGE").unwrap_err().starts_with("attach must be full|small|none"));
    }
}
