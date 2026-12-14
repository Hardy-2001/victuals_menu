import csv
from django.http import HttpResponse

def compute_audit_kpis(logs_qs, backups_qs) -> dict:
    """Computes executive KPI metrics for the Audit & Compliance Reports dashboard."""
    total_logs = logs_qs.count()
    success_count = logs_qs.filter(status="SUCCESS").count()
    failed_count = logs_qs.filter(status="FAILED").count()
    success_rate = round((success_count / total_logs) * 100, 1) if total_logs > 0 else 100.0

    netmiko_count = logs_qs.filter(protocol_used__icontains="NETMIKO").count()
    paramiko_count = logs_qs.filter(protocol_used__icontains="PARAMIKO").count()
    restconf_count = logs_qs.filter(protocol_used__icontains="RESTCONF").count()

    return {
        "total_logs": total_logs,
        "success_count": success_count,
        "failed_count": failed_count,
        "success_rate": success_rate,
        "total_backups": backups_qs.count(),
        "netmiko_count": netmiko_count,
        "paramiko_count": paramiko_count,
        "restconf_count": restconf_count,
    }

def generate_audit_csv_response(workspace, logs_qs) -> HttpResponse:
    """Streams a downloadable CSV compliance & change-management report."""
    response = HttpResponse(content_type="text/csv")
    ws_label = getattr(workspace, "slug", None) or getattr(workspace, "id", "report")
    filename = f"corex_netauto_audit_{ws_label}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow([
        "Job ID",
        "Timestamp",
        "Executed By",
        "Target Device",
        "Device IP",
        "Action / Change Title",
        "Protocol Driver",
        "Status",
        "Commands Sent",
    ])

    for log in logs_qs.select_related("device"):
        writer.writerow([
            log.id,
            log.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            log.executed_by,
            log.device.hostname if log.device else "Multi-Device Fleet",
            log.device.ip_address if log.device else "Multiple",
            log.action_title,
            log.protocol_used,
            log.status,
            (log.commands_sent or "").replace("\n", " | "),
        ])

    return response
