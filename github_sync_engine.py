"""
TRIPTOASIA DMC - PROJECT EXPORT & GITHUB SYNC ENGINE
File: github_sync_engine.py
Provides:
  1. Project file scanner & sensitive file filtering
  2. In-memory project ZIP generator with file tree preview
  3. Git blob SHA-1 calculation
  4. GitHub REST & Git Data API integration (blobs, trees, commits, refs)
  5. Multi-file atomic commits & conflict detection
"""

import os
import io
import zipfile
import hashlib
import json
import base64
import urllib.request
import urllib.error
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))

# Directories to exclude from export and sync
EXCLUDE_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    "venv",
    "env",
    ".venv",
    ".system_generated",
    ".user_uploaded",
    "browser_evidence",
    ".gemini",
    "node_modules",
    "$RECYCLE.BIN",
    ".idea",
    ".vscode"
}

# File extensions to exclude
EXCLUDE_EXTS = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".zip",
    ".tar",
    ".gz",
    ".log",
    ".tmp",
    ".bak",
    ".swp"
}

# Specific sensitive or local files to strictly exclude
EXCLUDE_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "secrets.toml",  # Actual secrets file is excluded
    "triptoasia.db",
    "Thumbs.db",
    "Desktop.ini",
    ".DS_Store"
}

def calculate_git_sha(content_bytes: bytes) -> str:
    """Calculates the exact Git SHA-1 object hash (blob <length>\0<content>)."""
    header = f"blob {len(content_bytes)}\0".encode("utf-8")
    return hashlib.sha1(header + content_bytes).hexdigest()

def get_project_files(root_dir=None):
    """
    Scans the project directory and returns a sorted list of eligible file dictionaries:
    [{'rel_path': 'app.py', 'abs_path': '...', 'size': 1234, 'git_sha': '...'}, ...]
    """
    if root_dir is None:
        root_dir = PROJECT_ROOT
        
    eligible_files = []
    
    for dirpath, dirnames, filenames in os.walk(root_dir):
        # Exclude directories
        dirnames[:] = [
            d for d in dirnames 
            if d not in EXCLUDE_DIRS and not (d.startswith(".") and d != ".streamlit")
        ]
        
        for f in filenames:
            ext = os.path.splitext(f)[1].lower()
            if ext in EXCLUDE_EXTS:
                continue
            if f in EXCLUDE_FILES:
                continue
                
            full_path = os.path.join(dirpath, f)
            rel_path = os.path.relpath(full_path, root_dir).replace("\\", "/")
            
            # Additional safety: never export actual secrets.toml
            if rel_path.endswith("secrets.toml") and not rel_path.endswith("secrets.toml.example"):
                continue
                
            try:
                size = os.path.getsize(full_path)
                with open(full_path, "rb") as fp:
                    content = fp.read()
                git_sha = calculate_git_sha(content)
                
                eligible_files.append({
                    "rel_path": rel_path,
                    "abs_path": full_path,
                    "size": size,
                    "git_sha": git_sha,
                    "is_binary": is_binary_file(full_path, content)
                })
            except Exception:
                continue
                
    eligible_files.sort(key=lambda x: x["rel_path"])
    return eligible_files

def is_binary_file(filepath: str, sample_bytes: bytes = None) -> bool:
    """Determines whether a file should be treated as binary."""
    ext = os.path.splitext(filepath)[1].lower()
    binary_exts = {".png", ".jpg", ".jpeg", ".ico", ".gif", ".webp", ".pdf", ".woff", ".woff2", ".ttf", ".eot"}
    if ext in binary_exts:
        return True
    if sample_bytes and b"\0" in sample_bytes[:1024]:
        return True
    return False

def generate_project_zip(export_prefix="TriptoAsia_DMC"):
    """
    Generates an in-memory ZIP archive of the complete project files,
    excluding all sensitive data, databases, and cache.
    Returns: (zip_bytes, file_count, total_uncompressed_size)
    """
    files = get_project_files()
    buf = io.BytesIO()
    total_size = 0
    
    # Ensure secrets.toml.example is present in the archive
    has_secrets_example = False
    
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f_info in files:
            rel = f_info["rel_path"]
            abs_p = f_info["abs_path"]
            if rel == ".streamlit/secrets.toml.example":
                has_secrets_example = True
            try:
                zf.write(abs_p, arcname=f"{export_prefix}/{rel}")
                total_size += f_info["size"]
            except Exception:
                pass
                
        # If secrets.toml.example does not exist on disk, inject a template
        if not has_secrets_example:
            example_content = get_secrets_example_template()
            zf.writestr(f"{export_prefix}/.streamlit/secrets.toml.example", example_content)
            total_size += len(example_content)
            
    buf.seek(0)
    return buf.getvalue(), len(files) + (0 if has_secrets_example else 1), total_size

