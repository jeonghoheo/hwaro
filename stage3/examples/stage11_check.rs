// Stage 11 verification helper (Rust, std + png crate only):
//   pixel <png> <x> <y> <r> <g> <b> [tol]
//   dims <png> <w> <h>
//   toon <png> <base_r> <base_g> <base_b> <ambient> <intensity> <bands> <min_each> <max_mid>
//   wrap <png> <x> <y> <base_r> <base_g> <base_b> <ambient> <intensity> <ndl> <wrap> [tol=4]
//   rim <off.png> <on.png> <cx> <cy> <r> <max_center_diff> <min_edge_bright>
//   grain <png> <x0> <y0> <x1> <y1> <base_r> <base_g> <base_b> <ambient> <intensity> <grain> <scale> <cam_z> <fov_deg> <w> <h> <half_w>
//   outline <off.png> <on.png> <r> <g> <b> <min_outline> <max_changed_outside_frontier>
//   box <small.png> <large.png> <factor> <tol>
//   diff <a.png> <b.png> <min_diff_pixels>
//   same <a.png> <b.png>
//   outline_postfx <on.png> <off.png> <r> <g> <b> <min_outline> <cx> <cy>
//   blended <png> <min>
//   pixdiff <a.png> <b.png> <x> <y> <min>
//   brighter <on.png> <off.png> <x> <y> <min>
// Exit 0 + "... OK ..." on pass, exit 1 + "... FAIL ..." on failure.
use std::path::Path;

fn decode_png(path: &Path) -> Result<(u32, u32, Vec<u8>), String> {
    let bytes = std::fs::read(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let mut dec = png::Decoder::new(std::io::Cursor::new(bytes));
    dec.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = dec
        .read_info()
        .map_err(|e| format!("decode {}: {e}", path.display()))?;
    let need = reader
        .output_buffer_size()
        .ok_or_else(|| format!("decode {}: no output buffer", path.display()))?;
    let mut buf = vec![0u8; need];
    let info = reader
        .next_frame(&mut buf)
        .map_err(|e| format!("decode {}: {e}", path.display()))?;
    if info.bit_depth != png::BitDepth::Eight {
        return Err(format!("decode {}: not 8-bit", path.display()));
    }
    let (w, h) = (info.width, info.height);
    if w == 0 || h == 0 {
        return Err(format!("decode {}: zero dimension", path.display()));
    }
    let line_size = info.line_size;
    let px = &buf[..line_size * h as usize];
    let rgba: Vec<u8> = match info.color_type {
        png::ColorType::Rgba => px.to_vec(),
        png::ColorType::Rgb => px
            .chunks_exact(3)
            .flat_map(|p| [p[0], p[1], p[2], 255])
            .collect(),
        png::ColorType::Grayscale => px.iter().flat_map(|v| [*v, *v, *v, 255]).collect(),
        png::ColorType::GrayscaleAlpha => px
            .chunks_exact(2)
            .flat_map(|p| [p[0], p[0], p[0], 255])
            .collect(),
        png::ColorType::Indexed => {
            return Err(format!("decode {}: indexed PNG unsupported", path.display()))
        }
    };
    Ok((w, h, rgba))
}

fn px_at(w: u32, rgba: &[u8], x: u32, y: u32) -> [u8; 3] {
    let i = ((y * w + x) * 4) as usize;
    [rgba[i], rgba[i + 1], rgba[i + 2]]
}

fn max_diff(a: [u8; 3], b: [u8; 3]) -> i64 {
    (0..3)
        .map(|i| (a[i] as i64 - b[i] as i64).abs())
        .max()
        .unwrap_or(0)
}

fn parse_f(s: &str, what: &str) -> Result<f32, String> {
    s.parse::<f32>().map_err(|e| format!("{what}: {e}"))
}

fn parse_u32(s: &str, what: &str) -> Result<u32, String> {
    s.parse::<u32>().map_err(|e| format!("{what}: {e}"))
}

fn parse_i64(s: &str, what: &str) -> Result<i64, String> {
    s.parse::<i64>().map_err(|e| format!("{what}: {e}"))
}

fn quant(v: f32) -> u8 {
    (v.clamp(0.0, 1.0) * 255.0).round().clamp(0.0, 255.0) as u8
}

fn need(args: &[String], n: usize, usage: &str) -> Result<(), i32> {
    if args.len() < n {
        eprintln!("FAIL usage: {usage}");
        return Err(64);
    }
    Ok(())
}

// ---- CPU mirrors of the WGSL S11 clay/toon formulas (plan §2.1) ----
fn clay_hash_cpu(i: [i32; 3]) -> u32 {
    let mut h = (i[0] as u32).wrapping_mul(374761393);
    h = h.wrapping_add((i[1] as u32).wrapping_mul(668265263)) ^ (h >> 13);
    h = h.wrapping_mul(1274126177) ^ (h >> 16);
    h = h.wrapping_add((i[2] as u32).wrapping_mul(2147483647));
    h = (h ^ (h >> 15)).wrapping_mul(2246822519);
    h ^ (h >> 13)
}

fn clay_hashf_cpu(i: [i32; 3]) -> f32 {
    (clay_hash_cpu(i) >> 8) as f32 / 16777215.0f32
}

fn clay_noise_cpu(p: [f32; 3]) -> f32 {
    let fl = [p[0].floor(), p[1].floor(), p[2].floor()];
    let f = [p[0] - fl[0], p[1] - fl[1], p[2] - fl[2]];
    let i = [fl[0] as i32, fl[1] as i32, fl[2] as i32];
    let u = [
        f[0] * f[0] * (3.0 - 2.0 * f[0]),
        f[1] * f[1] * (3.0 - 2.0 * f[1]),
        f[2] * f[2] * (3.0 - 2.0 * f[2]),
    ];
    let c = |dx: i32, dy: i32, dz: i32| clay_hashf_cpu([i[0] + dx, i[1] + dy, i[2] + dz]);
    let mix = |a: f32, b: f32, t: f32| a + (b - a) * t;
    let x00 = mix(c(0, 0, 0), c(1, 0, 0), u[0]);
    let x10 = mix(c(0, 1, 0), c(1, 1, 0), u[0]);
    let x01 = mix(c(0, 0, 1), c(1, 0, 1), u[0]);
    let x11 = mix(c(0, 1, 1), c(1, 1, 1), u[0]);
    let y0 = mix(x00, x10, u[1]);
    let y1 = mix(x01, x11, u[1]);
    mix(y0, y1, u[2])
}

fn dims_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 3, "dims <png> <w> <h>") {
        return c;
    }
    let path = Path::new(&args[0]);
    let (want_w, want_h) = match (parse_u32(&args[1], "w"), parse_u32(&args[2], "h")) {
        (Ok(w), Ok(h)) => (w, h),
        _ => {
            println!("DIMS FAIL bad dimensions");
            return 1;
        }
    };
    match decode_png(path) {
        Ok((w, h, _rgba)) => {
            let ok = w == want_w && h == want_h;
            println!(
                "DIMS {} path={} got={}x{} want={}x{}",
                if ok { "OK" } else { "FAIL" },
                path.display(), w, h, want_w, want_h
            );
            if ok { 0 } else { 1 }
        }
        Err(e) => {
            println!("DIMS FAIL {e}");
            1
        }
    }
}

