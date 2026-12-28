# Try PortalScope · Publisher task

Use the supplied 0.12.0 files in an empty directory. You need Python 3.11
or newer on macOS or Linux. On Linux use `sha256sum -c SHA256SUMS` for
the first command. Stop if verification fails.

```sh
shasum -a 256 -c SHA256SUMS &&
python3 -m venv .venv &&
. .venv/bin/activate &&
python -m pip install --no-index ./portalscope-0.12.0-py3-none-any.whl &&
portalscope --version
```

When the version appears, tell the observer. Choose one way to start.

- **Observatory** — Run `portalscope serve`, open the printed address
  and enter the one-time code. Keep the code private.
- **CLI** — Start with `portalscope workspace starter --help` and use
  its options to explore the example. To save HTML, use
  `--format html --out example.html` with the starter command.

Use only the built-in example. Work independently. No real website, account
or AI model is required. Find something a publisher could improve, check
the change and save an HTML report. Explain what you learned. What can you
say with confidence? What would you still need to check on your own site?

Tell the observer when you're ready. Close the report and stop the app
with Control-C if it is still running. When asked, open your saved report again.
