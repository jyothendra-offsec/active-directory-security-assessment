"""Send real packets through config/router.nft using Linux network namespaces.

Run on any Linux machine: sudo python3 tests/test_router_policy.py
Needs root, iproute2 and nftables. The host firewall is not touched: the rules
load inside a temporary namespace that is deleted on exit.

This tests the router policy only. The endpoints are plain sockets, not Windows.
"""
from pathlib import Path
import json, os, re, signal, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "config/router.nft"
NODES = {n["name"]: n for n in json.loads((ROOT / "config/topology.json").read_text())["nodes"]}
TAG = f"adlab{os.getpid()}"
FW = f"{TAG}-FW01"

# source, target, port, expected to connect
CASES = [
    ("WS01", "DC01", 53, True), ("WS01", "DC01", 88, True), ("WS01", "DC01", 445, True),
    ("SRV01", "DC01", 389, True), ("AUDIT01", "DC01", 88, True),
    ("WS01", "DC01", 3389, False), ("WS01", "DC01", 5985, False),
    ("WS01", "SRV01", 445, False), ("WS01", "SRV01", 3389, False), ("WS01", "SRV01", 5985, False),
    ("AUDIT01", "SRV01", 445, False), ("SRV01", "WS01", 445, False), ("DC01", "SRV01", 445, False),
]
# Same rule text as docs/LAB-SETUP.md, section 5.
EXCEPTION = "ip saddr 10.77.30.50 ip daddr 10.77.20.20 tcp dport 445 counter accept"

LISTENER = """
import select, socket, sys
socks = []
for port in map(int, sys.argv[1:]):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', port)); s.listen(); socks.append(s)
print('ready', flush=True)
while True:
    for s in select.select(socks, [], [])[0]: s.accept()[0].close()
"""
CONNECT = """
import socket, sys
s = socket.socket(); s.settimeout(0.7)
sys.exit(0 if s.connect_ex((sys.argv[1], int(sys.argv[2]))) == 0 else 1)
"""
UDP_BURST = """
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for _ in range(int(sys.argv[2])): s.sendto(b'x', (sys.argv[1], 9999))
"""

failures = 0


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def inside(ns, *cmd):
    return run("ip", "netns", "exec", ns, *cmd)


def connects(source, target, port):
    cmd = ["ip", "netns", "exec", f"{TAG}-{source}", sys.executable, "-c", CONNECT, NODES[target]["ip"], str(port)]
    return subprocess.run(cmd).returncode == 0


def report(label, expected, observed):
    global failures
    failures += expected != observed
    print(f"{'PASS' if expected == observed else 'FAIL'}  {label:<34} expected {expected!s:<8} observed {observed}")


def word(ok):
    return "open" if ok else "blocked"


def dropped():
    """Packets counted by the final drop rule."""
    rules = inside(FW, "nft", "list", "chain", "inet", "lab", "forward")
    return int(re.findall(r"counter packets (\d+) bytes \d+ drop", rules)[-1])


def build():
    run("ip", "netns", "add", FW)
    inside(FW, "ip", "link", "set", "lo", "up")
    bridges = {}
    for i, (name, node) in enumerate(NODES.items()):
        ns, net = f"{TAG}-{name}", node["network"]
        run("ip", "netns", "add", ns)
        inside(ns, "ip", "link", "set", "lo", "up")
        if net not in bridges:
            bridges[net] = f"br{len(bridges)}"
            inside(FW, "ip", "link", "add", bridges[net], "type", "bridge")
            inside(FW, "ip", "addr", "add", node["gateway"] + "/24", "dev", bridges[net])
            inside(FW, "ip", "link", "set", bridges[net], "up")
        run("ip", "link", "add", "eth0", "netns", ns, "type", "veth", "peer", "name", f"p{i}", "netns", FW)
        inside(FW, "ip", "link", "set", f"p{i}", "master", bridges[net], "up")
        inside(ns, "ip", "addr", "add", node["ip"] + "/24", "dev", "eth0")
        inside(ns, "ip", "link", "set", "eth0", "up")
        inside(ns, "ip", "route", "add", "default", "via", node["gateway"])
    inside(FW, "sysctl", "-qw", "net.ipv4.ip_forward=1")


def main():
    if os.geteuid() != 0:
        sys.exit("Run as root: network namespaces need it.")
    # Exit normally on these signals so the cleanup below still runs.
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda number, _: sys.exit(128 + number))
    servers = []
    try:
        build()
        for name in NODES:
            ports = sorted({p for _, target, p, _ in CASES if target == name})
            if ports:
                p = subprocess.Popen(["ip", "netns", "exec", f"{TAG}-{name}", sys.executable, "-c", LISTENER,
                                      *map(str, ports)], stdout=subprocess.PIPE, text=True)
                servers.append(p)
                p.stdout.readline()

        print("1. No firewall loaded: every listener must answer")
        report("all test paths", "open", word(all(connects(s, t, p) for s, t, p, _ in CASES)))

        print("\n2. config/router.nft loaded")
        inside(FW, "nft", "-f", str(RULES))
        for s, t, p, ok in CASES:
            report(f"{s} -> {t} tcp/{p}", word(ok), word(connects(s, t, p)))

        print("\n3. Drop counter during a burst of 200 blocked packets")
        before = dropped()
        inside(f"{TAG}-WS01", sys.executable, "-c", UDP_BURST, NODES["SRV01"]["ip"], "200")
        time.sleep(0.3)
        report("packets counted", 200, dropped() - before)

        print("\n4. Temporary exception from LAB-SETUP section 5")
        inside(FW, "nft", "insert", "rule", "inet", "lab", "forward", *EXCEPTION.split())
        report("AUDIT01 -> SRV01 tcp/445", "open", word(connects("AUDIT01", "SRV01", 445)))
        report("WS01 -> SRV01 tcp/445", "blocked", word(connects("WS01", "SRV01", 445)))
        inside(FW, "nft", "-f", str(RULES))
        report("AUDIT01 -> SRV01 after reload", "blocked", word(connects("AUDIT01", "SRV01", 445)))
    finally:
        for p in servers:
            p.terminate()
            p.wait()
        for name in (*NODES, "FW01"):
            subprocess.run(["ip", "netns", "del", f"{TAG}-{name}"], capture_output=True)
    print(f"\n{failures} failed" if failures else "\nAll checks passed")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
