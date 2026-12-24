"""Command line interface, for people and for the assistants they run in a terminal."""

from __future__ import annotations

import json
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer
import uvicorn
import yaml
from pydantic import BaseModel, ValidationError

from bulletproof import __version__, engine, images, keys, rules, templates
from bulletproof.api import create_app
from bulletproof.demo import JOB_AD, create_demo
from bulletproof.documents import DocumentError, read_document
from bulletproof.llm import ApiProvider, LLMError, build_provider, key_owner
from bulletproof.models import Application, Fact, Language, LLMConfig
from bulletproof.render import RenderError
from bulletproof.workspace import Workspace, WorkspaceError

app = typer.Typer(no_args_is_help=True, help="CVs where every bullet has a proof.")
Root = Annotated[
    Path, typer.Option("--workspace", "-w", envvar="BULLETPROOF_WORKSPACE", help="Workspace folder")
]
In = Annotated[Language, typer.Option("--language", "-l", help="Language of the CV")]
AsJson = Annotated[bool, typer.Option("--json", help="Print JSON")]
HERE = Path(".")


@contextmanager
def friendly_errors() -> Iterator[None]:
    try:
        yield
    except (
        WorkspaceError,
        engine.EngineError,
        LLMError,
        DocumentError,
        templates.TemplateError,
        RenderError,
    ) as exc:
        typer.secho(f"Error: {exc}", fg="red", err=True)
        raise typer.Exit(1) from None


def show_json(data: object) -> None:
    def encode(value: object) -> object:
        return value.model_dump(mode="json") if isinstance(value, BaseModel) else str(value)

    typer.echo(json.dumps(data, default=encode, indent=2, ensure_ascii=False))


def show_issues(issues: list[rules.Issue]) -> None:
    for issue in issues:
        color = "red" if issue.level == "error" else "yellow"
        typer.secho(f"{issue.level}: {issue.message}", fg=color)


def require_person(action: str) -> None:
    """Confirming is the person's job, so it needs a real terminal and a typed answer."""
    if not sys.stdin.isatty():
        typer.secho(
            f"Error: {action} needs a person at the terminal. Run the command yourself, or use "
            "the web interface.",
            fg="red",
            err=True,
        )
        raise typer.Exit(2)


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo(__version__)


@app.command()
def init(folder: Annotated[Path, typer.Argument()] = HERE) -> None:
    """Create a workspace."""
    with friendly_errors():
        ws = Workspace.create(folder)
    typer.echo(f"Workspace ready in {ws.root}")
    typer.echo("Next: fill in profile.yaml, put documents in context/, then run: bulletproof serve")


@app.command()
def add(files: list[Path], workspace: Root = HERE) -> None:
    """Copy documents into the workspace context."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        for file in files:
            if not file.is_file():
                raise WorkspaceError(f"{file} is not a file")
            read_document(file)
            typer.echo(f"Added {ws.add_context(file.name, file.read_bytes()).name}")


@app.command()
def picture(
    file: Annotated[Path, typer.Argument(help="PNG, JPEG or WebP")],
    badge: Annotated[str, typer.Option(help="Name of the certification it belongs to")] = "",
    workspace: Root = HERE,
) -> None:
    """Set your photo, or the badge of a certification."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        profile = ws.profile()
        found = [c for c in profile.certifications if c.name == badge]
        if badge and not found:
            raise WorkspaceError(f"There is no certification named {badge}")
        if not file.is_file():
            raise WorkspaceError(f"Not found: {file}")
        name = images.add(ws, file.name, file.read_bytes())
        if badge:
            found[0].badge = name
        else:
            profile.photo = name
        ws.save_profile(profile)
    typer.echo(f"Saved images/{name}")
    if not badge:
        typer.echo("It appears only in CVs with show_photo: true")


