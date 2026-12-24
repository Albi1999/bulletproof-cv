"""Offline demo: a fictional person and a scripted model. Used by `demo`, the tests and CI."""

from __future__ import annotations

import json
from pathlib import Path

from bulletproof.keywords import find_terms
from bulletproof.llm import LLMError, Task
from bulletproof.models import Certification, Config, Link, LLMConfig, Position, Profile
from bulletproof.workspace import Workspace

NOTES = """# Work notes, Northwind Logistics

- Led the redesign of the shipment tracking API in Python and FastAPI.
- Built a retrieval service over internal manuals with PostgreSQL and pgvector.
- Contributed to the move from virtual machines to Kubernetes.
- Wrote runbooks used by the support team.
- Cut the nightly import from 50 to 12 minutes.

Skills: Python, FastAPI, PostgreSQL, Docker
"""
JOB_AD = """Backend Engineer, Data Platform

We build APIs in Python and FastAPI on PostgreSQL, deployed with Docker and Kubernetes.
You know Kafka and Terraform, and you write documentation other teams can follow.
"""

PROFILE = Profile(
    name="Robin Vale",
    contacts=[
        Link(label="robin@example.com", url="mailto:robin@example.com"),
        Link(label="example.com/robin", url="https://example.com/robin"),
    ],
    experience=[
        Position(
            id="northwind",
            title="Backend Engineer",
            organization="Northwind Logistics",
            location="Utrecht, Netherlands",
            start="Mar. 2023",
            end="Present",
        )
    ],
    education=[
        Position(
            id="msc",
            title="MSc in Computer Science",
            organization="Example University",
            start="2020",
            end="2022",
        )
    ],
    certifications=[Certification(name="Cloud Engineer", issuer="Example", date="2024")],
    languages=["English (C1)", "Dutch (B2)"],
    translations={
        "it": {
            "Utrecht, Netherlands": "Utrecht, Paesi Bassi",
            "Mar. 2023": "mar. 2023",
            "MSc in Computer Science": "Laurea magistrale in Informatica",
            "English (C1)": "Inglese (C1)",
            "Dutch (B2)": "Olandese (B2)",
        }
    },
)

ITALIAN = {
    "Led the redesign": "Guidata la riprogettazione dell'API di tracciamento in Python e FastAPI.",
    "Built a retrieval": "Realizzato un servizio di ricerca sui manuali interni con PostgreSQL e "
    "pgvector.",
    "Contributed to": "Contribuito al passaggio dalle macchine virtuali a Kubernetes.",
    "Wrote runbooks": "Scritti i runbook usati dal team di supporto.",
    "Cut the nightly": "Ridotta l'importazione notturna da 50 a 12 minuti.",
    "Built a small": "Realizzato un piccolo strumento da riga di comando in Rust.",
}


def create_demo(root: Path) -> Workspace:
    ws = Workspace.create(root)
    ws.save_config(Config(llm=LLMConfig(provider="demo")))
    ws.save_profile(PROFILE)
    ws.add_context("northwind-notes.md", NOTES.encode())
    return ws


class DemoProvider:
    """Answers like a model would, including one invented claim that the rules must catch."""

    def run(self, task: Task) -> str:
        if task.kind == "test":
            return "ready"
        handler = getattr(self, f"_{task.kind}", None)
        if handler is None:
            raise LLMError("The offline demo cannot do this: choose a model in Settings")
        return json.dumps(handler(task.payload))

    def _extract(self, payload: dict) -> dict:
        position = payload["positions"][0]["id"] if payload["positions"] else None
        roles = {"Led": "led", "Built": "built", "Contributed": "contributed"}
        claims = []
        for line in payload["text"].splitlines():
            if line.startswith("- "):
                text = line[2:].strip()
                claims.append(
                    {
                        "kind": "bullet",
                        "position": position,
                        "text": text,
                        "contribution": roles.get(text.split()[0], "unknown"),
                        "tags": [t.lower() for t in find_terms(text)],
                        "evidence": text,
                    }
                )
            elif line.startswith("Skills: "):
                text = line.removeprefix("Skills: ").strip()
                claims.append(
                    {"kind": "skill", "label": "Backend", "text": text, "evidence": line.strip()}
                )
        claims.append(
            {
                "position": position,
                "text": "Increased revenue by 300%.",
                "evidence": "Revenue grew by 300% thanks to this work.",
            }
        )
        return {"claims": claims}

    def _translate(self, payload: dict) -> dict:
        def italian(text: str) -> str:
            return next((new for old, new in ITALIAN.items() if text.startswith(old)), text)

        lines = payload["lines"]
        return {"translations": [line | {"text": italian(line["text"])} for line in lines]}

    def _tailor(self, payload: dict) -> dict:
        language = payload["language"]
        base = next((b for b in payload["bases"] if b["language"] == language), payload["bases"][0])
        wanted = set(find_terms(payload["job"]))
        found = {f["id"]: set(find_terms(f"{f['label']} {f['text']}")) for f in payload["facts"]}
        known = set().union(*found.values()) if found else set()

        def rank(ids: list[str]) -> list[str]:
            return sorted((i for i in ids if i in found), key=lambda i: -len(found[i] & wanted))

        return {
            "base": base["name"],
            "summary": base["summary"] if base["language"] == language else "",
            "bullets": {k: rank(v) for k, v in base["bullets"].items()},
            "skills": [i for i in base["skills"] if i in found],
            "rationale": "Facts that share the most terms with the ad come first.",
            "gaps": sorted(wanted - known),
        }
