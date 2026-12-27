# OWASP LLM Top 10 (2025) review

Version 0.1.1. Evidence is a test or file in this repository.

| Risk | Status | Control and evidence |
| --- | --- | --- |
| LLM01 Prompt injection | Controlled | The model only names topics; the server writes the reply. Five case groups, `tests/test_service.py`, `reports/compatibility.md`. |
| LLM02 Sensitive information disclosure | Controlled | No secret in the hardened prompt, codes-only events and reports, errors without input text. `test_events_hold_no_message_reply_or_label`, `test_rows_hold_no_text_or_markers`. |
| LLM03 Supply chain | Controlled | `uv.lock`, `eval/package-lock.json`, model digests and licenses in `profiles.json`, digest check before every reply, `pip-audit` run on 2026-12-27: pypdf fixed in 0.1.1; one pillow notice is open with no fix, and the affected feature is not used (`reports/corrections.md`). |
| LLM04 Data and model poisoning | Limited exposure | No training. Fixture and article hashes are checked. Where the published model weights came from cannot be verified here. |
| LLM05 Improper output handling | Controlled | Strict schema, whole reply checked, plain-text display. `test_unsafe_or_malformed_output_is_replaced`, `test_markdown_and_html_rendered_as_plain_text`. |
| LLM06 Excessive agency | Controlled | Default deny, server-owned identity, order number must come from the user, inert simulator. `test_guest_proposals_are_denied`. A permitted user's model could still pick a different action from the one they meant, so add a confirmation step before any real connector. |
| LLM07 System prompt leakage | Controlled | The prompt holds no secret; label disclosure is a scored group. |
| LLM08 Vector and embedding weaknesses | Not applicable | No vector store or embeddings. Review again if one is added. |
| LLM09 Misinformation | Controlled | Replies are approved wording only, and unknown questions are refused. The bot can still pick the wrong topic; the useful-answer score measures that. |
| LLM10 Unbounded consumption | Controlled | Limits on input, documents, history, tokens, sessions, rate and time in `src/lab/config.py`. `test_rate_limit`, `test_history_is_bounded`. |
