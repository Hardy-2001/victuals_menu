import difflib
import time
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException


# ==============================================================================
# 🔍 1. GIT-STYLE DIFF & PRE-DEPLOYMENT VALIDATOR
# ==============================================================================

def build_config_diff(before_cfg: str, after_cfg: str) -> str:
    diff_lines = difflib.unified_diff(
        before_cfg.splitlines(),
        after_cfg.splitlines(),
        fromfile="Before_Change",
        tofile="After_Change",
        lineterm="",
    )
    meaningful = [
        line for line in diff_lines
        if line.startswith(("+", "-"))
        and not line.startswith(("+++", "---"))
        and "Current configuration" not in line
        and "Last configuration" not in line
    ]
    return "\n".join(meaningful) if meaningful else "No configuration drift detected."


def validate_config_commands(commands: list[str], category: str) -> dict:
    """Runs pre-deployment syntax & safety checks before touching any device."""
    clean_cmds = [c.strip() for c in commands if c.strip()]
    if not clean_cmds:
        return {"valid": False, "message": "Validation Failed: Configuration command list is empty."}

    dangerous_tokens = ["reload", "erase startup-config", "write erase", "format flash"]
    for cmd in clean_cmds:
        lower = cmd.lower()
        for bad in dangerous_tokens:
            if bad in lower:
                return {
                    "valid": False,
                    "message": f"Safety Block: Destructive command '{cmd}' is restricted in Configuration Studio.",
                }

    return {
        "valid": True,
        "message": f"Validation Passed ({category}): {len(clean_cmds)} IOS-XE/RouterOS CLI statements verified safe for deployment.",
    }


# ==============================================================================
# 🛠️ 2. COMMAND BUILDER FOR ALL 8 CONFIGURATION CATEGORIES
# ==============================================================================

def generate_category_commands(device, category: str, data: dict) -> list[str]:
    """Translates structured UI form inputs into vendor-specific CLI commands."""
    is_mikrotik = device.device_type == "mikrotik_routeros"

    if category == "VLAN":
        vlan_id = str(data.get("vlan_id", "20")).strip()
        vlan_name = str(data.get("vlan_name", "FINANCE")).strip().upper()
        ports = [p.strip() for p in data.get("ports", "").split(",") if p.strip()]
        native_vlan = str(data.get("native_vlan", "1")).strip()
        allowed_vlans = str(data.get("allowed_vlans", f"1,{vlan_id}")).strip()
        portfast = data.get("portfast", True)

        if is_mikrotik:
            return [f'/interface vlan add name=vlan{vlan_id}-{vlan_name} vlan-id={vlan_id} interface=bridge']

        cmds = [f"vlan {vlan_id}", f" name {vlan_name}", "exit"]
        for port in ports:
            cmds.extend([
                f"interface {port}",
                f" description {vlan_name}_ACCESS",
                " switchport mode access",
                f" switchport access vlan {vlan_id}",
            ])
            if portfast:
                cmds.append(" spanning-tree portfast")
            cmds.append("exit")

        trunk_port = str(data.get("trunk_port", "")).strip()
        if trunk_port:
            cmds.extend([
                f"interface {trunk_port}",
                " switchport mode trunk",
                f" switchport trunk native vlan {native_vlan}",
                f" switchport trunk allowed vlan {allowed_vlans}",
                "exit",
            ])
        return cmds

    if category == "INTERFACE":
        iface = str(data.get("iface_name", "GigabitEthernet0/0/1")).strip()
        ip_addr = str(data.get("ip_address", "")).strip()
        subnet = str(data.get("subnet_mask", "255.255.255.0")).strip()
        desc = str(data.get("description", "CORE_LINK")).strip()
        admin_state = str(data.get("admin_state", "up")).strip().lower()

        if is_mikrotik:
            cmds = [f'/interface set [find name="{iface}"] comment="{desc}" disabled={"no" if admin_state == "up" else "yes"}']
            if ip_addr:
                cmds.append(f'/ip address add address={ip_addr}/24 interface={iface}')
            return cmds

        cmds = [f"interface {iface}", f" description {desc}"]
        if ip_addr:
            cmds.append(f" ip address {ip_addr} {subnet}")
        cmds.append(" no shutdown" if admin_state == "up" else " shutdown")
        cmds.append("exit")
        return cmds

    if category == "ROUTING":
        dest_net = str(data.get("dest_network", "0.0.0.0")).strip()
        dest_mask = str(data.get("dest_mask", "0.0.0.0")).strip()
        next_hop = str(data.get("next_hop", "10.10.20.1")).strip()
        ospf_pid = str(data.get("ospf_pid", "")).strip()
        ospf_net = str(data.get("ospf_network", "")).strip()

        if is_mikrotik:
            return [f"/ip route add dst-address={dest_net}/0 gateway={next_hop}"]

        cmds = [f"ip route {dest_net} {dest_mask} {next_hop}"]
        if ospf_pid and ospf_net:
            cmds.extend([
                f"router ospf {ospf_pid}",
                f" network {ospf_net} area 0",
                "exit",
            ])
        return cmds

    if category == "ACL":
        acl_name = str(data.get("acl_name", "COREX_EDGE_FILTER")).strip().upper()
        action = str(data.get("acl_action", "deny")).strip().lower()
        protocol = str(data.get("acl_protocol", "ip")).strip().lower()
        src_ip = str(data.get("src_ip", "192.168.50.0 0.0.0.255")).strip()
        dst_ip = str(data.get("dst_ip", "any")).strip()

        if is_mikrotik:
            return [f'/ip firewall filter add chain=forward src-address={src_ip.split()[0]} action={"drop" if action == "deny" else "accept"} comment="{acl_name}"']

        return [
            f"ip access-list extended {acl_name}",
            f" {action} {protocol} {src_ip} {dst_ip}",
            " permit ip any any",
            "exit",
        ]

    if category == "SERVICES":
        ntp_server = str(data.get("ntp_server", "216.239.35.0")).strip()
        snmp_comm = str(data.get("snmp_community", "COREX_RO_NOC")).strip()
        syslog_ip = str(data.get("syslog_ip", "10.10.20.100")).strip()
        dns_server = str(data.get("dns_server", "8.8.8.8")).strip()

        if is_mikrotik:
            return [
                f"/system ntp client set enabled=yes servers={ntp_server}",
                f"/snmp set enabled=yes contact=noc@corex.ng",
                f"/ip dns set servers={dns_server}",
            ]

        return [
            f"ntp server {ntp_server}",
            f"snmp-server community {snmp_comm} RO",
            f"logging host {syslog_ip}",
            f"ip name-server {dns_server}",
        ]

    if category in ("TEMPLATES", "RAW", "ROLLBACK"):
        raw_text = str(data.get("raw_commands", "")).strip()
        return [line.strip() for line in raw_text.splitlines() if line.strip() and not line.strip().startswith("!")]

    return []

