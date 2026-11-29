"""RecipeFrame Agent API client. See --help and ../references/api.md."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

API = "/api/agent/v1"
LIMIT = 48 * 1024 * 1024


class ClientError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self):
        self.key = os.environ.get("RECIPEFRAME_API_KEY", "").strip()
        if not self.key:
            raise ClientError("Set RECIPEFRAME_API_KEY in the agent's secret settings")
        origin = urlsplit(os.environ.get("RECIPEFRAME_BASE_URL", "https://recipeframe.cn"))
        loopback = origin.hostname in ("localhost", "127.0.0.1", "::1")
        if (not origin.hostname or origin.username is not None or origin.path.rstrip("/")
                or origin.query or origin.fragment
                or origin.scheme not in (("http", "https") if loopback else ("https",))):
            raise ClientError("RECIPEFRAME_BASE_URL must be an HTTPS origin or a local loopback URL")
        self.origin = f"{origin.scheme}://{origin.netloc}"
        self.opener = build_opener(NoRedirect())

    def request(self, path, payload=None, *, download=False):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        if data is not None and len(data) > LIMIT:
            raise ClientError("Request exceeds 48 MiB after Base64 encoding. Use fewer or smaller images.")
        headers = {"Authorization": "Bearer " + self.key}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.origin + API + path, data=data, headers=headers)
        try:
            with self.opener.open(request, timeout=25) as response:
                body = response.read()
        except HTTPError as error:
            try:
                detail = json.loads(error.read(16_384)).get("error", {})
            except (ValueError, AttributeError):
                detail = {}
            code = detail.get("code", f"HTTP_{error.code}")
            message = detail.get("message", error.reason)
            raise ClientError(f"{code}: {message}") from None
        except (URLError, TimeoutError, OSError):
            advice = " The POST may have completed. Check existing results before retrying." if data is not None else ""
            raise ClientError(f"Unable to reach RecipeFrame at {self.origin}.{advice}") from None
        if download:
            if not body.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ClientError("The download did not contain a PNG image")
            return body
        try:
            return json.loads(body)
        except ValueError:
            raise ClientError("The server returned a non-JSON response. Check RECIPEFRAME_BASE_URL.") from None


def item_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise argparse.ArgumentTypeError("Invalid RecipeFrame ID")
    return value


def positive(value):
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return parsed


def images(paths, *, dimensions=False):
    if not paths:
        return [], []
    try:
        if dimensions:
            from PIL import Image, ImageOps
    except ImportError:
        raise ClientError("Install Pillow with python -m pip install Pillow for image-backed quoting") from None
    encoded, sizes = [], []
    size = 0
    for path in paths:
        size += path.stat().st_size
        if size * 4 // 3 > LIMIT:
            raise ClientError("The images exceed the request size limit")
        if dimensions:
            with Image.open(path) as photo:
                sizes.append(list(ImageOps.exif_transpose(photo).size))
        encoded.append(base64.b64encode(path.read_bytes()).decode("ascii"))
    return encoded, sizes


def generation(client, args):
    source = args.source
    if source == "recipe" and not args.recipe_id:
        raise ClientError("--recipe-id is required for source=recipe")
    if source != "recipe" and not (args.prompt or "").strip():
        raise ClientError("--prompt is required for free generation and recipe tests")
    if source in ("recipe", "test") and not args.image:
        raise ClientError("Pass at least one original with --image")
    if len(args.image) > 100 or len(args.reference) > 3:
        raise ClientError("At most 100 originals and three references are supported")
    if source == "recipe" and (args.reference or args.output_size or args.prompt):
        raise ClientError("Recipe runs use the saved prompt, references, and output size")
    originals, dimensions = images(args.image, dimensions=True)
    settings = {"source": source}
    for name, value in [("recipeId", args.recipe_id), ("quality", args.quality), ("outputSize", args.output_size)]:
        if value:
            settings[name] = value
    quote = client.request("/tasks/quote", {**settings, "dimensions": dimensions or [None]})
    if args.command == "quote":
        return quote
    if args.max_credits is not None and quote["charged"] > args.max_credits:
        raise ClientError(f"Quote is {quote['charged']} credits, above the limit of {args.max_credits}")
    references, _ = images(args.reference)
    payload = {**settings, "expectedCharge": quote["charged"]}
    if args.prompt:
        payload["prompt"] = args.prompt
    if originals:
        payload["images"] = originals
    if references:
        payload["references"] = references
    return client.request("/tasks", payload)


def download(client, task_id, output_dir):
    path = output_dir / (task_id + ".png")
    data = client.request(f"/tasks/{task_id}/download", download=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ClientError(f"Output already exists with different bytes: {path}") from None
    return str(path.resolve())


def wait(client, args):
    deadline = time.monotonic() + args.timeout
    while True:
        batch = client.request(f"/batches/{args.id}?pageSize=100")
        if not batch["batch"]["processing"]:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return {**batch, "timedOut": True}
        time.sleep(min(2, remaining))
    if args.output_dir:
        batch["files"] = []
        batch["downloadErrors"] = []
        for task in batch["tasks"]:
            if task["status"] == "success":
                task_id = item_id(task["id"])
                try:
                    batch["files"].append(download(client, task_id, args.output_dir))
                except (ClientError, OSError) as error:
                    batch["downloadErrors"].append({"taskId": task_id, "error": str(error)})
    return batch


def add_paging(parser):
    parser.add_argument("--page", type=positive, default=1)
    parser.add_argument("--page-size", type=positive, default=20)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="Search public recipes")
    search.add_argument("keywords", nargs="?", default="")
    search.add_argument("--category")
    search.add_argument("--author-id")
    add_paging(search)
    for command in ("recipe", "task", "batch", "wait", "download"):
        action = commands.add_parser(command)
        action.add_argument("id", type=item_id)
        if command == "batch":
            add_paging(action)
        if command == "wait":
            action.add_argument("--timeout", type=positive, default=90)
            action.add_argument("--output-dir", type=Path)
        if command == "download":
            action.add_argument("--output-dir", type=Path, required=True)
    for command in ("quote", "generate"):
        action = commands.add_parser(command)
        action.add_argument("--source", choices=("free", "recipe", "test"), default="free")
        action.add_argument("--recipe-id", type=item_id)
        action.add_argument("--prompt")
        action.add_argument("--image", type=Path, action="append", default=[])
        action.add_argument("--reference", type=Path, action="append", default=[])
        action.add_argument("--quality", choices=("low", "medium", "high"))
        action.add_argument("--output-size")
        if command == "generate":
            action.add_argument("--max-credits", type=int)
    create = commands.add_parser("create-recipe", help="Save a draft or submit for review")
    create.add_argument("--test-task-id", required=True, type=item_id)
    create.add_argument("--name", required=True)
    create.add_argument("--publish", action="store_true")
    for name in ("category", "description", "suitable"):
        create.add_argument("--" + name)
    args = parser.parse_args()
    try:
        client = Client()
        if args.command == "search":
            params = {"search": args.keywords, "category": args.category, "authorId": args.author_id,
                      "page": args.page, "pageSize": args.page_size}
            output = client.request("/recipes?" + urlencode({k: v for k, v in params.items() if v is not None}))
        elif args.command in ("quote", "generate"):
            output = generation(client, args)
        elif args.command in ("recipe", "task"):
            output = client.request(f"/{args.command}s/{args.id}")
        elif args.command == "batch":
            output = client.request(f"/batches/{args.id}?page={args.page}&pageSize={args.page_size}")
        elif args.command == "wait":
            output = wait(client, args)
        elif args.command == "download":
            output = {"file": download(client, args.id, args.output_dir)}
        else:
            task = client.request(f"/tasks/{args.test_task_id}")["task"]
            if task["status"] != "success" or task["source"] not in ("test", "free"):
                raise ClientError("Use a successful test or image-backed free-generation task")
            payload = {"name": args.name, "testTaskId": args.test_task_id,
                       "intent": "publish" if args.publish else "draft",
                       "quality": task["quality"], "outputSize": task["outputSize"]}
            for name in ("category", "description", "suitable"):
                if getattr(args, name):
                    payload[name] = getattr(args, name)
            output = client.request("/recipes", payload)
    except (ClientError, OSError, ValueError) as error:
        message = str(error)
        secret = os.environ.get("RECIPEFRAME_API_KEY", "").strip()
        print(message.replace(secret, "<redacted>") if secret else message, file=sys.stderr)
        return 1
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