@app.command()
def extract(workspace: Root = HERE, as_json: AsJson = False) -> None:
    """Ask the configured model to propose facts from the context documents."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        report = engine.extract(ws, build_provider(ws.config().llm))
    if as_json:
        return show_json(report)
    for fact in report.added:
        typer.echo(f"proposed  {fact.id}: {fact.text}")
    for text in report.dropped:
        typer.secho(f"dropped   {text} (the quoted evidence is not in the document)", fg="yellow")
    for reason in report.skipped:
        typer.secho(f"skipped   {reason}", fg="yellow")


@app.command()
def propose(
    file: Annotated[Path, typer.Argument(help="YAML list of facts")], workspace: Root = HERE
) -> None:
    """Add proposed facts from a YAML file, checking their evidence. Made for assistants."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        try:
            items = yaml.safe_load(file.read_text("utf-8"))
            facts = [Fact.model_validate(item) for item in items]
        except (OSError, TypeError, yaml.YAMLError, ValidationError) as exc:
            raise WorkspaceError(f"{file} is not a valid list of facts: {exc}") from exc
        sources = {p.name: p for p in ws.context_files()}
        accepted = []
        for fact in facts:
            source = sources.get(fact.source)
            reviewed = rules.review_proposal(fact, read_document(source)) if source else None
            if reviewed is None:
                reason = "the evidence is not in the source" if source else "unknown source"
                typer.secho(f"dropped   {fact.id} ({reason})", fg="yellow")
            else:
                accepted.append(reviewed)
        for fact in ws.add_proposals(accepted):
            typer.echo(f"proposed  {fact.id}: {fact.text}")


@app.command()
def facts(
    status: Annotated[str, typer.Option(help="proposed, confirmed or rejected")] = "",
    workspace: Root = HERE,
    as_json: AsJson = False,
) -> None:
    """List the facts in the archive."""
    with friendly_errors():
        found = [f for f in Workspace.open(workspace).facts() if status in ("", f.status)]
    if as_json:
        return show_json(found)
    for fact in found:
        typer.echo(f"{fact.status:<10}{fact.id}: {fact.text}")


@app.command()
def review(workspace: Root = HERE) -> None:
    """Go through the proposed facts and confirm or reject each one."""
    require_person("Confirming facts")
    with friendly_errors():
        ws = Workspace.open(workspace)
        for fact in [f for f in ws.facts() if f.status == "proposed"]:
            typer.secho(f"\n{fact.text}", bold=True)
            typer.echo(f"  role: {fact.contribution}   state: {fact.state or '-'}")
            typer.echo(f'  source: {fact.source} "{fact.evidence}"')
            for question in fact.questions:
                typer.secho(f"  ? {question}", fg="yellow")
            answer = typer.prompt("Is it true? [y]es, [n]o, [s]kip, [q]uit", default="s").lower()
            if answer.startswith("q"):
                break
            if answer.startswith(("y", "n")):
                ws.set_status(fact.id, "confirmed" if answer.startswith("y") else "rejected")
        for fact in [f for f in ws.facts() if f.status == "confirmed"]:
            for language, new in fact.translations.items():
                if new.status == "confirmed":
                    continue
                typer.secho(
                    f"\n[{language}] {' - '.join(filter(None, (new.label, new.text)))}", bold=True
                )
                typer.echo(f"  original: {fact.text}")
                for question in new.questions:
                    typer.secho(f"  ? {question}", fg="yellow")
                if typer.confirm("Does it say the same?", default=False):
                    engine.confirm_translation(ws, fact.id, language)


@app.command()
def translate(
    language: Annotated[Language, typer.Argument(help="Language to translate into")] = "it",
    file: Annotated[Path | None, typer.Option(help="YAML map of fact id to text")] = None,
    workspace: Root = HERE,
) -> None:
    """Propose translations of the confirmed facts, from the model or from a file."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        if file is None:
            done = engine.translate(ws, build_provider(ws.config().llm), language)
        else:
            try:
                items = dict(yaml.safe_load(file.read_text("utf-8")))
            except (OSError, TypeError, ValueError, yaml.YAMLError) as exc:
                raise WorkspaceError(f"{file} is not a valid map of translations: {exc}") from exc
            labels = {f.id: f.label for f in ws.facts()}
            done = [
                engine.edit_translation(ws, key, language, str(text), labels.get(key, ""))
                for key, text in items.items()
            ]
    for fact in done:
        typer.echo(f"proposed  {fact.id}: {fact.translations[language].text}")


@app.command("base")
def make_base(name: str = "general", language: In = "en", workspace: Root = HERE) -> None:
    """Create a base CV from every confirmed fact."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        if any(v.name == name for v in ws.variants()):
            raise WorkspaceError(f"A base CV named {name} already exists")
        ws.application_dir(name)  # validates the name
        engine.base_from_archive(ws, name, language)
    typer.echo(f"Created variants/{name}.yaml")


