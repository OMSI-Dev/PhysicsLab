import sys, os
import ctypes
import json
import re
import time
import threading
import subprocess
import cv2
import numpy as np
import datetime

def get_current_dir():
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.abspath(__file__))

width, height = 1280, 720
display_width, display_height = 1280, 720
internal_width, internal_height = 1280, 720

FPS = 25.0
FRAME_DELAY_MS = max(1, int(1000 / FPS))
show_cursor = "--show-cursor" in sys.argv

current_dir = get_current_dir()
log_file_path = os.path.join(current_dir, "log.txt")

print(current_dir)
print(log_file_path)

log = open(log_file_path, "a")
log.write("Start time of app: " + str(datetime.datetime.now()) + '\n')
log.write("Target resolution: " + str(internal_width) + "x" + str(internal_height) + " (display " + str(display_width) + "x" + str(display_height) + ")\n")
log.write("Camera FPS: " + str(FPS) + '\n')
log.write("Display: OpenCV imshow (no Tkinter, no PIL)\n")
log.write("OpenCV: " + cv2.__version__ + '\n')
log.flush()

log_file_size = os.path.getsize(log_file_path)
print(log_file_size)

def open_camera():
    """Try camera backends in order until one actually delivers a frame.

    GStreamer first (fast MJPG path for USB cameras), then plain V4L2,
    then ANY with property sets, then a plain open. Each candidate is
    verified with a real test read because isOpened() lies on some
    backends (notably GStreamer).
    """
    attempts = [
        ("GStreamer", cv2.CAP_GSTREAMER, True),
        ("V4L2", cv2.CAP_V4L2, True),
        ("ANY", cv2.CAP_ANY, True),
        ("ANY plain", cv2.CAP_ANY, False),
    ]
    for label, backend, with_props in attempts:
        cap = cv2.VideoCapture(0, backend)
        if not cap.isOpened():
            log.write("Camera " + label + ": failed to open\n")
            log.flush()
            cap.release()
            continue
        if with_props:
            cap.set(cv2.CAP_PROP_FPS, FPS)
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc('M','J','P','G'))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, internal_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, internal_height)
        ret, test_frame = cap.read()
        if ret and test_frame is not None:
            h, w = test_frame.shape[:2]
            log.write("Camera opened via " + label + " at " + str(w) + "x" + str(h) + "\n")
            log.flush()
            print("Camera backend: " + label + " (" + str(w) + "x" + str(h) + ")")
            return cap, label
        log.write("Camera " + label + ": opened but test read failed\n")
        log.flush()
        cap.release()
    return None, None

vid, backend_label = open_camera()
if vid is None:
    log.write("ERROR: Camera failed to open on all backends\n")
    log.flush()
    print("ERROR: Camera failed to open on all backends")
    sys.exit(1)

mask_dir1 = os.path.join(current_dir, "assets/images/mask1.png")
mask_dir2 = os.path.join(current_dir, "assets/images/mask2.png")
mask_dir3 = os.path.join(current_dir, "assets/images/mask3.png")
mask_dir4 = os.path.join(current_dir, "assets/images/mask4.png")

log.write("Mask Location:" + mask_dir1 + '\n')
log.flush()

if log_file_size > 1000:
    log.close()
    os.remove(log_file_path)
    log = open(log_file_path, "a")
    log.write("Log Cleared. Over 1000 Bytes" + '\n')
    log.write("Start time of app: " + str(datetime.datetime.now()) + '\n')
    log.write("Target resolution: " + str(internal_width) + "x" + str(internal_height) + " (display " + str(display_width) + "x" + str(display_height) + ")\n")
    log.write("Camera FPS: " + str(FPS) + '\n')
    log.write("Display: OpenCV imshow (no Tkinter, no PIL)\n")
    log.flush()

