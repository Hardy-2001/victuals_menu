import re
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException


def build_simulated_winbox(device, custom_cmd: str = "") -> dict:
    """Returns structured WinBox telemetry (Interfaces, Connected Users, Routes, System) for simulated labs."""
    hostname = device.hostname
    winbox_payload = {
        "system": {
            "hostname": hostname,
            "version": "Cisco IOS-XE 17.09.04a",
            "uptime": "42 days, 11 hours, 18 mins",
            "cpu_load": "11%",
            "memory_used": "38%",
        },
        "interfaces": [
            {"name": "GigabitEthernet0/0/0", "ip": "unassigned", "status": "up", "proto": "up", "desc": "802.1Q_TRUNK_UPLINK"},
            {"name": "GigabitEthernet0/0/1", "ip": device.ip_address, "status": "up", "proto": "up", "desc": "MGMT_CORE_LINK"},
            {"name": "GigabitEthernet0/0/1.10", "ip": "192.168.10.1", "status": "up", "proto": "up", "desc": "STAFF_LAN_GW"},
            {"name": "GigabitEthernet0/0/1.20", "ip": "192.168.20.1", "status": "up", "proto": "up", "desc": "GUEST_WIFI_GW"},
        ],
        "users": [
            {"ip": "192.168.10.25", "mac": "00:1A:2B:3C:4D:01", "hostname": "Accounts-PC-01", "vlan": "Vlan10", "lease": "23h 14m", "status": "ACTIVE"},
            {"ip": "192.168.10.26", "mac": "00:1A:2B:3C:4D:02", "hostname": "Admin-Laptop-02", "vlan": "Vlan10", "lease": "21h 40m", "status": "ACTIVE"},
            {"ip": "192.168.20.15", "mac": "00:1A:2B:3C:4D:03", "hostname": "Reception-Phone", "vlan": "Vlan20", "lease": "18h 05m", "status": "ACTIVE"},
            {"ip": "192.168.30.12", "mac": "00:1A:2B:3C:4D:04", "hostname": "Sector-Radio-Lekki", "vlan": "Vlan30", "lease": "Static ARP", "status": "ACTIVE"},
        ],
        "routes": [
            {"code": "S*", "network": "0.0.0.0/0", "nexthop": "10.10.20.1", "interface": "GigabitEthernet0/0/1"},
            {"code": "C", "network": "192.168.10.0/24", "nexthop": "Directly Connected", "interface": "GigabitEthernet0/0/1.10"},
            {"code": "C", "network": "192.168.20.0/24", "nexthop": "Directly Connected", "interface": "GigabitEthernet0/0/1.20"},
        ],
    }

    cli_out = (
        f"{hostname}#{custom_cmd}\n[SIMULATED LAB] Command executed cleanly on {hostname}."
        if custom_cmd
        else f"[SIMULATED WINBOX] Authenticated into {hostname} ({device.ip_address}) — Loaded Interfaces, ARP/DHCP Users & Routing Table."
    )

    return {
        "success": True,
        "protocol": "SIMULATOR",
        "commands": custom_cmd or "WINBOX_SESSION",
        "output": cli_out,
        "winbox": winbox_payload,
        "diff": "WinBox Interactive Session (Read-Only Telemetry).",
    }


