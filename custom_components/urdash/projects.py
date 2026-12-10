"""Serialized private project transactions. Only committed snapshots become visible."""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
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


class Projects:
    def __init__(self, records, persist):
        self.records = records
        self.persist = persist
        self.lock = asyncio.Lock()
        self.listeners = set()

    async def change(self, pid, edit):
        async with self.lock:
            records = self.records.copy()
            project = deepcopy(records.get(pid))
            updated, result = edit(project)
            if updated is not None:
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

    async def save_draft(self, pid, actor, expected, doc, diagnostics, job):
        def edit(p):
            access({pid: p}, pid, actor, True)
            check_version(p, expected)
            if job["status"] != "running":
                raise Problem("canceled")
            rid = uid()
            p["revisions"][rid] = {
                "id": rid,
                "projectId": pid,
                "parent": p["draft"],
                "schemaVersion": 1,
                "document": doc,
                "diagnostics": diagnostics,
                "provenance": "deterministic-v1",
                "created": now(),
            }
            p.update(draft=rid, version=expected + 1, updated=now())
            for old in list(p["revisions"])[:-25]:
                if old not in (rid, p["published"]):
                    del p["revisions"][old]
            return p, {"revisionId": rid, "version": p["version"]}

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

    async def publish(self, pid, actor, expected, rid, operation, catalog):
        def edit(p):
            access({pid: p}, pid, actor, True)
            prior = p["publications"].get(operation)
            if prior:
                if (rid, expected) != (prior["revisionId"], prior["base"]):
                    raise Problem("operation_conflict")
                return None, prior["result"]
            check_version(p, expected)
            if rid not in p["revisions"]:
                raise Problem("not_found", "Revision unavailable.")
            validate(p["revisions"][rid]["document"], catalog(p["scope"]))
            result = {
                "revisionId": rid,
                "version": expected + 1,
                "route": "/urdash/" + pid,
            }
            p["publications"][operation] = {
                "projectId": pid,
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
