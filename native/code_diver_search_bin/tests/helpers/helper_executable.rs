use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::OnceLock;

pub fn executable() -> &'static PathBuf {
    static HELPER: OnceLock<PathBuf> = OnceLock::new();
    HELPER.get_or_init(|| {
        let current = std::env::current_exe().unwrap();
        let target_dir = std::env::var_os("CARGO_TARGET_DIR")
            .map(PathBuf::from)
            .or_else(|| {
                current
                    .ancestors()
                    .find(|p| p.file_name().is_some_and(|n| n == "target"))
                    .map(Path::to_path_buf)
            })
            .unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target"));
        let profile = if cfg!(debug_assertions) {
            "dev"
        } else {
            "release"
        };
        let output = Command::new(env!("CARGO"))
            .args([
                "build",
                "--locked",
                "--test",
                "runtime-test-helper",
                "--message-format=json",
                "--manifest-path",
            ])
            .arg(PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("Cargo.toml"))
            .arg("--target-dir")
            .arg(&target_dir)
            .arg("--profile")
            .arg(profile)
            .output()
            .expect("cannot build test-only runtime helper with Cargo");
        assert!(
            output.status.success(),
            "runtime helper build failed: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        String::from_utf8(output.stdout)
            .unwrap()
            .lines()
            .filter_map(|line| {
                let message: serde_json::Value = serde_json::from_str(line).ok()?;
                (message["reason"] == "compiler-artifact"
                    && message["target"]["name"] == "runtime-test-helper")
                    .then(|| message["executable"].as_str().map(PathBuf::from))
                    .flatten()
            })
            .next()
            .expect("Cargo did not report the runtime helper executable")
    })
}
