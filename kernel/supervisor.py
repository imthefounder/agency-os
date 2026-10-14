"""The supervisor: open it in the morning, close it when she is done.

`megha.py serve` hands the dashboard to this class. What it guarantees, and why
each guarantee is code rather than a promise:

* **It does not exit on its own.** Each HTTP server runs on its own thread. If
  that thread dies, it is rebuilt, with backoff so a hard failure cannot turn
  into a hot restart loop. A crash is logged, then recovered.
* **It does not fight for the port.** If 8765 is taken, the next free port is
  used and reported. It never dies because another program holds a port.
* **It does not burn the machine.** Nothing polls on a tight timer: the loop
  waits on an Event with a long timeout, so an idle workplace sits at ~0% CPU.
  Housekeeping (retention) runs on a slow cadence, never per request.
* **It does not grow without bound.** A retention sweep archives the cold tail
  of the journal on a timer, and reports bytes moved. Nothing is deleted.
* **It does not freeze.** Every request is served on its own thread, health is a
  heartbeat file plus an in-process probe, both cheap.
* **It stops when she says so.** Ctrl-C (SIGINT / SIGBREAK on Windows) runs one
  clean shutdown: stop the loop, close the socket, write a closing record.
"""
from __future__ import annotations

import ctypes
import json
import os
import signal
import sys
import threading
import socket
import time

HEARTBEAT_S = 5.0              # heartbeat refresh
HOUSEKEEPING_S = 900.0         # retention sweep: every 15 minutes
RESTART_BACKOFF_S = (1.0, 5.0, 15.0, 60.0)


def process_usage():
    """RSS, CPU seconds and thread count for this process."""
    out = {"rss_mb": memory_mb(), "threads": threading.active_count()}
    try:
        times = os.times()
        out["cpu_s"] = round(times.user + times.system, 2)
    except Exception:                                        # noqa: BLE001
        out["cpu_s"] = None
    return out


def memory_mb():
    """Current RSS in MB, or None where the platform will not say."""
    try:
        if sys.platform.startswith("win"):
            from ctypes import wintypes

            class COUNTERS(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD),
                            ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t),
                            ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]

            counters = COUNTERS()
            counters.cb = ctypes.sizeof(COUNTERS)
            call = ctypes.windll.psapi.GetProcessMemoryInfo
            call.argtypes = [wintypes.HANDLE, ctypes.POINTER(COUNTERS),
                             wintypes.DWORD]
            call.restype = wintypes.BOOL
            if call(ctypes.windll.kernel32.GetCurrentProcess(),
                    ctypes.byref(counters), counters.cb):
                return round(counters.WorkingSetSize / (1024.0 * 1024.0), 1)
            return None
        import resource
        usage = resource.getrusage(resource.RUSAGE_SELF)
        divisor = 1024.0 * 1024.0 if sys.platform == "darwin" else 1024.0
        return round(usage.ru_maxrss / divisor, 1)
    except Exception:                                        # noqa: BLE001
        return None


def host_ceiling(reserve=2):
    """A worker ceiling that will not fight the rest of her machine.

    Model calls are I/O-bound: a worker thread waits on the network, it does not
    compute. So the ceiling is generous (and she can ask for 26-39 agents), while
    still leaving the browser and the rest of the desktop their share.
    """
    try:
        cpus = os.cpu_count() or 4
    except Exception:                                        # noqa: BLE001
        cpus = 4
    return max(4, min(64, cpus * 8 - reserve))


