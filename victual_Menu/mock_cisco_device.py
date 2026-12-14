import socket
import threading
import time
import paramiko

HOST = "127.0.0.1"
SSH_PORT = 2222
VALID_USER = "admin"
VALID_PASS = "cisco123"
HOSTNAME = "Cat9K-Live-Lab"

# Stateful running-config so real Netmiko pushes actually update the switch!
STATE = {
    "vlans": {
        "1": "default",
        "10": "STAFF_LAN",
        "20": "GUEST_WIFI",
    },
    "interfaces": {
        "GigabitEthernet0/0/0": {"ip": "unassigned", "mode": "trunk", "vlan": "1,10,20", "status": "up"},
        "GigabitEthernet0/0/1": {"ip": "127.0.0.1", "mode": "routed", "vlan": "none", "status": "up"},
        "GigabitEthernet0/0/2": {"ip": "unassigned", "mode": "access", "vlan": "10", "status": "up"},
        "GigabitEthernet0/0/3": {"ip": "unassigned", "mode": "access", "vlan": "20", "status": "up"},
    },
}

def render_running_config() -> str:
    lines = [
        "Building configuration...",
        "Current configuration : 1420 bytes",
        "!",
        "version 17.9",
        f"hostname {HOSTNAME}",
        "!",
    ]
    for vid, vname in sorted(STATE["vlans"].items(), key=lambda x: int(x[0])):
        lines.append(f"vlan {vid}")
        lines.append(f" name {vname}")
        lines.append("!")
    for ifname, cfg in STATE["interfaces"].items():
        lines.append(f"interface {ifname}")
        if cfg["ip"] != "unassigned":
            lines.append(f" ip address {cfg['ip']} 255.255.255.0")
        elif cfg["mode"] == "trunk":
            lines.append(" switchport trunk encapsulation dot1q")
            lines.append(" switchport mode trunk")
            lines.append(f" switchport trunk allowed vlan {cfg['vlan']}")
        else:
            lines.append(" switchport mode access")
            lines.append(f" switchport access vlan {cfg['vlan']}")
        lines.append("!")
    lines.append("end")
    return "\r\n".join(lines)

def handle_ios_command(cmd: str, mode: list) -> str:
    """Executes real Cisco IOS-XE CLI commands and mutates STATE in config mode."""
    c = cmd.strip()
    if not c:
        return ""

    # Mode transitions
    if c in ("enable", "en"):
        mode[0] = "priv"
        return ""
    if c in ("configure terminal", "conf t"):
        mode[0] = "config"
        return "Enter configuration commands, one per line.  End with CNTL/Z."
    if c == "end":
        mode[0] = "priv"
        return ""
    if c == "exit":
        if mode[0] in ("config-vlan", "config-if"):
            mode[0] = "config"
        elif mode[0] == "config":
            mode[0] = "priv"
        return ""

    # Configuration commands
    if mode[0].startswith("config"):
        if c.startswith("vlan "):
            vid = c.split()[1]
            STATE["vlans"].setdefault(vid, f"VLAN_{vid}")
            mode[0] = "config-vlan"
            mode[1] = vid
            return ""
        if mode[0] == "config-vlan" and c.startswith("name "):
            STATE["vlans"][mode[1]] = c.split(maxsplit=1)[1]
            if c.startswith("ip access-list") or "deny ip host" in c or c.startswith("permit ip"):
                return ""


        if c.startswith("interface "):
            ifname = c.split(maxsplit=1)[1]
            STATE["interfaces"].setdefault(ifname, {"ip": "unassigned", "mode": "access", "vlan": "1", "status": "up"})
            mode[0] = "config-if"
            mode[1] = ifname
            return ""
        if mode[0] == "config-if":
            if c.startswith("switchport access vlan "):
                STATE["interfaces"][mode[1]]["mode"] = "access"
                STATE["interfaces"][mode[1]]["vlan"] = c.split()[-1]
            elif c.startswith("switchport trunk allowed vlan add "):
                vid = c.split()[-1]
                cur = STATE["interfaces"][mode[1]]["vlan"]
                if vid not in cur.split(","):
                    STATE["interfaces"][mode[1]]["vlan"] = f"{cur},{vid}"
            return ""
        return ""

    # Show commands
    if c.startswith("terminal length") or c.startswith("terminal width"):
        return ""
    if c == "show running-config":
        return render_running_config()
    if c in ("write memory", "wr", "copy running-config startup-config"):
        return "Building configuration...\r\n[OK]"
    if c == "show ip interface brief":
        out = ["Interface              IP-Address      OK? Method Status                Protocol"]
        for ifname, cfg in STATE["interfaces"].items():
            out.append(f"{ifname:<22} {cfg['ip']:<15} YES manual {cfg['status']:<21} up")
        return "\r\n".join(out)
    if c == "show ip arp":
        return (
            "Protocol  Address          Age (min)  Hardware Addr   Type   Interface\r\n"
            "Internet  192.168.10.25           4   001a.2b3c.4d01  ARPA   GigabitEthernet0/0/2\r\n"
            "Internet  192.168.10.26          11   001a.2b3c.4d02  ARPA   GigabitEthernet0/0/2\r\n"
            "Internet  192.168.20.15           2   001a.2b3c.4d03  ARPA   GigabitEthernet0/0/3"
        )
    if c == "show ip route":
        return (
            "Codes: C - connected, S - static\r\n"
            "S*    0.0.0.0/0 [1/0] via 10.10.20.1\r\n"
            "C     192.168.10.0/24 is directly connected, GigabitEthernet0/0/2\r\n"
            "C     192.168.20.0/24 is directly connected, GigabitEthernet0/0/3"
        )
    if c.startswith("show version"):
        return f"Cisco IOS XE Software, Version 17.09.04a\r\n{HOSTNAME} uptime is 14 days, 6 hours, 22 minutes"
    if c == "show vlan brief":
        out = ["VLAN Name                             Status    Ports", "---- -------------------------------- --------- -------------------------------"]
        for vid, vname in sorted(STATE["vlans"].items(), key=lambda x: int(x[0])):
            out.append(f"{vid:<4} {vname:<32} active    Gi0/0/2")
        return "\r\n".join(out)

    return f"% Invalid input detected at '^' marker for: {c}"