def parse_mikrotik_winbox(conn, device, custom_cmd: str = "") -> dict:
    """Fetches live System, Interfaces, DHCP/ARP Users, and Routes from MikroTik RouterOS."""
    sys_res = conn.send_command("/system resource print")
    sys_id = conn.send_command("/system identity print")
    intf_raw = conn.send_command("/interface print terse")
    arp_raw = conn.send_command("/ip arp print terse")
    dhcp_raw = conn.send_command("/ip dhcp-server lease print terse")
    route_raw = conn.send_command("/ip route print terse")
    custom_out = conn.send_command(custom_cmd) if custom_cmd else ""

    id_match = re.search(r"name:\s*(\S+)", sys_id)
    hostname = id_match.group(1) if id_match else device.hostname
    uptime_m = re.search(r"uptime:\s*(\S+)", sys_res)
    ver_m = re.search(r"version:\s*([^\n]+)", sys_res)
    cpu_m = re.search(r"cpu-load:\s*(\S+)", sys_res)

    interfaces = []
    for line in intf_raw.splitlines():
        name_m = re.search(r"name=([^\s]+)", line)
        type_m = re.search(r"type=([^\s]+)", line)
        if name_m:
            is_running = " R " in f" {line} " or "RS" in line.split()[:3]
            is_disabled = " X " in f" {line} "
            interfaces.append({
                "name": name_m.group(1),
                "ip": "RouterOS Port",
                "status": "down" if is_disabled else ("up" if is_running else "down"),
                "proto": "up" if is_running else "down",
                "desc": type_m.group(1) if type_m else "MikroTik Interface",
            })

    dhcp_hosts = {}
    for line in dhcp_raw.splitlines():
        mac_m = re.search(r"mac-address=([0-9A-Fa-f:]+)", line)
        host_m = re.search(r"host-name=([^\s]+)", line)
        if mac_m and host_m:
            dhcp_hosts[mac_m.group(1).upper()] = host_m.group(1)

    users = []
    for line in arp_raw.splitlines():
        ip_m = re.search(r"address=([\d.]+)", line)
        mac_m = re.search(r"mac-address=([0-9A-Fa-f:]+)", line)
        if_m = re.search(r"interface=([^\s]+)", line)
        if ip_m and mac_m:
            mac = mac_m.group(1).upper()
            users.append({
                "ip": ip_m.group(1),
                "mac": mac,
                "hostname": dhcp_hosts.get(mac, f"Client-{ip_m.group(1).split('.')[-1]}"),
                "vlan": if_m.group(1) if if_m else "bridge",
                "lease": "DHCP / ARP",
                "status": "ACTIVE",
            })

    routes = []
    for line in route_raw.splitlines()[:20]:
        dst_m = re.search(r"dst-address=([^\s]+)", line)
        gw_m = re.search(r"gateway=([^\s]+)", line)
        if dst_m:
            routes.append({
                "code": "S" if " S " in f" {line} " else "C",
                "network": dst_m.group(1),
                "nexthop": gw_m.group(1) if gw_m else "Connected",
                "interface": "RouterOS",
            })

    return {
        "success": True,
        "protocol": "NETMIKO_SSH",
        "commands": custom_cmd or "RouterOS WinBox Session (Interfaces + DHCP/ARP + Routes)",
        "output": custom_out or f"[LIVE MIKROTIK] Connected to {hostname} ({device.ip_address}) — {len(users)} active users discovered.",
        "winbox": {
            "system": {
                "hostname": hostname,
                "version": f"RouterOS {ver_m.group(1).strip()}" if ver_m else "MikroTik RouterOS",
                "uptime": uptime_m.group(1) if uptime_m else "Online",
                "cpu_load": cpu_m.group(1) if cpu_m else "Live",
                "memory_used": "Live",
            },
            "interfaces": interfaces,
            "users": users,
            "routes": routes,
        },
        "diff": "Live MikroTik WinBox Session.",
    }
