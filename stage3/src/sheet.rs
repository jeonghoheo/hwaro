// S10-A opt-in contact sheet: deterministic nearest-neighbour grid of selected frame PNGs.
//
// Semantics (also documented in docs/design/stage10-plan.md and checked by smoke_stage10.sh):
//   T      = min(cfg.tiles, frames)
//   idx_k  = floor(k * (frames - 1) / (T - 1)) for k in 0..T; T == 1 -> [0]
//   cols   = cfg.cols, or min(T, ceil(sqrt(T))) when omitted
//   rows   = ceil(T / cols)
//   tile_height = max(1, floor((tile_width * frame_h + frame_w / 2) / frame_w))  (round half up)
//   sheet  = cols*tile_width x rows*tile_height
//   pixel  = nearest neighbour: src_x = min(frame_w - 1, floor(x * frame_w / tile_width)),
//            src_y = min(frame_h - 1, floor(y * frame_h / tile_height))
//   layout = row-major tiles starting at (0,0), background [16,16,16,255]; no text labels.
use crate::store::ContactSheetCfg;
use serde::Serialize;
use std::path::Path;
use std::time::Instant;

/// Guard on the composite sheet buffer plus one decoded source frame (sequential decode).
pub const MAX_SHEET_MEM_BYTES: u64 = 128 * 1024 * 1024;