# Load a mask PNG once (via cv2, no PIL) into precomputed uint16 blend
# arrays. The frame stays BGR end-to-end, so the blend math is identical
# and no color conversion is needed at all.
def load_mask_arrays(path):
    m = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if m is None:
        raise IOError("cv2.imread failed: " + path)
    if m.ndim == 2:
        m = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
    m = cv2.resize(m, (internal_width, internal_height), interpolation=cv2.INTER_LANCZOS4)
    if m.shape[2] == 4:
        rgb = m[:, :, :3]
        a = m[:, :, 3:4]
    else:
        rgb = m
        a = np.full((internal_height, internal_width, 1), 255, dtype=np.uint8)
    rgb16 = rgb.astype(np.uint16)
    a = a.astype(np.uint16)
    a3 = np.repeat(a, 3, axis=2)
    inv3 = (255 - a3).astype(np.uint16)
    return rgb16, a3, inv3

try:
    mask_blend = load_mask_arrays(mask_dir1)
except Exception as e:
    log.write("Mask load error: " + str(e) + '\n')
    log.flush()
    mask_blend = None

stop_event = threading.Event()
worker_thread = None
frame_lock = threading.Lock()
latest_frame = {"img": None, "gen": 0}
render_ms = {"v": 0.0}
fatal = {"msg": None}

def cleanup_and_exit():
    stop_event.set()
    if worker_thread is not None:
        worker_thread.join(timeout=3)
    try:
        log.write("End time of app: " + str(datetime.datetime.now()) + '\n')
        log.flush()
        log.close()
    except Exception:
        pass
    try:
        vid.release()
    except Exception:
        pass
    try:
        cv2.destroyAllWindows()
    except Exception:
        pass

def changeImage(currentMask):
    global mask_blend
    try:
        if currentMask == 1:
            print("Updating Mask")
            mask_blend = load_mask_arrays(mask_dir1)
        elif currentMask == 2:
            mask_blend = load_mask_arrays(mask_dir2)
        elif currentMask == 3:
            mask_blend = load_mask_arrays(mask_dir3)
        elif currentMask == 4:
            mask_blend = load_mask_arrays(mask_dir4)
    except Exception as e:
        log.write("Mask load error: " + str(e) + '\n')
        log.flush()
        mask_blend = None

# Live brightness/contrast, adjusted from the display thread:
#   out = frame * alpha + beta   (cv2.convertScaleAbs, clamped to 0..255)
# W/S = brightness up/down (beta, -100..+100), A/D = contrast down/up
# (alpha, 0.5..2.0), R = reset. Current values show on the FPS line (key 5).
brightness = 0.0
contrast = 1.0

def bump_brightness(delta):
    global brightness
    brightness = max(-100.0, min(100.0, brightness + delta))
    print("Brightness: %+.0f" % brightness)
    save_levels()

def bump_contrast(delta):
    global contrast
    contrast = max(0.5, min(2.0, contrast + delta))
    print("Contrast: %.2f" % contrast)
    save_levels()

def reset_levels():
    global brightness, contrast
    brightness, contrast = 0.0, 1.0
    print("Brightness/contrast reset")
    save_levels()

# Levels persist across restarts: a tiny JSON file next to the script,
# written on every change (crash-safe, no flush-on-exit needed).
levels_file_path = os.path.join(current_dir, "levels.json")

def save_levels():
    try:
        with open(levels_file_path, "w") as f:
            json.dump({"brightness": brightness, "contrast": contrast,
                       "focus_auto": focus_auto, "focus_value": focus_value}, f)
    except Exception as e:
        log.write("Levels save error: " + str(e) + '\n')
        log.flush()

