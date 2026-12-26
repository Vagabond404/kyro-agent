"""
ui_automation.py - Native Windows UI Automation (UIA) & Desktop Control
Provides semantic accessibility-tree snapshots (NO screenshots required!),
precise element click / double-click / right-click, drag-and-drop, typing,
hotkeys, scrolling, and window management using built-in Windows .NET UIA
+ pywin32 / pynput (zero extra pip dependencies).
"""

import json
import os
import subprocess
import time
from typing import Any, Dict, List, Optional, Tuple

IS_WINDOWS = os.name == "nt"


def _require_windows() -> None:
    if not IS_WINDOWS:
        raise RuntimeError("Windows UI Automation is only available on Windows.")


def _run_ps_json(script: str, timeout: int = 12) -> Any:
    _require_windows()
    full_script = "$OutputEncoding = [System.Text.Encoding]::UTF8; [Console]::OutputEncoding = [System.Text.Encoding]::UTF8;\n" + script
    res = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", full_script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0,
    )
    if res.returncode != 0:
        raise RuntimeError((res.stderr or res.stdout or f"PowerShell exit {res.returncode}").strip())
    out = (res.stdout or "").strip()
    if not out:
        return {}
    return json.loads(out)


def list_windows() -> List[Dict[str, Any]]:
    """List visible top-level windows with handle, title, and bounds."""
    _require_windows()
    import win32gui

    windows: List[Dict[str, Any]] = []

    def _cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = (win32gui.GetWindowText(hwnd) or "").strip()
        if not title:
            return
        try:
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            if right - left > 40 and bottom - top > 40:
                windows.append({
                    "hwnd": int(hwnd),
                    "title": title,
                    "rect": [int(left), int(top), int(right), int(bottom)],
                })
        except Exception:
            pass

    win32gui.EnumWindows(_cb, None)
    return windows


def focus_window(title_query: str) -> Dict[str, Any]:
    """Bring the first visible window matching title_query to the foreground."""
    _require_windows()
    import win32con
    import win32gui

    q = (title_query or "").strip().lower()
    if not q:
        return {"ok": False, "error": "Empty title query."}

    for w in list_windows():
        if q in w["title"].lower():
            hwnd = w["hwnd"]
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                pass
            return {"ok": True, "focused": w["title"], "hwnd": hwnd}
    return {"ok": False, "error": f"No visible window matching '{title_query}'."}


