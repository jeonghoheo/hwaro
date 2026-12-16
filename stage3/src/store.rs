// Stage 2 state: sessions are data-only snapshots (design §4 — no live VM tokens),
// jobs are journaled so a kill -9 restart can recover both.
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

/// Total GPU texture budget for live (queued + running) jobs. Design §5 "8GB: 동시 렌더 1·텍스처 상한".
pub const TEXTURE_CAP_BYTES: u64 = 128 * 1024 * 1024;

pub fn now_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

fn d_w() -> u32 {
    640
}
fn d_h() -> u32 {
    480
}
fn d_f() -> u32 {
    120
}
fn d_fps() -> u32 {
    24
}
fn d_sheet_tiles() -> u32 {
    12
}
fn d_sheet_tile_width() -> u32 {
    160
}

fn is_false(b: &bool) -> bool {
    !*b
}

/// S10-A opt-in contact sheet settings. Defaults apply when a field is omitted.
#[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Eq)]
pub struct ContactSheetCfg {
    #[serde(default = "d_sheet_tiles")]
    pub tiles: u32,
    #[serde(default = "d_sheet_tile_width")]
    pub tile_width: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub cols: Option<u32>,
}

impl Default for ContactSheetCfg {
    fn default() -> Self {
        ContactSheetCfg { tiles: d_sheet_tiles(), tile_width: d_sheet_tile_width(), cols: None }
    }
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct Params {
    #[serde(default = "d_w")]
    pub width: u32,
    #[serde(default = "d_h")]
    pub height: u32,
    #[serde(default = "d_f")]
    pub frames: u32,
    #[serde(default = "d_fps")]
    pub fps: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub contact_sheet: Option<ContactSheetCfg>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub script_timeout_ms: Option<u64>,
}

impl Default for Params {
    fn default() -> Self {
        Params { width: d_w(), height: d_h(), frames: d_f(), fps: d_fps(), contact_sheet: None, script_timeout_ms: None }
    }
}

impl Params {
    /// color texture (RGBA8) + 256-byte-aligned readback buffer for one canvas
    pub fn texture_bytes(&self) -> u64 {
        let w = self.width as u64;
        let h = self.height as u64;
        let padded = ((w * 4 + 255) & !255) * h;
        w * h * 4 + padded
    }

    pub fn validate(&self) -> Result<(), String> {
        if self.width < 1 || self.height < 1 {
            return Err("width/height must be >= 1".to_string());
        }
        if self.width > 4096 || self.height > 4096 {
            return Err("width/height must be <= 4096".to_string());
        }
        if self.frames < 1 || self.frames > 3600 {
            return Err("frames must be within 1..=3600".to_string());
        }
        if self.fps < 1 || self.fps > 120 {
            return Err("fps must be within 1..=120".to_string());
        }
        if let Some(cfg) = &self.contact_sheet {
            crate::sheet::validate_cfg(cfg, self.frames, self.width, self.height)?;
        }
        if let Some(ms) = self.script_timeout_ms {
            if !(1..=600000).contains(&ms) {
                return Err("script_timeout_ms must be within 1..=600000".to_string());
            }
        }
        Ok(())
    }
}

#[derive(Serialize, Deserialize, Clone, Debug, Default)]
pub struct ParamsOverride {
    #[serde(default)]
    pub width: Option<u32>,
    #[serde(default)]
    pub height: Option<u32>,
    #[serde(default)]
    pub frames: Option<u32>,
    #[serde(default)]
    pub fps: Option<u32>,
    #[serde(default)]
    pub contact_sheet: Option<ContactSheetCfg>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub script_timeout_ms: Option<u64>,
}

impl ParamsOverride {
    pub fn merged(&self, base: &Params) -> Params {
        let mut p = base.clone();
        if let Some(v) = self.width {
            p.width = v;
        }
        if let Some(v) = self.height {
            p.height = v;
        }
        if let Some(v) = self.frames {
            p.frames = v;
        }
        if let Some(v) = self.fps {
            p.fps = v;
        }
        if let Some(v) = &self.contact_sheet {
            p.contact_sheet = Some(v.clone());
        }
        if let Some(v) = self.script_timeout_ms {
            p.script_timeout_ms = Some(v);
        }
        p
    }
}

/// A session snapshot is code + data + seed only (design §4: no live tokens may be saved).
#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct Session {
    pub id: String,
    pub script: String,
    pub seed: u64,
    pub params: Params,
    #[serde(default, skip_serializing_if = "is_false")]
    pub typescript: bool,
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct Job {
    pub id: String,
    pub session_id: String,
    pub params: Params,
    pub status: String, // queued | running | done | failed
    pub frames_done: u32,
    pub texture_bytes: u64,
    pub created_ms: u64,
    pub started_ms: Option<u64>,
    pub finished_ms: Option<u64>,
    pub elapsed_ms: Option<u64>,
    pub mp4: Option<String>,
    pub mp4_bytes: Option<u64>,
    pub result_json: Option<String>,
    pub error: Option<String>,
    pub recovered: bool,
    /// Set by the `cancel` op while the job is running: the render loop checks it between frames.
    #[serde(default)]
    pub cancel_requested: bool,
    /// S10-A: path of the generated contact_sheet.png, when the job requested one.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub contact_sheet: Option<String>,
}

#[derive(Serialize, Deserialize, Default)]
struct JobsFile {
    jobs: BTreeMap<String, Job>,
}

pub struct Store {
    pub root: PathBuf,
    pub sessions: BTreeMap<String, Session>,
    pub jobs: BTreeMap<String, Job>,
    next_session: u64,
    next_job: u64,
}

fn max_suffix<'a>(ids: impl Iterator<Item = &'a str>, prefix: char) -> u64 {
    let mut max = 0u64;
    for id in ids {
        let rest = id.strip_prefix(prefix).unwrap_or("");
        if let Ok(n) = rest.parse::<u64>() {
            max = max.max(n);
        }
    }
    max
}

