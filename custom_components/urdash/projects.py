"""Serialized private project transactions. Only committed snapshots become visible."""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from time import time
from uuid import uuid4

from . import manual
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


def new_project(actor, title, brief, scope):
    return {
        "id": uid(),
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


def add_draft(
    project, document, *, provenance, diagnostics=(), plan=None, protected=()
):
    rid = uid()
    project["revisions"][rid] = {
        "id": rid,
        "projectId": project["id"],
        "parent": project["draft"],
        "schemaVersion": document["schemaVersion"],
        "document": document,
        "diagnostics": list(diagnostics),
        "plan": plan,
        "provenance": provenance,
        "visualChecks": dict.fromkeys(("phone", "tablet", "desktop"), "unevaluated"),
        "created": now(),
    }
    if protected:
        project["revisions"][rid]["protected"] = list(protected)
    project.update(draft=rid, version=project["version"] + 1, updated=now())
    ordered = sorted(project["revisions"].values(), key=lambda item: item["created"])
    for old in ordered[:-25]:
        if old["id"] not in (rid, project["published"]):
            del project["revisions"][old["id"]]
    return {"revisionId": rid, "version": project["version"]}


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
        p = new_project(actor, title, brief, scope)
        pid = p["id"]
        return await self.change(pid, lambda _: (p, {"projectId": pid, "version": 1}))

    async def manual_edit(
        self, pid, actor, expected, revision, operation, changes, catalog
    ):
        def edit(p):
            access({pid: p}, pid, actor, True)
            digest = manual.fingerprint(revision, expected, changes)
            for existing in p["revisions"].values():
                receipt = existing.get("manual")
                if receipt and receipt["operation"] == operation:
                    if receipt["digest"] != digest:
                        raise Problem("operation_conflict", "同一次操作的內容不同。")
                    return None, receipt["result"]
            check_version(p, expected)
            if p["draft"] != revision:
                raise Problem("stale_revision")
            if p.get("job", {}).get("status") in ACTIVE:
                raise Problem("operation_conflict", "請先完成或取消生成。")
            base = find_revision(p, revision)
            allowed = catalog(p["scope"])
            doc, protected = manual.apply_changes(base, changes, allowed)
            validate_project_document(p, doc, allowed)
            result = add_draft(
                p,
                doc,
                provenance="manual",
                diagnostics=base["diagnostics"],
                plan=base["plan"],
                protected=protected,
            )
            result["changed"] = [item["field"] for item in changes]
            p["revisions"][result["revisionId"]]["manual"] = {
                "operation": operation,
                "digest": digest,
                "result": result,
            }
            return p, result

        return await self.change(pid, edit)

    async def save_floor_plan(
        self, pid, actor, expected, revision, node, regions, catalog
    ):
        from .spatial import set_regions

        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            if p["draft"] != revision:
                raise Problem(
                    "stale_revision", "Open the current draft before moving rooms."
                )
            if p.get("job", {}).get("status") in ACTIVE:
                raise Problem(
                    "operation_conflict",
                    "Wait for generation to finish before moving rooms.",
                )
            base = find_revision(p, revision)
            document = deepcopy(base["document"])
            set_regions(document, node, regions)
            validate_project_document(p, document, catalog(p["scope"]))
            return p, add_draft(
                p,
                document,
                provenance="floor-plan",
                diagnostics=base["diagnostics"],
                protected=base.get("protected", []),
            )

        return await self.change(pid, edit)

    async def import_draft(
        self, actor, document, scope, images, catalog, store, remove
    ):
        p = new_project(actor, document["title"], document["title"], scope)
        p["images"] = images
        pid = p["id"]

        def validate_import():
            allowed = catalog(scope)
            if set(scope) - allowed.keys():
                raise Problem(
                    "capability_unavailable",
                    "An approved import entity is unavailable.",
                )
            validate_project_document(p, document, allowed)

        async with self.lock:
            validate_import()
            try:
                await store(pid)
                validate_import()
                result = add_draft(p, document, provenance="portable-export")
                records = {**self.records, pid: p}
                await self.persist(records)
            except Exception:
                await remove(pid)
                raise
            self.records = records
        return {"projectId": pid, **result}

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
        release=(),
    ):
        def edit(p):
            access({pid: p}, pid, actor, True)
            job = job_record(p, job_id)
            if job["status"] != "running":
                raise Problem("canceled")
            check_version(p, job["base"])
            if time() >= job["deadline"]:
                raise Problem("generation_timeout", "Generation timed out. Retry.")
            allowed = catalog(p["scope"])
            validate_project_document(p, doc, allowed)
            base = p["revisions"].get(p["draft"], {})
            document, locks, notes = manual.carry(base, doc, allowed, release)
            if locks:
                validate_project_document(p, document, allowed)
            job.update(
                status="completed",
                repairs=repairs,
                **add_draft(
                    p,
                    document,
                    provenance=provenance,
                    diagnostics=[*diagnostics, *notes],
                    plan=plan,
                    protected=locks,
                ),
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