fn pixel_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 6, "pixel <png> <x> <y> <r> <g> <b> [tol]") {
        return c;
    }
    let path = Path::new(&args[0]);
    let (x, y) = match (parse_u32(&args[1], "x"), parse_u32(&args[2], "y")) {
        (Ok(x), Ok(y)) => (x, y),
        (Err(e), _) | (_, Err(e)) => {
            println!("PIXEL FAIL {e}");
            return 1;
        }
    };
    let want: Vec<u32> = match args[3..6].iter().map(|s| s.parse::<u32>()).collect::<Result<Vec<_>, _>>() {
        Ok(v) => v,
        Err(e) => {
            println!("PIXEL FAIL rgb: {e}");
            return 1;
        }
    };
    let tol: i64 = args.get(6).and_then(|s| s.parse::<i64>().ok()).unwrap_or(4).max(0);
    let (w, h, rgba) = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            println!("PIXEL FAIL {e}");
            return 1;
        }
    };
    if x >= w || y >= h {
        println!("PIXEL FAIL {} ({x},{y}) outside {w}x{h}", path.display());
        return 1;
    }
    let got = px_at(w, &rgba, x, y);
    let ok = (0..3).all(|i| (got[i] as i64 - want[i] as i64).abs() <= tol);
    println!(
        "PIXEL {} xy=({},{}) got={},{},{} want={},{},{} tol={} {}",
        if ok { "OK" } else { "FAIL" },
        x, y, got[0], got[1], got[2], want[0], want[1], want[2], tol, path.display()
    );
    if ok { 0 } else { 1 }
}