fn write_atomic(path: &Path, bytes: &[u8]) -> Result<(), String> {
    let tmp = path.with_extension("tmp");
    std::fs::write(&tmp, bytes).map_err(|e| format!("write {}: {e}", tmp.display()))?;
    std::fs::rename(&tmp, path).map_err(|e| format!("rename {}: {e}", path.display()))
}

impl Store {
    pub fn open(root: &Path) -> Result<Store, String> {
        for d in ["run", "sessions", "state", "artifacts"] {
            std::fs::create_dir_all(root.join(d)).map_err(|e| format!("create {d}: {e}"))?;
        }

        let mut sessions: BTreeMap<String, Session> = BTreeMap::new();
        if let Ok(rd) = std::fs::read_dir(root.join("sessions")) {
            for entry in rd.flatten() {
                let p = entry.path();
                if p.extension().and_then(|e| e.to_str()) != Some("json") {
                    continue;
                }
                let text = std::fs::read_to_string(&p).map_err(|e| format!("read {}: {e}", p.display()))?;
                if let Ok(s) = serde_json::from_str::<Session>(&text) {
                    sessions.insert(s.id.clone(), s);
                }
            }
        }

        let mut jobs: BTreeMap<String, Job> = BTreeMap::new();
        let jpath = root.join("state/jobs.json");
        if let Ok(text) = std::fs::read_to_string(&jpath) {
            if let Ok(file) = serde_json::from_str::<JobsFile>(&text) {
                jobs = file.jobs;
            }
        }

        let next_session = max_suffix(sessions.keys().map(|s| s.as_str()), 's') + 1;
        let next_job = max_suffix(jobs.keys().map(|s| s.as_str()), 'j') + 1;
        Ok(Store { root: root.to_path_buf(), sessions, jobs, next_session, next_job })
    }

    pub fn session_path(&self, id: &str) -> PathBuf {
        self.root.join("sessions").join(format!("{id}.json"))
    }

    pub fn alloc_session_id(&mut self) -> String {
        let id = format!("s{}", self.next_session);
        self.next_session += 1;
        id
    }

    pub fn alloc_job_id(&mut self) -> String {
        let id = format!("j{}", self.next_job);
        self.next_job += 1;
        id
    }

    pub fn save_session(&self, s: &Session) -> Result<(), String> {
        let text = serde_json::to_string_pretty(s).map_err(|e| e.to_string())?;
        write_atomic(&self.session_path(&s.id), text.as_bytes())
    }

    pub fn insert_job(&mut self, job: Job) -> Result<(), String> {
        self.jobs.insert(job.id.clone(), job);
        self.save_jobs()
    }

    pub fn save_jobs(&self) -> Result<(), String> {
        let file = JobsFile { jobs: self.jobs.clone() };
        let text = serde_json::to_string_pretty(&file).map_err(|e| e.to_string())?;
        write_atomic(&self.root.join("state/jobs.json"), text.as_bytes())
    }

    pub fn live_texture_bytes(&self) -> u64 {
        self.jobs
            .values()
            .filter(|j| j.status == "queued" || j.status == "running")
            .map(|j| j.texture_bytes)
            .sum()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn old_session_json_defaults_typescript_false_and_script_timeout_none() {
        let text = r#"{"id":"s1","script":"console.log(1)","seed":7,"params":{"width":320,"height":240,"frames":2,"fps":24}}"#;
        let s: Session = serde_json::from_str(text).unwrap();
        assert!(!s.typescript);
        assert_eq!(s.params.script_timeout_ms, None);
        let out = serde_json::to_string(&s).unwrap();
        assert!(!out.contains("typescript"), "default false must be skipped: {out}");
        assert!(!out.contains("script_timeout_ms"), "None must be skipped: {out}");
    }

    #[test]
    fn session_typescript_and_script_timeout_round_trip() {
        let s = Session {
            id: "s2".into(),
            script: "let x: number = 1".into(),
            seed: 3,
            params: Params { script_timeout_ms: Some(150), ..Params::default() },
            typescript: true,
        };
        let text = serde_json::to_string(&s).unwrap();
        assert!(text.contains("\"typescript\":true"), "missing typescript in {text}");
        assert!(text.contains("\"script_timeout_ms\":150"), "missing timeout in {text}");
        let back: Session = serde_json::from_str(&text).unwrap();
        assert!(back.typescript);
        assert_eq!(back.params.script_timeout_ms, Some(150));
    }

    #[test]
    fn script_timeout_validation_and_merge() {
        let mut p = Params::default();
        p.script_timeout_ms = Some(0);
        assert!(p.validate().is_err());
        p.script_timeout_ms = Some(600001);
        assert!(p.validate().is_err());
        p.script_timeout_ms = Some(1);
        assert!(p.validate().is_ok());
        p.script_timeout_ms = Some(600000);
        assert!(p.validate().is_ok());
        p.script_timeout_ms = None;
        assert!(p.validate().is_ok());
        let base = Params { script_timeout_ms: Some(500), ..Params::default() };
        let ov: ParamsOverride = serde_json::from_str(r#"{"script_timeout_ms":150}"#).unwrap();
        let m = ov.merged(&base);
        assert_eq!(m.script_timeout_ms, Some(150));
        let empty: ParamsOverride = serde_json::from_str("{}").unwrap();
        assert_eq!(empty.merged(&base).script_timeout_ms, Some(500));
    }
}
