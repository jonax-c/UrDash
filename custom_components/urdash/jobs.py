"""Generation job lifecycle. Persist transitions and admit results under the project lock."""

import asyncio
from time import time

from homeassistant.exceptions import HomeAssistantError

from .contract import Problem
from .illustrations import redraw
from .live_generation import generate
from .projects import ACTIVE, access, check_version, find_revision, job_record
from .region import propose_region

DEADLINE_SECONDS = 120


class GenerationJobs:
    def __init__(self, projects, provider, spawn):
        self.projects = projects
        self.provider = provider
        self.spawn = spawn
        self.tasks = {}
        self.phases = {}
        self.illustrating = set()

    async def illustrate(self, pid, actor, request):
        return await self._candidate(pid, actor, request)

    async def refine_region(self, pid, actor, request, catalog):
        return await self._candidate(pid, actor, request, catalog)

    async def _candidate(self, pid, actor, request, catalog=None):
        def current():
            project = access(self.projects.records, pid, actor, write=True)
            check_version(project, request["expectedVersion"])
            if project["draft"] != request["baseRevisionId"]:
                raise Problem("stale_revision")
            if project.get("job", {}).get("status") in ACTIVE:
                raise Problem("operation_conflict")
            return project

        project = current()
        if pid in self.illustrating:
            raise Problem("operation_conflict")
        self.illustrating.add(pid)
        try:
            async with asyncio.timeout(DEADLINE_SECONDS):
                revision = find_revision(project, project["draft"])
                if catalog is not None:
                    return await propose_region(
                        self.provider, project, revision, request, catalog, current
                    )
                art = await redraw(self.provider, project, revision, request["viewId"])
            current()
            return {"art": art}
        except TimeoutError:
            raise Problem("generation_timeout") from None
        except (OSError, HomeAssistantError):
            raise Problem("generation_failed") from None
        finally:
            self.illustrating.discard(pid)

    async def recover(self):
        for project in list(self.projects.records.values()):
            if (job := project.get("job")) and job["status"] in ACTIVE:
                await self.projects.transition_job(
                    project["id"],
                    project["owner"],
                    job["jobId"],
                    "failed",
                    Problem(
                        "generation_interrupted",
                        "Home Assistant restarted. Retry generation.",
                    ).diagnostic,
                )

    async def start(self, pid, actor, request, catalog, *, reference=None):
        project = access(self.projects.records, pid, actor, write=True)
        if reference is None and not request.get("brief", project["brief"]).strip():
            raise Problem(
                "invalid_input", "Enter a prompt or choose a reference image."
            )
        job, project = await self.projects.start_job(
            pid,
            actor,
            request["expectedVersion"],
            request.get("baseRevisionId"),
            time() + DEADLINE_SECONDS,
        )
        job_id = job["jobId"]
        self.tasks[job_id] = self.spawn(
            self.run(project, job, request, catalog, reference)
        )
        self.tasks[job_id].add_done_callback(lambda _: self.tasks.pop(job_id, None))
        return {"jobId": job_id}

    async def run(self, project, job, request, catalog, reference=None):
        pid, actor, job_id = project["id"], job["actor"], job["jobId"]
        repairs = 0

        def report(stage):
            self.phases[job_id] = stage

        def count_repair():
            nonlocal repairs
            repairs += 1
            report("repair")

        try:
            current = await self.projects.transition_job(pid, actor, job_id, "running")
            if current["status"] != "running":
                return
            scoped = catalog(project["scope"])
            async with asyncio.timeout(max(0, job["deadline"] - time())):
                result = await generate(
                    self.provider,
                    project,
                    scoped,
                    request,
                    count_repair,
                    report,
                    **({"reference": reference} if reference is not None else {}),
                )
            reference = None
            report("compile")
            await self.projects.save_draft(
                pid,
                actor,
                job_id,
                *result,
                catalog,
                repairs=repairs,
                release=request.get("release", ()),
            )
        except (Problem, TimeoutError, OSError, HomeAssistantError) as error:
            if isinstance(error, TimeoutError):
                error = Problem("generation_timeout", "Generation timed out. Retry.")
            elif not isinstance(error, Problem):
                error = Problem(
                    "generation_failed", "Could not save the draft. Retry generation."
                )
            try:
                await self.projects.transition_job(
                    pid, actor, job_id, "failed", error.diagnostic, repairs=repairs
                )
            except Problem as transition_error:
                if transition_error.code != "not_found":
                    raise

        finally:
            self.phases.pop(job_id, None)

    async def cancel(self, pid, actor, job_id):
        result = await self.projects.transition_job(pid, actor, job_id, "canceled")
        if result["status"] == "canceled" and (task := self.tasks.get(job_id)):
            task.cancel()
        return result

    async def close(self):
        pending = list(self.tasks.values())
        for project in list(self.projects.records.values()):
            if (job := project.get("job")) and job["status"] in ACTIVE:
                await self.cancel(project["id"], project["owner"], job["jobId"])
        await asyncio.gather(*pending, return_exceptions=True)

    def status(self, project, job_id):
        job = job_record(project, job_id)
        if job["status"] == "running" and job_id in self.phases:
            return {**job, "phase": self.phases[job_id]}
        return job
