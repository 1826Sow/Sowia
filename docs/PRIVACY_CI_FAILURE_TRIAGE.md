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
