"""Serialized private project transactions. Only committed snapshots become visible."""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from time import time
from uuid import uuid4

from .contract import Problem, validate


def uid():
    return uuid4().hex


def now():
    return datetime.now(UTC).isoformat()


def check_version(project, expected):
    if project["version"] != expected:
        raise Problem("stale_revision", "Project changed. Reload and retry.")


def access(records, pid, actor, write=False):
    p = records.get(pid)
    if not p or (
        actor != p["owner"] and (actor not in p["viewers"] or not p["published"])
    ):
        raise Problem("not_found", "Project unavailable.")
    if write and p["owner"] != actor:
        raise Problem("forbidden", "Owner permission required.")
    return p


ACTIVE = ("queued", "running")


def find_revision(project, revision_id):
    revision = project["revisions"].get(revision_id)
    if revision is None:
        raise Problem("not_found", "Revision unavailable.")
    return revision


def validate_project_document(project, document, catalog):
    validate(document, catalog)
    for key, asset in document.get("assets", {}).items():
        if asset["type"] == "image":
            reference = project.get("images", {}).get(key)
            if not reference or any(
                asset[field] != reference[field] for field in ("height", "width")
            ):
                raise Problem(
                    "invalid_document",
                    "Image is unavailable in this project.",
                    "$.assets." + key,
                )


def job_record(project, job_id):
    job = project.get("job")
    if not job or job["jobId"] != job_id:
        raise Problem("not_found", "Generation job unavailable.")
    return job