fn toon_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 9, "toon <png> <base_r> <base_g> <base_b> <ambient> <intensity> <bands> <min_each> <max_mid>") {
        return c;
    }
    let path = Path::new(&args[0]);
    let vals: Vec<f32> = match args[1..8].iter().enumerate().map(|(i, s)| parse_f(s, &format!("arg{}", i + 1))).collect() {
        Ok(v) => v,
        Err(e) => {
            println!("TOON FAIL {e}");
            return 1;
        }
    };
    let base = [vals[0], vals[1], vals[2]];
    let (ambient, intensity, bands_f) = (vals[3], vals[4], vals[5]);
    let min_each = vals[6];
    let max_mid = parse_f(&args[8], "max_mid").unwrap_or(0.2);
    let bands = bands_f.round() as u32;
    if bands < 2 || bands > 8 || (bands as f32 - bands_f).abs() > 1e-6 {
        println!("TOON FAIL bands must be integer 2..=8, got {bands_f}");
        return 1;
    }
    let (w, h, rgba) = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            println!("TOON FAIL {e}");
            return 1;
        }
    };
    let mut levels: Vec<[u8; 3]> = Vec::new();
    for k in 0..=bands {
        let f = k as f32 / bands as f32;
        let kk = ambient + (1.0 - ambient) * f * intensity;
        levels.push([quant(base[0] * kk), quant(base[1] * kk), quant(base[2] * kk)]);
    }
    let corner = px_at(w, &rgba, 0, 0);
    let corners = [px_at(w, &rgba, w - 1, 0), px_at(w, &rgba, 0, h - 1), px_at(w, &rgba, w - 1, h - 1)];
    let corner_consistent = corners.iter().all(|c| max_diff(*c, corner) <= 1);
    let corner_not_level = levels.iter().all(|l| max_diff(*l, corner) > 4);
    let tol = 4i64;
    let mut counts = vec![0u64; levels.len()];
    let mut mid = 0u64;
    let mut total = 0u64;
    for y in 0..h {
        for x in 0..w {
            let p = px_at(w, &rgba, x, y);
            if max_diff(p, corner) <= 2 {
                continue;
            }
            total += 1;
            let mut best: Option<(i64, usize)> = None;
            for (k, l) in levels.iter().enumerate() {
                let d = max_diff(p, *l);
                if d <= tol && best.map(|b| d < b.0).unwrap_or(true) {
                    best = Some((d, k));
                }
            }
            match best {
                Some((_, k)) => counts[k] += 1,
                None => mid += 1,
            }
        }
    }
    let mid_ratio = if total > 0 { mid as f64 / total as f64 } else { 1.0 };
    let all_min = counts.iter().all(|&c| c as f64 >= min_each as f64);
    let ok = corner_consistent && corner_not_level && total > 0 && all_min && mid_ratio <= max_mid as f64;
    let count_s: Vec<String> = counts.iter().map(|c| c.to_string()).collect();
    println!(
        "TOON {} levels=[{}] total={} mid={} mid_ratio={:.4} corner={},{},{} corner_ok={} {}",
        if ok { "OK" } else { "FAIL" },
        count_s.join(","), total, mid, mid_ratio, corner[0], corner[1], corner[2],
        corner_consistent && corner_not_level, path.display()
    );
    if ok { 0 } else { 1 }
}

fn wrap_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 10, "wrap <png> <x> <y> <base_r> <base_g> <base_b> <ambient> <intensity> <ndl> <wrap> [tol=4]") {
        return c;
    }
    let path = Path::new(&args[0]);
    let (x, y) = match (parse_u32(&args[1], "x"), parse_u32(&args[2], "y")) {
        (Ok(x), Ok(y)) => (x, y),
        (Err(e), _) | (_, Err(e)) => {
            println!("WRAP FAIL {e}");
            return 1;
        }
    };
    let vals: Vec<f32> = match args[3..10].iter().enumerate().map(|(i, s)| parse_f(s, &format!("arg{}", i + 3))).collect() {
        Ok(v) => v,
        Err(e) => {
            println!("WRAP FAIL {e}");
            return 1;
        }
    };
    let base = [vals[0], vals[1], vals[2]];
    let (ambient, intensity, ndl, wrap) = (vals[3], vals[4], vals[5], vals[6]);
    let tol: i64 = args.get(10).and_then(|s| s.parse::<i64>().ok()).unwrap_or(4).max(0);
    let d = ((ndl + wrap) / (1.0 + wrap)).max(0.0);
    let k = ambient + (1.0 - ambient) * d * intensity;
    let want = [quant(base[0] * k), quant(base[1] * k), quant(base[2] * k)];
    let (w, h, rgba) = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            println!("WRAP FAIL {e}");
            return 1;
        }
    };
    if x >= w || y >= h {
        println!("WRAP FAIL ({x},{y}) outside {w}x{h}");
        return 1;
    }
    let got = px_at(w, &rgba, x, y);
    let ok = max_diff(got, want) <= tol;
    println!(
        "WRAP {} xy=({},{}) got={},{},{} want={},{},{} k={:.6} tol={} {}",
        if ok { "OK" } else { "FAIL" },
        x, y, got[0], got[1], got[2], want[0], want[1], want[2], k, tol, path.display()
    );
    if ok { 0 } else { 1 }
}