def load_levels():
    """Restore persisted levels, clamped to the allowed ranges; any
    problem (missing file, corrupt JSON) just keeps the defaults."""
    global brightness, contrast, focus_auto, focus_value
    try:
        with open(levels_file_path) as f:
            data = json.load(f)
        brightness = max(-100.0, min(100.0, float(data.get("brightness", 0.0))))
        contrast = max(0.5, min(2.0, float(data.get("contrast", 1.0))))
        focus_auto = bool(data.get("focus_auto", True))
        focus_value = max(FOCUS_MIN, min(FOCUS_MAX, int(data.get("focus_value", 125))))
        print("Loaded levels: Bright %+.0f, Contrast %.2f, Focus %s" %
              (brightness, contrast, "auto" if focus_auto else str(focus_value)))
    except Exception:
        brightness, contrast = 0.0, 1.0

# Manual camera focus (Logitech C920). Verified live on the Pi:
# focus_absolute is 0..250 step 5, and the autofocus bool is exposed as
# focus_automatic_continuous on this firmware (some builds call it
# focus_auto, so the name is probed once at startup and cached).
# OpenCV cannot reach these controls, so we shell out to v4l2-ctl,
# which works fine while the device is streaming. Keys: '+'/'=' = focus
# farther (up), '-' = closer (down), 'f' = back to autofocus. State
# persists in levels.json.
FOCUS_DEVICE = "/dev/video0"   # C920 capture node (video1 is metadata)
FOCUS_MIN, FOCUS_MAX, FOCUS_STEP = 0, 250, 5
focus_auto = True
focus_value = 125
_af_ctrl = None  # detected autofocus control name (probed at startup)

def _v4l2(args):
    """Run v4l2-ctl with the given args. Returns (ok, combined output).
    Never raises; failures are logged to log.txt instead."""
    cmd = ["v4l2-ctl", "-d", FOCUS_DEVICE] + args
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=3)
        out = r.stdout.decode(errors="replace").strip() if r.stdout else ""
        return r.returncode == 0, out
    except FileNotFoundError:
        log.write("Focus: v4l2-ctl not installed (sudo apt install v4l-utils)\n")
        log.flush()
    except Exception as e:
        log.write("Focus: v4l2-ctl error: " + str(e) + "\n")
        log.flush()
    return False, ""

def detect_af_control():
    """Probe once which autofocus control name this camera exposes
    (focus_auto vs focus_automatic_continuous). Result is cached in
    _af_ctrl and written to log.txt; None means neither was found."""
    global _af_ctrl
    for name in ("focus_auto", "focus_automatic_continuous"):
        ok, _out = _v4l2(["--get-ctrl", name])
        if ok:
            _af_ctrl = name
    log.write("Focus: autofocus control = " + (_af_ctrl or "NOT FOUND") + "\n")
    log.flush()
    return _af_ctrl

def set_focus_auto(enabled):
    """Set the autofocus control using the detected name; falls back to
    trying both names if detection never ran or found nothing."""
    names = [_af_ctrl] if _af_ctrl else ["focus_auto", "focus_automatic_continuous"]
    for name in names:
        ok, out = _v4l2(["--set-ctrl", "%s=%d" % (name, 1 if enabled else 0)])
        if ok:
            return True
    log.write("Focus: autofocus control rejected (name=" + str(names) + ")\n")
    log.flush()
    return False

def read_focus_value():
    """Read the camera's current focus_absolute (best effort: while AF
    is on the control is 'inactive', but the camera usually still tracks
    the lens position there, so manual mode can start from it)."""
    ok, out = _v4l2(["--get-ctrl", "focus_absolute"])
    if not ok:
        return None
    m = re.search(r"value=(\d+)", out)
    return int(m.group(1)) if m else None

def apply_focus():
    """Push the current focus state to the camera (manual value with AF
    off, or AF back on). Returns True when the camera accepted it."""
    if focus_auto:
        return set_focus_auto(True)
    # AF off must take effect for focus_absolute to matter; send both in
    # one command when the AF control name is known.
    if _af_ctrl:
        ok, out = _v4l2(["--set-ctrl", "%s=0,focus_absolute=%d" % (_af_ctrl, focus_value)])
        if ok:
            return True
        log.write("Focus: combined AF-off+value rejected: " + out + "\n")
        log.flush()
    if not set_focus_auto(False):
        return False
    ok, out = _v4l2(["--set-ctrl", "focus_absolute=%d" % focus_value])
    if not ok:
        log.write("Focus: focus_absolute rejected: " + out + "\n")
        log.flush()
    return ok

