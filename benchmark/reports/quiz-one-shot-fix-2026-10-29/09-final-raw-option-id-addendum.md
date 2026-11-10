# Final raw-option-ID AppTest addendum

## Verified Streamlit 1.66.0 behavior

`Radio.options` contains the formatted display strings. `Radio._widget_state` computes `Radio.index` by applying `format_func` to the value supplied to `set_value` and finding that formatted value in `options`.

Therefore, passing a displayed label to `set_value` is invalid for this application: `labels.get(displayed_text)` returns `None`. The raw option ID is required so `labels.get("A")` yields the displayed text and `Radio.index` can serialize the selection.

## Test-only correction

The authenticated test now performs:

```python
option_id = question["options"][0]["id"]
quiz_radio.set_value(option_id)
button(ui, "Nộp bài").click().run()
```

There is no intermediate `run()`. The existing `score_percent == 100` assertion remains the end-to-end check that the display selection reached backend-authoritative grading as the expected option ID. Public-option order and answer-key confidentiality assertions remain unchanged.

## Validation

The focused test was started with workspace-local temp storage and JUnit output, but the Codex wrapper stopped it after collection/start before either process exit or JUnit XML was finalized. It is **BLOCKED**, not PASS.

Run the Phase 3C command in unrestricted Windows PowerShell and require JUnit failures/errors/skips to be zero before granting offline GO.