def snapshot_ui_tree(window_title: Optional[str] = None, max_elements: int = 80, max_depth: int = 5) -> Dict[str, Any]:
    """
    Capture a semantic UI Automation tree of the foreground (or matching) window
    WITHOUT taking any screenshot. Returns interactive elements with role, name,
    automation_id, rect, and clickable center coordinates.
    """
    _require_windows()
    max_elements = max(10, min(int(max_elements or 80), 250))
    max_depth = max(1, min(int(max_depth or 5), 10))
    safe_title = (window_title or "").replace("'", "''")

    ps = rf"""
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$targetTitle = '{safe_title}'
$root = $null
if ($targetTitle) {{
  $cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Window)
  $wins = [System.Windows.Automation.AutomationElement]::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, $cond)
  foreach ($w in $wins) {{
    if ($w.Current.Name -and $w.Current.Name.ToLower().Contains($targetTitle.ToLower())) {{ $root = $w; break }}
  }}
}}
if (-not $root) {{
  $fg = [System.Windows.Automation.AutomationElement]::FocusedElement
  if ($fg) {{
    $walk = [System.Windows.Automation.TreeWalker]::ControlViewWalker
    $cur = $fg
    while ($cur -and $cur.Current.ControlType.ProgrammaticName -ne 'ControlType.Window') {{
      $parent = $walk.GetParent($cur)
      if (-not $parent -or $parent -eq [System.Windows.Automation.AutomationElement]::RootElement) {{ break }}
      $cur = $parent
    }}
    $root = $cur
  }}
}}
if (-not $root) {{
  @{{ ok = $false; error = 'No active window found'; elements = @() }} | ConvertTo-Json -Depth 4
  exit 0
}}

$interactive = @('Button','Edit','CheckBox','RadioButton','ComboBox','ListItem','MenuItem','TabItem','Hyperlink','Slider','Document','TreeItem')
$results = New-Object System.Collections.Generic.List[object]
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker

function Walk($node, $depth) {{
  if ($results.Count -ge {max_elements} -or $depth -gt {max_depth} -or -not $node) {{ return }}
  $cur = $node.Current
  $ct = $cur.ControlType.ProgrammaticName -replace '^ControlType\.', ''
  $name = ($cur.Name -as [string])
  $aid = ($cur.AutomationId -as [string])
  $rect = $cur.BoundingRectangle
  $validRect = (-not $rect.IsEmpty -and $rect.Width -gt 2 -and $rect.Height -gt 2 -and -not [double]::IsInfinity($rect.X))
  if ($validRect -and ($interactive -contains $ct) -and ($name -or $aid)) {{
    $cx = [int]($rect.X + $rect.Width / 2)
    $cy = [int]($rect.Y + $rect.Height / 2)
    $results.Add([ordered]@{{
      id = $results.Count + 1
      role = $ct
      name = if ($name) {{ $name.Substring(0, [Math]::Min(80, $name.Length)) }} else {{ '' }}
      automation_id = if ($aid) {{ $aid.Substring(0, [Math]::Min(60, $aid.Length)) }} else {{ '' }}
      enabled = [bool]$cur.IsEnabled
      center = @($cx, $cy)
      rect = @([int]$rect.X, [int]$rect.Y, [int]$rect.Width, [int]$rect.Height)
    }})
  }}
  $child = $walker.GetFirstChild($node)
  while ($child -and $results.Count -lt {max_elements}) {{
    Walk $child ($depth + 1)
    $child = $walker.GetNextSibling($child)
  }}
}}

Walk $root 0
[ordered]@{{
  ok = $true
  window = $root.Current.Name
  count = $results.Count
  elements = $results
}} | ConvertTo-Json -Depth 5 -Compress
"""
    data = _run_ps_json(ps, timeout=15)
    if isinstance(data, dict) and "elements" in data and data["elements"] is None:
        data["elements"] = []
    return data if isinstance(data, dict) else {"ok": False, "error": "Unexpected UIA output."}


def _find_element_center(
    name: Optional[str] = None,
    automation_id: Optional[str] = None,
    window_title: Optional[str] = None,
) -> Optional[Tuple[int, int, str]]:
    snap = snapshot_ui_tree(window_title=window_title, max_elements=180, max_depth=7)
    if not snap.get("ok"):
        return None
    nq = (name or "").strip().lower()
    aq = (automation_id or "").strip().lower()
    for el in snap.get("elements") or []:
        if aq and (el.get("automation_id") or "").lower() == aq:
            cx, cy = el["center"]
            return (int(cx), int(cy), el.get("name") or aq)
        if nq and nq in (el.get("name") or "").lower():
            cx, cy = el["center"]
            return (int(cx), int(cy), el.get("name") or nq)
    return None


def click(
    x: Optional[int] = None,
    y: Optional[int] = None,
    button: str = "left",
    clicks: int = 1,
    element_name: Optional[str] = None,
    automation_id: Optional[str] = None,
    window_title: Optional[str] = None,
) -> Dict[str, Any]:
    """Click / double-click / right-click by coordinates or UIA element name/automation_id."""
    _require_windows()
    from pynput.mouse import Button, Controller

    target_label = ""
    if x is None or y is None:
        found = _find_element_center(name=element_name, automation_id=automation_id, window_title=window_title)
        if not found:
            return {"ok": False, "error": "Target element not found in UIA tree."}
        x, y, target_label = found

    btn_map = {"left": Button.left, "right": Button.right, "middle": Button.middle}
    btn = btn_map.get((button or "left").lower(), Button.left)
    count = max(1, min(int(clicks or 1), 3))

    mouse = Controller()
    mouse.position = (int(x), int(y))
    time.sleep(0.04)
    mouse.click(btn, count)
    return {"ok": True, "x": int(x), "y": int(y), "button": button, "clicks": count, "element": target_label}


