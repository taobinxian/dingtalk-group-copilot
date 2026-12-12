# dingtalk-group-copilot

> **Superseded by [`taobinxian/im-copilot`](https://github.com/taobinxian/im-copilot)**
>
> This repository contains the legacy **scheduled-polling** skill (`poll_group.py`). It has been superseded by **[`im-copilot`](https://github.com/taobinxian/im-copilot)**, which upgrades to:
> - **Real-time event streams** via `dws event +listen-im` (with 1.8s debounce merging)
> - **8-second dual-channel owner self-commands** with strict 3-rule anti-false-trigger gating (`@yourself` / `/ai`, `@ai`, `@助手` / quoting AI replies)
> - **Two-tier active-topic relevance tracking** for non-`@me` follow-up messages
> - **Platform-extensible `IMAdapter` architecture** (DingTalk included; ready for Feishu & WeCom)
>
> **One-command migration:**
> ```bash
> git clone https://github.com/taobinxian/im-copilot.git
> cd im-copilot
> ./install.sh --remove-legacy
> ```
>
> *(Note: The companion `skills/dingtalk-group-mention/` skill remains hosted here for backward compatibility.)*

---

An AI agent skill and helper script for scheduled DingTalk group collaboration powered by the `dws` CLI. It turns passive group monitoring into a three-tier copilot workflow: silent polling, versioned deliverable revision/upload/recall, and `@mention` triage with an explicit autonomous-vs-escalation boundary.

## What It Covers

- **Three-tier message triage**:
  - **Case A (Deliverable Feedback)**: Revises target docs/decks/diagrams, bumps version numbers, uploads new files (`--ai-tag=true`), fetches new `openMessageId`s, recalls superseded files, and notifies the requester via Markdown `@mention` (avoiding raw ID leaks in plain-text replies).
  - **Case B (`@mention` Copilot)**: Inspects quoted context, handles factual Q&A, material re-sending, and non-binding doc edits autonomously with a post-action report, while queuing schedule, staffing, scope/acceptance commitments, permissions, or ambiguous requests in `pending_decisions` for human sign-off.
  - **Case C (Noise Filtering)**: Appends unrelated message IDs to `handled_msg_ids` and refreshes `last_checked_time` silently without spamming the group.
- **Reliable `dws` practices built in**: Clears proxy env vars to avoid local Go x509 proxy errors, keeps `--ai-tag=true` enabled on all outbound messages, uses Markdown channel for `@mentions` followed by read-back verification, and isolates `monitor_state.json` inside session scratch storage.
- **Companion skill `dingtalk-group-mention`** (`skills/dingtalk-group-mention/`): Generalized protocol for triggering real blue-highlight `@mentions` (`[AT_USER:<staffId>:<displayName>]` / `[AT_ALL]`), optional requester-only free in-app DING notifications (`dws ding +send-personal --type app`), and cross-org `staffId` lookup/capture with private member mappings kept locally in `~/.config/dingtalk-group-mention/members.json` (template in `references/members.example.json`).

## Prerequisites

- Authenticated `dws` CLI (`dws chat +chat-messages`, `dws contact +me`, `dws chat +messages-send`, `dws chat +messages-recall`)
- Python 3.9+

## Installation

```bash
git clone https://github.com/taobinxian/dingtalk-group-copilot.git
cd dingtalk-group-copilot
./install.sh
```

Preview target directories before copying:

```bash
./install.sh --dry-run
```

To also install the companion `dingtalk-group-mention` skill:

```bash
mkdir -p ~/.agents/skills/dingtalk-group-mention ~/.config/dingtalk-group-mention
cp -R skills/dingtalk-group-mention/* ~/.agents/skills/dingtalk-group-mention/
cp skills/dingtalk-group-mention/references/members.example.json ~/.config/dingtalk-group-mention/members.json
```

## Polling Script Usage

```bash
python3 ~/.agents/skills/dingtalk-group-copilot/scripts/poll_group.py \
  --state /path/to/scratch/monitor_state.json \
  --limit 25
```

- When no new relevant messages exist, it updates `last_checked_time` in `monitor_state.json` and exits silently.
- When new messages arrive, it prints full JSON payloads for classification without modifying `last_checked_time` until handled.

## License

[MIT](./LICENSE)