fn rim_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 7, "rim <off.png> <on.png> <cx> <cy> <r> <max_center_diff> <min_edge_bright>") {
        return c;
    }
    let off = Path::new(&args[0]);
    let on = Path::new(&args[1]);
    let (cx, cy, r, max_cd, min_eb) = match (
        parse_f(&args[2], "cx"), parse_f(&args[3], "cy"), parse_f(&args[4], "r"),
        parse_f(&args[5], "max_center_diff"), parse_f(&args[6], "min_edge_bright"),
    ) {
        (Ok(a), Ok(b), Ok(c), Ok(d), Ok(e)) => (a, b, c, d, e),
        _ => {
            println!("RIM FAIL bad numeric args");
            return 1;
        }
    };
    let (ow, oh, orgb) = match decode_png(off) {
        Ok(v) => v,
        Err(e) => {
            println!("RIM FAIL {e}");
            return 1;
        }
    };
    let (nw, nh, nrgb) = match decode_png(on) {
        Ok(v) => v,
        Err(e) => {
            println!("RIM FAIL {e}");
            return 1;
        }
    };
    if (ow, oh) != (nw, nh) {
        println!("RIM FAIL dims differ {}x{} vs {}x{}", ow, oh, nw, nh);
        return 1;
    }
    let mut center_max = 0i64;
    let mut center_bad = 0u64;
    let mut edge_bright = 0u64;
    let mut edge_max_gain = 0.0f32;
    for y in 0..oh {
        for x in 0..ow {
            let dx = x as f32 - cx;
            let dy = y as f32 - cy;
            let dist = (dx * dx + dy * dy).sqrt();
            let a = px_at(ow, &orgb, x, y);
            let b = px_at(nw, &nrgb, x, y);
            if dist <= r / 3.0 {
                let d = max_diff(a, b);
                if d > center_max {
                    center_max = d;
                }
                if d as f32 > max_cd {
                    center_bad += 1;
                }
            } else if dist >= 0.6 * r && dist <= 1.15 * r {
                let la = (a[0] as f32 + a[1] as f32 + a[2] as f32) / 3.0;
                let lb = (b[0] as f32 + b[1] as f32 + b[2] as f32) / 3.0;
                let gain = lb - la;
                if gain > edge_max_gain {
                    edge_max_gain = gain;
                }
                if gain >= min_eb && max_diff(a, b) > 0 {
                    edge_bright += 1;
                }
            }
        }
    }
    let ok = center_bad == 0 && edge_bright > 0;
    println!(
        "RIM {} center_max_diff={} center_bad={} edge_bright={} edge_max_gain={:.2} {} {}",
        if ok { "OK" } else { "FAIL" },
        center_max, center_bad, edge_bright, edge_max_gain, off.display(), on.display()
    );
    if ok { 0 } else { 1 }
}

