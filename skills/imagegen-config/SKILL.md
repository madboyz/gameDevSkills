---
name: imagegen-config
description: Use when a user asks to run image generation through a custom endpoint, proxy, gateway, base URL, URL, API key, credential, OpenAI-compatible Images API, or provider-specific imagegen configuration.
---

# Imagegen Config

Use this skill to route Image Gen requests through a custom OpenAI-compatible Images API endpoint. This skill configures only the system `imagegen` CLI path; do not use or claim that the built-in `image_gen` tool accepts custom URL or key parameters.

## Rules

- Use the system `imagegen` skill for prompt shaping, model choices, edit/generate semantics, output paths, and validation.
- Select CLI fallback whenever custom `IMAGEGEN_BASE_URL` or `IMAGEGEN_API_KEY` is required.
- Require `IMAGEGEN_BASE_URL` for every wrapper invocation.
- Require `IMAGEGEN_API_KEY` for live calls. `--dry-run` may run without a key.
- Treat `IMAGEGEN_BASE_URL` as the complete OpenAI-compatible API base URL. Do not append endpoint paths.
- Never print, store, commit, log, or ask the user to paste the full API key in chat.
- Do not modify the system `imagegen/scripts/image_gen.py` script.

## Configuration

The wrapper maps project-facing variables into child-process OpenAI variables:

| Project variable | Child variable | Purpose |
| --- | --- | --- |
| `IMAGEGEN_BASE_URL` | `OPENAI_BASE_URL` | OpenAI-compatible API base URL |
| `IMAGEGEN_API_KEY` | `OPENAI_API_KEY` | API credential |

Set these in the local shell before invoking the wrapper. Keep them out of repo files and command output.

## Wrapper

Run the bundled wrapper and pass normal system `image_gen.py` CLI arguments after it:

```powershell
powershell -ExecutionPolicy Bypass -File .codex\skills\imagegen-config\scripts\invoke_imagegen.ps1 generate --prompt "..." --out output\imagegen\asset.png
```

For dry-run validation:

```powershell
powershell -ExecutionPolicy Bypass -File .codex\skills\imagegen-config\scripts\invoke_imagegen.ps1 generate --dry-run --prompt "..."
```

If configuration is missing, stop before network access and name only the missing variable. If the endpoint is incompatible, preserve the underlying CLI error while keeping credentials hidden.
