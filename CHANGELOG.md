# Changelog

What changed in Citizen Telemetry Voices, newest first.

## Unreleased

## 1.0.0

- **First stable version**, the same as 0.1.1: make a line with the Kokoro voices, add it to
  Citizen Telemetry's MY LINES in one click, or save it as OGG or WAV. Citizen Telemetry's
  ALERTS & SOUNDS now links here.

## 0.1.1

- **The .exe starts when unzipped with Windows Explorer.** 0.1.0 stopped with "Failed to resolve
  Python.Runtime.Loader.Initialize": Windows marks every file of a downloaded zip, and .NET then
  refused the window's library. The tool now drops that mark from its own libraries at start, and
  explains what to do in a message if it still cannot start.

## 0.1.0

- **CitizenTelemetryVoices.exe:** a Windows zip, nothing else to install.
- **+ ADD TO CITIZEN TELEMETRY.** One click puts the line in Citizen Telemetry's **MY LINES**
  (ALERTS & SOUNDS → VOICE), where the cockpit chime, radio and SAY TWICE work on it. Needs the
  Citizen Telemetry version after 1.0.0-rc.5.
- Type a line, pick one of 28 English Kokoro voices (Heart, Bella and Emma first,
  the voices of Citizen Telemetry's own lines), set the speed, listen, and save it as OGG or WAV.
  Lines are trimmed and brought to the same loudness as Citizen Telemetry's. The voice model
  downloads once (206 MB, checked); after that everything runs offline.
