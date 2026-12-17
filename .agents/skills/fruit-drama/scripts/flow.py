"""Small resumable client of Flowith's public Canvas Cowork CLI. Local workdir only."""

import concurrent.futures as futures
import hashlib, json, math, shutil, subprocess as sp, tempfile, time, webbrowser
from pathlib import Path
from finish import read_json, save_json, check_image, check_clip, preflight, compose
from story import KEYS, prices, author, requests_for, validate

HERE = Path(__file__).resolve().parent
CLI = HERE / "cowork" / "dist" / "cw.mjs"


def cw(*args, data=None):
    r = sp.run(
        ["node", str(CLI), *map(str, args), "--json"],
        input=json.dumps(data, ensure_ascii=False) if data is not None else None,
        capture_output=True,
        text=True,
        timeout=145,
    )
    try:
        res = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(
            "Canvas Cowork returned no JSON. Run its whoami command to check login."
        ) from None
    if r.returncode or res.get("isError"):
        raise RuntimeError(
            str(res.get("message") or res.get("error") or "Flowith refused " + args[0])[
                :400
            ]
        )
    return res


def call(tool, **params):
    return cw("call", tool, "-", data=params)["answer"]


def wait(r, deadline=2200):
    end = time.monotonic() + deadline
    while r.get("status") in (
        "waiting",
        "running",
        "generating",
        "pending",
        "queued",
        "processing",
        "needs_approval",
        "awaiting_approval",
        "needs_budget",
    ):
        if not r.get("taskId") or time.monotonic() > end:
            raise RuntimeError(
                "Check original task or budget in Flowith, then resume. No automatic re-submission."
            )
        before = time.monotonic()
        q = call("get_task", taskId=r["taskId"], waitSeconds=45)
        r = {**r, **q}
        if time.monotonic() - before < 0.75 and r.get("status") != "done":
            time.sleep(2)
    if r.get("status") not in (
        "approved",
        "opened",
        "open",
        "active",
        "done",
        "completed",
        None,
    ):
        raise RuntimeError(
            f"Flowith: {r.get('status')}. {r.get('message', 'Check the job on the canvas.')}"[
                :450
            ]
        )
    return r


def get_script(text):
    decoder = json.JSONDecoder()
    for i, c in enumerate(text):
        if c == "{":
            try:
                obj, _ = decoder.raw_decode(text[i:])
            except ValueError:
                continue
            if "acts" in obj:
                return validate(obj)
    raise ValueError(
        "The writer returned no episode JSON. Review the screenplay card, save episode.json and rerun."
    )