def bump_focus(delta):
    """+/- keys: step manual focus by FOCUS_STEP, clamped to the C920
    range. First manual press disables autofocus, starting from wherever
    autofocus had parked the lens so the transition is seamless."""
    global focus_auto, focus_value
    if focus_auto:
        focus_auto = False
        cur = read_focus_value()
        if cur is not None:
            focus_value = max(FOCUS_MIN, min(FOCUS_MAX, cur))
        print("Focus: manual (autofocus off, value %d)" % focus_value)
    focus_value = max(FOCUS_MIN, min(FOCUS_MAX, focus_value + delta))
    if apply_focus():
        print("Focus: %d%s" % (focus_value, " (max)" if focus_value == FOCUS_MAX else (" (min)" if focus_value == FOCUS_MIN else "")))
    else:
        print("Focus: camera rejected change (see log.txt)")
    save_levels()

def toggle_focus_auto():
    """'f' key: hand focus back to the camera's autofocus."""
    global focus_auto
    focus_auto = not focus_auto
    if focus_auto:
        print("Focus: autofocus on")
    else:
        print("Focus: manual at %d" % focus_value)
    apply_focus()
    save_levels()

load_levels()
# Probe the autofocus control name once at startup (logged to log.txt),
# then if manual focus was persisted, hand it to the camera right away
# so the view stays stable across restarts (autofocus default = do nothing).
detect_af_control()
if not focus_auto:
    apply_focus()

def capture_worker():
    """Reads and processes frames off the display thread, as fast as the
    camera allows. Only the newest finished frame is kept, so slow frames
    are dropped instead of queueing up.
    """
    next_t = time.monotonic()
    err_count = 0
    last_err_log = 0.0
    while not stop_event.is_set():
        t0 = time.monotonic()
        try:
            ret, frame = vid.read()
        except Exception as e:
            log.write("Exception during read: " + str(e) + '\n')
            log.flush()
            fatal["msg"] = str(e)
            stop_event.set()
            return
        if not ret or frame is None:
            time.sleep(0.01)
            continue
        h, w = frame.shape[:2]
        if (w, h) != (internal_width, internal_height):
            frame = cv2.resize(frame, (internal_width, internal_height), interpolation=cv2.INTER_LINEAR)
        out = frame
        try:
            mb = mask_blend
            if mb is not None:
                # Per-pixel alpha blend in uint16 fixed point (NEON-optimized):
                # out = (frame*(255-a) + mask*a) / 255
                mask_rgb16, a3, inv3 = mb
                f16 = frame.astype(np.uint16)
                t1 = cv2.multiply(f16, inv3)
                t2 = cv2.multiply(mask_rgb16, a3)
                out = cv2.convertScaleAbs(cv2.add(t1, t2), alpha=1.0 / 255.0)
        except Exception as e:
            # Never let a blend error kill the worker thread (silent gray
            # screen). Fall back to the raw frame and log the error.
            err_count += 1
            if err_count <= 5 or time.monotonic() - last_err_log > 2.0:
                last_err_log = time.monotonic()
                log.write("Frame blend error (" + str(err_count) + "x): " + str(e) + '\n')
                log.flush()
                print("Frame blend error: " + str(e))
        # Live brightness/contrast (keys W/S/A/D/R), applied after the mask
        # blend on the full internal-resolution frame
        if brightness != 0.0 or contrast != 1.0:
            out = cv2.convertScaleAbs(out, alpha=contrast, beta=brightness)
        with frame_lock:
            latest_frame["img"] = out
            latest_frame["gen"] += 1
        render_ms["v"] = (time.monotonic() - t0) * 1000.0
        # Pace the worker to the target FPS so a faster camera does not waste CPU
        next_t = max(next_t, t0) + 1.0 / FPS
        delay = next_t - time.monotonic()
        if delay > 0:
            time.sleep(delay)