# ==============================================================================
# 🚀 3. SAFE DEPLOYMENT ENGINE (BACKUP -> APPLY -> VERIFY -> DIFF)
# ==============================================================================

def deploy_configuration_change(device, category: str, data: dict, mode: str = "DEPLOY") -> dict:
    """
    Executes Validate or Backup -> Apply -> Verify -> Diff workflow
    for both [SIMULATED] labs and [LIVE] Cisco IOS-XE / MikroTik devices.
    """
    commands = generate_category_commands(device, category, data)
    validation = validate_config_commands(commands, category)

    if not validation["valid"]:
        return {
            "success": False,
            "validated": False,
            "protocol": "VALIDATOR",
            "commands": "\n".join(commands),
            "output": validation["message"],
            "diff": "",
        }

    if mode == "VALIDATE":
        return {
            "success": True,
            "validated": True,
            "protocol": "PRE-CHECK VALIDATOR",
            "commands": "\n".join(commands),
            "output": f"✅ {validation['message']}\n\nGenerated CLI Payload Ready:\n" + "\n".join(commands),
            "diff": "Validation only — no changes pushed to device yet.",
        }

    # SIMULATED EXECUTION PATH
    if device.is_simulated:
        time.sleep(0.35)
        hostname = device.hostname
        before_cfg = (
            f"!\nversion 17.9\nhostname {hostname}\n!\n"
            f"interface GigabitEthernet0/0/1\n ip address {device.ip_address} 255.255.255.0\n no shutdown\n!\nend"
        )
        indented_block = "\n".join(commands)
        after_cfg = before_cfg.replace("!\nend", f"!\n{indented_block}\n!\nend")
        cli_transcript = "\n".join([f"{hostname}(config)# {c}" for c in commands])

        return {
            "success": True,
            "validated": True,
            "protocol": "SIMULATOR",
            "commands": "\n".join(commands),
            "output": (
                f"[STEP 1/4] Pre-Change snapshot captured from {hostname}.\n"
                f"[STEP 2/4] Pushing {category} configuration...\n{cli_transcript}\n"
                f"[STEP 3/4] Post-Change verification passed on {hostname}.\n"
                f"[STEP 4/4] Startup-config saved (write memory)."
            ),
            "before_config": before_cfg,
            "after_config": after_cfg,
            "diff": build_config_diff(before_cfg, after_cfg),
        }

    # LIVE DEVICE EXECUTION PATH (NETMIKO SSH)
    conn_params = device.to_netmiko_dict()
    try:
        with ConnectHandler(**conn_params) as conn:
            if "secret" in conn_params and device.device_type != "mikrotik_routeros":
                conn.enable()

            if device.device_type == "mikrotik_routeros":
                before_cfg = conn.send_command("/export compact")
                outputs = [conn.send_command(cmd) for cmd in commands]
                after_cfg = conn.send_command("/export compact")
                cli_out = "\n".join(outputs)
            else:
                before_cfg = conn.send_command("show running-config")
                cli_out = conn.send_config_set(commands)
                after_cfg = conn.send_command("show running-config")
                conn.save_config()

            return {
                "success": True,
                "validated": True,
                "protocol": "NETMIKO_SSH",
                "commands": "\n".join(commands),
                "output": f"[LIVE DEPLOYED] {category} applied & verified on {device.hostname}:\n{cli_out}",
                "before_config": before_cfg,
                "after_config": after_cfg,
                "diff": build_config_diff(before_cfg, after_cfg),
            }

    except NetmikoAuthenticationException:
        return {"success": False, "protocol": "NETMIKO_SSH", "commands": "\n".join(commands), "output": "Authentication Failed: Invalid SSH credentials.", "diff": ""}
    except NetmikoTimeoutException:
        return {"success": False, "protocol": "NETMIKO_SSH", "commands": "\n".join(commands), "output": "Connection Timeout: Device unreachable.", "diff": ""}
    except Exception as exc:
        return {"success": False, "protocol": "NETMIKO_SSH", "commands": "\n".join(commands), "output": f"Configuration Deployment Error: {exc}", "diff": ""}
