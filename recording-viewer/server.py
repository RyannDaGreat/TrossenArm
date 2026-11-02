"""Read-only recording browser; independent of the robot server and SDK."""
import hashlib
import json
import subprocess
import threading
from pathlib import Path

import imageio_ffmpeg
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
RECORDINGS = ROOT / "data/recordings"
CACHE = ROOT / "agents/.scratchpad/viewer"
FPS = 30
NANOSECONDS = 1_000_000_000
MILLISECONDS = 1000
PREVIEW_LOCK = threading.Lock()
app = FastAPI(title="Recording viewer")


def source_path(session, file="session.json"):
    """Query. Resolve an existing recording file, confined to its session.

    Args:
        session: Session directory name.
        file: Relative file inside the session.
    Returns:
        Path to the source file; invalid paths raise HTTP404.
    """
    base = (RECORDINGS / session).resolve()
    path = (base / file).resolve()
    if base.parent != RECORDINGS.resolve() or not path.is_relative_to(base) or not path.is_file():
        raise HTTPException(404, "Recording file not found")
    return path


def rows(path):
    """Query. Iterate complete JSONL rows; report malformed or partial records.

    Args:
        path: JSONL file path.
    Returns:
        Iterator of decoded dictionaries. Missing files produce no rows.
    """
    if path.exists():
        with path.open() as stream:
            for line in stream:
                yield json.loads(line)


@app.get("/api/sessions")
def sessions():
    """Query. Return saved session summaries, newest folder first."""
    result = []
    for path in sorted(RECORDINGS.glob("*/session.json"), reverse=True):
        value = json.loads(path.read_text())
        result.append({key: value.get(key) for key in (
            "session_id", "active", "stopping", "started", "errors", "dropped_records", "written_records")})
    return result


def browser_start(events, epoch_ms):
    """Pure function. Estimate media offset using the lowest-latency clock sample.

    Args:
        events: Browser event dictionaries with clock samples and media_start.
        epoch_ms: Session start on server clock, milliseconds.
    Returns:
        Offset seconds or None when no usable clock sample exists.

    >>> browser_start([{'type': 'media_start', 'client_unix_ms': 1100},
    ... {'type': 'clock_sync', 'round_trip_ms': 2, 'before': {'client_unix_ms': 1000},
    ... 'after': {'client_unix_ms': 1002}, 'server': {'server_time_ns': 2001000000}}], 2000)
    0.1
    """
    sync = [event for event in events if event.get("type") == "clock_sync"]
    starts = [event for event in events if event.get("type") == "media_start"]
    if not sync or not starts:
        return None
    sample = min(sync, key=lambda event: event["round_trip_ms"])
    midpoint = (sample["before"]["client_unix_ms"] + sample["after"]["client_unix_ms"]) / 2
    offset = sample["server"]["server_time_ns"] / 1_000_000 - midpoint
    return (starts[0]["client_unix_ms"] + offset - epoch_ms) / MILLISECONDS


@app.get("/api/sessions/{session}")
def detail(session):
    """Query. Return manifest, video timelines and downloadable source inventory.

    Args:
        session: Existing session folder name.
    Returns:
        Manifest, media list, source files, and session duration seconds.
    """
    path = source_path(session)
    manifest = json.loads(path.read_text())
    epoch = manifest["started"]["server_monotonic_ns"] / NANOSECONDS
    media, camera_rows = [], {}
    duration = 0
    for row in rows(path.parent / "records.jsonl"):
        duration = max(duration, row["server_monotonic_ns"] / NANOSECONDS - epoch)
        if row["kind"] == "camera":
            camera_rows.setdefault(row["source"], []).append([
                row.get("captured_monotonic_s", row["server_monotonic_ns"] / NANOSECONDS) - epoch,
                row["video_frame_index"] / FPS])
    for file in sorted(path.parent.rglob("*.mp4")):
        relative = file.relative_to(path.parent).as_posix()
        role = file.stem.removeprefix("camera_")
        timeline = camera_rows.get(role, [])
        alignment = "Saved camera frame timestamps"
        start = None
        if file.name == "browser.mp4":
            events = [event for row in rows(file.parent / "events.jsonl") for event in row["data"]["events"]]
            start = browser_start(events, manifest["started"]["server_time_ns"] / 1_000_000)
            alignment = "Estimated browser clock alignment" if start is not None else "No clock alignment; use individual controls"
        media.append({"file": relative, "label": role if timeline else file.parent.name,
                      "timeline": timeline, "start": start, "alignment": alignment})
    files = [{"path": file.relative_to(path.parent).as_posix(), "bytes": file.stat().st_size}
             for file in sorted(path.parent.rglob("*")) if file.is_file()]
    return {"manifest": manifest, "media": media, "files": files, "duration": duration}


@app.get("/api/sessions/{session}/records")
def records(session, file="records.jsonl", offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=500)):
    """Query. Read a page of raw JSONL rows without loading the whole file.

    Args:
        session: Session folder.
        file: Relative JSONL filename.
        offset: First zero-based row.
        limit: Maximum returned rows, up to500.
    Returns:
        Rows and a next-page flag.
    """
    path = source_path(session, file)
    if path.suffix != ".jsonl":
        raise HTTPException(400, "Choose a JSONL file")
    page = []
    for index, row in enumerate(rows(path)):
        if index >= offset:
            page.append(row)
        if len(page) > limit:
            break
    return {"rows": page[:limit], "more": len(page) > limit}


@app.get("/api/sessions/{session}/file/{file:path}")
def download(session, file):
    """Query. Serve an unchanged source file with range support.

    Args:
        session: Session folder.
        file: Relative source filename.
    Returns:
        FileResponse with original filename.
    """
    return FileResponse(source_path(session, file), filename=Path(file).name)


@app.get("/api/sessions/{session}/preview/{file:path}")
def preview(session, file):
    """Command. Cache H264/AAC browser previews without altering source media.

    Args:
        session: Session folder.
        file: Relative MP4 filename.
    Returns:
        Range-capable video response. Conversion errors are reported as HTTP500.
    """
    source = source_path(session, file)
    if source.suffix != ".mp4":
        raise HTTPException(400, "Choose an MP4 file")
    manifest = json.loads(source_path(session).read_text())
    if manifest.get("active") or manifest.get("stopping"):
        raise HTTPException(409, "Recording is still being saved; refresh after stopping")
    stat = source.stat()
    key = hashlib.sha256(f"{session}/{file}:{stat.st_size}:{stat.st_mtime_ns}".encode()).hexdigest()
    target = CACHE / f"{key}.mp4"
    with PREVIEW_LOCK:
        if not target.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".partial.mp4")
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", str(source),
                            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-movflags", "+faststart", str(temporary)], check=True)
            temporary.replace(target)
    return FileResponse(target, media_type="video/mp4")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="viewer")
