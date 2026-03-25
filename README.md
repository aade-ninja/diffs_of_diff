# diff²

`diff²` is a small local web app for comparing multiple file pairs and then comparing the resulting diffs against each other.

Instead of stopping at "what changed between File 1 and File 2?", this project also answers "what changed between comparison A and comparison B?"

## What it does

- Creates a unified diff for each comparison you enter
- Computes meta-diffs between adjacent comparisons
- Shows results inline or side-by-side
- Supports paste-in text or file upload for each side of a comparison
- Includes a built-in demo dataset for quick testing

## Project structure

- `server.py` runs a lightweight local Python server and exposes `POST /api/diff`
- `index.html` contains the full frontend UI, styling, and client-side rendering

## Requirements

- Python 3.9+ recommended
- A modern browser

No third-party Python packages are required.

## Run locally

```bash
python server.py
```

The app will start on `http://localhost:8765` or the next available port up to `8785`, and it attempts to open your browser automatically.

## How to use

1. Start the server with `python server.py`
2. Open the app in your browser if it does not open automatically
3. Enter or upload content for `File 1` and `File 2`
4. Click `Add another comparison` if you want to compare multiple revisions or scenarios
5. Click `Compute diff²` or press `Ctrl+Enter`
6. Review:
   - `Diffs` for each individual comparison
   - `Diff of Diffs` for what changed between adjacent comparisons

## Example workflow

This is useful when you want to answer questions like:

- How did the patch change between v1 and v2?
- What is different between two refactor attempts?
- How did one review revision differ from the previous one?
- What changed in the diff after applying a second fix?

## API shape

The frontend sends JSON like this to `POST /api/diff`:

```json
{
  "patches": [
    {
      "label": "Comparison 1",
      "before": "old text",
      "after": "new text"
    }
  ]
}
```

The response includes:

- `diffs`: one unified diff per comparison
- `metas`: one meta-diff for each adjacent pair of comparisons

## Notes

- This project is intended for local use
- The server enables permissive CORS headers
- If port `8765` is busy, the server automatically picks the next open port
