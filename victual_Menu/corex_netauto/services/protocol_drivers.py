import json
import time
import requests
import urllib3
import paramiko
from netmiko import ConnectHandler

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def execute_via_paramiko(device, commands: list[str]) -> dict:
    """Executes CLI commands directly using Paramiko SSHClient (low-level SSH transport)."""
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
        shell = client.invoke_shell()
        time.sleep(0.4)
        if shell.recv_ready():
            shell.recv(4096)

        shell.send("terminal length 0\n")
        time.sleep(0.2)
        outputs = []
        for cmd in commands:
            shell.send(f"{cmd}\n")
            time.sleep(0.35)
            chunk = shell.recv(65535).decode("utf-8", errors="ignore") if shell.recv_ready() else ""
            outputs.append(chunk.strip())

        return {
            "success": True,
            "protocol": "PARAMIKO_SSH",
            "output": "\n".join(outputs) or f"[PARAMIKO] Executed {len(commands)} command(s) on {device.hostname}.",
        }
    except Exception as exc:
        return {"success": False, "protocol": "PARAMIKO_SSH", "output": f"[PARAMIKO ERROR] {exc}"}
    finally:
        client.close()


def execute_via_netmiko(device, commands: list[str], is_config: bool = False) -> dict:
    """Executes CLI commands or configuration sets using Netmiko ConnectHandler."""
    conn_params = device.to_netmiko_dict()
    try:
        with ConnectHandler(**conn_params) as conn:
            if "secret" in conn_params and device.device_type != "mikrotik_routeros":
                conn.enable()

            if is_config and device.device_type != "mikrotik_routeros":
                out = conn.send_config_set(commands)
                conn.save_config()
            else:
                out = "\n".join([conn.send_command(cmd) for cmd in commands])

            return {"success": True, "protocol": "NETMIKO_SSH", "output": out}
    except Exception as exc:
        return {"success": False, "protocol": "NETMIKO_SSH", "output": f"[NETMIKO ERROR] {exc}"}


def execute_via_restconf(device, yang_path: str = "ietf-interfaces:interfaces", method: str = "GET", payload: dict = None) -> dict:
    """Executes model-driven YANG API calls over HTTPS RESTCONF."""
    url = f"https://{device.ip_address}:{device.restconf_port}/restconf/data/{yang_path}"
    headers = {
        "Accept": "application/yang-data+json",
        "Content-Type": "application/yang-data+json",
    }
    try:
        if method.upper() == "PATCH" and payload:
            resp = requests.patch(url, auth=(device.username, device.get_plain_password()), headers=headers, json=payload, verify=False, timeout=15)
        else:
            resp = requests.get(url, auth=(device.username, device.get_plain_password()), headers=headers, verify=False, timeout=15)

        if resp.status_code in (200, 201, 204):
            body = json.dumps(resp.json(), indent=2) if resp.text.strip() else "204 No Content (YANG Patch Applied)"
            return {"success": True, "protocol": "RESTCONF_API", "output": f"HTTP {resp.status_code} — {method} {url}\n\n{body}"}
        return {"success": False, "protocol": "RESTCONF_API", "output": f"HTTP {resp.status_code}: {resp.text[:400]}"}
    except Exception as exc:
        return {"success": False, "protocol": "RESTCONF_API", "output": f"[RESTCONF ERROR] {exc}"}
