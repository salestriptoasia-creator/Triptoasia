"""
TRIPTOASIA DMC - AUTOMATED VENDOR RECONFIRMATION REMINDER SCHEDULER
File: reminder_scheduler.py
Runs independently of the Streamlit UI (via Windows Task Scheduler, cron, or GitHub Actions)
and is also invocable on-demand from Operations -> Duty Sheet & Vendor Management.

Delivery Channels:
  1. In-App Notifications (always active; persisted in reminder_history)
  2. Email via SMTP (only sent when SMTP settings are genuinely configured & enabled)
  3. Optional WhatsApp Business API (only sent when API URL & Bearer token are configured & enabled)

Never claims an external reminder was sent unless delivery actually succeeded.
"""

import argparse
import json
import os
import smtplib
import time
import urllib.request
import urllib.error
from datetime import datetime, date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import database


def build_reconfirmation_message(duty_item):
    """Builds the standardized operational vendor reconfirmation reminder message."""
    activity = duty_item.get("activity_attraction") or duty_item.get("hotel_name") or duty_item.get("service_category") or "Service"
    bkg_id = duty_item.get("booking_id") or duty_item.get("duty_sheet_id") or "N/A"
    s_date = duty_item.get("travel_date") or ""
    vendor = duty_item.get("vendor_name") or "Vendor"
    pax = f"{duty_item.get('adults', 0)}A"
    if duty_item.get("children"):
        pax += f"+{duty_item.get('children')}C"
    if duty_item.get("infants"):
        pax += f"+{duty_item.get('infants')}I"
    return (
        f"Reconfirmation required for {activity} – Booking ID {bkg_id} "
        f"(Service Date: {s_date}, Guest: {duty_item.get('passenger_name', 'Guest')}, Pax: {pax}, Vendor: {vendor}). "
        f"Please contact the vendor and reconfirm passenger count, pickup time, vehicle and service availability."
    )


def _is_true(val):
    return str(val or "").strip().lower() in ("1", "true", "yes", "on", "enabled")


def get_delivery_channel_status(settings=None):
    """Honest configuration status report for all 3 reminder channels."""
    s = settings or database.get_settings()
    smtp_host = os.environ.get("TRIPTOASIA_SMTP_HOST") or s.get("SMTP_HOST", "")
    smtp_user = os.environ.get("TRIPTOASIA_SMTP_USER") or s.get("SMTP_USER", "")
    smtp_pass = os.environ.get("TRIPTOASIA_SMTP_PASSWORD") or s.get("SMTP_PASSWORD", "")
    email_to = os.environ.get("TRIPTOASIA_NOTIFY_EMAIL") or s.get("REMINDER_NOTIFY_EMAIL", "")
    email_enabled = _is_true(s.get("REMINDER_EMAIL_ENABLED")) and bool(smtp_host and smtp_user and smtp_pass and email_to)

    wa_url = os.environ.get("TRIPTOASIA_WA_API_URL") or s.get("WHATSAPP_API_URL", "")
    wa_token = os.environ.get("TRIPTOASIA_WA_API_TOKEN") or s.get("WHATSAPP_API_TOKEN", "")
    wa_phone = os.environ.get("TRIPTOASIA_WA_NOTIFY_PHONE") or s.get("WHATSAPP_NOTIFY_PHONE", "")
    wa_enabled = _is_true(s.get("WHATSAPP_API_ENABLED")) and bool(wa_url and wa_token and wa_phone)

    return {
        "in_app": {"configured": True, "label": "Active (In-App Operations & Dashboard Alerts)"},
        "email": {
            "configured": email_enabled,
            "recipient": email_to,
            "label": f"Configured ({smtp_host} -> {email_to})" if email_enabled else "Not Configured (Set SMTP details in Settings)"
        },
        "whatsapp_api": {
            "configured": wa_enabled,
            "recipient": wa_phone,
            "label": f"Configured ({wa_phone})" if wa_enabled else "Not Configured (Optional WhatsApp Business API)"
        }
    }


def _send_email_smtp(subject, body, recipient, settings):
    """Attempts real SMTP email delivery. Returns (ok: bool, error_msg: str)."""
    host = os.environ.get("TRIPTOASIA_SMTP_HOST") or settings.get("SMTP_HOST", "")
    port = int(os.environ.get("TRIPTOASIA_SMTP_PORT") or settings.get("SMTP_PORT") or 587)
    user = os.environ.get("TRIPTOASIA_SMTP_USER") or settings.get("SMTP_USER", "")
    pwd = os.environ.get("TRIPTOASIA_SMTP_PASSWORD") or settings.get("SMTP_PASSWORD", "")
    from_addr = settings.get("SMTP_FROM_EMAIL") or user

    if not (host and user and pwd and recipient):
        return False, "SMTP credentials or recipient email not configured."

    try:
        msg = MIMEMultipart()
        msg["From"] = from_addr
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            server.starttls()
        server.login(user, pwd)
        server.sendmail(from_addr, [recipient], msg.as_string())
        server.quit()
        return True, ""
    except Exception as e:
        return False, str(e)


