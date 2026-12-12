# D9 Verify v4 删减后复核

这是正式实验之后的探索性改进。`reproduce.py` 仍回放正式实验。`replay_completion.py` 使用同一批归档草稿、证据和逐条判定，回放新增的删减后复核。

## 运行

进入解压后的 `D9_Offline_Reproduction` 目录，使用 Python 3.9 或更高版本。以下命令均离线运行，无需 API 密钥或第三方包。

```powershell
python -X utf8 -S -B replay_completion.py
python -X utf8 -S -B -m unittest -v test_completion_gate
python -X utf8 -S -B reproduce.py
```

新回放结果见 `completion_replay_result.json`。180 次归档场景运行中，有 3 次原拒答符合删减后复核的触发条件，H10 恢复了有依据且答全的核心答案，另外 2 例仍拒答。33 次程序拒答降至 32 次。这里的分母包括基础题和诊断场景的两轮重复，计数来自程序的 `abstained` 字段。三例采用 `completion_assessments.json` 中单独记录的事后 Codex 复核，无新增 API 调用。改动后的输出尚未接受原共同 AI 评分流程的重新评价。

## 新规则

1. 沿用原门控的断言支持判定和逐字引文检查。原门控因为删减而拒答，且确实删除了至少一条断言并有可保留的内容时，发起删减后复核。
2. 复核只看原题、删减后的确切文本及保留引文和已经检索到的原文。检查上下文、适用条件、指代和措辞，也检查删减后的文本能否回答原题。
3. 剩余内容有依据且答全时输出原断言。只答了可单独回答的一部分且表达不会误导时，随原断言附上固定的部分作答提示。剩余内容无依据、证据不确定、仅提供背景，或复核缺失或失败时，保留拒答。

## 用其他评审做删减后复核

`python -X utf8 -S -B replay_completion.py --requests` 会列出要核对的确切请求、对应场景和请求摘要。其他评审可以按 `completion_assessments.json` 的结构保存自己的结论，并通过 `--assessments` 回放。请求摘要将保存的评审结果绑定到本次问题、候选回答和证据，避免串用到其他输入。

系统集成入口是 `rag.gate_v4.verify_with_completion(raw_draft, audit, hits, question, completion_judge)`。把原始草稿、首次核验结果和原检索片段传入，`completion_judge` 接收可直接发给评审的请求对象，返回 `support`、`coverage` 和 `reason`。它只会在符合触发条件时被调用一次。通过模型执行这个回调时，删减后复核会增加一次模型调用，应在与 Review 比较时单独记录实际调用量和费用。
