import os
import shutil
import zipfile

source_dir = os.path.abspath(os.path.dirname(__file__) + "/..")
dest_dir = os.path.join(source_dir, "GITHUB_UPLOAD")
zip_path = os.path.join(source_dir, "TriptoAsia_GitHub_Upload.zip")

exclude_dirs = {
    ".git", "__pycache__", ".pytest_cache", "venv", ".venv", "env",
    "node_modules", "GITHUB_UPLOAD", "GITHUB_UPLOAD_STAGING",
    ".system_generated", ".user_uploaded", "browser_evidence", ".gemini",
    "$RECYCLE.BIN", ".idea", ".vscode"
}
exclude_exts = {".db", ".sqlite", ".sqlite3", ".pyc", ".pyo", ".log", ".zip", ".tmp", ".bak"}
exclude_files = {".env", "secrets.toml"}

if os.path.exists(dest_dir):
    shutil.rmtree(dest_dir)
os.makedirs(dest_dir, exist_ok=True)

copied = 0
for root, dirs, files in os.walk(source_dir):
    dirs[:] = [d for d in dirs if d not in exclude_dirs]
    rel_path = os.path.relpath(root, source_dir)
    if rel_path == ".":
        target_root = dest_dir
    else:
        target_root = os.path.join(dest_dir, rel_path)
    os.makedirs(target_root, exist_ok=True)
    
    for f in files:
        if f in exclude_files:
            continue
        ext = os.path.splitext(f)[1].lower()
        if ext in exclude_exts and f != "triptoasia.db":
            continue
        src_file = os.path.join(root, f)
        dst_file = os.path.join(target_root, f)
        shutil.copy2(src_file, dst_file)
        copied += 1

sec_dir = os.path.join(dest_dir, ".streamlit")
os.makedirs(sec_dir, exist_ok=True)
sec_tmpl = os.path.join(sec_dir, "secrets.toml.example")
with open(sec_tmpl, "w", encoding="utf-8") as sf:
    sf.write("[github]\ntoken = \"ghp_your_github_personal_access_token_here\"\nrepository = \"salestriptoasia-creator/Triptoasia\"\nbranch = \"main\"\n")

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(dest_dir):
        for f in files:
            full_p = os.path.join(root, f)
            arc_p = os.path.relpath(full_p, dest_dir)
            zf.write(full_p, arc_p)

print(f"Done: {copied} files prepared in GITHUB_UPLOAD; ZIP: {os.path.getsize(zip_path)} bytes")