#[derive(Serialize, Clone, Debug)]
pub struct SheetInfo {
    pub path: String,
    pub bytes: u64,
    pub width: u32,
    pub height: u32,
    pub tiles: u32,
    pub cols: u32,
    pub rows: u32,
    pub tile_width: u32,
    pub tile_height: u32,
    pub frame_indices: Vec<u32>,
    pub ms: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SheetPlan {
    pub tiles: u32,
    pub cols: u32,
    pub rows: u32,
    pub tile_width: u32,
    pub tile_height: u32,
    pub width: u32,
    pub height: u32,
    pub frame_indices: Vec<u32>,
}

/// Deterministic frame selection: T = min(tiles, frames); T == 1 -> [0].
pub fn select_indices(frames: u32, tiles: u32) -> Vec<u32> {
    if frames == 0 || tiles == 0 {
        return Vec::new();
    }
    let t = tiles.min(frames);
    if t == 1 {
        return vec![0];
    }
    (0..t)
        .map(|k| ((k as u64 * (frames - 1) as u64) / (t - 1) as u64) as u32)
        .collect()
}

/// ceil(sqrt(tiles)) without floats, capped at tiles.
pub fn default_cols(tiles: u32) -> u32 {
    if tiles == 0 {
        return 1;
    }
    let mut c = 1u32;
    while c * c < tiles {
        c += 1;
    }
    c.min(tiles)
}

/// Round-half-up aspect-preserving tile height, at least 1 pixel.
pub fn tile_height_for(tile_width: u32, frame_w: u32, frame_h: u32) -> u32 {
    if frame_w == 0 {
        return 1;
    }
    let num = tile_width as u64 * frame_h as u64;
    ((num + (frame_w as u64) / 2) / (frame_w as u64)).max(1) as u32
}

/// Nearest-neighbour source coordinate for one destination axis position.
pub fn nearest_src(pos: u32, src_len: u32, dst_len: u32) -> u32 {
    if src_len == 0 || dst_len == 0 {
        return 0;
    }
    ((pos as u64 * src_len as u64) / dst_len as u64).min(src_len as u64 - 1) as u32
}

/// Grid/dimension plan for a validated configuration.
pub fn plan(cfg: &ContactSheetCfg, frames: u32, frame_w: u32, frame_h: u32) -> SheetPlan {
    let tiles = cfg.tiles.min(frames).max(1);
    let cols = cfg.cols.unwrap_or_else(|| default_cols(tiles)).max(1);
    let rows = (tiles + cols - 1) / cols;
    let tile_width = cfg.tile_width.max(1);
    let tile_height = tile_height_for(tile_width, frame_w.max(1), frame_h.max(1));
    let width = (cols as u64 * tile_width as u64).min(u32::MAX as u64) as u32;
    let height = (rows as u64 * tile_height as u64).min(u32::MAX as u64) as u32;
    SheetPlan {
        tiles,
        cols,
        rows,
        tile_width,
        tile_height,
        width,
        height,
        frame_indices: select_indices(frames, cfg.tiles),
    }
}

pub fn memory_estimate(sheet_w: u32, sheet_h: u32, frame_w: u32, frame_h: u32) -> u64 {
    (sheet_w as u64 * sheet_h as u64 * 4) + (frame_w as u64 * frame_h as u64 * 4)
}

/// Validation used by Params::validate: all errors start with "contact sheet: ".
pub fn validate_cfg(cfg: &ContactSheetCfg, frames: u32, frame_w: u32, frame_h: u32) -> Result<(), String> {
    if !(1..=32).contains(&cfg.tiles) {
        return Err("contact sheet: tiles must be within 1..=32".to_string());
    }
    if !(16..=512).contains(&cfg.tile_width) {
        return Err("contact sheet: tile_width must be within 16..=512".to_string());
    }
    if let Some(c) = cfg.cols {
        if !(1..=8).contains(&c) {
            return Err("contact sheet: cols must be within 1..=8".to_string());
        }
    }
    if frames == 0 || frame_w == 0 || frame_h == 0 {
        return Err("contact sheet: cannot build a sheet for zero frames or a zero-sized frame".to_string());
    }
    let p = plan(cfg, frames, frame_w, frame_h);
    if p.width > 4096 || p.height > 4096 {
        return Err(format!(
            "contact sheet: sheet dimensions {}x{} exceed 4096",
            p.width, p.height
        ));
    }
    let est = memory_estimate(p.width, p.height, frame_w, frame_h);
    if est > MAX_SHEET_MEM_BYTES {
        return Err(format!(
            "contact sheet: memory estimate {est} bytes exceeds cap {MAX_SHEET_MEM_BYTES} bytes"
        ));
    }
    Ok(())
}

pub fn make_contact_sheet(
    out_dir: &Path,
    frames: u32,
    cfg: &ContactSheetCfg,
    frame_w: u32,
    frame_h: u32,
) -> Result<SheetInfo, String> {
    let started = Instant::now();
    validate_cfg(cfg, frames, frame_w, frame_h)?;
    let p = plan(cfg, frames, frame_w, frame_h);
    let sheet_px = p.width as usize * p.height as usize;
    let mut canvas = vec![0u8; sheet_px * 4];
    for px in canvas.chunks_exact_mut(4) {
        px.copy_from_slice(&[16, 16, 16, 255]);
    }
    for (k, idx) in p.frame_indices.iter().enumerate() {
        let src_path = out_dir.join(format!("frame_{idx:04}.png"));
        let raw = std::fs::read(&src_path)
            .map_err(|e| format!("contact sheet: read {}: {e}", src_path.display()))?;
        let name = src_path.to_string_lossy().into_owned();
        let (fw, fh, rgba) = crate::engine::decode_png(&raw, &name)
            .map_err(|e| format!("contact sheet: {e}"))?;
        if fw != frame_w || fh != frame_h {
            return Err(format!(
                "contact sheet: frame {idx} is {fw}x{fh}, expected {frame_w}x{frame_h}"
            ));
        }
        let col = k as u32 % p.cols;
        let row = k as u32 / p.cols;
        let dst_x0 = col * p.tile_width;
        let dst_y0 = row * p.tile_height;
        for ty in 0..p.tile_height {
            let sy = nearest_src(ty, fh, p.tile_height);
            for tx in 0..p.tile_width {
                let sx = nearest_src(tx, fw, p.tile_width);
                let si = ((sy * fw + sx) * 4) as usize;
                let dx = dst_x0 + tx;
                let dy = dst_y0 + ty;
                let di = ((dy * p.width + dx) * 4) as usize;
                canvas[di..di + 4].copy_from_slice(&rgba[si..si + 4]);
            }
        }
    }
    let out_path = out_dir.join("contact_sheet.png");
    let bytes = crate::engine::encode_png(&out_path, p.width, p.height, &canvas)?;
    let ms = started.elapsed().as_millis() as u64;
    Ok(SheetInfo {
        path: out_path.to_string_lossy().into_owned(),
        bytes,
        width: p.width,
        height: p.height,
        tiles: p.tiles,
        cols: p.cols,
        rows: p.rows,
        tile_width: p.tile_width,
        tile_height: p.tile_height,
        frame_indices: p.frame_indices,
        ms,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn selection_indices_bounds_and_tiles_over_frames() {
        assert_eq!(select_indices(8, 4), vec![0, 2, 4, 7]);
        assert_eq!(select_indices(5, 12), vec![0, 1, 2, 3, 4]);
        assert_eq!(select_indices(1, 12), vec![0]);
        assert_eq!(select_indices(10, 1), vec![0]);
        assert_eq!(select_indices(3, 3), vec![0, 1, 2]);
        assert_eq!(select_indices(2, 8), vec![0, 1]);
        assert_eq!(select_indices(12, 12), vec![0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
    }

    #[test]
    fn nearest_mapping_formula_clamps_and_floors() {
        // 240 -> 48 exact 5:1: floor(x*240/48) = 5*x for the first 47, last sample 235
        assert_eq!(nearest_src(0, 240, 48), 0);
        assert_eq!(nearest_src(1, 240, 48), 5);
        assert_eq!(nearest_src(47, 240, 48), 235);
        // upscale: 2 -> 64 clamps at src_len-1
        assert_eq!(nearest_src(0, 2, 64), 0);
        assert_eq!(nearest_src(31, 2, 64), 0);
        assert_eq!(nearest_src(32, 2, 64), 1);
        assert_eq!(nearest_src(63, 2, 64), 1);
        // non-integer ratio floors
        assert_eq!(nearest_src(3, 10, 4), (3 * 10 / 4) as u32);
    }

    #[test]
    fn grid_dims_aspect_and_default_cols() {
        let cfg = ContactSheetCfg { tiles: 4, tile_width: 64, cols: Some(2) };
        let p = plan(&cfg, 8, 320, 240);
        assert_eq!(p.tiles, 4);
        assert_eq!(p.cols, 2);
        assert_eq!(p.rows, 2);
        assert_eq!(p.tile_height, 48);
        assert_eq!(p.width, 128);
        assert_eq!(p.height, 96);
        assert_eq!(p.frame_indices, vec![0, 2, 4, 7]);

        let cfg = ContactSheetCfg { tiles: 12, tile_width: 160, cols: None };
        let p = plan(&cfg, 12, 640, 480);
        assert_eq!(default_cols(12), 4);
        assert_eq!(p.cols, 4);
        assert_eq!(p.rows, 3);
        assert_eq!(p.tile_height, 120);
        assert_eq!(p.width, 640);
        assert_eq!(p.height, 360);

        // 1 frame / 1 tile yields a single tile, rounding half up on odd aspect
        let cfg = ContactSheetCfg { tiles: 12, tile_width: 16, cols: None };
        let p = plan(&cfg, 1, 3, 2);
        assert_eq!(p.tiles, 1);
        assert_eq!(p.cols, 1);
        assert_eq!(p.rows, 1);
        assert_eq!(p.tile_height, 11); // (16*2 + 1) / 3 = 11
        assert_eq!(p.frame_indices, vec![0]);
    }

    #[test]
    fn validation_errors_are_prefixed_and_bounded() {
        let base = ContactSheetCfg::default();
        assert!(validate_cfg(&base, 8, 320, 240).is_ok());
        let bad = [
            (ContactSheetCfg { tiles: 0, ..base.clone() }, "tiles"),
            (ContactSheetCfg { tiles: 33, ..base.clone() }, "tiles"),
            (ContactSheetCfg { tile_width: 15, ..base.clone() }, "tile_width"),
            (ContactSheetCfg { tile_width: 513, ..base.clone() }, "tile_width"),
            (ContactSheetCfg { cols: Some(0), ..base.clone() }, "cols"),
            (ContactSheetCfg { cols: Some(9), ..base.clone() }, "cols"),
        ];
        for (cfg, needle) in bad {
            let err = validate_cfg(&cfg, 8, 320, 240).expect_err("must reject");
            assert!(err.starts_with("contact sheet: "), "err={err}");
            assert!(err.contains(needle), "want {needle} in {err}");
        }
        // tall frame makes the sheet height exceed 4096
        let cfg = ContactSheetCfg { tiles: 1, tile_width: 16, cols: Some(1) };
        let err = validate_cfg(&cfg, 1, 1, 4096).expect_err("must reject dimensions");
        assert!(err.contains("contact sheet:") && err.contains("4096"), "err={err}");
        // memory estimate helper covers sheet + one frame
        assert_eq!(memory_estimate(128, 96, 320, 240), (128 * 96 + 320 * 240) * 4);
        assert!(memory_estimate(4096, 4096, 4096, 4096) <= MAX_SHEET_MEM_BYTES);
    }
}
