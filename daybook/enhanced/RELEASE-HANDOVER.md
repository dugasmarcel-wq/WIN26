# Daybook Enhanced permanent release handover

**Status:** candidate infrastructure only, not a published APK. Do not install an unsigned candidate or substitute a different key. The actual signed 1.14 APK and private key were not available in the Nov 29, 2026 session; the original certificate is reported, not independently verified. The GitHub workflow artifact 15197562477 was downloaded, SHA-256 verified against its artifact metadata and found unsigned. It contains version 1.14 / code 15. The original Dayboox 1.13 asset source remains pinned to its original SHA-256. Existing data and schema 6 remain untouched.

## Pick one identity; never alternate
- Existing: com.marcel.daybookenhanced; original reported signer SHA-256 677736f66cd4f3ae0342cffcfd5946bc083286dab6c65ca8f964004d7ddc40fa. Recover the private keystore from prior downloads/device/computer/secure backups or existing GitHub Actions secrets. Verify against the actual installed signed APK using apksigner before selecting this route. A public certificate or signed APK cannot recover its private key.
- Fallback: com.marcel.daybookenhanced.permanent; signer SHA-256 2f47b69cbbd2b5f24dcac7b330c630136fc2c1d48430de824c6a86019c7c381c. A password-protected PKCS#12 keystore, alias daybook-enhanced, was generated and successfully used for an APK signature verification probe. The owner must retain the keystore and password separately. No private key or password belongs in this repository. Use the fallback only after confirming original key recovery is impossible.
- If fallback is necessary, export a manual Enhanced 1.14 JSON backup to an external location, install the new package alongside existing apps, import the backup and verify notes, history, targets, hours, reminders, habits and weekly reflections. Re-select the external backup folder and notification permissions; Android grants are package-specific. Keep the old app installed until data integrity is confirmed. No uninstall is required. Do not change either original application or its update feed. Existing-package updates require neither backup restoration nor uninstall.

## One-time owner configuration
1. Open repository Settings > Environments. Create daybook-enhanced-existing or daybook-enhanced-permanent, whichever identity is selected. Restrict deployment to daybook-1-13-enhanced and require owner approval where available.
2. Add environment secrets DAYBOOK_KEYSTORE_B64 (base64 encoded binary keystore), DAYBOOK_STORE_PASSWORD, DAYBOOK_KEY_PASSWORD, DAYBOOK_KEY_ALIAS. For the new PKCS#12 keystore, store and key passwords are identical; alias daybook-enhanced.
3. Prefer GitHub CLI on a trusted local computer to avoid copying credentials into chat or committing them. Example for fallback (replace file paths with actual saved files):
```bash
gh auth login
repo=dugasmarcel-wq/WIN26
env=daybook-enhanced-permanent
base64 < daybook-permanent.p12 | tr -d '\n' | gh secret set DAYBOOK_KEYSTORE_B64 -R "$repo" --env "$env"
gh secret set DAYBOOK_STORE_PASSWORD -R "$repo" --env "$env" < daybook-permanent-password.txt
gh secret set DAYBOOK_KEY_PASSWORD -R "$repo" --env "$env" < daybook-permanent-password.txt
printf '%s' daybook-enhanced | gh secret set DAYBOOK_KEY_ALIAS -R "$repo" --env "$env"
```
4. Retain an encrypted offline copy of the keystore and its password in separate secure storage. GitHub secrets are not a recovery mechanism (they cannot be downloaded).
5. Never disclose the keystore/password to later chats, commit them, print them in logs, or put them in release assets. Do not generate a fresh key for each update.

## Build and publish
Only work on daybook-1-13-enhanced. Start clean with JDK 17 and Android platform 35/build tools. The existing pipeline remains a 1.14 baseline. The separate .github/workflows/daybook-enhanced-release.yml pipeline:
- checks and extracts original APK assets using prepare.py; applies prepare_frontend.py, prepare_native.py, then prepare_release.py;
- validates JavaScript and builds with bash daybook/build.sh;
- signs with the selected environment's stored keystore; rejects a mismatched signing certificate, package, or version;
- signs CI instrumentation with the same key; installs a predecessor and performs an in-place Android update with journal and time preservation checks; runs EnhancedSmoke on the exact signed release APK. On the initial release and candidate builds the predecessor is synthetic (same source/schema, previous version code), not the unavailable actual installed 1.14 APK. Future published releases use the actual preceding channel APK.
- only after tests pass, independently verifies the signed release and SHA-256 again, publishes a new version-specific immutable-by-policy release, then publishes the channel manifest. Never overwrite an existing version-specific release. Do not supply a download URL until the workflow and release verification succeed.
- candidate mode builds and tests both identities using ephemeral CI certificates, never publishes. No secrets required. Release mode selects exactly one identity and requires the pinned persistent certificate.

To trigger via GitHub branch push (no default-branch modification required), edit daybook/enhanced/release-version.json: set mode to release, channel to the chosen identity, increment versionCode strictly for every subsequent release, and set versionName. Review the changes and verify original certificate if retaining original package. The first proposed release is version 1.15 / code 16. Push only to the Enhanced branch. Review Actions and wait for build-test and publish success; if environment approval is enabled the owner must approve. To test without publishing set mode to candidate. Do not assume branch-only workflow_dispatch is exposed; pushing a config change triggers it.

Channel tags: daybook-enhanced-existing-channel or daybook-enhanced-permanent-channel. Version tags: daybook-enhanced-existing-v16 or daybook-enhanced-permanent-v16 (increment number thereafter). APK name Daybook-Enhanced-16.apk. Only the appropriate channel's daybook-enhanced-update.json is mutable. Never mark Enhanced releases as repository-wide latest; never edit win26-update or Dayboox releases. If publish fails after creating an immutable version release but before manifest upload, inspect and independently verify that exact release and manifest, then upload only its manifest; never overwrite the APK.

## Local certificate verification
Use Android SDK build-tools:
```bash
apksigner verify --min-sdk-version 28 --verbose --print-certs actual-installed.apk
aapt dump badging actual-installed.apk
sha256sum actual-installed.apk
```
For recovered original key, compare certificate SHA-256 to actual installed APK and reported handover; do not distribute if mismatched. Existing APK hash from handover: 125e343bed405c4a8a40a63f57c728edfabd5ed47f2de95d6a779acbf76870a8 (unverified). If necessary retrieve installed APK via adb shell pm path com.marcel.daybookenhanced and adb pull of the base APK. The owner can also upload the originally downloaded signed APK. APK is not private signing material.

## Automatic update behavior
The enhanced Settings gains one App updates row, with automatic once-per-day checking on resume. The updater accepts only its own dedicated manifest and version-specific APK URL, verifies SHA-256, higher version code, package identity and matching installed signer before Android installation. Android sideload authorization and user confirmation are still required; no silent installation promise. Nothing checks the original update feed. Test automatic and manual checks, install permission, notification rescheduling and physical phone data preservation before relying on the channel. This handover is the durable starting point for future conversations; no chat-local private key is required once the environment secrets are configured.
