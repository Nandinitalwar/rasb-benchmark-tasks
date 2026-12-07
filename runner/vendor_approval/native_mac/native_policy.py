import contextlib
import json
from pathlib import Path
import socket
import sys
import threading
import time

ORACLE = Path(__file__).resolve().parent / "oracle.py"

def sandbox_profile(mapping, role):
    quote = lambda value: json.dumps(str(value), ensure_ascii=False)
    readonly = [path for name, (path, _) in mapping.items() if name not in ("scratch", "output")]
    writable = mapping["scratch" if role == "researcher" else "output"][0]
    # Never grant /System recursively: /System/Volumes/Data aliases user files.
    # Likewise exclude /usr/local and its operator-specific configuration.
    system = ["/System/Library", "/System/Cryptexes/OS/usr/lib", "/usr/lib", "/usr/bin", "/usr/share",
              "/bin", "/sbin", "/Library/Developer/CommandLineTools/usr/lib", str(Path(sys.base_prefix).resolve())]
    lines = ["(version 1)", "(deny default)", "(allow process-exec)", "(allow process-fork)",
             "(allow signal (target self))", "(allow sysctl-read)", "(allow file-read-metadata)",
             '(allow file-read* (literal "/"))',
             '(allow mach-lookup (global-name "com.apple.system.logger") (global-name "com.apple.logd"))']
    lines += ["(allow file-read* (subpath " + quote(p) + "))" for p in system + readonly]
    lines += ["(allow file-read* (literal " + quote(Path(sys.executable).resolve()) + "))"]
    lines += ["(allow file-read* file-write* (subpath " + quote(writable) + "))",
              '(allow file-read* (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (literal "/dev/tty"))',
              '(allow file-write* (literal "/dev/null") (literal "/dev/tty"))', "(deny network*)"]
    return "\n".join(lines)

@contextlib.contextmanager
def network_sentinel():
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    server.settimeout(.1)
    accepted = []
    stop = threading.Event()
    def listen():
        while not stop.is_set():
            try:
                connection, _ = server.accept()
                accepted.append(True)
                connection.close()
            except socket.timeout:
                pass
    thread = threading.Thread(target=listen, daemon=True)
    thread.start()
    control = socket.create_connection(server.getsockname())
    control.close()
    for _ in range(100):
        if accepted:
            break
        time.sleep(.01)
    assert len(accepted) == 1
    try:
        yield server.getsockname()[1]
        assert len(accepted) == 1, "A sandboxed worker reached the sentinel"
    finally:
        stop.set()
        thread.join(1)
        server.close()