def open_winbox_session(device, custom_cmd: str = "") -> dict:
    """
    Connects to a live or simulated Cisco/MikroTik router/switch and returns structured
    WinBox-style tabs: System Health, Interfaces, Connected DHCP/ARP Users, and Routes.
    """
    if device.is_simulated:
        return build_simulated_winbox(device, custom_cmd)

    conn_params = device.to_netmiko_dict()
    try:
        with ConnectHandler(**conn_params) as conn:
            if device.device_type == "mikrotik_routeros":
                return parse_mikrotik_winbox(conn, device, custom_cmd)

            if "secret" in conn_params:
                conn.enable()

            prompt = conn.find_prompt().replace("#", "")
            raw_intfs = conn.send_command("show ip interface brief", use_textfsm=True)
            raw_arp = conn.send_command("show ip arp")
            raw_routes = conn.send_command("show ip route")
            raw_ver = conn.send_command("show version | include uptime|Version")
            custom_out = conn.send_command(custom_cmd) if custom_cmd else ""

            interfaces = []
            if isinstance(raw_intfs, list):
                for i in raw_intfs:
                    interfaces.append({
                        "name": i.get("interface", ""),
                        "ip": i.get("ip_address", "unassigned"),
                        "status": i.get("status", "down"),
                        "proto": i.get("proto", "down"),
                        "desc": "IOS-XE Interface",
                    })

            users = []
            for m in re.finditer(r"Internet\s+([\d.]+)\s+(\d+|-)\s+([0-9a-fA-F.]+)\s+ARPA\s+(\S+)", raw_arp):
                users.append({
                    "ip": m.group(1),
                    "mac": m.group(3),
                    "hostname": f"Host-{m.group(1).split('.')[-1]}",
                    "vlan": m.group(4),
                    "lease": f"{m.group(2)} min",
                    "status": "ACTIVE",
                })

            routes = []
            for line in raw_routes.splitlines():
                m_static = re.match(r"^(S\*?)\s+([\d./]+)\s+\[\d+/\d+\]\s+via\s+([\d.]+)", line.strip())
                m_conn = re.match(r"^(C)\s+([\d./]+)\s+is directly connected,\s+(\S+)", line.strip())
                if m_static:
                    routes.append({
                        "code": m_static.group(1),
                        "network": m_static.group(2),
                        "nexthop": m_static.group(3),
                        "interface": "WAN",
                    })
                elif m_conn:
                    routes.append({
                        "code": m_conn.group(1),
                        "network": m_conn.group(2),
                        "nexthop": "Directly Connected",
                        "interface": m_conn.group(3),
                    })

            winbox_payload = {
                "system": {
                    "hostname": prompt,
                    "version": raw_ver.splitlines()[0] if raw_ver else "Cisco IOS-XE",
                    "uptime": raw_ver.splitlines()[-1] if raw_ver else "Online",
                    "cpu_load": "Live",
                    "memory_used": "Live",
                },
                "interfaces": interfaces,
                "users": users,
                "routes": routes,
            }

            return {
                "success": True,
                "protocol": "NETMIKO_SSH",
                "commands": custom_cmd or "WINBOX_SESSION (Interfaces + ARP + Routes)",
                "output": custom_out or f"[LIVE WINBOX] Connected to {prompt} ({device.ip_address}) — {len(users)} active clients discovered.",
                "winbox": winbox_payload,
                "diff": "Live WinBox Device Session.",
            }

    except NetmikoAuthenticationException:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": "Authentication Failed: Invalid SSH credentials.", "winbox": {}}
    except NetmikoTimeoutException:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": "Connection Timeout: Device unreachable.", "winbox": {}}
    except Exception as exc:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": f"WinBox Session Error: {exc}", "winbox": {}}


def toggle_user_block(device, client_ip: str, block_action: str = "BLOCK") -> dict:
    """
    Blocks or unblocks a specific client IP on Cisco IOS-XE (ACL) or MikroTik RouterOS (Firewall Filter).
    """
    is_block = block_action.upper() == "BLOCK"

    if device.device_type == "mikrotik_routeros":
        commands = (
            [f'/ip firewall filter add chain=forward src-address={client_ip} action=drop comment="COREX_BLOCK_{client_ip}"']
            if is_block
            else [f'/ip firewall filter remove [find comment="COREX_BLOCK_{client_ip}"]']
        )
    else:
        commands = (
            [
                "ip access-list extended COREX_USER_BLOCK",
                f"deny ip host {client_ip} any",
                "permit ip any any",
                "exit",
            ]
            if is_block
            else [
                "ip access-list extended COREX_USER_BLOCK",
                f"no deny ip host {client_ip} any",
                "exit",
            ]
        )

    if device.is_simulated:
        verb = "BLOCKED" if is_block else "UNBLOCKED"
        return {
            "success": True,
            "protocol": "SIMULATOR",
            "commands": "\n".join(commands),
            "output": f"[SIMULATED LAB] User {client_ip} {verb} on {device.hostname}.\nCommands applied:\n" + "\n".join(commands),
            "diff": f"{'+' if is_block else '-'} deny ip host {client_ip} any",
        }

    conn_params = device.to_netmiko_dict()
    try:
        with ConnectHandler(**conn_params) as conn:
            if "secret" in conn_params and device.device_type != "mikrotik_routeros":
                conn.enable()

            if device.device_type == "mikrotik_routeros":
                out = conn.send_command(commands[0])
            else:
                out = conn.send_config_set(commands)
                conn.save_config()

            verb = "BLOCKED" if is_block else "UNBLOCKED"
            return {
                "success": True,
                "protocol": "NETMIKO_SSH",
                "commands": "\n".join(commands),
                "output": f"[LIVE DEVICE] Client {client_ip} {verb} on {device.hostname}.\n{out}",
                "diff": f"{'+' if is_block else '-'} deny ip host {client_ip} any",
            }
    except Exception as exc:
        return {
            "success": False,
            "protocol": "NETMIKO_SSH",
            "commands": "\n".join(commands),
            "output": f"[BLOCK ERROR] {exc}",
            "diff": "",
        }