_x11_display = None

def _define_blank_cursor(x11):
    """Define a blank 1x1 cursor on the root window, trying the
    available libX11 cursor-creation paths in turn. Returns the open
    display on success, None otherwise. Never raises: every symbol is
    probed before use, because some libX11 builds (e.g. Fedora 45's
    1.8.13) do not export XCreateBitmapCursor.
    """
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XDefaultRootWindow.restype = ctypes.c_void_p
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XFreePixmap.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    x11.XDefineCursor.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    dpy = x11.XOpenDisplay(None)
    if not dpy:
        log.write("Cursor hide: XOpenDisplay failed (DISPLAY=" + str(os.environ.get("DISPLAY")) + ")\n")
        log.flush()
        return None
    root = x11.XDefaultRootWindow(dpy)
    # 1x1 all-zero bitmap: source and mask both blank => fully transparent
    # pixel. (XCreateBitmapFromData returns a 1-plane Pixmap.)
    bitmap = None
    if hasattr(x11, "XCreateBitmapFromData"):
        x11.XCreateBitmapFromData.restype = ctypes.c_void_p
        x11.XCreateBitmapFromData.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
        bitmap = x11.XCreateBitmapFromData(dpy, root, b"\x00", 1, 1)
    cursor = None
    if bitmap and hasattr(x11, "XCreateBitmapCursor"):
        # Preferred path: core XCreateBitmapCursor (most libX11 builds,
        # including Raspberry Pi OS).
        x11.XCreateBitmapCursor.restype = ctypes.c_void_p
        x11.XCreateBitmapCursor.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        cursor = x11.XCreateBitmapCursor(dpy, root, bitmap, bitmap, 0, 0)
        x11.XFreePixmap(dpy, bitmap)
    elif bitmap and hasattr(x11, "XCreatePixmapCursor"):
        # Fallback for builds without XCreateBitmapCursor: the 1-plane
        # pixmap doubles as source and mask.
        class _XColor(ctypes.Structure):
            _fields_ = [("pixel", ctypes.c_ulong), ("red", ctypes.c_ushort),
                        ("green", ctypes.c_ushort), ("blue", ctypes.c_ushort),
                        ("flags", ctypes.c_byte)]
        fg = _XColor()   # black — unused anyway, mask=0 is transparent
        bg = _XColor()
        bg.pixel = 0xFFFFFFFF
        x11.XCreatePixmapCursor.restype = ctypes.c_void_p
        x11.XCreatePixmapCursor.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                            ctypes.c_void_p, ctypes.POINTER(_XColor),
                                            ctypes.POINTER(_XColor), ctypes.c_uint, ctypes.c_uint]
        cursor = x11.XCreatePixmapCursor(dpy, root, bitmap, bitmap,
                                         ctypes.byref(fg), ctypes.byref(bg), 0, 0)
        x11.XFreePixmap(dpy, bitmap)
    if not cursor:
        log.write("Cursor hide: no working cursor-creation path in this libX11 (bitmap=" + str(bool(bitmap)) + ")\n")
        log.flush()
        return None
    # XDefineCursor is void; a bad cursor would surface via the X error
    # handler, not a return value.
    x11.XDefineCursor(dpy, root, cursor)
    return dpy