fn grain_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(
        args, 17,
        "grain <png> <x0> <y0> <x1> <y1> <base_r> <base_g> <base_b> <ambient> <intensity> <grain> <scale> <cam_z> <fov_deg> <w> <h> <half_w>",
    ) {
        return c;
    }
    let path = Path::new(&args[0]);
    let u: Vec<u32> = match (parse_u32(&args[1], "x0"), parse_u32(&args[2], "y0"), parse_u32(&args[3], "x1"), parse_u32(&args[4], "y1")) {
        (Ok(a), Ok(b), Ok(c), Ok(d)) => vec![a, b, c, d],
        _ => {
            println!("GRAIN FAIL bad box args");
            return 1;
        }
    };
    let vals: Vec<f32> = match args[5..17].iter().enumerate().map(|(i, s)| parse_f(s, &format!("arg{}", i + 5))).collect() {
        Ok(v) => v,
        Err(e) => {
            println!("GRAIN FAIL {e}");
            return 1;
        }
    };
    let base = [vals[0], vals[1], vals[2]];
    let (ambient, intensity, grain, scale, cam_z, fov_deg) = (vals[3], vals[4], vals[5], vals[6], vals[7], vals[8]);
    let w_expect = vals[9].round() as u32;
    let h_expect = vals[10].round() as u32;
    let half_w = vals[11];
    let (w, h, rgba) = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            println!("GRAIN FAIL {e}");
            return 1;
        }
    };
    if w != w_expect || h != h_expect {
        println!("GRAIN FAIL dims {w}x{h} != expected {w_expect}x{h_expect}");
        return 1;
    }
    let (x0, y0, x1, y1) = (u[0], u[1], u[2], u[3]);
    if x0 >= x1 || y0 >= y1 || x1 > w || y1 > h {
        println!("GRAIN FAIL bad box {x0},{y0}..{x1},{y1} in {w}x{h}");
        return 1;
    }
    let tan_half = (fov_deg.to_radians() * 0.5).tan();
    let aspect = w as f32 / h as f32;
    let depth = cam_z - half_w;
    if depth <= 0.0 {
        println!("GRAIN FAIL cam_z <= half_w");
        return 1;
    }
    let k = ambient + (1.0 - ambient) * intensity;
    let mut max_diff_obs = 0i64;
    let mut bad = 0u64;
    let mut reds: Vec<f32> = Vec::new();
    let mut worst = String::new();
    for py in y0..y1 {
        for px in x0..x1 {
            let ndc_x = 2.0 * (px as f32 + 0.5) / w as f32 - 1.0;
            let ndc_y = 1.0 - 2.0 * (py as f32 + 0.5) / h as f32;
            let wx = depth * ndc_x * aspect * tan_half;
            let wy = depth * ndc_y * tan_half;
            let wp = [wx, wy, half_w];
            let n = clay_noise_cpu([wp[0] * scale, wp[1] * scale, wp[2] * scale]);
            let bb = [
                base[0] * (1.0 + (n - 0.5) * grain),
                base[1] * (1.0 + (n - 0.5) * grain),
                base[2] * (1.0 + (n - 0.5) * grain),
            ];
            let want = [quant(bb[0] * k), quant(bb[1] * k), quant(bb[2] * k)];
            let got = px_at(w, &rgba, px, py);
            reds.push(got[0] as f32);
            let d = max_diff(got, want);
            if d > max_diff_obs {
                max_diff_obs = d;
            }
            if d > 4 {
                bad += 1;
                if worst.is_empty() {
                    worst = format!("at ({px},{py}) got={},{},{} want={},{},{} noise={:.6}", got[0], got[1], got[2], want[0], want[1], want[2], n);
                }
            }
        }
    }
    let n_px = reds.len() as f32;
    let mean = reds.iter().sum::<f32>() / n_px;
    let var = reds.iter().map(|v| (v - mean) * (v - mean)).sum::<f32>() / n_px;
    let ok = bad == 0 && var > 25.0;
    println!(
        "GRAIN {} pixels={} max_diff={} bad={} red_mean={:.2} red_var={:.2} {} {}",
        if ok { "OK" } else { "FAIL" },
        reds.len(), max_diff_obs, bad, mean, var, worst, path.display()
    );
    if ok { 0 } else { 1 }
}

fn outline_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 7, "outline <off.png> <on.png> <r> <g> <b> <min_outline> <max_changed_outside_frontier>") {
        return c;
    }
    let off = Path::new(&args[0]);
    let on = Path::new(&args[1]);
    let target = match (parse_i64(&args[2], "r"), parse_i64(&args[3], "g"), parse_i64(&args[4], "b")) {
        (Ok(a), Ok(b), Ok(c)) => [a, b, c],
        _ => {
            println!("OUTLINE FAIL bad rgb args");
            return 1;
        }
    };
    let min_outline = parse_i64(&args[5], "min_outline").unwrap_or(0);
    let max_out = parse_i64(&args[6], "max_changed_outside_frontier").unwrap_or(0);
    let (ow, oh, orgb) = match decode_png(off) {
        Ok(v) => v,
        Err(e) => {
            println!("OUTLINE FAIL {e}");
            return 1;
        }
    };
    let (nw, nh, nrgb) = match decode_png(on) {
        Ok(v) => v,
        Err(e) => {
            println!("OUTLINE FAIL {e}");
            return 1;
        }
    };
    if (ow, oh) != (nw, nh) {
        println!("OUTLINE FAIL dims differ {}x{} vs {}x{}", ow, oh, nw, nh);
        return 1;
    }
    let bg = px_at(ow, &orgb, 0, 0);
    let is_bg = |x: u32, y: u32| -> bool { max_diff(px_at(ow, &orgb, x, y), bg) <= 2 };
    // frontier: any foreground/border transition pixel in off (4-neighbourhood)
    let mut frontier = vec![false; (ow * oh) as usize];
    for y in 0..oh {
        for x in 0..ow {
            let fg = !is_bg(x, y);
            let mut edge = false;
            if x > 0 && (!is_bg(x - 1, y) != fg) { edge = true; }
            if x + 1 < ow && (!is_bg(x + 1, y) != fg) { edge = true; }
            if y > 0 && (!is_bg(x, y - 1) != fg) { edge = true; }
            if y + 1 < oh && (!is_bg(x, y + 1) != fg) { edge = true; }
            frontier[(y * ow + x) as usize] = edge;
        }
    }
    let mut changed = 0u64;
    let mut bad_changed = 0u64;
    let mut outside = 0u64;
    let mut first_bad = String::new();
    for y in 0..oh {
        for x in 0..ow {
            let a = px_at(ow, &orgb, x, y);
            let b = px_at(nw, &nrgb, x, y);
            if a == b {
                continue;
            }
            changed += 1;
            let is_target = (0..3).all(|i| (b[i] as i64 - target[i]).abs() <= 1);
            if !is_target {
                bad_changed += 1;
                if first_bad.is_empty() {
                    first_bad = format!("changed non-outline at ({x},{y}) off={:?} on={:?}", a, b);
                }
                continue;
            }
            let mut near = false;
            let x0 = x.saturating_sub(2);
            let y0 = y.saturating_sub(2);
            let x1 = (x + 2).min(ow - 1);
            let y1 = (y + 2).min(oh - 1);
            for yy in y0..=y1 {
                for xx in x0..=x1 {
                    if frontier[(yy * ow + xx) as usize] {
                        near = true;
                    }
                }
            }
            if !near {
                outside += 1;
            }
        }
    }
    let cx = ow / 2;
    let cy = oh / 2;
    let center_same = px_at(ow, &orgb, cx, cy) == px_at(nw, &nrgb, cx, cy);
    let ok = changed as i64 >= min_outline && bad_changed == 0 && outside as i64 <= max_out && center_same;
    println!(
        "OUTLINE {} outline_px={} bad_changed={} outside_frontier={} center_same={} [{}] {} {}",
        if ok { "OK" } else { "FAIL" },
        changed, bad_changed, outside, center_same, first_bad, off.display(), on.display()
    );
    if ok { 0 } else { 1 }
}

