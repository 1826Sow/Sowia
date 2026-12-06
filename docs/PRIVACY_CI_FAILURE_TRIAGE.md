# SOW IA — CI failure triage (2026-12-06)

Scope: read-only diagnosis of the latest workflow run on `main` (commit
`353d6014b4ce1cce3e167dd608ed40b79a8002bb`) and a narrowly scoped test-harness
correction on `feature/privacy-account-rights`. No production deployment,
Supabase data, secrets, signing material, or application runtime code was changed.

## Findings

### 1. Live browser verification

Workflow run: https://github.com/1826Sow/Sowia/actions/runs/47531893927

The deployed page loaded and rendered the French landing page and login form.
The browser reported no console errors, page errors, failed requests, or bad
HTTP responses. The workflow failed while waiting for the English landing
heading after selecting a language.

The application declares the language choices as the canonical values
`Français`, `English`, `Español`, `中文`, `Deutsch`, and `العربية`
in `i18n.py`. The test selected options by ordinal position even though the
test only needs the canonical option label. This was brittle and provided no
useful guarantee about the accessible option identity.

Correction committed on the audit branch:
- Replace positional option selection with exact accessible-name selection.
- Restore French using the exact `Français` option name.
- Preserve the existing six expected landing-page translations and runtime
  assertions.

Commit: `591c9aa2b9e11b675b27eb3ab85bdf2c5be37bbe`.

This is a test-harness correction, not proof that the deployed language switch
now passes. A fresh workflow run is still required to verify it.

### 2. Supabase two-account RLS integration checks

Workflow run: https://github.com/1826Sow/Sowia/actions/runs/47531893917

The ordinary quality-test job passed: **1,609 tests passed and 4 were skipped**
in 8.08 seconds. The separate real-account integration job failed four cases
because Supabase Auth returned HTTP 400
`invalid_credentials` for the configured TEST user credentials:
- private message isolation;
- memory-item isolation;
- private PDF storage isolation;
- project-register ownership and professional-access gating.

The failure occurs during test-account sign-in, before the RLS assertions
execute. It therefore does not demonstrate an RLS policy failure or success.

No credentials or GitHub secrets were read, changed, or exposed. The test
accounts/secrets require owner-side verification or rotation before this
integration suite can provide evidence.

### 3. Android release bundle signing

Workflow run: https://github.com/1826Sow/Sowia/actions/runs/47531893935

The signing-preparation step stopped because none of the configured existing
keystore/password/alias combinations both unlocks the private key and matches
the registered Google Play upload certificate. The workflow explicitly
reported that no signing material was changed and did not generate a new key.

This cannot safely be repaired by changing or regenerating credentials in an
audit task. The original Play upload key and its existing credentials must be
verified by the account owner. Keep all existing secrets and signing material
unchanged.

## Current status

- Browser-test selector correction: committed on the audit branch; not yet
  rerun against the deployed page.
- Unit/quality test job: passed in the referenced workflow run.
- Real-account RLS integration: blocked by invalid TEST account credentials;
  policy assertions did not run.
- Android signing: blocked by a mismatch among existing signing credentials
  and the registered Play upload certificate.
- PayPal subscription safety workflow: passed in the referenced main push.
- No production changes, secret changes, database mutations, key regeneration,
  pull request, merge, or deployment were performed.

These blockers are external configuration/credential prerequisites, not
issues that should be bypassed by weakening tests or replacing production
signing credentials.


## Latest main-push verification — 2026-12-06

Runs triggered by main commit `81072e0436c1e6eee03295692a9ed3f090941a2b`:

- Quality job: **1,609 passed, 4 skipped** (12.12 seconds).
- PayPal subscription safety: passed.
- Real-account RLS job: failed at the same four TEST-user authentication attempts
  with `invalid_credentials`; the RLS assertions did not execute.
