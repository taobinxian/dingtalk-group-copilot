---
name: dingtalk-group-copilot
description: >-
  Use when the user asks to monitor a DingTalk group on a schedule, track
  feedback on deliverables/documents, handle @mentions on their behalf with an
  autonomous-vs-escalation boundary, and upload/recall updated files via dws.
---

# DingTalk Group Copilot

将钉钉群从「被动看群」变成「定时巡检 + 交付物版本闭环 + `@我` 分级协同」的工作流程。

## 前置红线

1. **必须带 AI 角标**：所有通过 `dws` 发送的群消息、文件与卡片均保持/显式传入 `--ai-tag=true`，严禁 `--ai-tag=false`。
2. **清空代理直连**：所有 `dws` 命令统一通过以下前缀执行，保持原生 TLS 校验：
   ```bash
   env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY dws ...
   ```
3. **群内 `@人` 必须走 Markdown 通道**：严禁在 `+messages-reply` 中使用 `--at-open-dingtalk-ids`（会露出原始 `<@openDingTalkId>`）。必须使用：
   ```bash
   dws chat +messages-send --as user --group "<CID>" --title "<标题>" \
     --markdown "<@SENDER_ID> ..." --at-open-dingtalk-ids "<SENDER_ID>" \
     --ai-tag=true --yes --format json
   ```
   发完立即调用 `+chat-messages --limit 3` 确认解析为 `@姓名` 且无原始 ID 残留。
4. **状态文件隔离**：巡检状态 `monitor_state.json` 必须落在当前会话的 `scratch/` 目录，不得写入用户的项目交付目录。

---

## 阶段一：初始化状态与守护任务

1. **识别群与本人身份**：
   - 调用 `dws contact +me --format json` 获取本人 `name`、`userId`；在目标群近期消息中核对本人的 `senderId`（`openDingTalkId`）与群昵称/花名，作为 `at_patterns` 与自身消息过滤依据。
   - 若群 ID 未知，用 `dws chat +search` / `dws aisearch` 定位并确认 `group_id`。
2. **创建 `scratch/monitor_state.json`**：
   ```json
   {
     "group_id": "<cid...>",
     "group_name": "<群名>",
     "owner": {
       "name": "<姓名>",
       "nickname": "<群昵称/花名>",
       "senderId": "<openDingTalkId>",
       "userId": "<userId>",
       "at_patterns": ["@<姓名>", "@<群昵称>"]
     },
     "current_version": "V1.0",
     "work_dir": "<交付物目录>",
     "scratch_dir": "<会话 scratch 目录>",
     "latest_files": [],
     "latest_file_msg_ids": [],
     "handled_msg_ids": [],
     "pending_decisions": [],
     "last_handled_time": "",
     "last_checked_time": ""
   }
   ```
3. **注册守护定时任务**：使用 `schedule`（`CronExpression: "*/10 * * * *"` 或用户指定周期，`IsDaemon: true`），在 Prompt 中固化拉取脚本路径与下文三类分级处理规则，直到用户明确要求取消才调用 `manage_task` `kill`。

---

## 阶段二：单命令轮询与消息过滤

每轮定时唤醒执行：

```bash
python3 ~/.agents/skills/dingtalk-group-copilot/scripts/poll_group.py \
  --state "<scratch>/monitor_state.json" --limit 25
```

- 脚本读取 `messages`（兼容 `result.messages`），自动过滤：`handled_msg_ids`、`messageAiSendFlag == "DWS"`、本人 `owner.senderId` 发出的消息，以及 `createTime <= last_handled_time` 的旧消息。
- **若 `NEW_COUNT == 0`**：脚本自动刷新 `last_checked_time` 并退出，本轮静默结束，**禁止**向群里发言。
- **若 `NEW_COUNT > 0`**：输出新消息完整 JSON（含 `quotedMessage`、`resourceRefs`），若含图片且上下文指向交付物或 `@我` 但语义不明，先通过 `+messages-resource-download` 下载并委派 `research` subagent 看图识别后再分类。

---

## 阶段三：三类消息分级处理

### Case A：针对交付物/文档的修改要求或反馈（无论是否 `@我`）

1. 按要求修订源码/生成脚本并递增版本号（如 `V1.1 → V1.2`），更新修订记录；校验无敏感凭据或过期测试域名，导出 PDF/PNG 确认版式与中文渲染正常后移除旧版临时文件。
2. `cd "<work_dir>"` 后用相对文件名逐个上传新版文件（`--ai-tag=true`），随后调用 `+messages-query-send-status --open-task-id <ID>` 取回新版 `openMessageId`。
3. 逐个调用 `+messages-recall` 撤回 `latest_file_msg_ids` 中的上一版本文件（若超出钉钉撤回时限则如实向用户和群里说明）。
4. 通过 Markdown 通道发送带 AI 角标的 `@提出人` 通知并回查 `+chat-messages --limit 3` 确认 `@姓名` 渲染正常。
5. 更新 `monitor_state.json`（`current_version`、`latest_files`、`latest_file_msg_ids`、`handled_msg_ids`、`last_handled_time`、`last_checked_time`），并向用户汇报结果。

### Case B：群内明确 `@我`（文本命中 `at_patterns` 或 `quotedMessage.sender` 为本人）的其他事项

1. **先分析上下文**：提取提出人、被引用原消息与具体诉求（需要「我」做什么）。
2. **判断决策边界**：
   - **可自主决策并执行**：
     - 基于本地文档/代码库即可核实答复的纯事实性问题；
     - 已有资料的补充说明或重新发送；
     - 非对外商务/验收承诺类的文档整理与修订；
     - 纯礼节性致谢/收到（仅静默记录，不刷屏）。
     - 执行完成后：如需在群内回复，按 Markdown + `--ai-tag=true` + `--at-open-dingtalk-ids` 发送并回查渲染；随后向用户清晰汇报「谁 `@` 了你、要求做什么、我已代做什么、群里回复了什么」。
   - **不可自主决策（必须先报用户拍板）**：
     - 个人日程或参会时间确认、人力/出差/现场支持安排；
     - 研发排期、功能补做、商务或验收口径承诺；
     - 账号密码、权限开通或生产环境操作；
     - 跨方职责争议或上下文多义无法唯一判断。
     - **严禁擅自代拍板回复群里**。将该消息记入 `monitor_state.json` 的 `pending_decisions` 与 `handled_msg_ids`（防重复提醒），立即向用户汇报：原消息与上下文、需要决策的问题、无法自主决策的原因，以及 2–3 个可选处理建议/拟好的群回复草稿。

### Case C：与交付物无关且未 `@我` 的普通群聊

- 将 `messageId` 追加至 `handled_msg_ids` 并更新 `last_checked_time`，静默结束，不在群里发言。