fn box_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 4, "box <small.png> <large.png> <factor> <tol>") {
        return c;
    }
    let small = Path::new(&args[0]);
    let large = Path::new(&args[1]);
    let factor = match parse_u32(&args[2], "factor") {
        Ok(f) if f >= 1 => f,
        _ => {
            println!("BOX FAIL bad factor");
            return 1;
        }
    };
    let tol = parse_f(&args[3], "tol").unwrap_or(2.0);
    let (sw, sh, srgb) = match decode_png(small) {
        Ok(v) => v,
        Err(e) => {
            println!("BOX FAIL {e}");
            return 1;
        }
    };
    let (lw, lh, lrgb) = match decode_png(large) {
        Ok(v) => v,
        Err(e) => {
            println!("BOX FAIL {e}");
            return 1;
        }
    };
    if lw != sw * factor || lh != sh * factor {
        println!("BOX FAIL large {}x{} != small {}x{} * {factor}", lw, lh, sw, sh);
        return 1;
    }
    let mut max_d = 0.0f32;
    let mut bad = 0u64;
    let mut first = String::new();
    let denom = (factor * factor) as f32;
    for sy in 0..sh {
        for sx in 0..sw {
            let want = px_at(sw, &srgb, sx, sy);
            let mut sums = [0u64; 3];
            for dy in 0..factor {
                for dx in 0..factor {
                    let p = px_at(lw, &lrgb, sx * factor + dx, sy * factor + dy);
                    for c in 0..3 {
                        sums[c] += p[c] as u64;
                    }
                }
            }
            for c in 0..3 {
                let mean = sums[c] as f32 / denom;
                let d = (want[c] as f32 - mean).abs();
                if d > max_d {
                    max_d = d;
                }
                if d > tol {
                    bad += 1;
                    if first.is_empty() {
                        first = format!("at ({sx},{sy}) ch={c} small={} mean={:.3}", want[c], mean);
                    }
                }
            }
        }
    }
    let ok = bad == 0;
    println!(
        "BOX {} small={}x{} large={}x{} factor={} tol={} max_diff={:.3} bad={} {} {} {}",
        if ok { "OK" } else { "FAIL" },
        sw, sh, lw, lh, factor, tol, max_d, bad, first, small.display(), large.display()
    );
    if ok { 0 } else { 1 }
}

fn diff_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 3, "diff <a.png> <b.png> <min_diff_pixels>") {
        return c;
    }
    let ap = Path::new(&args[0]);
    let bp = Path::new(&args[1]);
    let min: u64 = args[2].parse().unwrap_or(0);
    let (aw, ah, argb) = match decode_png(ap) {
        Ok(v) => v,
        Err(e) => {
            println!("DIFF FAIL {e}");
            return 1;
        }
    };
    let (bw, bh, brgb) = match decode_png(bp) {
        Ok(v) => v,
        Err(e) => {
            println!("DIFF FAIL {e}");
            return 1;
        }
    };
    if (aw, ah) != (bw, bh) {
        println!("DIFF FAIL dims differ {}x{} vs {}x{}", aw, ah, bw, bh);
        return 1;
    }
    let mut diff = 0u64;
    for y in 0..ah {
        for x in 0..aw {
            if px_at(aw, &argb, x, y) != px_at(bw, &brgb, x, y) {
                diff += 1;
            }
        }
    }
    let ok = diff >= min;
    println!(
        "DIFF {} diff_pixels={} min={} {} {}",
        if ok { "OK" } else { "FAIL" }, diff, min, ap.display(), bp.display()
    );
    if ok { 0 } else { 1 }
}