- Live browser job: failed. The root URL returned HTTP 503 in the captured run.
  The page body nevertheless contained the rendered application. The same run
  exposed a test-harness issue: the language test selected options by ordinal
  position, stopped after the Chinese assertion timed out, and did not restore
  French before the independent French login-heading assertion.

Additional audit-branch correction committed:
- bounded retry (three attempts, 15-second intervals) for transient root-page
  HTTP 5xx responses; persistent 5xx remains a hard failure;
- canonical accessible-name selection for each language;
- unconditional French restoration in a `finally` block, so a failed language
  assertion cannot contaminate the independent login-screen assertion;
- explicit reporting of recovered transient root failures.

Commit: `d987a03a6b30951f1a648c3b379a857e32160ad8`.

The corrected workflow has not yet been executed. It is not possible to claim
that the live browser check is now passing until a fresh run executes the
updated workflow. The Supabase credential blocker remains external and is not
bypassed.


## Follow-up verification — 2026-12-06 (audit branch)

The browser test harness was further corrected to select languages using the stable order declared by the application's language catalogue, because Streamlit's BaseWeb menu did not consistently expose option roles to Playwright. The public-page login assertion now checks the rendered SOW IA title and the presence of the two expected inputs rather than depending on a translated French heading after a failed language loop.

Latest workflow runs on audit commit `ea25ff6bcde11c5fd8a031f3c1269e9e0d4744b8`:

- Quality checks: https://github.com/1826Sow/Sowia/actions/runs/47648799582 — **1,631 passed, 4 skipped**; dependency audit reported no known vulnerabilities.
- Live browser verification: https://github.com/1826Sow/Sowia/actions/runs/47648799583 — success.
- PayPal isolated SQL regression probe: https://github.com/1826Sow/Sowia/actions/runs/47648799585 — success. This is a synthetic isolated probe, not a live PayPal payment.

The Supabase real-account RLS integration job was skipped on this feature branch by its workflow condition. Previous attempts on the TEST project stopped at Auth sign-in with `invalid_credentials`; the RLS assertions have not been validated using two real TEST accounts.

The Android release workflow still requires the existing upload keystore and credentials to unlock the private key whose certificate fingerprint matches the registered Play upload certificate. Static inspection confirms the release build reads only the existing signing environment variables. No signing workflow was run in this follow-up, and no secret, key, certificate, or release artifact was changed.

The account-closure UI/orchestrator remains unimplemented; the export remains explicitly partial. The GLOBAL rate-limit migration remains unapplied and requires isolated PostgreSQL execution, concurrency/ACL/rollback tests, and separate authorization before applying to Supabase TEST.

No production deployment, merge, PR, migration, secret change, or signing-material change was performed. These results validate only the named checks, not the entire application or legal compliance.


## Final browser synchronization check — 2026-12-06

The stricter French authentication check initially exposed mixed-language snapshots while the Streamlit app was still rerunning after a language selection. The browser harness now allows the full rerun to settle before reading the UI. This was a browser synchronization issue; it did not justify changing production localization code.

The completed verification on audit commit `3b7a70546050bd8962fc34eae58c6e88decf19a6` passed:

- Live browser workflow: https://github.com/1826Sow/Sowia/actions/runs/47649847798 — success. It checked the six landing-page languages and, after restoring French, confirmed the authentication headings, email/password labels, submit action, and password-recovery label are French; the corresponding English/German labels were absent from the final snapshot.
- Quality workflow: https://github.com/1826Sow/Sowia/actions/runs/47649847705 — **1,631 passed, 4 skipped**; dependency audit reported no known vulnerabilities.
- PayPal isolated SQL regression probe: https://github.com/1826Sow/Sowia/actions/runs/47649847643 — success, using synthetic isolated data.

This verifies the tested public pre-authentication surface only. It does not validate all post-login screens, all six languages across every module, real-account RLS, Android signing, account closure, or the unapplied GLOBAL rate-limit migration. No production deploy or database change was performed.
