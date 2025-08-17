import os, subprocess, tempfile, shutil, json
from pathlib import Path

DISALLOWED_PATTERNS = [
    ("md5", "MD5 hash used"),
    ("sha1", "SHA-1 hash used"),
    ("RC4", "RC4 cipher used"),
    ("DES", "DES cipher used"),
    ("TripleDES", "3DES cipher used"),
]

def clone_repo(repo_url: str, token: str | None = None, branch: str | None = None) -> dict:
    tmp = tempfile.mkdtemp(prefix="scan-")
    env = os.environ.copy()
    url = repo_url
    if token and repo_url.startswith("https://"):
        url = repo_url.replace("https://", f"https://{token}@")
    try:
        cmd = ["git", "clone", "--depth", "1"]
        if branch:
            cmd += ["-b", branch]
        cmd += [url, tmp]
        subprocess.check_call(cmd, env=env)
        return {"status": "success", "path": tmp}
    except subprocess.CalledProcessError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return {"status": "error", "error_message": str(e)}

def detect_languages(path: str) -> list[str]:
    exts = set(Path(p).suffix for p in Path(path).rglob("*") if Path(p).is_file())
    langs = []
    if any(e in exts for e in [".py"]): langs.append("python")
    if any(e in exts for e in [".go"]): langs.append("go")
    if any(e in exts for e in [".js",".ts",".tsx"]): langs.append("javascript")
    if any(e in exts for e in [".rs"]): langs.append("rust")
    if any(e in exts for e in [".java"]): langs.append("java")
    if any(e in exts for e in [".c",".h",".cpp",".hpp"]): langs.append("c/cpp")
    return langs

def run_semgrep(path: str) -> dict:
    try:
        out = subprocess.check_output(["semgrep", "--config", "auto", "--json", path], text=True)
        return {"status": "success", "json": json.loads(out)}
    except Exception as e:
        return {"status": "error", "error_message": str(e)}

def run_bandit(path: str) -> dict:
    try:
        out = subprocess.check_output(["bandit", "-r", path, "-f", "json"], text=True)
        return {"status": "success", "json": json.loads(out)}
    except Exception as e:
        return {"status": "error", "error_message": str(e)}

def fips_signal_scan(path: str) -> dict:
    matches = []
    for file in Path(path).rglob("*"):
        if file.is_file() and file.suffix.lower() in {".py",".go",".rs",".js",".ts",".java",".c",".cpp",".h",".hpp"}:
            try:
                text = file.read_text(errors="ignore")
            except Exception:
                continue
            low = text.lower()
            for needle, desc in DISALLOWED_PATTERNS:
                if needle.lower() in low:
                    matches.append({"file": str(file), "pattern": needle.lower(), "desc": desc})
    return {"status": "success", "matches": matches}
