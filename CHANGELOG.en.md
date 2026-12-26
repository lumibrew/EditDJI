# Changelog

[简体中文](CHANGELOG.md) · [All releases](https://github.com/lumibrew/EditDJI/releases)

## v1.8.0 · 2026-12-26

### Added

- Use a reference image to guide color, layout and typography. A web-enabled assistant can suggest four visual directions and three tracks to audition. Refresh, skip or create a video, Live clip or triptych directly.
- Smart audio defaults on for videos and single Live clips. Original-only and mute options are available. Triptychs stay silent.
- Filter by recording month and check for added or removed files. Enable automatic updates per folder.
- Review disk usage and remove registered, reproducible render files from approved edits. Automatic cleanup is off by default, with optional 7- or 30-day retention.

### Improved and fixed

- Read additional DJI metadata to identify some previously unrecognized D-Log M clips.
- Simplified editing controls, improved shortlist and storyboard reviews, and added guidance on location sound, titles, openings and transitions.

### Upgrading

- Back up your workspace. Keep originals, database, cache and editing projects when updating the program files. Restart the browser service. Reuse existing indexes and reanalyze affected clips if older records lack color information.
- D-Log M conversion requires a matching local LUT. Automatic Mandarin announcement detection requires [optional offline speech components](docs/resources.md).

## 2026-12-18 · [Storyboards and Live batches](https://github.com/lumibrew/EditDJI/commit/11d994203f4e5558f0f712c1ce23311ef7dcdf22)

Cached shortlists, storyboard reviews and batch Live exports with one MP4 per result.

## 2026-12-16 · [First public commit](https://github.com/lumibrew/EditDJI/commit/ab5cfa5)

Local shot browser, vlog editing assistant and Live exports. Early entries use commit dates.
