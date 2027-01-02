"""Validate declared shot plans; never infer visual continuity from footage."""
from dataclasses import asdict, dataclass
from typing import Any

STATE_FIELDS = (
    "location", "position", "costume", "prop", "movement",
    "screen_direction", "lighting", "sound",
)
TRANSITIONS = {"start", "cut", "time_jump", "scene_change"}

@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    shot: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)

def integer(value: Any) -> bool:
    return type(value) is int

def nonblank(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def state_value(value: Any) -> str | None:
    if not nonblank(value) or value.strip().lower() == "unknown":
        return None
    return value.strip()

def validate(plan: Any) -> list[Issue]:
    issues: list[Issue] = []

    def issue(severity: str, code: str, shot: str, message: str) -> None:
        issues.append(Issue(severity, code, shot, message))

    if not isinstance(plan, dict):
        issue("ERROR", "PLAN_TYPE", "project", "Plan must be a JSON object.")
        return issues
    if type(plan.get("schema_version")) is not int or plan["schema_version"] != 1:
        issue("ERROR", "SCHEMA_VERSION", "project", "Use schema_version 1.")
    if not nonblank(plan.get("title")):
        issue("ERROR", "TITLE", "project", "A project title is required.")
    fps = plan.get("fps")
    if not integer(fps) or not 1 <= fps <= 120:
        issue("ERROR", "FPS", "project", "fps must be an integer from 1 to 120.")
    target = plan.get("target_frames")
    if not integer(target) or target <= 0:
        issue("ERROR", "TARGET_FRAMES", "project", "target_frames must be a positive integer.")
    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        issue("ERROR", "SHOTS", "project", "Provide a nonempty shots array.")
        return issues

    seen: set[str] = set()
    previous: dict | None = None
    previous_end: int | None = 0
    for index, shot in enumerate(shots):
        fallback = f"row {index + 1}"
        if not isinstance(shot, dict):
            issue("ERROR", "SHOT_TYPE", fallback, "Shot must be an object.")
            previous, previous_end = None, None
            continue
        raw_id = shot.get("id")
        sid = raw_id if nonblank(raw_id) else fallback
        if not nonblank(raw_id):
            issue("ERROR", "SHOT_ID", sid, "A stable shot id is required.")
        elif raw_id in seen:
            issue("ERROR", "DUPLICATE_ID", sid, "Shot id is not unique.")
        if nonblank(raw_id):
            seen.add(raw_id)
        for field in ("scene", "action", "camera"):
            if not nonblank(shot.get(field)):
                issue("ERROR", "REQUIRED_FIELD", sid, f"{field} is required.")

        start, end = shot.get("start_frame"), shot.get("end_frame")
        time_valid = integer(start) and integer(end) and 0 <= start < end
        if not time_valid:
            issue("ERROR", "FRAME_RANGE", sid, "Use integers with 0 <= start_frame < end_frame.")
        elif previous_end is not None:
            if start > previous_end:
                issue("ERROR", "GAP", sid, f"Timeline gap: {start - previous_end} frame(s).")
            elif start < previous_end:
                issue("ERROR", "OVERLAP", sid, f"Timeline overlap: {previous_end - start} frame(s).")

        transition = shot.get("transition")
        if not isinstance(transition, dict):
            issue("ERROR", "TRANSITION", sid, "transition must be an object.")
            transition = {}
        kind = transition.get("type")
        reason = transition.get("reason")
        exceptions = transition.get("exceptions", {})
        if not isinstance(exceptions, dict):
            issue("ERROR", "EXCEPTIONS", sid, "exceptions must be an object.")
            exceptions = {}
        valid_exceptions: set[str] = set()
        for field, note in exceptions.items():
            if field not in STATE_FIELDS or not nonblank(note):
                issue("ERROR", "EXCEPTION_REASON", sid, f"Invalid or unexplained exception: {field}.")
            else:
                valid_exceptions.add(field)
        if not isinstance(kind, str) or kind not in TRANSITIONS:
            issue("ERROR", "TRANSITION_TYPE", sid, "Use start, cut, time_jump or scene_change.")
        if index == 0 and kind != "start":
            issue("ERROR", "FIRST_TRANSITION", sid, "First shot must use start.")
        if index > 0 and kind == "start":
            issue("ERROR", "UNEXPECTED_START", sid, "Only the first shot can use start.")
        if kind in ("time_jump", "scene_change") and not nonblank(reason):
            issue("ERROR", "TRANSITION_REASON", sid, "Explain the intentional discontinuity.")
        if kind != "cut" and exceptions:
            issue("ERROR", "UNUSED_EXCEPTIONS", sid, "Field exceptions are only valid for cut.")

        for endpoint in ("entry", "exit"):
            values = shot.get(endpoint)
            if not isinstance(values, dict):
                issue("ERROR", "STATE_TYPE", sid, f"{endpoint} must be an object.")
                continue
            for field in STATE_FIELDS:
                val = values.get(field)
                if val is not None and not isinstance(val, str):
                    issue("ERROR", "STATE_VALUE", sid, f"{endpoint}.{field} must be a string or null.")
                elif state_value(val) is None:
                    issue("WARN", "UNKNOWN_STATE", sid, f"{endpoint}.{field} is not declared.")

        if previous is not None and kind == "cut":
            if nonblank(previous.get("scene")) and nonblank(shot.get("scene")) and previous["scene"] != shot["scene"]:
                issue("WARN", "SCENE_CUT", sid, "Scene id changed; review whether scene_change is intended.")
            left, right = previous.get("exit"), shot.get("entry")
            if isinstance(left, dict) and isinstance(right, dict):
                for field in STATE_FIELDS:
                    before, after = state_value(left.get(field)), state_value(right.get(field))
                    if before is not None and after is not None and before != after:
                        if field in valid_exceptions:
                            issue("INFO", "INTENTIONAL_CHANGE", sid, f"{field}: {before!r} → {after!r}; {exceptions[field]}")
                        else:
                            issue("ERROR", "CONTINUITY", sid, f"{field}: {before!r} → {after!r}.")
        previous = shot
        previous_end = end if time_valid else None

    if integer(target) and target > 0 and previous_end is not None and previous_end != target:
        issue("ERROR", "TARGET_MISMATCH", "project", f"Final frame {previous_end} does not match target {target}.")
    return issues

def timecode(frame: int, fps: int) -> str:
    """Non-drop timecode for integer frame rates and nonnegative frames."""
    if not integer(frame) or frame < 0 or not integer(fps) or not 1 <= fps <= 120:
        raise ValueError("Invalid frame or integer fps.")
    whole_seconds, remainder = divmod(frame, fps)
    minutes, seconds = divmod(whole_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}:{remainder:02}"

def shot_rows(plan: dict) -> list[dict]:
    """Build an editorial shot list. Refuse plans with validation errors."""
    if any(item.severity == "ERROR" for item in validate(plan)):
        raise ValueError("Correct plan errors before exporting.")
    fps = plan["fps"]
    return [
        {
            "id": shot["id"], "scene": shot["scene"],
            "in": timecode(shot["start_frame"], fps),
            "out_exclusive": timecode(shot["end_frame"], fps),
            "frames": shot["end_frame"] - shot["start_frame"],
            "seconds": f"{(shot['end_frame'] - shot['start_frame']) / fps:.3f}",
            "action": shot["action"], "camera": shot["camera"],
            "transition": shot["transition"]["type"],
        }
        for shot in plan["shots"]
    ]
