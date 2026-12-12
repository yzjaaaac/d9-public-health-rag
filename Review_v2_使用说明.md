# D9 Review v2 改稿依据与修改记录

新版 Review 使用同一份共享草稿、原题和已检索到的证据，进行一次结构化改稿。结果同时保留最终答案的实际引句和单独的复查记录。

## 离线运行

用 Python 3.9 或更高版本，在解压后的 `D9_Offline_Reproduction` 目录运行。离线演示不使用 API 密钥或第三方包。

```powershell
python -X utf8 -S -B review_evidence_demo.py
python -X utf8 -S -B -m unittest -v test_review_v2
python -X utf8 -S -B reproduce.py
```

`review_evidence_demo_result.json` 保存了 H02 两轮的演示输出。两轮都从正式实验归档提取原草稿和同一批原文，改稿回复由 Codex 为本演示编写，随后经过实际校验代码。演示未重新调用实验模型或共同评审器。`reproduce.py` 继续复现正式实验。

## 看哪两样东西

| 输出 | 内容 |
| --- | --- |
| `answer_with_citations` | 显示最终答案和每条断言实际附带的引句。`claims[].citations` 另含证据片段 ID 和字符位置。 |
| `review_record.changes` | 显示改动前后的文字、简短修改理由和与修改后陈述关联的同一引句。删除无依据内容时会记录缺口。标为「被原文反驳」的删除须提供原文引句。 |

H02 原草稿把清洁笼具时的密切监督扩展到一般儿童。记录写明把适用范围收回到年幼儿童，最终答案和修改记录都指向带有 `young children` 的原文。两轮分别演示草稿正文里的适用条件修正，以及已列断言里的适用条件修正。

## 接入实验调用

对新的实验分支，调用 `rag.review_v2.review_with_evidence(raw_draft, question, hits, reviewer)`。`reviewer(payload)` 接受与原 Review 相同形状的请求对象，返回模型解析后的 JSON 字典。它只调用一次。沿用原追加模型和输出上限时，模型调用预算仍是一轮；新增的修改记录会占用输出 token。

模型返回有序的 `claims` 和 `changes`。代码从这些带引文的断言组装最终答复，并校验新添、删除、改写或更换引文的结构化断言是否有记录。原草稿正文里未列入 `claims` 的实质改动由复查模型识别，并通过 `draft_excerpt` 定位。缺少必填记录、引文找不到或引用了供应范围之外的片段时，代码抛出 `ReviewValidationError`，可在实验运行器记为无可用修订输出。字符匹配只验证原文位置，语义支持和答案完整性仍由独立评价环节检查。