@app.command()
def tailor(
    name: Annotated[str, typer.Argument(help="Short name, e.g. acme-backend")],
    job_ad: Annotated[Path, typer.Argument(help="Text file with the job ad")],
    language: In = "en",
    workspace: Root = HERE,
) -> None:
    """Ask the configured model to select facts for a job ad."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        text = read_document(job_ad)
        application = engine.tailor(ws, build_provider(ws.config().llm), name, text, language)
    typer.echo(f"Draft saved in applications/{name}/application.yaml")
    typer.echo(f"Why: {application.rationale}")
    if application.gaps:
        typer.secho(f"Gaps: {', '.join(application.gaps)}", fg="yellow")


@app.command()
def build(
    name: Annotated[str, typer.Argument(help="Application or base CV")],
    workspace: Root = HERE,
    as_json: AsJson = False,
) -> None:
    """Render the PDF and run every check. Exits with 1 when a rule is broken."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        cv = next((a for a in ws.applications() if a.name == name), None) or ws.variant(name)
        pdf, report = engine.build(ws, cv)
        if not isinstance(cv, Application):
            (ws.root / "variants" / f"{name}.pdf").write_bytes(pdf)
    if as_json:
        show_json(report)
    else:
        typer.echo(f"{'Final' if report.final else 'Draft'} PDF, {report.pages} page(s)")
        show_issues(report.issues)
        if report.keywords:
            typer.echo(f"Keyword coverage: {report.keywords.coverage}%")
            typer.echo(f"  gaps: {', '.join(report.keywords.gaps) or 'none'}")
    if rules.has_errors(report.issues):
        raise typer.Exit(1)


@app.command()
def approve(name: str, workspace: Root = HERE) -> None:
    """Approve an application, which removes the draft mark from its PDF."""
    require_person("Approving a CV")
    with friendly_errors():
        ws = Workspace.open(workspace)
        application = ws.application(name)
        typer.echo(f"Summary: {application.summary or '(none)'}")
        typer.confirm("Is every line of this CV true?", abort=True)
        engine.approve(ws, name)
    typer.echo(f"Final PDF: applications/{name}/cv.pdf")


Port = Annotated[int, typer.Option(help="Port on this machine")]


@app.command()
def model(
    name: Annotated[str, typer.Argument(help="provider/model, for example mistral/mistral-large")],
    base_url: Annotated[str, typer.Option(help="Only for local models and custom servers")] = "",
    workspace: Root = HERE,
) -> None:
    """Choose the model, and save its API key if you type one."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        config = ws.config()
        values = {"provider": "api", "model": name, "base_url": base_url}
        config.llm = LLMConfig(**config.llm.model_dump() | values)
        ApiProvider(config.llm)  # explains what is wrong before anything is saved
        ws.save_config(config)
        if sys.stdin.isatty() and (
            key := typer.prompt("API key (Enter to skip)", default="", hide_input=True)
        ):
            keys.put(key_owner(config.llm), key)
    typer.echo(f"Using {name}")


template_app = typer.Typer(no_args_is_help=True, help="List and add PDF templates.")
app.add_typer(template_app, name="template")


@template_app.command("list")
def list_templates(workspace: Root = HERE) -> None:
    """Show the templates you can use."""
    with friendly_errors():
        for item in templates.available(Workspace.open(workspace)):
            typer.echo(f"{item.name:<20}{item.license:<14}{item.source}")


@template_app.command("add")
def add_template(
    source: Annotated[str, typer.Argument(help="A .typ file, or a package from Typst Universe")],
    workspace: Root = HERE,
) -> None:
    """Add a template: your own file, or a public one that the model connects."""
    with friendly_errors():
        ws = Workspace.open(workspace)
        path = Path(source)
        if path.suffix == ".typ" and path.is_file():
            added = templates.add(ws, path.name, path.read_text("utf-8"))
        else:
            added = templates.adapt(ws, build_provider(ws.config().llm), source)
    typer.echo(f"Added {added.name}")


@app.command()
def serve(workspace: Root = HERE, port: Port = 8770) -> None:
    """Start the web interface on this machine."""
    with friendly_errors():
        ws = Workspace.open(workspace)
    typer.echo(f"Bulletproof CV on http://127.0.0.1:{port} (workspace: {ws.root})")
    uvicorn.run(create_app(ws), host="127.0.0.1", port=port, log_level="warning")


@app.command()
def demo(port: Port = 8770) -> None:
    """Try the app offline with a fictional person. Nothing is kept."""
    with tempfile.TemporaryDirectory(prefix="bulletproof-demo-") as folder:
        ws = create_demo(Path(folder) / "workspace")
        typer.echo(f"Demo on http://127.0.0.1:{port}\n\nA job ad to paste:\n\n{JOB_AD}")
        uvicorn.run(create_app(ws), host="127.0.0.1", port=port, log_level="warning")
