# Lessons Learned: Ubuntu + Docker Migration

## 1. Self-Recursion Bug in `executor.py`

### What went wrong
The `executor.py` file was calling itself recursively, causing a `RecursionError` when the download API endpoint was hit.

### Root cause
`executor.py` imported `trigger_download` but the function name conflicted with a local variable, causing `trigger_download()` to re-call itself instead of the intended pipeline function. The import was:
```python
from .pipeline import trigger_download
```
and the file was named `executor.py` with a `trigger_download` function that was not properly separated from the pipeline.

### Fix applied
- Renamed the module-level function in `pipeline.py` to `_download_and_ingest` (internal)
- `executor.py` now imports and calls `trigger_download` from `pipeline` correctly
- Added a dedicated entrypoint `ytdl_bridge:main` for CLI usage

### Prevention rule
**Before declaring a Docker migration done:**
- Verify no circular imports exist between `__init__.py`, `app.py`, `executor.py`, and `pipeline.py`
- Run `python -m pytest tests/` in a fresh virtual environment to catch import/runtime issues
- Confirm `gunicorn ytdl_bridge.app:app` runs without module-load errors

---

## 2. Dockerfile Issues

### What went wrong
Three separate Dockerfile issues prevented the image from building or running:
1. `yt-dlp` failed with `WARNING: [youtube] No supported JavaScript runtime could be found...`
2. `chmod +x /entrypoint.sh` failed with `Permission denied`
3. `README.md` was not copied into the image

### Root cause
1. **Missing deno runtime:** `yt-dlp` requires JavaScript runtime for certain extractors; `deno` was not installed in the image
2. **Wrong `USER` placement:** `USER appuser` was set *before* `COPY entrypoint.sh` and `RUN chmod`, so the non-root user lacked permission to modify the entrypoint
3. **Missing `README.md` copy:** `COPY` only included `pyproject.toml` and `uv.lock` initially; `README.md` was not explicitly copied

### Fix applied
1. Added `curl` and `unzip` to `apt-get install`, then installed `deno` via the official installer script:
   ```dockerfile
   RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh
   ```
2. Moved `COPY entrypoint.sh` and `RUN chmod +x /entrypoint.sh` *before* `USER appuser`
3. Added `README.md` to the initial `COPY` statement
4. Set `ENV PATH="/app/.venv/bin:/usr/local/bin:$PATH"` so all binaries (gunicorn, yt-dlp, beet, deno) are on PATH

### Prevention rule
**Before declaring a Docker migration done:**
- Test the image builds end-to-end: `docker compose build --no-cache`
- Verify all required runtime tools are installed (e.g., `deno`, `ffmpeg`, `fpcalc`)
- Confirm `USER` switch happens only after all `COPY` and permission-altering `RUN` steps
- Verify `ENTRYPOINT` and `CMD` are correctly defined and match the intended startup command

---

## 3. Legacy Files Left Behind After Migration

### What went wrong
After migrating from Windows/PowerShell to Linux/Python, legacy files remained in the repo:
- `scripts/download_single.ps1`
- `scripts/stacher_import.ps1`
- `local_config.example.ps1`
- `config.example.yaml` (old beets config with Windows paths)
- `navidrome.example.toml` (old Navidrome config)

These files caused confusion about what is actually used at runtime.

### Root cause
The migration was performed incrementally, and old files were not systematically removed. The `.gitignore` continued to ignore `local_config.ps1` and `.env`, and example files remained as historical artifacts.

### Fix applied
- Deleted `scripts/*.ps1` (3 files)
- Deleted `local_config.example.ps1`
- Deleted `config.example.yaml`
- Deleted `navidrome.example.toml`
- Deleted `current_archive.txt` (dev artifact)
- Removed empty `scripts/` directory

### Prevention rule
**Before declaring a Docker migration done:**
- Search the entire codebase for `.ps1`, `powershell`, `C:\Users`, and `local_config.ps1`
- Compare all `*.example` and `*.example.*` files against current `docker-compose.yml`/`.env` patterns
- Ensure `config/beets/config.yaml` contains the canonical beets configuration
- Run `git status` and delete any files marked as "untracked" that appear to be legacy

---

## Final Checklist for Docker Migration

Before declaring a migration complete:

- [ ] All tests pass: `uv run pytest tests/`
- [ ] Docker builds without errors: `docker compose build --no-cache`
- [ ] No PowerShell/Windows references remain: `grep -r "\.ps1\|powershell\|C:\\Users"`
- [ ] No legacy `*.example` files exist: only `config/beets/config.yaml` and `.env.example` should remain
- [ ] All entrypoints are correct: `gunicorn ytdl_bridge.app:app` and `entrypoint.sh` align
- [ ] All required runtime tools are installed: `deno`, `ffmpeg`, `fpcalc`, `beet`, `yt-dlp`
- [ ] File permissions are correct: `chmod` runs before `USER` switch in Dockerfile
- [ ] Path injection is correct: `PATH` includes both venv and deno binaries
- [ ] Runtime smoke test passes: container starts, real endpoint/job succeeds, and data persists across restart