def get_prompt(mode: list) -> str:
    if mode[0] == "priv":
        return f"{HOSTNAME}#"
    if mode[0] == "config":
        return f"{HOSTNAME}(config)#"
    if mode[0] == "config-vlan":
        return f"{HOSTNAME}(config-vlan)#"
    if mode[0] == "config-if":
        return f"{HOSTNAME}(config-if)#"
    return f"{HOSTNAME}>"

class MockCiscoSSHServer(paramiko.ServerInterface):
    def __init__(self):
        self.event = threading.Event()

    def check_channel_request(self, kind, chanid):
        return paramiko.OPEN_SUCCEEDED if kind == "session" else paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_auth_password(self, username, password):
        if username == VALID_USER and password == VALID_PASS:
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_shell_request(self, channel):
        self.event.set()
        return True

    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        return True

def handle_client(client_sock, host_key):
    transport = paramiko.Transport(client_sock)
    transport.add_server_key(host_key)
    server = MockCiscoSSHServer()
    try:
        transport.start_server(server=server)
        chan = transport.accept(20)
        if chan is None:
            return
        server.event.wait(10)

        mode = ["priv", ""]
        chan.send(f"\r\n{get_prompt(mode)}")
        buf = ""

        while True:
            data = chan.recv(1024)
            if not data:
                break
            text = data.decode("utf-8", errors="ignore")
            for ch in text:
                if ch in ("\r", "\n"):
                    cmd = buf.strip()
                    buf = ""
                    if cmd:
                        chan.send(cmd + "\r\n")
                        if cmd in ("quit", "logout"):
                            chan.close()
                            return
                        resp = handle_ios_command(cmd, mode)
                        if resp:
                            chan.send(resp + "\r\n")
                    else:
                        chan.send("\r\n")
                    chan.send(get_prompt(mode))
                elif ch in ("\x7f", "\b"):
                    buf = buf[:-1]
                else:
                    buf += ch

    except Exception:
        pass
    finally:
        transport.close()

if __name__ == "__main__":
    host_key = paramiko.RSAKey.generate(2048)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, SSH_PORT))
    sock.listen(10)
    print(f"[LIVE CISCO SSH LAB] Listening on {HOST}:{SSH_PORT} (User: {VALID_USER} / Pass: {VALID_PASS})")
    while True:
        client, addr = sock.accept()
        threading.Thread(target=handle_client, args=(client, host_key), daemon=True).start()
