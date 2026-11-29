# RecipeFrame Agent API v1

Paths below are relative to `/api/agent/v1` on the configured origin. Send `Authorization: Bearer <RECIPEFRAME_API_KEY>` and use `Content-Type: application/json` for POST. Return the server's `error.code` and actionable message on failure without exposing the key.

| Method | Path | Inputs and outputs |
| --- | --- | --- |
| GET | `/recipes` | Optional `search`, `category`, `authorId`, `page`, `pageSize`. Returns `list` of public recipes. |
| GET | `/recipes/{recipeId}` | Returns `recipe` with public metadata. |
| POST | `/tasks/quote` | Send the same generation settings used for submission and one `dimensions` entry per output (`[width,height]` for each original image, `null` for text-only). Returns `charged` in credits. |
| POST | `/tasks` | Submit generation. Returns `batchId`, `taskIds`, and actual `charged`. |
| GET | `/batches/{batchId}` | Returns aggregate counts and paginated `tasks`. |
| GET | `/tasks/{taskId}` | Returns `task`. Status is `pending`, `processing`, `success`, or `failed`. A retained successful task has a relative `downloadUrl`. |
| GET | `/tasks/{taskId}/download` | Returns PNG bytes. Use the task ID on the configured origin. |
| POST | `/recipes` | Send `name`, `testTaskId`, `intent`, `quality`, and `outputSize`. Optional `category`, `description`, `suitable`. |

## Generation payloads

- Recipe: `{"source":"recipe","recipeId":"rcp_…","images":["data:image/png;base64,…"]}`. The server uses the recipe's prompt and output size. An optional `quality` can override its default.
- Free generation: `{"source":"free","prompt":"Warm film portrait","quality":"medium","outputSize":"original"}`. Omit `images` for text-to-image. For photo editing, send an `images` array. `references` is optional and supports up to three images.
- Recipe test: `{"source":"test","prompt":"Warm film portrait","images":["data:image/png;base64,…"],"quality":"medium","outputSize":"original"}`. At least one original image is required. When saving a recipe, pass one successful task ID from this submission as `testTaskId`. A successful `free` task with an original image may also be used while its media is retained.

Images accept data URLs or raw Base64 strings. Limits are 100 original images and 48 MiB per request. Use `expectedCharge` to pass the quote's `charged`. On `QUOTE_CHANGED`, fetch another quote and honor the user's approved amount before proceeding. A `401 API_KEY_INVALID` can indicate a rotated key. Ask the user to update the secret. A task's `expiresAt` gives the media retention deadline.