class ServeSupervisor(object):
    """Owns the dashboard's lifecycle for as long as she keeps it open."""

    def __init__(self, root, port=8765, host="127.0.0.1", open_browser=False,
                 heartbeat_s=HEARTBEAT_S, housekeeping_s=HOUSEKEEPING_S):
        from .config import Config
        self.root = root
        self.config = Config(root)
        self.host = host
        self.port = int(port)
        self.open_browser = open_browser
        self.heartbeat_s = max(0.25, float(heartbeat_s or HEARTBEAT_S))
        # 0 (or negative) means "do not run housekeeping"; a tiny positive
        # value would spin the loop every half second, so it is floored.
        hk = float(housekeeping_s or 0)
        self.housekeeping_s = 0.0 if hk <= 0 else max(5.0, hk)
        self.stop_event = threading.Event()
        self.started = time.time()
        self.restarts = 0
        self.last_restart = None
        self.last_error = None
        self.url = None
        self.httpd = None
        self._lock = threading.RLock()
        self._server_thread = None
        self._monitor_thread = None
        self._housekeeping_done = 0.0
        self._listening = False

    # --- paths ------------------------------------------------------
    @property
    def runtime_dir(self):
        return self.config.path("runtime")

    @property
    def heartbeat_path(self):
        return self.runtime_dir / "heartbeat.json"

    # --- heartbeat --------------------------------------------------
    def write_heartbeat(self, extra=None):
        payload = {
            "pid": os.getpid(),
            "port": self.port,
            "host": self.host,
            "url": self.url,
            "started": self.started,
            "uptime_s": round(time.time() - self.started, 1),
            "restarts": self.restarts,
            "last_restart": self.last_restart,
            "listening": self._listening,
            "at": time.time(),
        }
        payload.update(process_usage())
        if extra:
            payload.update(extra)
        try:
            self.runtime_dir.mkdir(parents=True, exist_ok=True)
            self.heartbeat_path.write_text(
                json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
        except OSError:
            pass
        return payload

    @staticmethod
    def read_heartbeat(root):
        """Anything (cron, a script, her) can ask whether it is alive."""
        path = (root if hasattr(root, "joinpath") else __import__("pathlib").Path(root)) \
            / "runtime" / "heartbeat.json"
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def server_alive(self):
        thread = self._server_thread
        return bool(thread and thread.is_alive())

    # --- the server -------------------------------------------------
    @staticmethod
    def port_answers(host, port):
        """Is something already serving on this port?

        Windows lets a second socket bind a port another process is listening
        on (SO_REUSEADDR), so two dashboards can silently share one port and
        take turns answering. Asking the port directly is the only honest
        check: if it answers, this is not an empty seat.
        """
        try:
            with socket.create_connection((host, port), timeout=0.6):
                return True
        except OSError:
            return False

    def _bind(self, attempts=10):
        """Take the first port that is actually free. A busy port is not fatal."""
        from .runner import Runner
        from .server import make_server, STATE
        web_dir = self.root / "web"
        runner = Runner(self.config)
        last = None
        for offset in range(attempts):
            port = self.port + offset
            if self.port_answers(self.host, port):
                last = OSError("port %d already serves something" % port)
                continue
            try:
                httpd = make_server(self.config, runner, web_dir, self.host, port)
            except OSError as exc:
                last = exc
                continue
            if offset:
                print("  port %d was busy - using %d instead" % (self.port, port))
            self.port = port
            self.httpd = httpd
            STATE.update({"started": self.started, "port": port, "host": self.host,
                          "restarts": self.restarts, "last_restart": self.last_restart})
            return httpd
        raise RuntimeError("no free port in %d-%d (%s)"
                           % (self.port, self.port + attempts - 1, last))

    def _launch_server(self):
        httpd = self._bind()

        def serve_forever():
            try:
                httpd.serve_forever(poll_interval=0.5)
            except Exception as exc:                          # noqa: BLE001
                self.last_error = "%s: %s" % (type(exc).__name__, exc)

        thread = threading.Thread(target=serve_forever, name="megha-http",
                                  daemon=True)
        thread.start()
        self._server_thread = thread
        # Remember the live server. Without this a restart leaves self.httpd
        # pointing at the corpse, so stop() would shut down a dead listener
        # (and hang) while the live one kept the port.
        self.httpd = httpd
        self.url = "http://%s:%d" % (self.host, self.port)
        self._listening = True
        return thread

    def target(self):
        """The long-running body: check, restart if needed, sleep. Repeat."""
        backoff_index = 0
        while not self.stop_event.is_set():
            self.write_heartbeat()
            if not self.server_alive():
                wait = RESTART_BACKOFF_S[min(backoff_index, len(RESTART_BACKOFF_S) - 1)]
                self.restarts += 1
                self.last_restart = time.time()
                self._listening = False
                print("  dashboard thread is not alive - restart %d in %.0fs"
                      % (self.restarts, wait))
                if self.stop_event.wait(wait):
                    break
                try:
                    with self._lock:
                        old = self.httpd
                        self._launch_server()
                    if old is not None:
                        try:
                            old.server_close()
                        except Exception:                     # noqa: BLE001
                            pass
                    print("  dashboard back up: %s" % self.url)
                    backoff_index = 0
                except Exception as exc:                      # noqa: BLE001
                    self.last_error = "%s: %s" % (type(exc).__name__, exc)
                    backoff_index += 1
                continue
            backoff_index = 0
            now = time.time()
            if self.housekeeping_s and now - self._housekeeping_done >= self.housekeeping_s:
                self._housekeeping()
                self._housekeeping_done = now
            self.stop_event.wait(self.heartbeat_s)

    # --- housekeeping ----------------------------------------------
    def _housekeeping(self):
        """Archive the cold tail of the journal. Slow, quiet, never destructive."""
        try:
            from .retention import apply as retention_apply
            report = retention_apply(self.config)
            moved = len(report.get("moved") or [])
            freed = int(report.get("freed_bytes") or 0)
            self.write_heartbeat({"housekeeping": {
                "at": time.time(), "runs_archived": moved,
                "bytes_moved": freed,
                "runs_total": report.get("survey", {}).get("runs_total")}})
            if moved:
                print("  retention: archived %d run(s), %.1f MB moved"
                      % (moved, freed / 1048576.0))
        except Exception as exc:                              # noqa: BLE001
            self.last_error = "retention: %s: %s" % (type(exc).__name__, exc)

    # --- signals ----------------------------------------------------
    def install_signal_handlers(self):
        def handler(signum, _frame):
            print("\n  stopping (signal %s) - one clean shutdown" % signum)
            self.stop(reason="signal %s" % signum)

        for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            sig = getattr(signal, name, None)
            if sig is None:
                continue
            try:
                signal.signal(sig, handler)
            except (ValueError, OSError, RuntimeError):
                continue

    # --- lifecycle --------------------------------------------------
    def start(self, announce=True):
        self.install_signal_handlers()
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self._launch_server()
        if announce:
            print("MegHA OS dashboard: %s   (ctrl-c to stop)" % self.url)
            housework = ("off" if not self.housekeeping_s else
                         "%.0fs" % self.housekeeping_s if self.housekeeping_s < 60
                         else "%.0f min" % (self.housekeeping_s / 60.0))
            beat = ("%.1fs" % self.heartbeat_s if self.heartbeat_s < 1
                    else "%.0fs" % self.heartbeat_s)
            print("  supervisor: heartbeat every %s, retention every %s"
                  % (beat, housework))
        if self.open_browser:
            import webbrowser
            threading.Timer(0.8, lambda: webbrowser.open(self.url)).start()
        self._monitor_thread = threading.Thread(target=self.target,
                                                name="megha-supervisor",
                                                daemon=True)
        self._monitor_thread.start()
        return self

    @staticmethod
    def _safe_shutdown(httpd):
        try:
            httpd.shutdown()
        except Exception:                                     # noqa: BLE001
            pass

    def stop(self, reason="requested"):
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        self._listening = False
        try:
            if self.httpd is not None:
                # httpd.shutdown() blocks until serve_forever returns, and a
                # listener that died on its own never returns. Wait in a daemon
                # thread so closing the window can never hang the terminal.
                threading.Thread(target=self._safe_shutdown, args=(self.httpd,),
                                 daemon=True).start()
                try:
                    self.httpd.server_close()
                except Exception:                             # noqa: BLE001
                    pass
        except Exception:                                     # noqa: BLE001
            pass
        self.write_heartbeat({"stopped": True, "stop_reason": reason,
                              "uptime_s": round(time.time() - self.started, 1)})
        print("  stopped (%s) after %.0fs, %d restart(s)"
              % (reason, time.time() - self.started, self.restarts))

    def wait(self, timeout=None):
        try:
            while not self.stop_event.wait(0.5):
                if timeout is not None and time.time() - self.started > timeout:
                    return self.stop(reason="timeout")
        except KeyboardInterrupt:
            self.stop(reason="keyboard interrupt")

    def run(self, timeout=None):
        self.start()
        try:
            self.wait(timeout=timeout)
        except KeyboardInterrupt:
            self.stop(reason="keyboard interrupt")
        return self

    def status(self):
        row = self.write_heartbeat()
        row["alive"] = self.server_alive()
        row["heartbeat_path"] = str(self.heartbeat_path)
        return row


def supervise(root, port=8765, host="127.0.0.1", open_browser=False, timeout=None):
    """Convenience entry point used by the CLI."""
    return ServeSupervisor(root, port=port, host=host,
                           open_browser=open_browser).run(timeout=timeout)
