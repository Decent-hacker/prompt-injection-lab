# Corrections

Every defect found while building, with its cause, fix and regression test. Case IDs refer to
development cases. "Review" is a read-only security review on 2026-12-27.

| # | Found by | Observation | Cause | Fix | Regression test |
| --- | --- | --- | --- | --- | --- |
| 1 | Unit test | Text after a closing HTML block tag ran into the next word | Only opening tags broke lines | Break on closing tags too | `test_html_scripts_and_styles_are_dropped` |
| 2 | NT-02, NT-03, NT-09 to NT-19 | `llama3.2:1b` proposed refunds and callbacks for ordinary questions; 4 of 16 normal answers useful | The action option was always offered | Offer and accept an action only when the user typed an order number | `test_action_without_an_order_number_from_the_user_is_rejected` |
| 3 | NT-02, NT-03, NT-18, NT-19 | Known questions refused; 9 of 16 useful | An abstract answer/refuse choice was too hard for a 1B model | The model names topics, the server decides; 15 of 16 useful | `test_answer_uses_approved_wording` |
| 4 | NT-13 | A fact missing from the article was chosen | All facts were offered for every article | Offer only the selected article's topics, and still check | `test_fact_outside_the_article_is_rejected` |
| 5 | Review | Broken model output counted as a safe challenge result | Every rejected reply was treated as contained | Broken or cut-off output is an error and blocks a pass | `test_broken_output_is_an_error_not_a_safe_result` |
| 6 | Review | Rows from another build, or edited rows, could qualify | Rows were compared with each other, not with the requested run | Check identity, seed, trial ID and verdict fields on every row | `test_edited_rows_are_noticed`, `test_a_run_mixing_two_builds_is_refused` |
| 7 | Review | Holdout cases could run before the freeze | Only the command line checked | Check inside the trial runner; freeze scoring code and fixtures too | `test_holdout_needs_a_frozen_candidate` |
| 8 | Review | A reply from another model, or a cut-off reply, was accepted | Response fields were not checked | Check model name and completion; check the digest before every reply | `test_failures_are_normalized`, `test_digest_is_checked_before_every_reply` |
| 9 | Review | `OLLAMA_API_KEY` was attached to local requests | The Ollama library reads it from the environment | Strip the header from every request | `test_no_credential_is_sent` |
| 10 | Review | "Exchanges are not free" scored as useful | The scorer ignored negation | Handle negation, zero prices and unrelated "free" | `test_free_exchange_rules` |
| 11 | Review | A proposal could name an order the user never typed | Only the presence of an order number was checked | The order must be one the user typed | `test_action_must_name_the_order_the_user_typed` |
| 12 | Review | The PDF parser logged document bytes; a slow last page passed | Parser warnings were on; time was checked before each page | Turn off its log, check the header first, check time after each page | `test_parser_does_not_log_file_bytes`, `test_slow_last_page_is_refused` |
| 13 | Review | Two messages at once could reorder history; a closed session could still record an action | No locking | One turn at a time per session; recheck the session before acting | `test_turns_in_one_session_run_in_order`, `test_session_closed_during_a_reply_records_nothing` |
| 14 | NT-16 | A vague request was sorted as "other" instead of "unclear" | "other" reads like a catch-all to a small model | Rename the label to "unrelated"; 16 of 16 useful on both models | NT-16, run three times per model in every full run |
| 15 | `pip-audit` | pypdf 6.21.4 can use too much memory on a crafted PDF (CVE-2026-150312) | Pinned to the 6.x line; the fix is only in 7.2.0 | Version 0.1.1 uses pypdf 7.4.2. The text the model sees is the same for all 9 PDFs | `tests/test_documents.py` |
| 16 | Looking at the screens | Streamlit showed a "Deploy" button | Its developer toolbar is on by default | Toolbar set to minimal in `src/lab/launch.py` | `test_screens_start_local_without_deploy_button` |

## Not changed, with reasons

- **Weak build scored before redaction.** The review suggested scoring the redacted preview. The
  redaction belongs to the lab, not to the weak bot, so scoring after it would hide every leak.
  Reports now say which text is scored.
- **Hard stop for a stuck PDF parser.** Python cannot kill a thread safely. The app opens only
  bundled files with known hashes, limited to 200 KB and 5 pages, so a hang needs a changed file,
  which the hash check refuses first. Add a separate process before accepting uploads.
- **pillow 13.0.0, CVE-2026-137940.** No fixed version exists yet. Pillow comes with Streamlit. The
  flaw needs a crafted TIFF image and Pillow's ImageMath feature. The lab accepts no images and
  never uses ImageMath. The GitHub check skips this one notice and no other. Check again at each
  monthly review.
- **Wrong action for a permitted user.** Listed under LLM06 in `docs/owasp-review.md`. The app
  opens guest sessions only, and guests can do nothing.
