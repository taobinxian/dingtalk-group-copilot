#!/usr/bin/env python3
"""Poll a DingTalk group via dws, filter handled/self/DWS messages, and update state when idle."""

import argparse
import datetime
import json
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Poll DingTalk group messages cleanly.")
    parser.add_argument("--state", required=True, help="Path to monitor_state.json")
    parser.add_argument("--limit", type=int, default=25, help="Number of recent messages to fetch")
    args = parser.parse_args()

    with open(args.state, "r", encoding="utf-8") as f:
        state = json.load(f)

    handled = set(state.get("handled_msg_ids", []))
    last_handled = state.get("last_handled_time", "")
    owner_sender_id = state.get("owner", {}).get("senderId", "")

    cmd = [
        "env", "-u", "http_proxy", "-u", "https_proxy", "-u", "all_proxy",
        "-u", "HTTP_PROXY", "-u", "HTTPS_PROXY", "-u", "ALL_PROXY",
        "dws", "chat", "+chat-messages",
        "--group", state["group_id"],
        "--limit", str(args.limit),
        "--no-reactions",
        "--format", "json",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("CMD_ERROR:", res.returncode, res.stderr, res.stdout, file=sys.stderr)
        return 1

    data = json.loads(res.stdout)
    msgs = data.get("messages") or data.get("result", {}).get("messages", [])

    new_msgs = []
    for m in msgs:
        mid = m.get("messageId") or m.get("openMessageId")
        ctime = m.get("createTime", "")
        ai_flag = m.get("messageAiSendFlag", "")
        sid = m.get("senderId") or m.get("senderOpenDingTalkId") or ""
        if mid in handled or ai_flag == "DWS":
            continue
        if owner_sender_id and sid == owner_sender_id:
            continue
        if last_handled and ctime and ctime <= last_handled:
            continue
        new_msgs.append(m)

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if not new_msgs:
        state["last_checked_time"] = now
        with open(args.state, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"NOW={now} TOTAL_FETCHED={len(msgs)} NEW_COUNT=0 UPDATED=true")
        return 0

    print(f"NOW={now} TOTAL_FETCHED={len(msgs)} NEW_COUNT={len(new_msgs)}")
    for m in new_msgs:
        print(json.dumps(m, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
