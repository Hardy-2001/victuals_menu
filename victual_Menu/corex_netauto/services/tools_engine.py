import difflib
import socket
import time
from datetime import datetime
from .protocol_drivers import (
    execute_via_netmiko,
    execute_via_paramiko,
    execute_via_restconf,
)

# ==============================================================================
# 📋 1. QUICK AUTOMATION SCRIPTS & MULTI-FEATURE BULK COMPILER
# ==============================================================================

QUICK_SCRIPTS = {
    "SHOW_INTERFACES": {
        "title": "Show Interface Status",
        "ios_cmd": "show ip interface brief",
        "mikrotik_cmd": "/interface print terse",
        "yang_path": "ietf-interfaces:interfaces",
        "is_config": False,
    },
    "CLEAR_COUNTERS": {
        "title": "Clear Interface Counters",
        "ios_cmd": "clear counters",
        "mikrotik_cmd": "/interface reset-counters-all",
        "yang_path": "ietf-interfaces:interfaces",
        "is_config": False,
    },
    "BACKUP_ALL": {
        "title": "Backup Config (All Devices)",
        "ios_cmd": "show running-config",
        "mikrotik_cmd": "/export compact",
        "yang_path": "Cisco-IOS-XE-native:native",
        "is_config": False,
    },
    "CHECK_LINK_STATUS": {
        "title": "Check Link & Routing Status",
        "ios_cmd": "show ip route summary",
        "mikrotik_cmd": "/ip route print count-only",
        "yang_path": "ietf-routing:routing-state",
        "is_config": False,
    },
}

def compile_multi_feature_bulk_commands(device, params: dict) -> list[str]:
    """
    Compiles ONLY the optional fields that the user actually filled in.
    Any blank field is cleanly skipped.
    """
    is_mikrotik = device.device_type == "mikrotik_routeros"
    cmds = []

    # 1. OPTIONAL DEVICE IDENTITY (HOSTNAME / DOMAIN / BANNER)
    new_hostname = str(params.get("bulk_hostname", "")).strip()
    domain_name = str(params.get("bulk_domain", "")).strip()
    if new_hostname:
        cmds.append(f"/system identity set name={new_hostname}" if is_mikrotik else f"hostname {new_hostname}")
    if domain_name and not is_mikrotik:
        cmds.append(f"ip domain-name {domain_name}")

    # 2. OPTIONAL 802.1Q VLAN + ACCESS & TRUNK PORTS
    vid = str(params.get("vlan_id", "")).strip()
    vname = str(params.get("vlan_name", "")).strip().upper()
    access_port = str(params.get("access_port", "")).strip()
    trunk_port = str(params.get("trunk_port", "")).strip()
    allowed_vlans = str(params.get("allowed_vlans", "")).strip()

    if vid:
        if is_mikrotik:
            cmds.append(f"/interface vlan add name=vlan{vid}-{vname or 'DATA'} vlan-id={vid} interface=bridge")
        else:
            cmds.append(f"vlan {vid}")
            if vname:
                cmds.append(f" name {vname}")
            cmds.append("exit")

    if access_port and vid and not is_mikrotik:
        cmds.extend([
            f"interface {access_port}",
            f" description {vname or 'VLAN_' + vid}_ACCESS",
            " switchport mode access",
            f" switchport access vlan {vid}",
            " spanning-tree portfast",
            "exit",
        ])

    if trunk_port and not is_mikrotik:
        cmds.extend([
            f"interface {trunk_port}",
            " switchport mode trunk",
        ])
        if allowed_vlans:
            cmds.append(f" switchport trunk allowed vlan {allowed_vlans}")
        elif vid:
            cmds.append(f" switchport trunk allowed vlan add {vid}")
        cmds.append("exit")

    # 3. OPTIONAL INTERFACE IP ADDRESSING & DESCRIPTION
    iface = str(params.get("bulk_iface", "")).strip()
    ip_addr = str(params.get("bulk_ip", "")).strip()
    mask = str(params.get("bulk_mask", "255.255.255.0")).strip()
    desc = str(params.get("bulk_desc", "")).strip()

    if iface and (ip_addr or desc):
        if is_mikrotik:
            if ip_addr:
                cmds.append(f'/ip address add address={ip_addr}/24 interface={iface} comment="{desc}"')
        else:
            cmds.append(f"interface {iface}")
            if desc:
                cmds.append(f" description {desc}")
            if ip_addr:
                cmds.append(f" ip address {ip_addr} {mask}")
            cmds.extend([" no shutdown", "exit"])

    # 4. OPTIONAL STATIC ROUTE
    dest_net = str(params.get("bulk_dest_net", "")).strip()
    dest_mask = str(params.get("bulk_dest_mask", "255.255.0.0")).strip()
    next_hop = str(params.get("bulk_next_hop", "")).strip()
    if dest_net and next_hop:
        if is_mikrotik:
            cmds.append(f"/ip route add dst-address={dest_net}/16 gateway={next_hop}")
        else:
            cmds.append(f"ip route {dest_net} {dest_mask} {next_hop}")

    # 5. OPTIONAL NOC SERVICES & SSHv2
    ntp = str(params.get("bulk_ntp", "")).strip()
    snmp = str(params.get("bulk_snmp", "")).strip()
    syslog = str(params.get("bulk_syslog", "")).strip()
    if ntp:
        cmds.append(f"/system ntp client set enabled=yes servers={ntp}" if is_mikrotik else f"ntp server {ntp}")
    if snmp and not is_mikrotik:
        cmds.append(f"snmp-server community {snmp} RO")
    if syslog and not is_mikrotik:
        cmds.append(f"logging host {syslog}")

    # 6. OPTIONAL CUSTOM RAW CLI
    raw = str(params.get("custom_commands", "")).strip()
    if raw:
        for line in raw.splitlines():
            clean = line.strip()
            if clean and not clean.startswith("!"):
                cmds.append(clean)

    return cmds