fn same_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 2, "same <a.png> <b.png>") {
        return c;
    }
    let ap = Path::new(&args[0]);
    let bp = Path::new(&args[1]);
    let (aw, ah, argb) = match decode_png(ap) {
        Ok(v) => v,
        Err(e) => {
            println!("SAME FAIL {e}");
            return 1;
        }
    };
    let (bw, bh, brgb) = match decode_png(bp) {
        Ok(v) => v,
        Err(e) => {
            println!("SAME FAIL {e}");
            return 1;
        }
    };
    let mut diff = 0u64;
    if (aw, ah) == (bw, bh) {
        for y in 0..ah {
            for x in 0..aw {
                if px_at(aw, &argb, x, y) != px_at(bw, &brgb, x, y) {
                    diff += 1;
                }
            }
        }
    } else {
        diff = aw as u64 * ah as u64;
    }
    let ok = (aw, ah) == (bw, bh) && diff == 0;
    println!(
        "SAME {} pixels={} diff_pixels={} {} {}",
        if ok { "OK" } else { "FAIL" }, aw as u64 * ah as u64, diff, ap.display(), bp.display()
    );
    if ok { 0 } else { 1 }
}

fn outline_postfx_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 8, "outline_postfx <on.png> <off.png> <r> <g> <b> <min_outline> <cx> <cy>") {
        return c;
    }
    let on = Path::new(&args[0]);
    let off = Path::new(&args[1]);
    let target = match (parse_i64(&args[2], "r"), parse_i64(&args[3], "g"), parse_i64(&args[4], "b")) {
        (Ok(a), Ok(b), Ok(c)) => [a, b, c],
        _ => {
            println!("OUTLINE_POSTFX FAIL bad rgb args");
            return 1;
        }
    };
    let min_outline: u64 = args[5].parse().unwrap_or(0);
    let (cx, cy) = match (parse_u32(&args[6], "cx"), parse_u32(&args[7], "cy")) {
        (Ok(a), Ok(b)) => (a, b),
        _ => {
            println!("OUTLINE_POSTFX FAIL bad cx/cy");
            return 1;
        }
    };
    let (nw, nh, nrgb) = match decode_png(on) {
        Ok(v) => v,
        Err(e) => {
            println!("OUTLINE_POSTFX FAIL {e}");
            return 1;
        }
    };
    let (ow, oh, orgb) = match decode_png(off) {
        Ok(v) => v,
        Err(e) => {
            println!("OUTLINE_POSTFX FAIL {e}");
            return 1;
        }
    };
    if (nw, nh) != (ow, oh) || cx >= nw || cy >= nh {
        println!("OUTLINE_POSTFX FAIL dims/coord mismatch");
        return 1;
    }
    let mut count = 0u64;
    for y in 0..nh {
        for x in 0..nw {
            let p = px_at(nw, &nrgb, x, y);
            if (0..3).all(|i| (p[i] as i64 - target[i]).abs() <= 1) {
                count += 1;
            }
        }
    }
    let con = px_at(nw, &nrgb, cx, cy);
    let coff = px_at(ow, &orgb, cx, cy);
    let center_is_target = (0..3).all(|i| (con[i] as i64 - target[i]).abs() <= 1);
    let center_diff = max_diff(con, coff);
    let ok = count >= min_outline && !center_is_target && center_diff > 0;
    println!(
        "OUTLINE_POSTFX {} outline_px={} min={} center_on={},{},{} center_off={},{},{} center_diff={} {} {}",
        if ok { "OK" } else { "FAIL" },
        count, min_outline, con[0], con[1], con[2], coff[0], coff[1], coff[2], center_diff,
        on.display(), off.display()
    );
    if ok { 0 } else { 1 }
}

fn blended_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 2, "blended <png> <min>") {
        return c;
    }
    let p = Path::new(&args[0]);
    let min: u64 = args[1].parse().unwrap_or(0);
    let (w, h, rgba) = match decode_png(p) {
        Ok(v) => v,
        Err(e) => {
            println!("BLENDED FAIL {e}");
            return 1;
        }
    };
    let bg = px_at(w, &rgba, 0, 0);
    let mut bg_n = 0u64;
    let mut pure_n = 0u64;
    let mut blended_n = 0u64;
    for y in 0..h {
        for x in 0..w {
            let q = px_at(w, &rgba, x, y);
            if max_diff(q, bg) <= 2 {
                bg_n += 1;
                continue;
            }
            let pure = q.iter().all(|&v| v <= 3 || v >= 252);
            if pure {
                pure_n += 1;
            } else {
                blended_n += 1;
            }
        }
    }
    let ok = blended_n >= min && bg_n > 0 && pure_n > 0;
    println!(
        "BLENDED {} blended={} min={} bg={} pure={} {}",
        if ok { "OK" } else { "FAIL" }, blended_n, min, bg_n, pure_n, p.display()
    );
    if ok { 0 } else { 1 }
}