def drag(
    from_x: int,
    from_y: int,
    to_x: int,
    to_y: int,
    duration: float = 0.25,
    button: str = "left",
) -> Dict[str, Any]:
    """Smooth drag-and-drop between two screen coordinates."""
    _require_windows()
    from pynput.mouse import Button, Controller

    btn_map = {"left": Button.left, "right": Button.right, "middle": Button.middle}
    btn = btn_map.get((button or "left").lower(), Button.left)
    mouse = Controller()
    mouse.position = (int(from_x), int(from_y))
    time.sleep(0.05)
    mouse.press(btn)
    steps = max(4, min(int(max(0.05, float(duration or 0.25)) * 40), 40))
    for i in range(1, steps + 1):
        t = i / float(steps)
        nx = int(from_x + (to_x - from_x) * t)
        ny = int(from_y + (to_y - from_y) * t)
        mouse.position = (nx, ny)
        time.sleep(max(0.005, float(duration or 0.25) / steps))
    mouse.release(btn)
    return {"ok": True, "from": [int(from_x), int(from_y)], "to": [int(to_x), int(to_y)], "button": button}


def type_text(text: str, press_enter: bool = False) -> Dict[str, Any]:
    """Type Unicode text into the currently focused control."""
    _require_windows()
    from pynput.keyboard import Controller, Key

    kb = Controller()
    kb.type(text or "")
    if press_enter:
        time.sleep(0.04)
        kb.press(Key.enter)
        kb.release(Key.enter)
    return {"ok": True, "length": len(text or ""), "enter": bool(press_enter)}


def hotkey(keys: List[str]) -> Dict[str, Any]:
    """Send a keyboard shortcut such as ['ctrl', 'c'] or ['alt', 'tab']."""
    _require_windows()
    from pynput.keyboard import Controller, Key

    special = {
        "ctrl": Key.ctrl, "control": Key.ctrl,
        "alt": Key.alt, "shift": Key.shift,
        "win": Key.cmd, "cmd": Key.cmd, "super": Key.cmd,
        "enter": Key.enter, "return": Key.enter,
        "tab": Key.tab, "esc": Key.esc, "escape": Key.esc,
        "space": Key.space, "backspace": Key.backspace, "delete": Key.delete,
        "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
        "home": Key.home, "end": Key.end, "pageup": Key.page_up, "pagedown": Key.page_down,
    }
    parsed = []
    for k in keys or []:
        kl = str(k).strip().lower()
        if not kl:
            continue
        parsed.append(special.get(kl, kl[0] if len(kl) == 1 else getattr(Key, kl, kl)))
    if not parsed:
        return {"ok": False, "error": "No keys provided."}

    kb = Controller()
    for k in parsed:
        kb.press(k)
    time.sleep(0.04)
    for k in reversed(parsed):
        kb.release(k)
    return {"ok": True, "keys": keys}


def scroll(dx: int = 0, dy: int = -3, x: Optional[int] = None, y: Optional[int] = None) -> Dict[str, Any]:
    """Scroll vertically/horizontally at the current or specified position."""
    _require_windows()
    from pynput.mouse import Controller

    mouse = Controller()
    if x is not None and y is not None:
        mouse.position = (int(x), int(y))
        time.sleep(0.03)
    mouse.scroll(int(dx or 0), int(dy or 0))
    return {"ok": True, "dx": int(dx or 0), "dy": int(dy or 0)}
