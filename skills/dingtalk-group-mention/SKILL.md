---
name: dingtalk-group-mention
description: 钉钉协作群蓝字真 @ 成员、应用内 DING 交付强提醒与跨组织 userId 排查指南。Use when 需要在钉钉机器人群回复中触发真正的蓝字高亮 @ 提醒、异步任务交付后补发免费应用内 DING 通知，或遇到跨组织 DWS 查不到成员 staffId/userId 需要引导捕获与维护本地成员映射表时触发。
---

# 钉钉协作群蓝字真 @ 与交付强提醒指南 (`dingtalk-group-mention`)

本技能用于规范钉钉 Stream / 机器人桥接通道下的**真实蓝字 `@mention`**、**可选应用内 DING 强提醒**，以及**跨组织查不到成员 `userId` 时的标准排查流程**。

## 1. 本地私有成员映射（配置与技能分离）

严禁把真实成员姓名、`staffId`、`openDingTalkId`、组织 `profile` 或业务内网地址直接写进开源仓库。先基于 [references/members.example.json](references/members.example.json) 在本机创建私有配置：

- 推荐本机路径：`~/.config/dingtalk-group-mention/members.json`（权限建议 `600`）
- 每个成员记录建议包含：`aliases`（常用称呼/别名）、`display_name`（展示姓名）、`staff_id`（当前群所属组织的 `userId`）、`open_dingtalk_id`（应用内 DING 所需 ID）、`org_note`（组织备注）
- 可按需在配置文件中记录 `dws_profile`（该群所属组织的 `dws` profile 标识）与 `default_links`（交付时顺手附上的常用入口地址）

## 2. 触发蓝字真 @ 的输出规范

在钉钉机器人回复通道中，正文里手写 `@姓名` 仅显示为纯文本，不会触发蓝字高亮与强提醒。需要真正艾特群成员时，在回复**末尾单独占一行**输出桥接器指令：

- **@ 单人**：`[AT_USER:<staffId>:<displayName>]`
- **@ 多人**：每位成员单独占一行连续输出
- **@ 全员**：`[AT_ALL]`

### 避坑红线

1. 正文若只是举例讨论该语法，切勿把示例指令放在行首单独成行，以免被桥接器误解析并误触艾特。
2. 严禁猜测或编造 `staffId`；严禁把 `openDingTalkId` 或其他钉钉组织的 `staffId` 填进 `[AT_USER:...]`。
3. 严禁在群回复中意外输出其他机器人的 `@` 提及，避免触发循环接力。
4. 若本地 `members.json` 配置了该业务线对应的 `default_links`，最终交付并 `@` 相关成员时可一并附上直达链接，方便手机端一键打开。

## 3. 异步任务交付可选补发应用内 DING（防漏看 + 防打扰）

对于耗时/异步交付任务（如视频渲染、批量整理、代码发布上线、长报告生成等），若仅靠群内 `@` 容易漏看，可在最终交付时通过 `dws` 补发一次**免费的应用内 DING（`--type app`）**（严禁未经用户明确同意使用收费的 `--type sms` 或 `--type call`）：

```bash
env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
  dws --profile "<DWS_PROFILE>" ding +send-personal \
  --type app \
  --users "<OPEN_DINGTALK_ID>" \
  --content "【任务已完成】<简明交付摘要，请到协作群查收>" \
  --yes --format json
```

- **谁发起就只 DING 谁**：默认只通知发起该任务的成员，避免顺带打扰群内无关同事；仅在明确要求同时通知多人时，才用英文逗号拼接多个 `openDingTalkId`。
- **只发终态**：简短问答或中间进度播报不发 DING，仅在最终交付完成时发 1 次。

## 4. 未知成员 `staffId` 排查与获取流程

当目标成员不在本地 `members.json` 中时，按以下顺序定位其在**当前群所属组织**的真实 `staffId`：

1. **查本地映射表**：优先读取 `~/.config/dingtalk-group-mention/members.json`，命中后直接使用。
2. **查当前对话上下文**：若对方刚在当前群发言，桥接器通常会在消息头透传 `(userId: <staffId>)`，直接取用。
3. **用 DWS 查询（必须先确认组织一致）**：
   - 先执行 `dws profile list --format json` 核对当前登录组织是否与群所属组织一致（同一人在不同企业组织的 `staffId` 互不通用）。
   - 组织一致时执行：`dws aisearch person --query "<姓名>" --dimension name --format json`；若命中多候选必须先向用户消歧，禁止默认取第一项。
   - 多组织场景使用一次性 `--profile <corpId:userId>` 做只读查询，不要擅自执行 `profile switch`。
4. **跨组织查不到时的两种兜底**：
   - **群内回传捕获（最快）**：请目标成员在群里随便发一条消息（甚至一个表情），由桥接器自动透传其真实 `staffId` 到下一轮上下文；
   - **管理后台复制**：由组织管理员登录钉钉 OA 管理后台 `https://oa.dingtalk.com/` → 切换至当前群所属组织 → **通讯录** → **成员管理** → 点开目标成员详情复制 **UserID**。

获取到可复用的新成员信息后，直接补录到本地 `~/.config/dingtalk-group-mention/members.json` 即可。
