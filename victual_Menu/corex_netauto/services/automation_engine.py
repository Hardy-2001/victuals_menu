import difflib
import json
import time
import requests
import urllib3
import paramiko
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

# Disable self-signed SSL warnings for Cisco IOS-XE / DevNet RESTCONF endpoints
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ==============================================================================
# 🔍 1. GIT-STYLE CONFIGURATION DIFF ENGINE (PYTHON DIFFLIB)
# ==============================================================================

def generate_config_diff(before_cfg: str, after_cfg: str) -> str:
    """
    Compares before and after running-config snapshots line-by-line and returns
    clean '+' (added) and '-' (removed) lines without noisy Cisco timestamps.
    """
    diff_lines = difflib.unified_diff(
        before_cfg.splitlines(),
        after_cfg.splitlines(),
        fromfile="Before_Change",
        tofile="After_Change",
        lineterm="",
    )
    meaningful = []
    for line in diff_lines:
        if (
            line.startswith(("+", "-"))
            and not line.startswith(("+++", "---"))
            and "Current configuration" not in line
            and "Last configuration" not in line
        ):
            meaningful.append(line)

    return "\n".join(meaningful) if meaningful else "No configuration drift detected."


# ==============================================================================
# 🧪 2. CREDIBLE INTERVIEW SIMULATOR ENGINE (EXPLICITLY LABELED [SIMULATED])
# ==============================================================================

def simulate_device_execution(device, action_type: str, payload: dict) -> dict:
    """
    Generates realistic, verifiable Cisco IOS-XE CLI output and Git-style diffs
    for [SIMULATED] devices so recruiters can safely test every workflow live.
    """
    time.sleep(0.4)  # Realistic execution latency
    hostname = device.hostname

    base_config = f"""!
version 17.9
hostname {hostname}
!
ip domain name corex.ng
!
vlan 1
 name default
!
interface GigabitEthernet0/0/0
 description UPLINK_CORE_TRUNK
 switchport trunk encapsulation dot1q
 switchport mode trunk
!
end"""

    if action_type == "TEST_CONNECTION":
        return {
            "success": True,
            "protocol": "SIMULATOR",
            "output": (
                f"[SIMULATED LAB] SSH-2.0-Cisco-1.25 handshake verified on {device.ip_address}:{device.ssh_port}\n"
                f"Prompt detected: {hostname}#\n"
                f"IOS-XE Software, Version 17.09.04a — Uptime: 42 days, 11 hours"
            ),
            "before_config": base_config,
            "after_config": base_config,
            "diff": "No configuration changes made (Read-Only Connection Test).",
        }

    if action_type == "SHOW_INTERFACES":
        structured = [
            {"interface": "GigabitEthernet0/0/0", "ip_address": "unassigned", "status": "up", "proto": "up"},
            {"interface": "GigabitEthernet0/0/1", "ip_address": device.ip_address, "status": "up", "proto": "up"},
            {"interface": "Vlan10", "ip_address": "192.168.10.1", "status": "up", "proto": "up"},
        ]
        return {
            "success": True,
            "protocol": "SIMULATOR",
            "output": json.dumps(structured, indent=2),
            "before_config": base_config,
            "after_config": base_config,
            "diff": "Read-Only TextFSM Structured Telemetry.",
        }

    if action_type == "PROVISION_VLAN":
        vlan_id = payload.get("vlan_id", "10")
        vlan_name = payload.get("vlan_name", "STAFF_LAN").upper()
        access_port = payload.get("access_port", "GigabitEthernet0/0/2")
        trunk_port = payload.get("trunk_port", "GigabitEthernet0/0/0")

        commands = [
            f"vlan {vlan_id}",
            f"name {vlan_name}",
            "exit",
            f"interface {access_port}",
            f"description Access_Port_{vlan_name}",
            "switchport mode access",
            f"switchport access vlan {vlan_id}",
            "spanning-tree portfast",
            "exit",
            f"interface {trunk_port}",
            f"switchport trunk allowed vlan add {vlan_id}",
            "exit",
        ]

        after_config = base_config.replace(
            "!\nend",
            f"!\nvlan {vlan_id}\n name {vlan_name}\n!\ninterface {access_port}\n"
            f" description Access_Port_{vlan_name}\n switchport mode access\n"
            f" switchport access vlan {vlan_id}\n spanning-tree portfast\n!\nend",
        )

        return {
            "success": True,
            "protocol": "SIMULATOR",
            "commands": "\n".join(commands),
            "output": (
                f"[SIMULATED LAB] Pre-check backup saved.\n"
                f"{hostname}(config)#vlan {vlan_id}\n"
                f"{hostname}(config-vlan)#name {vlan_name}\n"
                f"{hostname}(config-if)#switchport access vlan {vlan_id}\n"
                f"[POST-CHECK VERIFIED] VLAN {vlan_id} ({vlan_name}) active on {access_port}."
            ),
            "before_config": base_config,
            "after_config": after_config,
            "diff": generate_config_diff(base_config, after_config),
        }

    if action_type == "RESTCONF_GET":
        yang_response = {
            "ietf-interfaces:interfaces": {
                "interface": [
                    {
                        "name": "GigabitEthernet1",
                        "description": "WAN_UPLINK_LEKKI",
                        "type": "iana-if-type:ethernetCsmacd",
                        "enabled": True,
                        "ietf-ip:ipv4": {"address": [{"ip": device.ip_address, "netmask": "255.255.255.0"}]},
                    },
                    {
                        "name": "Loopback100",
                        "description": "COREX_NETAUTO_MANAGEMENT",
                        "type": "iana-if-type:softwareLoopback",
                        "enabled": True,
                        "ietf-ip:ipv4": {"address": [{"ip": "10.100.100.1", "netmask": "255.255.255.0"}]},
                    },
                ]
            }
        }
        return {
            "success": True,
            "protocol": "SIMULATOR",
            "output": f"HTTP 200 OK — GET https://{device.ip_address}/restconf/data/ietf-interfaces:interfaces\n\n"
                      + json.dumps(yang_response, indent=2),
            "before_config": base_config,
            "after_config": base_config,
            "diff": "RESTCONF YANG Read Operation (No Config Drift).",
        }

    return {
        "success": True,
        "protocol": "SIMULATOR",
        "output": f"[SIMULATED LAB] Backup snapshot captured for {hostname}.",
        "before_config": base_config,
        "after_config": base_config,
        "diff": "Baseline snapshot recorded.",
    }