def hide_cursor():
    """Define a blank 1x1 cursor on the X root window so the pointer is
    invisible on this kiosk display.

    The mouse does nothing here (mask switching is keys 1-5), so a
    permanently hidden cursor is the correct behavior, and it survives
    whatever happens to unclutter (never started, thrashing, jitter
    re-arm). ctypes + libX11 only, no new dependency.

    The display connection must stay open for the process lifetime: the
    X server frees a client's resources (including this cursor) when the
    client disconnects, and windows then revert to the default cursor.
    Process exit closes the connection and restores the normal cursor.

    Purely cosmetic: any failure (missing library, missing symbols, no
    display) is logged and the app continues with a visible cursor.
    """
    global _x11_display
    try:
        x11 = ctypes.CDLL("libX11.so.6")
    except OSError:
        log.write("Cursor hide: libX11.so.6 not found\n")
        log.flush()
        return
    try:
        dpy = _define_blank_cursor(x11)
    except Exception as e:
        log.write("Cursor hide: unexpected error (" + str(e) + "); continuing with visible cursor\n")
        log.flush()
        return
    if dpy is None:
        return
    _x11_display = dpy
    log.write("Cursor hide: blank cursor defined on root window (opt out: --show-cursor)\n")
    log.flush()

win_name = "Harmonograph"
cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
cv2.resizeWindow(win_name, 1920, 1080)
# Borderless fullscreen on X11 (removes the title bar via override-redirect)
cv2.setWindowProperty(win_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
if not show_cursor:
    hide_cursor()

fps_visible = False
last_shown_gen = 0
last_display_t = None
ema_fps = 0.0

def run_display():
    """Display thread: show the newest processed frame at the target rate.

    cv2.imshow + waitKey replaces the Tkinter PhotoImage/X path entirely.
    """
    global fps_visible, last_shown_gen, last_display_t, ema_fps
    while not stop_event.is_set():
        if fatal["msg"] is not None:
            print("Camera error: " + fatal["msg"])
            break
        now = time.monotonic()
        with frame_lock:
            img = latest_frame["img"]
            gen = latest_frame["gen"]
        if img is not None and gen != last_shown_gen:
            last_shown_gen = gen
            if last_display_t is not None:
                inst = 1.0 / max(0.001, now - last_display_t)
                ema_fps = inst if ema_fps == 0.0 else ema_fps * 0.9 + inst * 0.1
            last_display_t = now
            if fps_visible:
                text = "FPS: %.1f  (%.0f ms/frame)" % (ema_fps, render_ms["v"])
                cv2.putText(img, text, (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 255), 4, cv2.LINE_AA)
                cv2.putText(img, text, (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (255, 255, 255), 2, cv2.LINE_AA)
                levels = "Bright: %+.0f  Contrast: %.2f" % (brightness, contrast)
                cv2.putText(img, levels, (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3, cv2.LINE_AA)
                cv2.putText(img, levels, (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 1, cv2.LINE_AA)
                focus_txt = "Focus: %s" % ("auto" if focus_auto else str(focus_value))
                cv2.putText(img, focus_txt, (30, 160), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3, cv2.LINE_AA)
                cv2.putText(img, focus_txt, (30, 160), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow(win_name, img)
        key = cv2.waitKey(FRAME_DELAY_MS) & 0xFF
        if key == 27:  # Esc
            break
        elif key == ord('1'):
            changeImage(1)
        elif key == ord('2'):
            changeImage(2)
        elif key == ord('3'):
            changeImage(3)
        elif key == ord('4'):
            changeImage(4)
        elif key == ord('5'):
            fps_visible = not fps_visible
        elif key == ord('w'):
            bump_brightness(10)
        elif key == ord('s'):
            bump_brightness(-10)
        elif key == ord('a'):
            bump_contrast(-0.1)
        elif key == ord('d'):
            bump_contrast(0.1)
        elif key == ord('r'):
            reset_levels()
        elif key == ord('+') or key == ord('='):
            bump_focus(+FOCUS_STEP)
        elif key == ord('-') or key == ord('_'):
            bump_focus(-FOCUS_STEP)
        elif key == ord('f'):
            toggle_focus_auto()
    cv2.destroyAllWindows()

worker_thread = threading.Thread(target=capture_worker, daemon=True)
worker_thread.start()

run_display()
cleanup_and_exit()
