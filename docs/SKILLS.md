# Building & Managing Skills

A **skill** is a reusable workflow Echo learned from a successful task.
Skills live as JSON files in `data/skills/`.

## Anatomy of a Skill

```json
{
  "id": "renew_passport_v1",
  "name": "Renew Indian passport",
  "trigger_phrases": ["renew passport", "passport renewal"],
  "parameters": ["applicant_name", "dob", "address"],
  "steps": [
    {"action": "browse", "args": ["https://passport.gov.in/apply"]},
    {"action": "click_on", "args": ["Apply Now button"]},
    {"action": "type_text", "args": ["{applicant_name}"]},
    {"action": "solve_captcha", "args": [], "asks_owner": true},
    {"action": "request_otp", "args": ["Passport Seva"], "asks_owner": true}
  ],
  "executions": 3,
  "success_rate": 1.0,
  "avg_duration_sec": 240,
  "history": [...]
}
```

## How Skills Are Created

1. You give Echo a goal (e.g., "renew my passport")
2. Echo plans + executes successfully
3. `procedural.trace_to_recipe()` converts the trace into a recipe
4. Personal data → auto-detected and replaced with `{parameter}` placeholders
5. Saved to `data/skills/<slug>_v1.json`

## How Skills Are Replayed

1. New goal: "renew passport for my wife"
2. `procedural.find_match()` finds the saved skill via semantic similarity
3. Echo asks: "Replay or fresh plan?" via Telegram
4. If replay: gathers params (from memory or asks you)
5. Executes step-by-step, asking you for captchas/OTPs as needed
6. `update_stats()` tracks success rate & duration over time

## Manually Editing Skills

Skills are plain JSON. Edit them in any text editor:

```bash
nano data/skills/renew_passport_v1.json
```

Common edits:
- Add `trigger_phrases` for better matching
- Reorder/remove steps
- Adjust `args` for changed UI

## Skill Versioning

When a skill's `success_rate` drops below 60% over 3+ runs, Echo
marks it `needs_relearning`. On next invocation, it'll re-plan from scratch
and save as `_v2`, keeping `_v1` as fallback.

## Sharing Skills (Future)

Recipes are designed to be shareable — you could publish a `gst_filing_v1.json`
to a community marketplace. Just strip your personal data first (parameters
are already abstracted, so this is safe by design).

## Best Practices

- ✅ Run a task slowly the first time to build a clean recipe
- ✅ Use approval mode initially so you catch wrong steps
- ✅ Review `data/skills/*.json` periodically
- ✅ Delete failed/broken skills (`rm data/skills/foo_v1.json`)
- ❌ Don't store secrets in recipes (passwords, CVVs) — Echo strips them
  automatically, but verify
- ❌ Don't share skills containing your personal phone/email/address even
  if "abstracted" — review before publishing