# ==============================================================================
# 🚀 3. LIVE DEVICE EXECUTION ENGINE (PARAMIKO + NETMIKO + RESTCONF)
# ==============================================================================

def test_paramiko_ssh(device) -> dict:
    """Direct Paramiko SSH handshake test verifying reachability & credentials."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=device.ip_address,
            port=device.ssh_port,
            username=device.username,
            password=device.get_plain_password(),
            timeout=15,
            look_for_keys=False,
            allow_agent=False,
        )
        transport = client.get_transport()
        banner = transport.remote_version if transport else "SSH-2.0"
        return {
            "success": True,
            "protocol": "PARAMIKO_SSH",
            "output": f"[LIVE PARAMIKO] Connected to {device.hostname} ({device.ip_address}:{device.ssh_port})\nRemote SSH Banner: {banner}",
            "diff": "Read-Only Paramiko Handshake Check.",
        }
    except Exception as exc:
        return {
            "success": False,
            "protocol": "PARAMIKO_SSH",
            "output": f"[PARAMIKO ERROR] {exc}",
            "diff": "",
        }
    finally:
        client.close()


def execute_restconf_get(device) -> dict:
    """Queries live Cisco IOS-XE interfaces via RESTCONF YANG model over HTTPS."""
    url = f"https://{device.ip_address}:{device.restconf_port}/restconf/data/ietf-interfaces:interfaces"
    headers = {
        "Accept": "application/yang-data+json",
        "Content-Type": "application/yang-data+json",
    }
    try:
        resp = requests.get(
            url,
            auth=(device.username, device.get_plain_password()),
            headers=headers,
            verify=False,
            timeout=20,
        )
        if resp.status_code == 200:
            return {
                "success": True,
                "protocol": "RESTCONF_API",
                "output": f"HTTP 200 OK — GET {url}\n\n" + json.dumps(resp.json(), indent=2),
                "diff": "RESTCONF YANG Telemetry Query (No Config Drift).",
            }
        return {
            "success": False,
            "protocol": "RESTCONF_API",
            "output": f"RESTCONF HTTP {resp.status_code}: {resp.text[:400]}",
            "diff": "",
        }
    except Exception as exc:
        return {
            "success": False,
            "protocol": "RESTCONF_API",
            "output": f"[RESTCONF ERROR] {exc}",
            "diff": "",
        }


def run_device_task(device, action_type: str, payload: dict = None) -> dict:
    """
    Unified entry point called by Django views:
    - Routes simulated devices to simulate_device_execution()
    - Routes live devices to Paramiko, RESTCONF, or Netmiko safe Pre/Post pipeline
    """
    payload = payload or {}

    if device.is_simulated:
        return simulate_device_execution(device, action_type, payload)

    if action_type == "TEST_CONNECTION":
        return test_paramiko_ssh(device)

    if action_type == "RESTCONF_GET":
        return execute_restconf_get(device)

    # Live Netmiko SSH Workflow (Pre-Check Backup -> Execute -> Post-Check -> Save)
    conn_params = device.to_netmiko_dict()
    try:
        with ConnectHandler(**conn_params) as conn:
            if "secret" in conn_params:
                conn.enable()

            before_config = conn.send_command("show running-config")

            if action_type == "BACKUP_CONFIG":
                return {
                    "success": True,
                    "protocol": "NETMIKO_SSH",
                    "output": f"[LIVE NETMIKO] Backup captured from {conn.find_prompt()} ({len(before_config)} bytes).",
                    "before_config": before_config,
                    "after_config": before_config,
                    "diff": "Baseline backup snapshot saved.",
                }

            if action_type == "SHOW_INTERFACES":
                structured = conn.send_command("show ip interface brief", use_textfsm=True)
                return {
                    "success": True,
                    "protocol": "NETMIKO_SSH",
                    "output": json.dumps(structured, indent=2),
                    "before_config": before_config,
                    "after_config": before_config,
                    "diff": "Read-Only TextFSM Interface Telemetry.",
                }

            if action_type == "PROVISION_VLAN":
                vlan_id = str(payload.get("vlan_id", "10")).strip()
                vlan_name = str(payload.get("vlan_name", "STAFF_LAN")).strip().upper()
                access_port = str(payload.get("access_port", "")).strip()
                trunk_port = str(payload.get("trunk_port", "")).strip()

                commands = [f"vlan {vlan_id}", f"name {vlan_name}", "exit"]
                if access_port:
                    commands.extend([
                        f"interface {access_port}",
                        f"description Access_Port_{vlan_name}",
                        "switchport mode access",
                        f"switchport access vlan {vlan_id}",
                        "spanning-tree portfast",
                        "exit",
                    ])
                if trunk_port:
                    commands.extend([
                        f"interface {trunk_port}",
                        f"switchport trunk allowed vlan add {vlan_id}",
                        "exit",
                    ])

                cli_out = conn.send_config_set(commands)
                after_config = conn.send_command("show running-config")
                conn.save_config()

                return {
                    "success": True,
                    "protocol": "NETMIKO_SSH",
                    "commands": "\n".join(commands),
                    "output": f"[LIVE NETMIKO] Config pushed & saved:\n{cli_out}",
                    "before_config": before_config,
                    "after_config": after_config,
                    "diff": generate_config_diff(before_config, after_config),
                }

            return {"success": False, "protocol": "NETMIKO_SSH", "output": f"Unknown action: {action_type}", "diff": ""}

    except NetmikoAuthenticationException:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": "Authentication Failed: Invalid SSH credentials.", "diff": ""}
    except NetmikoTimeoutException:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": "Connection Timeout: Device unreachable or VTY busy.", "diff": ""}
    except Exception as exc:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": f"Netmiko Execution Error: {exc}", "diff": ""}
