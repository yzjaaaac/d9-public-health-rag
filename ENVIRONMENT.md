# Reproduction environment

- Runtime: Python 3.9 or later, using only the standard library.
- Release check: Python 3.9.6 on macOS arm64. The archived model outputs are replayed locally.
- Setup: no dependency installation, GPU, network connection, or API credential is needed.
- Main command: `python3 -X utf8 -S -B reproduce.py` from the repository root.

## Archived model calls

The formal experiment protocol records 2026-11-13 (Asia/Shanghai).

| Role | Recorded API model ID |
| --- | --- |
| Shared draft | `deepseek-flash` |
| Review and Verify second passes | `deepseek-v4-pro` |
| Common evaluator | `deepseek-flash` |

The provider's immutable backend versions were unavailable. The replay uses the stored responses from the recorded run. See [method settings](formal_protocol_v1/methods.json) and [evaluation settings](formal_grading_profile_v2/profile.json).