def get_secrets_example_template():
    """Returns safe template text for secrets.toml.example."""
    return """# TRIPTOASIA DMC - STREAMLIT SECRETS CONFIGURATION TEMPLATE
# Copy this file to .streamlit/secrets.toml and fill in your values.
# IMPORTANT: Never commit actual secrets.toml to GitHub!

[github]
token = "ghp_your_github_personal_access_token_here"
repository = "salestriptoasia-creator/Triptoasia"
branch = "main"

[security]
admin_passcode = "your_secure_passcode"
"""

# =========================================================================
# GITHUB API CLIENT
# =========================================================================

class GitHubClient:
    """
    High-performance GitHub REST & Git Data API client.
    Supports:
      - Connection testing & permissions verification
      - Empty & initialized repository handling
      - Recursive tree fetching & local-to-remote comparison
      - Atomic multi-file commits using Git Data API (Blobs -> Tree -> Commit -> Ref)
    """
    def __init__(self, owner="salestriptoasia-creator", repo="Triptoasia", branch="main", token=None):
        self.owner = owner.strip()
        self.repo = repo.strip()
        self.branch = branch.strip() or "main"
        self.token = token.strip() if token else None
        self.base_url = f"https://api.github.com/repos/{self.owner}/{self.repo}"

    def _request(self, endpoint, method="GET", data=None):
        """Helper to execute GitHub API requests."""
        if endpoint.startswith("http"):
            url = endpoint
        else:
            url = f"{self.base_url}/{endpoint.lstrip('/')}"
            
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "TriptoAsia-DMC-Sync",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp_data = resp.read().decode("utf-8")
                return {
                    "status_code": resp.status,
                    "headers": dict(resp.headers),
                    "data": json.loads(resp_data) if resp_data else {}
                }
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8")
                parsed_err = json.loads(err_body)
                msg = parsed_err.get("message", err_body)
            except Exception:
                msg = err_body or str(e)
            return {
                "status_code": e.code,
                "headers": dict(e.headers),
                "error": True,
                "message": msg
            }
        except Exception as e:
            return {
                "status_code": 0,
                "error": True,
                "message": str(e)
            }

    def test_connection(self):
        """
        Tests GitHub connectivity, repository existence, authentication status,
        and branch readiness.
        """
        # 1. Check repository details
        repo_resp = self._request("")
        if repo_resp.get("error"):
            code = repo_resp.get("status_code", 0)
            if code == 401:
                return {
                    "connected": False,
                    "auth": False,
                    "message": "Authentication failed: Invalid or expired GitHub Personal Access Token."
                }
            elif code == 404:
                return {
                    "connected": False,
                    "auth": bool(self.token),
                    "message": f"Repository '{self.owner}/{self.repo}' not found. Check repository name and permissions."
                }
            return {
                "connected": False,
                "auth": bool(self.token),
                "message": f"GitHub API error: {repo_resp.get('message')}"
            }

        repo_data = repo_resp.get("data", {})
        permissions = repo_data.get("permissions", {})
        has_push = permissions.get("push", False) or permissions.get("admin", False)
        
        # 2. Check branch & commit existence
        branch_resp = self._request(f"branches/{self.branch}")
        is_empty_repo = False
        latest_commit_sha = None
        
        if branch_resp.get("error"):
            if branch_resp.get("status_code") == 404:
                is_empty_repo = True
        else:
            latest_commit_sha = branch_resp.get("data", {}).get("commit", {}).get("sha")

        # Check rate limits
        rate_limit_remaining = repo_resp.get("headers", {}).get("x-ratelimit-remaining", "N/A")

        return {
            "connected": True,
            "auth": bool(self.token),
            "repo_full_name": repo_data.get("full_name"),
            "private": repo_data.get("private", False),
            "default_branch": repo_data.get("default_branch", self.branch),
            "has_push_access": has_push,
            "is_empty": is_empty_repo,
            "latest_commit_sha": latest_commit_sha,
            "rate_limit_remaining": rate_limit_remaining,
            "html_url": repo_data.get("html_url", f"https://github.com/{self.owner}/{self.repo}"),
            "message": "Connected successfully! Ready for synchronisation."
        }

    def get_remote_tree(self):
        """
        Retrieves the recursive Git tree for the target branch.
        Returns a dict mapping { 'path': {'sha': '...', 'size': 123, 'type': 'blob'} }.
        If repo is empty or branch does not exist, returns an empty dict.
        """
        # Get branch ref
        ref_resp = self._request(f"git/ref/heads/{self.branch}")
        if ref_resp.get("error"):
            # Check if default branch ref exists
            return {"empty": True, "tree": {}, "latest_commit_sha": None, "tree_sha": None}
            
        commit_sha = ref_resp.get("data", {}).get("object", {}).get("sha")
        if not commit_sha:
            return {"empty": True, "tree": {}, "latest_commit_sha": None, "tree_sha": None}
            
        commit_resp = self._request(f"git/commits/{commit_sha}")
        if commit_resp.get("error"):
            return {"empty": False, "tree": {}, "latest_commit_sha": commit_sha, "tree_sha": None}
            
        tree_sha = commit_resp.get("data", {}).get("tree", {}).get("sha")
        tree_resp = self._request(f"git/trees/{tree_sha}?recursive=1")
        if tree_resp.get("error"):
            return {"empty": False, "tree": {}, "latest_commit_sha": commit_sha, "tree_sha": tree_sha}
            
        tree_items = tree_resp.get("data", {}).get("tree", [])
        remote_map = {}
        for item in tree_items:
            if item.get("type") == "blob":
                remote_map[item["path"]] = {
                    "sha": item.get("sha"),
                    "size": item.get("size", 0),
                    "mode": item.get("mode", "100644")
                }
                
        return {
            "empty": False,
            "tree": remote_map,
            "latest_commit_sha": commit_sha,
            "tree_sha": tree_sha
        }

    def compare_files(self, local_files=None):
        """
        Compares local eligible files against the remote repository tree.
        Categorises files into:
          - 'new': file exists locally but not on remote
          - 'modified': file exists in both, but git SHAs differ
          - 'unchanged': file exists in both with identical git SHA
          - 'deleted_local': file exists on remote but not locally
        """
        if local_files is None:
            local_files = get_project_files()
            
        remote_info = self.get_remote_tree()
        remote_tree = remote_info.get("tree", {})
        is_empty = remote_info.get("empty", False)
        
        local_map = {f["rel_path"]: f for f in local_files}
        
        new_files = []
        modified_files = []
        unchanged_files = []
        deleted_local_files = []
        
        if is_empty or not remote_tree:
            # All local files are new
            for f in local_files:
                new_files.append({
                    "path": f["rel_path"],
                    "status": "New",
                    "size": f["size"],
                    "local_sha": f["git_sha"],
                    "remote_sha": None
                })
        else:
            # Check local files against remote
            for rel_p, f in local_map.items():
                if rel_p not in remote_tree:
                    new_files.append({
                        "path": rel_p,
                        "status": "New",
                        "size": f["size"],
                        "local_sha": f["git_sha"],
                        "remote_sha": None
                    })
                else:
                    remote_sha = remote_tree[rel_p]["sha"]
                    if f["git_sha"] != remote_sha:
                        modified_files.append({
                            "path": rel_p,
                            "status": "Modified",
                            "size": f["size"],
                            "local_sha": f["git_sha"],
                            "remote_sha": remote_sha
                        })
                    else:
                        unchanged_files.append({
                            "path": rel_p,
                            "status": "Unchanged",
                            "size": f["size"],
                            "local_sha": f["git_sha"],
                            "remote_sha": remote_sha
                        })
                        
            # Check remote files not present locally
            for rem_p, rem_f in remote_tree.items():
                if rem_p not in local_map:
                    deleted_local_files.append({
                        "path": rem_p,
                        "status": "Deleted Locally",
                        "size": rem_f["size"],
                        "local_sha": None,
                        "remote_sha": rem_f["sha"]
                    })
                    
        return {
            "is_empty_repo": is_empty,
            "remote_commit_sha": remote_info.get("latest_commit_sha"),
            "base_tree_sha": remote_info.get("tree_sha"),
            "new": new_files,
            "modified": modified_files,
            "unchanged": unchanged_files,
            "deleted_local": deleted_local_files,
            "total_local": len(local_files)
        }

    def create_sync_commit(self, selected_files, commit_message, user_name="Super Admin"):
        """
        Creates a single atomic commit with all selected files via Git Data API.
        selected_files: list of relative file paths to upload
        """
        if not self.token:
            return {"success": False, "error": "GitHub Personal Access Token is required for upload."}
            
        all_local = {f["rel_path"]: f for f in get_project_files()}
        files_to_process = [all_local[p] for p in selected_files if p in all_local]
        
        if not files_to_process:
            return {"success": False, "error": "No valid files selected for upload."}

        # Step 1: Upload blobs
        tree_entries = []
        for f in files_to_process:
            try:
                with open(f["abs_path"], "rb") as fp:
                    content_bytes = fp.read()
            except Exception as e:
                return {"success": False, "error": f"Failed to read file '{f['rel_path']}': {str(e)}"}
                
            if f["is_binary"]:
                b64_content = base64.b64encode(content_bytes).decode("utf-8")
                blob_payload = {"content": b64_content, "encoding": "base64"}
            else:
                try:
                    text_content = content_bytes.decode("utf-8")
                    blob_payload = {"content": text_content, "encoding": "utf-8"}
                except Exception:
                    b64_content = base64.b64encode(content_bytes).decode("utf-8")
                    blob_payload = {"content": b64_content, "encoding": "base64"}

            blob_resp = self._request("git/blobs", method="POST", data=blob_payload)
            if blob_resp.get("error"):
                return {"success": False, "error": f"Failed to create blob for '{f['rel_path']}': {blob_resp.get('message')}"}
                
            blob_sha = blob_resp.get("data", {}).get("sha")
            tree_entries.append({
                "path": f["rel_path"],
                "mode": "100644",
                "type": "blob",
                "sha": blob_sha
            })

        # Step 2: Get current branch state
        ref_resp = self._request(f"git/ref/heads/{self.branch}")
        is_initial_commit = False
        parent_commits = []
        base_tree_sha = None

        if ref_resp.get("error") and ref_resp.get("status_code") == 404:
            is_initial_commit = True
        else:
            parent_sha = ref_resp.get("data", {}).get("object", {}).get("sha")
            if parent_sha:
                parent_commits = [parent_sha]
                # Get commit tree
                commit_info = self._request(f"git/commits/{parent_sha}")
                base_tree_sha = commit_info.get("data", {}).get("tree", {}).get("sha")

        # Step 3: Create Git Tree
        tree_payload = {"tree": tree_entries}
        if base_tree_sha and not is_initial_commit:
            tree_payload["base_tree"] = base_tree_sha

        new_tree_resp = self._request("git/trees", method="POST", data=tree_payload)
        if new_tree_resp.get("error"):
            return {"success": False, "error": f"Failed to create git tree: {new_tree_resp.get('message')}"}
            
        new_tree_sha = new_tree_resp.get("data", {}).get("sha")

        # Step 4: Create Commit
        author_info = {
            "name": user_name,
            "email": "operations@triptoasia.com",
            "date": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        }
        commit_payload = {
            "message": commit_message,
            "tree": new_tree_sha,
            "parents": parent_commits,
            "author": author_info,
            "committer": author_info
        }
        new_commit_resp = self._request("git/commits", method="POST", data=commit_payload)
        if new_commit_resp.get("error"):
            return {"success": False, "error": f"Failed to create commit: {new_commit_resp.get('message')}"}
            
        new_commit_sha = new_commit_resp.get("data", {}).get("sha")

        # Step 5: Update or Create Ref
        if is_initial_commit:
            create_ref_payload = {
                "ref": f"refs/heads/{self.branch}",
                "sha": new_commit_sha
            }
            ref_update = self._request("git/refs", method="POST", data=create_ref_payload)
        else:
            update_ref_payload = {
                "sha": new_commit_sha,
                "force": False
            }
            ref_update = self._request(f"git/refs/heads/{self.branch}", method="PATCH", data=update_ref_payload)

        if ref_update.get("error"):
            return {"success": False, "error": f"Failed to update branch ref: {ref_update.get('message')}"}

        commit_url = f"https://github.com/{self.owner}/{self.repo}/commit/{new_commit_sha}"

        return {
            "success": True,
            "commit_sha": new_commit_sha,
            "commit_url": commit_url,
            "files_count": len(files_to_process),
            "branch": self.branch,
            "message": commit_message
        }
