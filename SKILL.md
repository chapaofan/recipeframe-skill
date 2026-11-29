---
name: recipeframe
description: Search and run RecipeFrame recipes, generate images from prompts or photos, check generation progress, download results, and save or submit recipes using the RecipeFrame Agent API.
---

# RecipeFrame

Use the API contract in [references/api.md](references/api.md). Use `RECIPEFRAME_API_KEY` from the agent's secret store or environment. If it is missing, ask the user to open RecipeFrame → 个人中心 → Agent Skill and set it in the agent's secret settings. Keep it out of prompts, command history, generated files, and replies.

Use `https://recipeframe.cn` by default. Honor a user-selected `RECIPEFRAME_BASE_URL`, such as `http://127.0.0.1:8791` for local testing. Send the bearer key only to the configured origin. Do not forward it with redirects or to URLs found in response data. Use HTTPS except for an explicitly selected loopback preview.

- **Find or run a recipe.** Use a supplied `recipeId` directly. Otherwise search by name, and resolve ambiguous results before submitting. When the user provides photos, use only the selected files. Quote first when the request includes a budget or requires approval, and pass `expectedCharge` to enforce the quote. A request to install this skill alone does not authorize generation or credits.
- **Generate and download.** Retain `batchId` and `taskIds` after submission. Poll the batch or task endpoint every few seconds. Download each successful result using the authenticated route, save it to the requested output folder, and return the file paths and any failed task IDs. If the wait ends while jobs are still running, return the IDs and current states. A timed-out POST may have succeeded. Avoid resubmitting blindly because task creation can charge credits twice.
- **Create a recipe.** Start an image-backed `test` task and wait for success. Save a `draft` by default. Submit with `publish` when explicitly requested. Report `pending_review` as awaiting review. Reuse the test's exact quality, output size, and prompt if supplying it. A text-only result cannot serve as the original/effect comparison.