fn pixdiff_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 5, "pixdiff <a.png> <b.png> <x> <y> <min>") {
        return c;
    }
    let ap = Path::new(&args[0]);
    let bp = Path::new(&args[1]);
    let (x, y) = match (parse_u32(&args[2], "x"), parse_u32(&args[3], "y")) {
        (Ok(a), Ok(b)) => (a, b),
        _ => {
            println!("PIXDIFF FAIL bad xy");
            return 1;
        }
    };
    let min = parse_f(&args[4], "min").unwrap_or(1.0);
    let (aw, ah, argb) = match decode_png(ap) {
        Ok(v) => v,
        Err(e) => {
            println!("PIXDIFF FAIL {e}");
            return 1;
        }
    };
    let (bw, bh, brgb) = match decode_png(bp) {
        Ok(v) => v,
        Err(e) => {
            println!("PIXDIFF FAIL {e}");
            return 1;
        }
    };
    if (aw, ah) != (bw, bh) || x >= aw || y >= ah {
        println!("PIXDIFF FAIL dims/coord mismatch");
        return 1;
    }
    let a = px_at(aw, &argb, x, y);
    let b = px_at(bw, &brgb, x, y);
    let d = max_diff(a, b) as f32;
    let ok = d >= min;
    println!(
        "PIXDIFF {} xy=({},{}) a={},{},{} b={},{},{} diff={} min={} {} {}",
        if ok { "OK" } else { "FAIL" }, x, y, a[0], a[1], a[2], b[0], b[1], b[2], d, min,
        ap.display(), bp.display()
    );
    if ok { 0 } else { 1 }
}

fn brighter_cmd(args: &[String]) -> i32 {
    if let Err(c) = need(args, 5, "brighter <on.png> <off.png> <x> <y> <min>") {
        return c;
    }
    let on = Path::new(&args[0]);
    let off = Path::new(&args[1]);
    let (x, y) = match (parse_u32(&args[2], "x"), parse_u32(&args[3], "y")) {
        (Ok(a), Ok(b)) => (a, b),
        _ => {
            println!("BRIGHTER FAIL bad xy");
            return 1;
        }
    };
    let min = parse_f(&args[4], "min").unwrap_or(1.0);
    let (nw, nh, nrgb) = match decode_png(on) {
        Ok(v) => v,
        Err(e) => {
            println!("BRIGHTER FAIL {e}");
            return 1;
        }
    };
    let (ow, oh, orgb) = match decode_png(off) {
        Ok(v) => v,
        Err(e) => {
            println!("BRIGHTER FAIL {e}");
            return 1;
        }
    };
    if (nw, nh) != (ow, oh) || x >= nw || y >= nh {
        println!("BRIGHTER FAIL dims/coord mismatch");
        return 1;
    }
    let a = px_at(nw, &nrgb, x, y);
    let b = px_at(ow, &orgb, x, y);
    let la = (a[0] as f32 + a[1] as f32 + a[2] as f32) / 3.0;
    let lb = (b[0] as f32 + b[1] as f32 + b[2] as f32) / 3.0;
    let gain = la - lb;
    let ok = gain >= min;
    println!(
        "BRIGHTER {} xy=({},{}) on={},{},{} off={},{},{} gain={:.2} min={} {} {}",
        if ok { "OK" } else { "FAIL" }, x, y, a[0], a[1], a[2], b[0], b[1], b[2], gain, min,
        on.display(), off.display()
    );
    if ok { 0 } else { 1 }
}

fn main() {
    let args_all: Vec<String> = std::env::args().skip(1).collect();
    if args_all.is_empty() {
        eprintln!("usage: stage11_check <pixel|dims|toon|wrap|rim|grain|outline|box|diff|same|outline_postfx|blended|pixdiff|brighter> ...");
        std::process::exit(64);
    }
    let cmd = args_all[0].as_str();
    let args = &args_all[1..];
    let code = match cmd {
        "pixel" => pixel_cmd(args),
        "dims" => dims_cmd(args),
        "toon" => toon_cmd(args),
        "wrap" => wrap_cmd(args),
        "rim" => rim_cmd(args),
        "grain" => grain_cmd(args),
        "outline" => outline_cmd(args),
        "box" => box_cmd(args),
        "diff" => diff_cmd(args),
        "same" => same_cmd(args),
        "outline_postfx" => outline_postfx_cmd(args),
        "blended" => blended_cmd(args),
        "pixdiff" => pixdiff_cmd(args),
        "brighter" => brighter_cmd(args),
        other => {
            eprintln!("unknown command: {other}");
            64
        }
    };
    std::process::exit(code);
}
