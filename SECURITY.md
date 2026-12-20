# Security

Citizen Telemetry Voices downloads a voice model from GitHub once, asks GitHub for a newer version at
start (this can be turned off) and installs one only when you click INSTALL & RESTART. It writes sound
files only in Citizen Telemetry's settings folder (`%LOCALAPPDATA%\CitizenTelemetry\voices`)
or where you choose. If you find a way to misuse any of that, please tell us privately first.

## Report a problem privately

Use **Security → Report a vulnerability** on this repository. Please do not open a public issue
for it. Include the tool's version (top right of the window), what an attacker could do, and the
steps.

## What is in scope

- The model download: a file that is not the pinned one (size and SHA-256) being kept or loaded.
- An update that is not the published one (size and SHA-256) being installed, or writing outside the
  tool's folder.
- Files written outside the folders above, or file names that escape them.
- The page calling the Python side in a way it should not.

## Supported versions

Only the newest version gets fixes.