class Projects:
    def __init__(self, records, persist):
        self.records = records
        self.persist = persist
        self.lock = asyncio.Lock()
        self.listeners = set()

    async def change(self, pid, edit, *, delete=False):
        async with self.lock:
            records = self.records.copy()
            project = deepcopy(records.get(pid))
            updated, result = edit(project)
            if updated is not None or delete:
                if delete:
                    del records[pid]
                else:
                    records[pid] = updated
                await self.persist(records)
                self.records = records
                for listener in tuple(self.listeners):
                    listener(pid)
            return result

    async def create(self, actor, title, brief, scope):
        pid = uid()
        p = {
            "id": pid,
            "owner": actor,
            "title": title,
            "brief": brief,
            "scope": list(dict.fromkeys(scope)),
            "viewers": [],
            "draft": None,
            "published": None,
            "version": 1,
            "revisions": {},
            "publications": {},
            "created": now(),
            "updated": now(),
        }
        return await self.change(pid, lambda _: (p, {"projectId": pid, "version": 1}))

    async def update(self, pid, actor, expected, fields, catalog):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            scope = list(dict.fromkeys(fields.get("scope", p["scope"])))
            added = set(scope) - set(p["scope"])
            if added and added - catalog(added).keys():
                raise Problem("capability_unavailable", "Refresh the entity list.")
            p.update(fields, scope=scope, version=expected + 1, updated=now())
            return p, {"version": p["version"]}

        return await self.change(pid, edit)

    async def approve_image(self, pid, actor, expected, image, limit, store):
        async with self.lock:
            project = access(self.records, pid, actor, True)
            check_version(project, expected)
            images = project.get("images", {})
            if image["id"] in images:
                return images[image["id"]]
            if (
                len(images) >= 64
                or sum(item["size"] for item in images.values()) + image["size"] > limit
            ):
                raise Problem("asset_limit", "The project image library is full.")
            undo = await store()
            project = {
                **project,
                "images": {**images, image["id"]: image},
                "version": expected + 1,
                "updated": now(),
            }
            records = {**self.records, pid: project}
            try:
                await self.persist(records)
            except OSError:
                await undo()
                raise
            self.records = records
            for listener in tuple(self.listeners):
                listener(pid)
            return image

    async def delete(self, pid, actor, expected):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            return None, {"deleted": True}

        return await self.change(pid, edit, delete=True)

    async def checkout(self, pid, actor, expected, revision_id):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            find_revision(p, revision_id)
            p.update(draft=revision_id, version=expected + 1, updated=now())
            return p, {"revisionId": revision_id, "version": p["version"]}

        return await self.change(pid, edit)

    async def start_job(self, pid, actor, expected, base_revision, expires):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            if base_revision is not None and base_revision != p["draft"]:
                raise Problem("stale_revision", "Open the current draft and retry.")
            if p.get("job", {}).get("status") in ACTIVE:
                raise Problem("operation_conflict", "Generation already in progress.")
            job = {
                "jobId": uid(),
                "projectId": pid,
                "actor": actor,
                "base": expected,
                "baseRevisionId": base_revision,
                "deadline": expires,
                "status": "queued",
            }
            p["job"] = job
            return p, (job.copy(), p)

        return await self.change(pid, edit)

    async def transition_job(
        self, pid, actor, job_id, status, diagnostic=None, *, repairs=None
    ):
        def edit(p):
            access({pid: p}, pid, actor, True)
            job = job_record(p, job_id)
            if job["status"] not in ACTIVE:
                return None, job
            job["status"] = status
            if diagnostic:
                job["diagnostic"] = diagnostic
            if repairs is not None:
                job["repairs"] = repairs
            return p, job

        return await self.change(pid, edit)

    async def save_draft(
        self,
        pid,
        actor,
        job_id,
        doc,
        diagnostics,
        plan,
        provenance,
        catalog,
        *,
        repairs=0,
    ):
        def edit(p):
            access({pid: p}, pid, actor, True)
            job = job_record(p, job_id)
            if job["status"] != "running":
                raise Problem("canceled")
            check_version(p, job["base"])
            if time() >= job["deadline"]:
                raise Problem("generation_timeout", "Generation timed out. Retry.")
            validate_project_document(p, doc, catalog(p["scope"]))
            rid = uid()
            p["revisions"][rid] = {
                "id": rid,
                "projectId": pid,
                "parent": p["draft"],
                "schemaVersion": doc["schemaVersion"],
                "document": doc,
                "diagnostics": diagnostics,
                "plan": plan,
                "provenance": provenance,
                "visualChecks": dict.fromkeys(
                    ("phone", "tablet", "desktop"), "unevaluated"
                ),
                "created": now(),
            }
            p.update(draft=rid, version=p["version"] + 1, updated=now())
            ordered = sorted(p["revisions"].values(), key=lambda item: item["created"])
            for old in ordered[:-25]:
                if old["id"] not in (rid, p["published"]):
                    del p["revisions"][old["id"]]
            job.update(
                status="completed",
                revisionId=rid,
                version=p["version"],
                repairs=repairs,
            )
            return p, job

        return await self.change(pid, edit)

    async def share(self, pid, actor, expected, viewers):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            p.update(
                viewers=sorted(set(viewers) - {actor}),
                version=expected + 1,
                updated=now(),
            )
            return p, {"version": p["version"]}

        return await self.change(pid, edit)

    async def publish(
        self, pid, actor, expected, rid, operation, catalog, *, kind="publish"
    ):
        def edit(p):
            access({pid: p}, pid, actor, True)
            prior = p["publications"].get(operation)
            if prior:
                if (rid, expected, kind) != (
                    prior["revisionId"],
                    prior["base"],
                    prior.get("kind", "publish"),
                ):
                    raise Problem("operation_conflict")
                return None, prior["result"]
            check_version(p, expected)
            revision = find_revision(p, rid)
            validate_project_document(p, revision["document"], catalog(p["scope"]))
            result = {
                "revisionId": rid,
                "version": expected + 1,
                "route": "/urdash/" + pid,
            }
            p["publications"][operation] = {
                "projectId": pid,
                "kind": kind,
                "revisionId": rid,
                "previous": p["published"],
                "actor": actor,
                "at": now(),
                "base": expected,
                "operationId": operation,
                "result": result,
            }
            p.update(published=rid, version=expected + 1, updated=now())
            return p, result

        return await self.change(pid, edit)
