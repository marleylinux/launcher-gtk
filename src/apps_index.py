"""Desktop application discovery, categorization, search scoring, and launching."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import logging
import math
import os
import re
import shlex
import shutil

from gi.repository import Gio

from constants import USAGE_PATH, atomic_write
import wm

log = logging.getLogger(__name__)

_CATEGORY_MAP = {
    "development": "development",
    "ide": "development",
    "building": "development",
    "debugger": "development",
    "revisioncontrol": "development",
    "game": "games",
    "arcadegame": "games",
    "emulator": "games",
    "graphics": "graphics",
    "2dgraphics": "graphics",
    "3dgraphics": "graphics",
    "photography": "graphics",
    "network": "internet",
    "webbrowser": "internet",
    "email": "internet",
    "chat": "internet",
    "instantmessaging": "internet",
    "audiovideo": "multimedia",
    "audio": "multimedia",
    "video": "multimedia",
    "player": "multimedia",
    "music": "multimedia",
    "office": "office",
    "wordprocessor": "office",
    "spreadsheet": "office",
    "presentation": "office",
    "viewer": "office",
    "system": "system",
    "settings": "system",
    "desktopsettings": "system",
    "hardwaresettings": "system",
    "monitor": "system",
    "terminalemulator": "system",
    "filemanager": "utilities",
    "utility": "utilities",
    "accessories": "utilities",
    "texteditor": "utilities",
    "archiving": "utilities",
}

_FIELD_CODE_RE = re.compile(r"%([%fFuUdDnNickvm])")
_WORD_SPLIT_RE = re.compile(r"[\s\-_./]+")


@dataclass(frozen=True)
class DesktopAction:
    action_id: str
    name: str


@dataclass
class DesktopApp:
    app_id: str
    name: str
    generic_name: str
    description: str
    executable: str
    commandline: str
    icon: Gio.Icon | None
    icon_name: str
    categories: tuple[str, ...]
    keywords: tuple[str, ...]
    terminal: bool
    app_info: Gio.AppInfo | None = None
    actions: tuple[DesktopAction, ...] = ()
    working_dir: str = ""

    @property
    def primary_category(self) -> str:
        return self.categories[0] if self.categories else "other"


def get_desktop_dirs_signature() -> tuple[tuple[str, int], ...]:
    """Return a lightweight mtime signature of XDG applications directories."""
    data_home = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    data_dirs = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    candidates = [os.path.join(data_home, "applications")]
    for base in data_dirs:
        if base:
            candidates.append(os.path.join(base, "applications"))
    sig: list[tuple[str, int]] = []
    seen: set[str] = set()
    for d in candidates:
        norm = os.path.abspath(d)
        if norm in seen:
            continue
        seen.add(norm)
        try:
            st = os.stat(norm)
            sig.append((norm, st.st_mtime_ns))
        except OSError:
            continue
    return tuple(sig)


def classify_categories(raw_categories: str | None) -> tuple[str, ...]:
    """Map Freedesktop Categories string to canonical drawer category keys."""
    if not raw_categories:
        return ("other",)
    found: list[str] = []
    for token in raw_categories.split(";"):
        key = _CATEGORY_MAP.get(token.strip().lower())
        if key and key not in found:
            found.append(key)
    return tuple(found) if found else ("other",)


def load_usage_counts(path: str = USAGE_PATH) -> dict[str, int]:
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            out: dict[str, int] = {}
            for k, v in data.items():
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                    continue
                out[str(k)] = max(0, int(v))
            return out
    except Exception as e:
        log.debug("Could not load usage counts: %s", e)
    return {}


def record_app_launch(app_id: str, path: str = USAGE_PATH) -> None:
    if not app_id:
        return
    counts = load_usage_counts(path)
    counts[app_id] = counts.get(app_id, 0) + 1
    try:
        atomic_write(path, json.dumps(counts, indent=2) + "\n")
    except OSError as e:
        log.debug("Could not save usage counts: %s", e)


def clear_usage_counts(path: str = USAGE_PATH) -> bool:
    """Reset saved application launch usage history."""
    try:
        if os.path.exists(path):
            os.remove(path)
        return True
    except OSError as e:
        log.debug("Could not clear usage counts: %s", e)
        return False


def load_desktop_apps() -> list[DesktopApp]:
    """Discover all visible desktop applications via Gio.AppInfo."""
    apps: list[DesktopApp] = []
    seen_ids: set[str] = set()
    try:
        all_infos = Gio.AppInfo.get_all()
    except Exception as e:
        log.warning("Gio.AppInfo.get_all failed: %s", e)
        return []

    for info in all_infos:
        try:
            if not info.should_show():
                continue
            app_id = str(info.get_id() or "").strip()
            if not app_id or app_id in seen_ids:
                continue
            name = str(info.get_display_name() or info.get_name() or "").strip()
            if not name:
                continue
            seen_ids.add(app_id)

            generic_name = ""
            raw_cats = ""
            keywords: tuple[str, ...] = ()
            terminal = False
            actions: tuple[DesktopAction, ...] = ()
            working_dir = ""

            if isinstance(info, Gio.DesktopAppInfo):
                if info.get_is_hidden() or info.get_nodisplay():
                    continue
                generic_name = str(info.get_generic_name() or "").strip()
                raw_cats = str(info.get_categories() or "")
                try:
                    kws = info.get_keywords() or []
                    keywords = tuple(str(k).strip().lower() for k in kws if k)
                except Exception:
                    keywords = ()
                try:
                    terminal = bool(info.get_boolean("Terminal"))
                except Exception:
                    terminal = False
                try:
                    raw_path = str(info.get_string("Path") or "").strip()
                    working_dir = os.path.expanduser(raw_path) if raw_path else ""
                except Exception:
                    working_dir = ""
                try:
                    found_actions: list[DesktopAction] = []
                    for raw_aid in info.list_actions() or []:
                        aid = str(raw_aid or "").strip()
                        if not aid:
                            continue
                        try:
                            aname = str(info.get_action_name(aid) or "").strip()
                        except Exception:
                            aname = ""
                        found_actions.append(DesktopAction(action_id=aid, name=aname or aid))
                    actions = tuple(found_actions)
                except Exception:
                    actions = ()

            icon = info.get_icon()
            icon_name = ""
            if icon is not None:
                try:
                    icon_name = icon.to_string() or ""
                except Exception:
                    icon_name = ""

            apps.append(
                DesktopApp(
                    app_id=app_id,
                    name=name,
                    generic_name=generic_name,
                    description=str(info.get_description() or "").strip(),
                    executable=str(info.get_executable() or "").strip(),
                    commandline=str(info.get_commandline() or "").strip(),
                    icon=icon,
                    icon_name=icon_name,
                    categories=classify_categories(raw_cats),
                    keywords=keywords,
                    terminal=terminal,
                    app_info=info,
                    actions=actions,
                    working_dir=working_dir,
                )
            )
        except Exception as e:
            log.debug("Skipping desktop entry: %s", e)
            continue

    apps.sort(key=lambda a: a.name.lower())
    return apps


def _split_words(text: str) -> list[str]:
    return [w for w in _WORD_SPLIT_RE.split(text) if w]


def _word_boundary_match(text: str, needle: str) -> bool:
    if not text or not needle:
        return False
    return any(w.startswith(needle) for w in _split_words(text))


def _acronym_match(text: str, needle: str) -> bool:
    if not text or not needle or len(needle) < 2:
        return False
    words = _split_words(text)
    if len(words) < len(needle):
        return False
    initials = "".join(w[0] for w in words if w)
    return initials.startswith(needle) or needle in initials


def _score_subsequence_pass(text: str, needle: str, prefer_boundary: bool) -> int:
    ti = 0
    tlen = len(text)
    first_idx = -1
    prev_idx = -2
    consecutive = 0
    boundaries = 0
    for ch in needle:
        if prefer_boundary:
            found = -1
            scan = ti
            first_hit = -1
            while scan < tlen:
                if text[scan] == ch:
                    if first_hit == -1:
                        first_hit = scan
                    if scan == 0 or text[scan - 1] in " -_./":
                        found = scan
                        break
                scan += 1
            if found == -1:
                found = first_hit
        else:
            found = text.find(ch, ti)
        if found == -1:
            return 0
        if first_idx == -1:
            first_idx = found
        if found == prev_idx + 1:
            consecutive += 1
        if found == 0 or text[found - 1] in " -_./":
            boundaries += 1
        prev_idx = found
        ti = found + 1

    span = (prev_idx - first_idx + 1) - len(needle)
    score = 16
    if first_idx == 0:
        score += 8
    score += min(10, consecutive * 3)
    score += min(8, boundaries * 3)
    score -= min(10, span)
    return max(14, min(38, score))


def _fuzzy_subsequence_score(text: str, needle: str) -> int:
    """Score a subsequence match (0 when absent, 14 to 38 when matched)."""
    if not text or not needle or len(needle) < 2 or len(needle) > len(text):
        return 0
    score = _score_subsequence_pass(text, needle, prefer_boundary=True)
    if score > 0:
        return score
    return _score_subsequence_pass(text, needle, prefer_boundary=False)


def _score_action_names(action_names: tuple[str, ...], needle: str) -> int:
    best = 0
    for aname in action_names:
        if aname == needle:
            return 48
        if aname.startswith(needle) or _word_boundary_match(aname, needle):
            best = max(best, 44)
        elif needle in aname:
            best = max(best, 36)
    return best


def score_app_match(
    app: DesktopApp,
    query: str,
    usage_counts: dict[str, int] | None = None,
) -> int:
    """Return a positive relevance score if app matches query, else 0."""
    q = (query or "").strip().lower()
    if not q:
        return 1
    tokens = [t for t in q.split() if t]
    if not tokens:
        return 1

    name_l = app.name.lower()
    gen_l = app.generic_name.lower()
    desc_l = app.description.lower()
    exe_l = os.path.basename(app.executable).lower()
    id_l = app.app_id.lower()
    kw_blob = " ".join(app.keywords)
    action_names = tuple(a.name.lower() for a in app.actions if a.name)
    action_blob = " ".join(action_names)
    haystack = f"{name_l} {gen_l} {desc_l} {exe_l} {id_l} {kw_blob} {action_blob}"

    name_fuzzy = 0
    exe_fuzzy = 0
    for tok in tokens:
        if tok in haystack:
            continue
        if _acronym_match(name_l, tok) or _acronym_match(gen_l, tok):
            continue
        nf = _fuzzy_subsequence_score(name_l, tok)
        if nf > 0:
            name_fuzzy = max(name_fuzzy, nf)
            continue
        ef = _fuzzy_subsequence_score(exe_l, tok)
        if ef > 0:
            exe_fuzzy = max(exe_fuzzy, ef)
            continue
        return 0

    best = 0
    if name_l == q:
        best = 220
    elif name_l.startswith(q):
        best = 140
    elif _word_boundary_match(name_l, q):
        best = 105
    elif q in name_l:
        best = 80
    elif exe_l == q:
        best = 75
    elif exe_l.startswith(q):
        best = 65
    elif _acronym_match(name_l, q):
        best = 55
    elif gen_l.startswith(q):
        best = 48
    else:
        act_score = _score_action_names(action_names, q)
        if act_score > 0:
            best = act_score
        elif q in kw_blob:
            best = 32
        else:
            nf = name_fuzzy or _fuzzy_subsequence_score(name_l, q)
            if nf > 0:
                best = nf
            else:
                ef = exe_fuzzy or _fuzzy_subsequence_score(exe_l, q)
                if ef > 0:
                    best = max(12, ef - 8)
                elif q in desc_l:
                    best = 15
                elif len(tokens) > 1:
                    best = 24
                    if any(t in name_l for t in tokens):
                        best += 20
                    if any(t in action_blob for t in tokens):
                        best += 12

    score = 10 + best
    if usage_counts:
        count = max(0, int(usage_counts.get(app.app_id, 0)))
        if count > 0:
            score += min(25, count * 3)
    return score


def find_matching_action(app: DesktopApp, query: str) -> DesktopAction | None:
    """Return the best matching DesktopAction when query targets an action rather than only the app name."""
    if not app.actions:
        return None
    q = (query or "").strip().lower()
    if not q:
        return None
    tokens = [t for t in q.split() if t]
    if not tokens:
        return None

    name_l = app.name.lower()
    exe_l = os.path.basename(app.executable).lower()
    if q in name_l:
        return None

    def _is_app_token(t: str) -> bool:
        return (
            t in name_l
            or (bool(exe_l) and (t == exe_l or exe_l.startswith(t)))
            or _acronym_match(name_l, t)
            or _fuzzy_subsequence_score(name_l, t) > 0
        )

    action_tokens = [t for t in tokens if not _is_app_token(t)]
    if not action_tokens:
        return None

    target_q = " ".join(action_tokens)
    best_act: DesktopAction | None = None
    best_key: tuple[int, int] = (0, 0)

    for act in app.actions:
        aname = act.name.lower().strip()
        if not aname:
            continue
        if not all(t in aname for t in action_tokens):
            continue
        if aname == target_q or aname == q:
            rank = 100
        elif aname.startswith(target_q) or aname.startswith(q):
            rank = 80
        elif _word_boundary_match(aname, target_q):
            rank = 60
        else:
            rank = 40
        cand_key = (rank, -len(aname))
        if best_act is None or cand_key > best_key:
            best_act = act
            best_key = cand_key

    return best_act


def filter_and_sort_apps(
    apps: list[DesktopApp],
    query: str = "",
    category: str = "all",
    hidden_ids: set[str] | None = None,
    sort_mode: str = "alpha",
    usage_counts: dict[str, int] | None = None,
) -> list[DesktopApp]:
    hidden = hidden_ids or set()
    counts = usage_counts or {}
    q = (query or "").strip()
    cat = (category or "all").strip().lower()

    results: list[tuple[int, int, str, DesktopApp]] = []
    for app in apps:
        if app.app_id in hidden:
            continue
        if not q and cat != "all" and cat not in app.categories:
            continue
        score = score_app_match(app, q, usage_counts=counts)
        if score <= 0:
            continue
        use_n = counts.get(app.app_id, 0) if sort_mode == "usage" else 0
        results.append((-score, -use_n, app.name.lower(), app))

    results.sort(key=lambda item: (item[0], item[1], item[2]))
    return [item[3] for item in results]


_TERMINAL_EXEC_FLAGS: dict[str, list[str]] = {
    "xdg-terminal-exec": [],
    "wezterm": ["start", "--"],
    "gnome-terminal": ["--"],
    "ptyxis": ["--"],
    "kgx": ["--"],
    "xfce4-terminal": ["-x"],
}


def _detect_terminal() -> list[str]:
    env_term = os.environ.get("TERMINAL", "").strip()
    if env_term:
        try:
            parts = shlex.split(env_term)
        except ValueError:
            parts = env_term.split()
        if parts and shutil.which(parts[0]):
            base = os.path.basename(parts[0]).lower()
            flags = _TERMINAL_EXEC_FLAGS.get(base, ["-e"])
            if len(parts) > 1 and any(tok in ("-e", "-x", "--", "start") for tok in parts[1:]):
                return parts
            return parts + flags
    for term, flags in (
        ("xdg-terminal-exec", []),
        ("kitty", ["-e"]),
        ("alacritty", ["-e"]),
        ("foot", ["-e"]),
        ("wezterm", ["start", "--"]),
        ("ghostty", ["-e"]),
        ("ptyxis", ["--"]),
        ("kgx", ["--"]),
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("xfce4-terminal", ["-x"]),
        ("xterm", ["-e"]),
    ):
        if shutil.which(term):
            return [term] + flags
    return []


def _strip_exec_field_codes(commandline: str) -> list[str]:
    try:
        parts = shlex.split(commandline)
    except ValueError:
        parts = commandline.split()
    out: list[str] = []
    for p in parts:
        cleaned = _FIELD_CODE_RE.sub(lambda m: "%" if m.group(1) == "%" else "", p)
        if cleaned:
            out.append(cleaned)
    return out


def launch_in_terminal(argv: list[str]) -> bool:
    """Launch a command inside the detected terminal emulator with tilde expansion."""
    if not argv:
        return False
    term = _detect_terminal()
    if not term:
        return False
    expanded = [os.path.expanduser(str(arg)) for arg in argv]
    return wm.run_detached(term + expanded)


@contextmanager
def _clean_ld_preload_env():
    """Temporarily strip libgtk4 layer shell from LD_PRELOAD during Gio launches."""
    prev_preload = os.environ.get("LD_PRELOAD")
    modified = False
    if prev_preload and "libgtk4-layer-shell" in prev_preload:
        parts = [p for p in prev_preload.split(":") if p and "libgtk4-layer-shell" not in p]
        if parts:
            os.environ["LD_PRELOAD"] = ":".join(parts)
        else:
            os.environ.pop("LD_PRELOAD", None)
        modified = True
    try:
        yield
    finally:
        if modified:
            if prev_preload is not None:
                os.environ["LD_PRELOAD"] = prev_preload
            else:
                os.environ.pop("LD_PRELOAD", None)


def _get_active_display():
    try:
        from gi.repository import Gdk

        return Gdk.Display.get_default()
    except Exception:
        return None


def _make_clean_launch_context() -> Gio.AppLaunchContext | None:
    """Create a launch context preferring GdkDisplay for Wayland activation tokens."""
    ctx: Gio.AppLaunchContext | None = None
    display = _get_active_display()
    if display is not None:
        try:
            ctx = display.get_app_launch_context()
        except Exception:
            ctx = None

    if ctx is None:
        try:
            ctx = Gio.AppLaunchContext()
        except Exception:
            return None

    try:
        ctx.unsetenv("LAUNCHER_GTK_PRELOADED")
        preload = os.environ.get("LD_PRELOAD", "")
        if preload:
            parts = [p for p in preload.split(":") if p and "libgtk4-layer-shell" not in p]
            if parts:
                ctx.setenv("LD_PRELOAD", ":".join(parts))
            else:
                ctx.unsetenv("LD_PRELOAD")
    except Exception:
        pass
    return ctx


def launch_desktop_app(app: DesktopApp) -> bool:
    """Launch a desktop application cleanly using Wayland activation when available."""
    tried_gio = False
    if not app.terminal and app.app_info is not None and _get_active_display() is not None:
        tried_gio = True
        ctx = _make_clean_launch_context()
        try:
            with _clean_ld_preload_env():
                if bool(app.app_info.launch([], ctx)):
                    record_app_launch(app.app_id)
                    return True
        except Exception as e:
            log.debug("Gio launch failed for %s, falling back to detached spawn: %s", app.app_id, e)

    cmd: list[str] = []
    if app.commandline:
        cmd = _strip_exec_field_codes(app.commandline)
    elif app.executable:
        cmd = [app.executable]

    if app.terminal and cmd:
        term = _detect_terminal()
        if term:
            cmd = term + cmd
        else:
            cmd = []

    launched = False
    if cmd:
        launched = wm.run_detached(cmd, cwd=app.working_dir or None)
    elif app.app_info is not None and not tried_gio:
        ctx = _make_clean_launch_context()
        try:
            with _clean_ld_preload_env():
                launched = bool(app.app_info.launch([], ctx))
        except Exception as e:
            log.warning("Failed to launch %s via Gio: %s", app.app_id, e)

    if launched:
        record_app_launch(app.app_id)
    return launched


def launch_desktop_action(app: DesktopApp, action_id: str) -> bool:
    """Launch a desktop entry action via Gio with Wayland activation context."""
    aid = (action_id or "").strip()
    if not aid:
        return False

    info = app.app_info
    if info is None and app.app_id:
        try:
            info = Gio.DesktopAppInfo.new(app.app_id)
        except Exception as e:
            log.debug("Could not resolve DesktopAppInfo for %s: %s", app.app_id, e)
            info = None

    if info is None or not hasattr(info, "launch_action"):
        return False

    ctx = _make_clean_launch_context()
    try:
        with _clean_ld_preload_env():
            info.launch_action(aid, ctx)
    except Exception as e:
        log.warning("Failed to launch action %s for %s: %s", aid, app.app_id, e)
        return False

    record_app_launch(app.app_id)
    return True