def _send_whatsapp_business_api(message_text, recipient_phone, settings):
    """Attempts real WhatsApp Business Cloud API delivery. Returns (ok: bool, error_msg: str)."""
    url = os.environ.get("TRIPTOASIA_WA_API_URL") or settings.get("WHATSAPP_API_URL", "")
    token = os.environ.get("TRIPTOASIA_WA_API_TOKEN") or settings.get("WHATSAPP_API_TOKEN", "")
    if not (url and token and recipient_phone):
        return False, "WhatsApp Business API endpoint, token, or recipient phone not configured."

    clean_phone = "".join(ch for ch in str(recipient_phone) if ch.isdigit())
    payload = json.dumps({
        "messaging_product": "whatsapp",
        "to": clean_phone,
        "type": "text",
        "text": {"body": message_text}
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if 200 <= resp.status < 300:
                return True, ""
            return False, f"HTTP {resp.status}"
    except urllib.error.HTTPError as he:
        return False, f"HTTP {he.code}: {he.reason}"
    except Exception as e:
        return False, str(e)


def run_reminder_cycle(reference_date=None, retry_failed=True):
    """
    Executes one complete daily reminder check cycle:
      1. Finds all upcoming confirmed services with reminder_date <= reference_date <= travel_date.
      2. Generates In-App notification (deduplicated per duty_sheet_id + channel + date).
      3. Dispatches Email & WhatsApp Business API notifications ONLY if configured.
      4. Optionally retries failed deliveries (max 3 retries).
    Returns summary dict.
    """
    database.init_db()
    database.sync_vendor_reconfirmation_reminders()
    ref_d = reference_date or date.today()
    ref_str = ref_d.strftime("%Y-%m-%d") if hasattr(ref_d, "strftime") else str(ref_d)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    settings = database.get_settings()
    channels = get_delivery_channel_status(settings)
    due_items = database.get_due_reconfirmation_duty_sheets(reference_date=ref_d)

    # Also inspect dual 5-day (1st) and 4-day (2nd) schedules in vendor_reconfirmation_reminders
    conn_r = database.get_connection()
    rem_schedules = {
        r["duty_sheet_id"]: dict(r)
        for r in conn_r.execute("SELECT * FROM vendor_reconfirmation_reminders").fetchall()
    }
    conn_r.close()

    summary = {
        "run_at": now_str,
        "reference_date": ref_str,
        "due_services_found": len(due_items),
        "first_reminders_sent": 0,
        "second_reminders_sent": 0,
        "in_app_created": 0,
        "email_sent": 0,
        "whatsapp_sent": 0,
        "skipped_duplicates": 0,
        "failed": 0,
        "retried": 0,
        "channels": channels
    }

    for item in due_items:
        # Cancelled services must NEVER generate reminders
        if item.get("booking_status") == "Cancelled":
            continue
        ds_id = item["duty_sheet_id"]
        bkg_id = item.get("booking_id", "")
        staff = item.get("assigned_staff") or "Operations Desk"
        sched_row = rem_schedules.get(ds_id) or {}
        if sched_row.get("status") in ("Cancelled", "Reconfirmed"):
            continue

        # Determine whether this is 1st reminder (5 days before) or 2nd reminder (4 days before if still pending)
        r1_date = sched_row.get("first_reminder_date") or item.get("reminder_date") or ref_str
        r2_date = sched_row.get("second_reminder_date") or r1_date
        reminder_stage = None
        if not sched_row.get("first_sent_at") and ref_str >= r1_date:
            reminder_stage = "first"
        elif sched_row.get("first_sent_at") and not sched_row.get("second_sent_at") and ref_str >= r2_date:
            reminder_stage = "second"

        stage_label = "[2nd Reminder] " if reminder_stage == "second" else ""
        msg = stage_label + build_reconfirmation_message(item)
        sched_ts = f"{ref_str} {settings.get('REMINDER_RUN_TIME', '09:00')}:00"

        # 1. In-App Notification (always active, deduplicated per date & stage)
        if database.has_reminder_been_sent(ds_id, "In-App", ref_str):
            summary["skipped_duplicates"] += 1
        else:
            database.log_reminder_history({
                "duty_sheet_id": ds_id,
                "booking_id": bkg_id,
                "reminder_type": "In-App",
                "recipient": staff,
                "message": msg,
                "scheduled_at": sched_ts,
                "sent_at": now_str,
                "delivery_status": "Sent",
                "retry_count": 0,
                "error_message": ""
            })
            summary["in_app_created"] += 1
            if reminder_stage == "first":
                summary["first_reminders_sent"] += 1
                conn_u = database.get_connection()
                conn_u.execute(
                    "UPDATE vendor_reconfirmation_reminders SET first_sent_at = ?, status = 'First Sent', updated_at = ? WHERE duty_sheet_id = ?",
                    (now_str, now_str, ds_id)
                )
                conn_u.commit()
                conn_u.close()
            elif reminder_stage == "second":
                summary["second_reminders_sent"] += 1
                conn_u = database.get_connection()
                conn_u.execute(
                    "UPDATE vendor_reconfirmation_reminders SET second_sent_at = ?, status = 'Second Sent', updated_at = ? WHERE duty_sheet_id = ?",
                    (now_str, now_str, ds_id)
                )
                conn_u.commit()
                conn_u.close()

        # 2. Email Reminder (ONLY if genuinely configured)
        if channels["email"]["configured"]:
            if database.has_reminder_been_sent(ds_id, "Email", ref_str):
                summary["skipped_duplicates"] += 1
            else:
                recip = channels["email"]["recipient"]
                subj = f"[TriptoAsia Operations] Vendor Reconfirmation Due – {bkg_id} ({item.get('travel_date')})"
                ok, err = _send_email_smtp(subj, msg, recip, settings)
                database.log_reminder_history({
                    "duty_sheet_id": ds_id,
                    "booking_id": bkg_id,
                    "reminder_type": "Email",
                    "recipient": recip,
                    "message": msg,
                    "scheduled_at": sched_ts,
                    "sent_at": now_str if ok else None,
                    "delivery_status": "Sent" if ok else "Failed",
                    "retry_count": 0 if ok else 1,
                    "error_message": err
                })
                if ok:
                    summary["email_sent"] += 1
                else:
                    summary["failed"] += 1

        # 3. Optional WhatsApp Business API (ONLY if genuinely configured)
        if channels["whatsapp_api"]["configured"]:
            if database.has_reminder_been_sent(ds_id, "WhatsApp API", ref_str):
                summary["skipped_duplicates"] += 1
            else:
                recip_ph = channels["whatsapp_api"]["recipient"]
                ok, err = _send_whatsapp_business_api(msg, recip_ph, settings)
                database.log_reminder_history({
                    "duty_sheet_id": ds_id,
                    "booking_id": bkg_id,
                    "reminder_type": "WhatsApp API",
                    "recipient": recip_ph,
                    "message": msg,
                    "scheduled_at": sched_ts,
                    "sent_at": now_str if ok else None,
                    "delivery_status": "Sent" if ok else "Failed",
                    "retry_count": 0 if ok else 1,
                    "error_message": err
                })
                if ok:
                    summary["whatsapp_sent"] += 1
                else:
                    summary["failed"] += 1

    # 4. Retry previously failed reminders (up to 3 attempts)
    if retry_failed:
        conn = database.get_connection()
        c = conn.cursor()
        failed_rows = [dict(r) for r in c.execute("""
            SELECT * FROM reminder_history
            WHERE delivery_status = 'Failed' AND retry_count < 3
        """).fetchall()]
        conn.close()

        for fr in failed_rows:
            rtype = fr.get("reminder_type")
            ok, err = False, "Channel not configured"
            if rtype == "Email" and channels["email"]["configured"]:
                subj = f"[Retry] Vendor Reconfirmation Due – {fr.get('booking_id')}"
                ok, err = _send_email_smtp(subj, fr.get("message", ""), fr.get("recipient", ""), settings)
            elif rtype == "WhatsApp API" and channels["whatsapp_api"]["configured"]:
                ok, err = _send_whatsapp_business_api(fr.get("message", ""), fr.get("recipient", ""), settings)
            else:
                continue

            summary["retried"] += 1
            database.log_reminder_history({
                "reminder_id": fr["reminder_id"],
                "duty_sheet_id": fr["duty_sheet_id"],
                "booking_id": fr.get("booking_id", ""),
                "reminder_type": rtype,
                "recipient": fr.get("recipient", ""),
                "message": fr.get("message", ""),
                "scheduled_at": fr.get("scheduled_at"),
                "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S") if ok else None,
                "delivery_status": "Sent" if ok else "Failed",
                "retry_count": int(fr.get("retry_count", 0)) + 1,
                "error_message": "" if ok else err,
                "created_at": fr.get("created_at")
            })
            if ok:
                if rtype == "Email":
                    summary["email_sent"] += 1
                elif rtype == "WhatsApp API":
                    summary["whatsapp_sent"] += 1
            else:
                summary["failed"] += 1

    return summary


def main():
    parser = argparse.ArgumentParser(description="TriptoAsia DMC Automated Vendor Reconfirmation Reminder Scheduler")
    parser.add_argument("--run-once", action="store_true", help="Run a single reminder check cycle and exit")
    parser.add_argument("--daemon", action="store_true", help="Run continuously and trigger daily at configured REMINDER_RUN_TIME")
    parser.add_argument("--date", type=str, default="", help="Override reference date (YYYY-MM-DD) for testing")
    args = parser.parse_args()

    ref_d = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else None

    if args.daemon:
        print("[reminder_scheduler] Starting daily background scheduler daemon...")
        last_run_date = None
        while True:
            settings = database.get_settings()
            run_time = settings.get("REMINDER_RUN_TIME", "09:00")
            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")
            if now.strftime("%H:%M") >= run_time and last_run_date != today_str:
                res = run_reminder_cycle()
                print(f"[reminder_scheduler] Daily run complete: {json.dumps(res)}")
                last_run_date = today_str
            time.sleep(60)
    else:
        res = run_reminder_cycle(reference_date=ref_d)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
