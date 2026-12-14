import platform
import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

def probe_tcp_socket(ip: str, port: int, timeout: float = 1.2) -> tuple[bool, float]:
    """Fast TCP 3-way handshake probe (returns is_open, latency_ms)."""
    start = time.perf_counter()
    try:
        with socket.create_connection((ip, int(port)), timeout=timeout):
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            return True, elapsed_ms
    except Exception:
        return False, 0.0

def probe_icmp_burst(ip: str, count: int = 2) -> tuple[bool, float, float]:
    """Fast 2-packet ICMP echo check (max 1s wait per packet)."""
    is_win = platform.system().lower() == "windows"
    cmd = ["ping", "-n", str(count), "-w", "1000", ip] if is_win else ["ping", "-c", str(count), "-W", "1", ip]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
        out = proc.stdout

        loss_match = re.search(r"(\d+)%\s*(packet\s*)?loss", out, re.IGNORECASE)
        loss_pct = float(loss_match.group(1)) if loss_match else (0.0 if proc.returncode == 0 else 100.0)

        avg_ms = 0.0
        if is_win:
            m = re.search(r"Average\s*=\s*(\d+)ms", out, re.IGNORECASE)
            if m:
                avg_ms = float(m.group(1))
        else:
            m = re.search(r"=\s*[\d.]+/([\d.]+)/", out)
            if m:
                avg_ms = round(float(m.group(1)), 2)

        return (loss_pct < 100.0), avg_ms, loss_pct
    except Exception:
        return False, 0.0, 100.0

def check_single_link(link) -> dict:
    """Combines TCP socket handshake + ICMP burst to score real link health."""
    tcp_ok, tcp_ms = probe_tcp_socket(link.target_ip, link.tcp_port)
    icmp_ok, icmp_ms, loss_pct = probe_icmp_burst(link.target_ip, count=2)

    if tcp_ok or icmp_ok:
        latency = icmp_ms if icmp_ms > 0 else tcp_ms
        effective_loss = 0.0 if tcp_ok and loss_pct == 100.0 else loss_pct
        status = "WARNING" if (effective_loss > 0 or latency > 180.0) else "HEALTHY"
        proto_note = f"TCP:{link.tcp_port} OK" if tcp_ok else "ICMP OK"
        line_text = f"{link.branch_name} ({link.target_ip}) | LATENCY: {latency:.2f} ms | {proto_note} | ACTIVE"
    else:
        latency = 0.0
        effective_loss = 100.0
        status = "DOWN"
        line_text = f"{link.branch_name} ({link.target_ip}) | LOSS: 100% | TCP:{link.tcp_port} TIMEOUT | DOWN"

    return {
        "id": link.id,
        "branch_name": link.branch_name,
        "target_ip": link.target_ip,
        "status": status,
        "latency_ms": latency,
        "packet_loss_pct": effective_loss,
        "line_text": line_text,
    }

def poll_all_workspace_links(links_queryset) -> list[dict]:
    """Polls all monitored links concurrently."""
    links = list(links_queryset)
    if not links:
        return []

    with ThreadPoolExecutor(max_workers=min(12, len(links))) as pool:
        results = list(pool.map(check_single_link, links))

    res_map = {r["id"]: r for r in results}
    for link in links:
        r = res_map[link.id]
        was_down = link.status == "DOWN"
        link.status = r["status"]
        link.latency_ms = r["latency_ms"]
        link.packet_loss_pct = r["packet_loss_pct"]
        if r["status"] == "DOWN" and not was_down:
            link.alarm_acknowledged = False
        link.save(update_fields=["status", "latency_ms", "packet_loss_pct", "alarm_acknowledged", "updated_at"])

    return results