def fingerprint(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class Production:
    def __init__(self, job, story, tier):
        self.job = Path(job)
        self.story = story
        self.tier = tier
        self.state = self.job / ".progress"
        self.state.mkdir(exist_ok=True, parents=True)
        self.raw = self.job / "raw"
        self.raw.mkdir(exist_ok=True)
        p = self.state / "project.json"
        info = {"story": story, "tier": tier}
        if p.exists() and read_json(p) != info:
            raise ValueError(
                "This folder belongs to another premise or tier. Use a fresh --job."
            )
        save_json(p, info)

    def connect(self):
        p = self.state / "canvas.json"
        if not p.exists():
            q = call("create_canvas", title="Fruit drama · " + self.story[:54])
            save_json(p, {"id": q["canvasId"], "url": q.get("url")})
        self.canvas = read_json(p)["id"]
        print("Canvas:", read_json(p).get("url") or self.canvas, flush=True)

    def approve(self, script_needed):
        p = self.state / "approved.json"
        if p.exists():
            self.budget = read_json(p)["id"]
            return
        q = call("quote_plan", canvasId=self.canvas, steps=prices(self.tier))
        if (
            not q.get("complete")
            or not q.get("total")
            or any(
                s.get("priced") is False or s.get("payable") is False
                for s in q.get("steps", [])
            )
        ):
            raise RuntimeError(
                "Incomplete or unavailable media quote; nothing submitted."
            )
        # Text is metered separately; reserve at most 100 credits for a single screenplay.
        cap = math.ceil(q["total"]) + (100 if script_needed else 0)
        print(
            "Media quote:",
            q["total"],
            "credits. Total cap with writer:",
            cap,
            flush=True,
        )
        if input("Approve up to this cap? [y/N] ").strip().lower() not in ("y", "yes"):
            raise SystemExit("Nothing submitted.")
        r = call(
            "open_budget",
            canvasId=self.canvas,
            label="Fruit drama: " + self.story[:65],
            credits=cap,
        )
        if r.get("url"):
            print("Confirm in Flowith:", r["url"], flush=True)
            webbrowser.open(r["url"])
        r = wait(r)
        budget = r.get("budget") or {}
        self.budget = r.get("budgetId") or budget.get("budgetId") or budget.get("id")
        if not self.budget:
            raise RuntimeError(
                "Flowith did not return an approved budget. No generation started."
            )
        save_json(p, {"id": self.budget, "max": cap})

    def take(self, name, tool, params, dest, verify):
        """Record intent before submission; never silently retry a paid request."""
        state = self.state / (name + ".json")
        sig = fingerprint(params)
        if state.exists():
            r = read_json(state)
            if sig != r["sig"]:
                raise ValueError(
                    f"{name}: prompt changed. Use new --job or reconcile the original card."
                )
            if dest.exists():
                verify(dest)
                return r["card"]
            if not r.get("taskId") and not r.get("card"):
                raise RuntimeError(
                    f"{name}: check canvas first. Unknown submission state; see recovery notes."
                )
        else:
            save_json(state, dict(sig=sig, phase="submitting"))
            r = call(tool, canvasId=self.canvas, budgetId=self.budget, **params)
            if r.get("tasks"):
                r = {**r, **r["tasks"][0]}
            r = {
                k: r[k]
                for k in ("taskId", "status", "card", "credits", "message")
                if k in r
            }
            r["sig"] = sig
            save_json(state, r)
        if r.get("taskId"):
            r = wait({**r, "status": "generating"})
        if not r.get("card"):
            raise ValueError("No card was created: " + name)
        save_json(
            state,
            {k: r[k] for k in ("sig", "taskId", "status", "card", "credits") if k in r},
        )
        # Use the CLI's card resolver; no signed CDN addresses are persisted.
        with tempfile.TemporaryDirectory() as t:
            m = cw("save", r["card"], "--canvas", self.canvas, "--out", t)["saved"][0]
            if not m.get("file"):
                raise RuntimeError("Card not yet downloadable. Resume: " + name)
            source = Path(m["file"])
            verify(source)
            temp = dest.with_suffix(".partial")
            shutil.copyfile(source, temp)
            temp.replace(dest)
        print("Ready:", name, flush=True)
        return r["card"]

    def shoot(self):
        path = self.job / "episode.json"
        if not path.exists():
            md = self.job / "screenplay.md"
            self.take(
                "script",
                "generate_text",
                dict(
                    title="Fruit drama · Script",
                    prompt=author(self.story),
                    maxOutputTokens=8192,
                ),
                md,
                lambda p: None,
            )
            ep = get_script(md.read_text(encoding="utf-8-sig"))
            ep["story"] = self.story
            save_json(path, ep)
        plan = requests_for(read_json(path), self.tier)
        save_json(self.job / "requests.json", plan)
        refs = {}

        def make(key):
            pp = plan[key].copy()
            vid = key in KEYS
            for field in ["sources", "references"]:
                if field in pp:
                    pp[field] = [refs[name] for name in pp[field]]
            typ = (
                "generate_video"
                if vid
                else "generate_image"
                if key == "cast"
                else "edit_image"
            )
            dest = self.raw / (key.split("-")[0] + (".mp4" if vid else ".png"))
            ref = self.take(
                key,
                typ,
                pp,
                dest,
                check_clip
                if vid
                else lambda p: check_image(p, 1.5 if key == "cast" else 9 / 16),
            )
            return key, ref

        for batch in [["cast"], [k + "-frame" for k in KEYS], list(KEYS)]:
            with futures.ThreadPoolExecutor(max_workers=4) as pool:
                jobs = [pool.submit(make, k) for k in batch]
                futures.wait(jobs)
                errors = [str(job.exception()) for job in jobs if job.exception()]
                if errors:
                    raise RuntimeError("\n".join(errors))
                refs.update(job.result() for job in jobs)

    def produce(self, out):
        # Prepare speech timing before spending anything on the new story.
        model = preflight(True)
        if model is None:
            raise RuntimeError("Live CLI needs faster-whisper; see requirements.txt.")
        self.connect()
        self.approve(not (self.job / "episode.json").exists())
        self.shoot()
        compose(self.job, out, model)
        for name in ("EN.mp4", "ZH.mp4", "Cover.jpg"):
            receipt = self.state / ("uploaded-" + name + ".json")
            if not receipt.exists():
                cw(
                    "add",
                    Path(out).resolve() / name,
                    "--canvas",
                    self.canvas,
                    "--group",
                    "Final",
                )
                save_json(receipt, {"uploaded": True})