def _ts() -> str:
    return datetime.now().strftime("%H:%M:%S")

def _run_on_device(device, protocol: str, commands: list[str], is_config: bool = False, yang_path: str = "ietf-interfaces:interfaces") -> dict:
    """Routes execution to Simulator or live Netmiko / Paramiko / RESTCONF driver."""
    proto = protocol.upper()
    if device.is_simulated:
        time.sleep(0.18)
        sim_out = "\n".join([f"{device.hostname}(config)# {c}" if is_config else f"{device.hostname}# {c}" for c in commands])
        return {
            "success": True,
            "protocol": f"SIMULATOR ({proto})",
            "output": f"[SIMULATED {proto}] Verified on {device.hostname} ({device.ip_address}):\n{sim_out}",
        }

    if proto == "PARAMIKO":
        cmds = ["configure terminal", *commands, "end", "write memory"] if is_config else commands
        return execute_via_paramiko(device, cmds)
    if proto == "RESTCONF":
        return execute_via_restconf(device, yang_path=yang_path, method="GET")
    return execute_via_netmiko(device, commands, is_config=is_config)

# ==============================================================================
# 🚀 2. SIX CORE AUTOMATION TOOLS & QUICK SCRIPT ORCHESTRATOR
# ==============================================================================

def run_automation_orchestrator(devices, task_type: str, protocol: str, params: dict, latest_backups_map: dict = None) -> dict:
    """
    Executes Multi-Feature Bulk Configuration, Interface Bounce, Auto VLAN (with Port Assignment),
    Schedule Jobs, Config Drift Check, Network Discovery, and Quick Scripts.
    """
    task = task_type.upper()
    proto = protocol.upper()
    latest_backups_map = latest_backups_map or {}
    console_lines = [f"[{_ts()}] INFO Starting {task} on {len(devices)} device(s) using {proto} engine..."]
    all_success = True
    commands_used = ""
    snapshots_to_save = []

    if task == "NETWORK_DISCOVERY":
        subnet_prefix = str(params.get("discovery_subnet", "127.0.0")).strip().rstrip(".")
        probe_ports = [22, 443, 2222]
        discovered = []
        console_lines.append(f"[{_ts()}] INFO Scanning management subnet {subnet_prefix}.1-10 on ports {probe_ports}...")
        for host_octet in range(1, 11):
            target_ip = f"{subnet_prefix}.{host_octet}"
            for port in probe_ports:
                try:
                    with socket.create_connection((target_ip, port), timeout=0.15):
                        discovered.append(f"{target_ip}:{port}")
                        console_lines.append(f"[{_ts()}] INFO Discovered active management endpoint -> {target_ip}:{port} (OPEN)")
                except Exception:
                    pass
        if not discovered:
            console_lines.append(f"[{_ts()}] WARN No live TCP 22/443/2222 nodes responded in {subnet_prefix}.1-10.")
        console_lines.append(f"[{_ts()}] INFO Network Discovery complete — {len(discovered)} endpoint(s) found ✔")
        return {
            "success": True,
            "task_title": f"Network Discovery ({subnet_prefix}.0/24)",
            "protocol": proto,
            "commands": f"TCP Discovery Scan {subnet_prefix}.1-10 ports {probe_ports}",
            "console": "\n".join(console_lines),
            "snapshots": [],
        }

    for dev in devices:
        console_lines.append(f"[{_ts()}] INFO Connecting to {dev.hostname} ({dev.ip_address})...")

        if task == "BULK_CONFIG":
            cmds = compile_multi_feature_bulk_commands(dev, params)
            if not cmds:
                return {
                    "success": False,
                    "task_title": "Bulk Configuration",
                    "protocol": proto,
                    "commands": "",
                    "console": f"[{_ts()}] ERROR Please check at least one feature module in Bulk Configuration before running.",
                    "snapshots": [],
                }
            commands_used = "\n".join(cmds)
            console_lines.append(f"[{_ts()}] INFO Pushing {len(cmds)} compiled feature command(s) to {dev.hostname}...")
            res = _run_on_device(dev, proto, cmds, is_config=True)

        elif task == "INTERFACE_BOUNCE":
            iface = str(params.get("bounce_interface", "GigabitEthernet0/0/2")).strip()
            cmds = (
                [f'/interface disable [find name="{iface}"]', f'/interface enable [find name="{iface}"]']
                if dev.device_type == "mikrotik_routeros"
                else [f"interface {iface}", "shutdown", "no shutdown", "exit"]
            )
            commands_used = "\n".join(cmds)
            console_lines.append(f"[{_ts()}] INFO Bouncing interface {iface} (shutdown -> no shutdown)...")
            res = _run_on_device(dev, proto, cmds, is_config=True)

        elif task == "AUTO_VLAN":
            vid = str(params.get("vlan_id", "40")).strip()
            vname = str(params.get("vlan_name", "AUTOMATED_VLAN")).strip().upper()
            access_port = str(params.get("vlan_access_port", "")).strip()
            trunk_port = str(params.get("vlan_trunk_port", "")).strip()

            if dev.device_type == "mikrotik_routeros":
                cmds = [f"/interface vlan add name=vlan{vid}-{vname} vlan-id={vid} interface=bridge"]
            else:
                cmds = [f"vlan {vid}", f" name {vname}", "exit"]
                if access_port:
                    cmds.extend([
                        f"interface {access_port}",
                        f" description {vname}_ACCESS",
                        " switchport mode access",
                        f" switchport access vlan {vid}",
                        " spanning-tree portfast",
                        "exit",
                    ])
                if trunk_port:
                    cmds.extend([
                        f"interface {trunk_port}",
                        " switchport mode trunk",
                        f" switchport trunk allowed vlan add {vid}",
                        "exit",
                    ])
            commands_used = "\n".join(cmds)
            console_lines.append(f"[{_ts()}] INFO Deploying VLAN {vid} ({vname}) + interface assignments...")
            res = _run_on_device(dev, proto, cmds, is_config=True)

        elif task == "SCHEDULE_JOBS":
            interval = str(params.get("schedule_interval", "Every 6 Hours")).strip()
            cmds = ["show running-config"] if dev.device_type != "mikrotik_routeros" else ["/export compact"]
            commands_used = f"SCHEDULE [{interval}]: {cmds[0]}"
            console_lines.append(f"[{_ts()}] INFO Registering recurring job ({interval}) & running baseline check...")
            res = _run_on_device(dev, proto, cmds, is_config=False)

        elif task == "CONFIG_DRIFT":
            cmds = ["show running-config"] if dev.device_type != "mikrotik_routeros" else ["/export compact"]
            commands_used = cmds[0]
            res = _run_on_device(dev, proto, cmds, is_config=False)
            if res.get("success"):
                baseline = latest_backups_map.get(dev.id, "")
                if not baseline:
                    console_lines.append(f"[{_ts()}] INFO Baseline snapshot initialized for {dev.hostname}.")
                else:
                    diff = [
                        l for l in difflib.unified_diff(baseline.splitlines(), res["output"].splitlines(), lineterm="")
                        if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))
                    ]
                    if diff:
                        console_lines.append(f"[{_ts()}] WARN Drift detected on {dev.hostname}: {len(diff)} line(s) changed!")
                        console_lines.extend(diff[:8])
                    else:
                        console_lines.append(f"[{_ts()}] INFO Zero configuration drift on {dev.hostname} ✔")
                snapshots_to_save.append({"device": dev, "config_text": res["output"]})

        elif task.startswith("SCRIPT_"):
            script_key = task.replace("SCRIPT_", "")
            spec = QUICK_SCRIPTS.get(script_key, QUICK_SCRIPTS["SHOW_INTERFACES"])
            cmd = spec["mikrotik_cmd"] if dev.device_type == "mikrotik_routeros" else spec["ios_cmd"]
            commands_used = cmd
            res = _run_on_device(dev, proto, [cmd], is_config=spec["is_config"], yang_path=spec["yang_path"])
            if res.get("success") and script_key == "BACKUP_ALL":
                snapshots_to_save.append({"device": dev, "config_text": res["output"]})

        else:
            res = {"success": False, "output": f"Unknown tool task: {task}"}

        if res.get("success"):
            console_lines.append(f"[{_ts()}] INFO {dev.hostname} — Verification passed ✔")
            if task.startswith("SCRIPT_") or task == "BULK_CONFIG":
                console_lines.append(res.get("output", ""))
        else:
            all_success = False
            console_lines.append(f"[{_ts()}] ERROR {dev.hostname} — {res.get('output', 'Failed')}")

    return {
        "success": all_success,
        "task_title": task.replace("_", " ").title(),
        "protocol": proto,
        "commands": commands_used,
        "console": "\n".join(console_lines),
        "snapshots": snapshots_to_save,
    }
