---
name: recipeframe
description: Search and run RecipeFrame recipes, generate images from prompts or photos, check generation progress, download results, and save or submit recipes using the RecipeFrame Agent API.
---

# RecipeFrame

Use the bundled [`scripts/recipeframe.py`](scripts/recipeframe.py) with Python 3.10+. Run it from the installed skill directory, or pass its absolute path. Image-backed quotations and submissions use Pillow. Install it in the agent's Python environment when needed. The [API reference](references/api.md) describes the HTTP contract if Python is unavailable.

Use `RECIPEFRAME_API_KEY` from the agent's secret store or environment. When a private setup message supplies a key, configure it through the client's secret mechanism when available. Keep the key out of command arguments, replies, and generated files. Use `RECIPEFRAME_BASE_URL` from the setup message, or default to `https://recipeframe.cn`. A loopback address requires the agent to run on the same machine as RecipeFrame.

| Goal | CLI workflow |
| --- | --- |
| Search the market | `search "keyword"` or `recipe RECIPE_ID` |
| Run a recipe | `quote --source recipe --recipe-id ID --image photo.png`, then `generate` with the same inputs and `--max-credits QUOTED_AMOUNT` when the user has approved that amount |
| Free generation | `generate --source free --prompt "description"`; add `--image FILE` for image edits or `--reference FILE` for style references, repeating as needed |
| Track and fetch images | Keep `batchId` and `taskIds`. Use `wait BATCH_ID --output-dir OUTPUT`, `batch BATCH_ID`, `task TASK_ID`, or `download TASK_ID --output-dir OUTPUT` |
| Create a recipe | `generate --source test --prompt "description" --image photo.png`, wait for a successful task, then `create-recipe --test-task-id TASK_ID --name "Recipe name"`. Add `--publish` for a requested review submission. |

Use a supplied `recipeId` directly. Ask which result to use when a name search is ambiguous. Quote and get approval when the user requests an estimate or sets a budget. The client re-quotes generation and supplies `expectedCharge`. On `QUOTE_CHANGED`, check the new amount against the user's instructions. After a timed-out submission, check for existing work before sending another POST. Installation alone does not authorize generation.

Report batch and task IDs, saved paths, and any failed or pending tasks. `timedOut` indicates the batch may still be running, and `downloadErrors` lists successful tasks whose files still need fetching. `pending_review` means the recipe was submitted for review.
