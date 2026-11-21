# TransCora repository guidance

## Agreed decisions and application startup

Treat Christoph's explicit decisions as requirements for implementation, test builds and releases. Preserve their intent when choosing tools or languages. Before editing, check the relevant agreements. Before building, check the actual diff, entry point and build command against them. If a concrete technical obstacle requires a departure, explain the conflict and obtain Christoph's agreement before implementing it.

Follow the existing windowed PyInstaller build in `scripts/build_windows.py`. Introducing an additional application starter, wrapper or bootstrap process requires Christoph's prior agreement in any language.
