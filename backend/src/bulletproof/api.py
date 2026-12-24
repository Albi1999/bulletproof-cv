"""Local HTTP API and static frontend. It is meant to listen on this machine only."""

from __future__ import annotations

import threading
from base64 import b64encode
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, SecretStr
from starlette.middleware.trustedhost import TrustedHostMiddleware

from bulletproof import __version__, engine, images, keys, templates
from bulletproof.documents import MAX_BYTES, SUPPORTED
from bulletproof.llm import LLMError, Provider, Task, build_provider, catalog, key_owner
from bulletproof.models import Application, Fact, Language, Profile, Variant
from bulletproof.render import RenderError, to_images
from bulletproof.workspace import Workspace, WorkspaceError

LOCAL = ("127.0.0.1", "localhost", "[::1]")
STATIC = Path(__file__).parent / "static"


class FactEdit(BaseModel):
    text: str | None = None
    label: str | None = None
    position: str | None = None
    contribution: Literal["led", "built", "contributed", "unknown"] | None = None
    state: str | None = None


class StatusChange(BaseModel):
    status: Literal["proposed", "confirmed", "rejected"]


class JobAd(BaseModel):
    name: str
    job_ad: str
    language: Language = "en"


class TranslationEdit(BaseModel):
    text: str
    label: str = ""


class PublicTemplate(BaseModel):
    package: str


class Settings(BaseModel):
    """What the browser may change. Commands and key names stay in config.yaml."""

    provider: Literal["none", "api", "command", "demo"]
    base_url: str = ""
    model: str = ""
    api_key: SecretStr | None = None  # write only; an empty key removes the saved one


class SettingsView(BaseModel):
    provider: str
    base_url: str
    model: str
    saved_keys: list[str]  # who the saved keys belong to, never the keys


class ApplicationView(BaseModel):
    application: Application
    job_ad: str
    report: engine.BuildReport


def create_app(ws: Workspace, provider: Provider | None = None, static: Path = STATIC) -> FastAPI:
    app = FastAPI(title="Bulletproof CV", version=__version__)
    lock = threading.Lock()  # one writer at a time on the YAML files

    def model() -> Provider:
        return provider or build_provider(ws.config().llm)

    # A web page on another site must not reach this server, directly or by DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL))

    @app.middleware("http")
    async def same_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and urlparse(origin).hostname not in {"127.0.0.1", "localhost", "::1"}:
            return JSONResponse({"detail": "Cross-origin requests are not allowed"}, 403)
        return await call_next(request)

    @app.exception_handler(WorkspaceError)
    @app.exception_handler(engine.EngineError)
    @app.exception_handler(templates.TemplateError)
    @app.exception_handler(RenderError)
    def bad_request(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, 400)

    @app.exception_handler(LLMError)
    def model_error(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, 502)

    api = APIRouter(prefix="/api")

    @api.get("/status")
    def status() -> dict:
        facts = ws.facts()
        return {
            "version": __version__,
            "workspace": str(ws.root),
            "provider": ws.config().llm.provider,
            "facts": {
                s: sum(f.status == s for f in facts) for s in ("proposed", "confirmed", "rejected")
            },
        }

    @api.get("/settings")
    def get_settings() -> SettingsView:
        llm = ws.config().llm.model_dump(include={"provider", "base_url", "model"})
        return SettingsView(**llm, saved_keys=keys.saved())

    @api.put("/settings")
    def put_settings(settings: Settings) -> SettingsView:
        with lock:
            config = ws.config()
            config.llm = config.llm.model_copy(update=settings.model_dump(exclude={"api_key"}))
            if settings.provider != "none":
                build_provider(config.llm)  # fails with a clear message when incomplete
            ws.save_config(config)
            if settings.provider == "api" and settings.api_key is not None:
                keys.put(key_owner(config.llm), settings.api_key.get_secret_value())
        return get_settings()

    @api.post("/settings/test")
    def test_model() -> dict:
        """Send one short message, so a wrong key or name shows up here and not mid-task."""
        answer = model().run(Task("test", "You are being tested.", "Answer with the word: ready"))
        return {"answer": answer.strip()[:100]}

    @api.get("/models")
    def list_models() -> dict[str, list[str]]:
        return catalog()

    @api.get("/profile")
    def get_profile() -> Profile:
        return ws.profile()

    @api.put("/profile")
    def put_profile(profile: Profile) -> Profile:
        with lock:
            ws.save_profile(profile)
        return profile

    @api.post("/images", status_code=201)
    def add_image(file: UploadFile) -> dict:
        content = file.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "The file is too large")
        with lock:
            return {"name": images.add(ws, file.filename or "", content)}

    @api.get("/images/{name}")
    def get_image(name: str) -> FileResponse:
        return FileResponse(images.find(ws, name))

    @api.get("/context")
    def list_context() -> list[dict]:
        return [{"name": p.name, "size": p.stat().st_size} for p in ws.context_files()]

    @api.post("/context", status_code=201)
    def upload(file: UploadFile) -> dict:
        name = file.filename or ""
        if Path(name).suffix.lower() not in SUPPORTED:
            raise HTTPException(415, f"Unsupported type. Use {', '.join(sorted(SUPPORTED))}")
        content = file.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "The file is too large")
        with lock:
            return {"name": ws.add_context(name, content).name}

    @api.post("/extract")
    def extract() -> engine.ExtractReport:
        with lock:
            return engine.extract(ws, model())

    @api.get("/facts")
    def list_facts() -> list[Fact]:
        return ws.facts()

    @api.patch("/facts/{fact_id}")
    def edit_fact(fact_id: str, edit: FactEdit) -> Fact:
        with lock:
            return ws.edit_fact(fact_id, **edit.model_dump(exclude_unset=True))

    @api.post("/facts/{fact_id}/status")
    def set_status(fact_id: str, change: StatusChange) -> Fact:
        with lock:
            return ws.set_status(fact_id, change.status)

    @api.post("/translate/{language}")
    def translate(language: Language) -> list[Fact]:
        with lock:
            return engine.translate(ws, model(), language)

    @api.put("/facts/{fact_id}/translations/{language}")
    def edit_translation(fact_id: str, language: Language, edit: TranslationEdit) -> Fact:
        with lock:
            return engine.edit_translation(ws, fact_id, language, edit.text, edit.label)

    @api.post("/facts/{fact_id}/translations/{language}/confirm")
    def confirm_translation(fact_id: str, language: Language) -> Fact:
        with lock:
            return engine.confirm_translation(ws, fact_id, language)

    @api.get("/variants")
    def list_variants() -> list[Variant]:
        return ws.variants()

    @api.post("/variants", status_code=201)
    def create_variant(name: str, language: Language = "en") -> Variant:
        with lock:
            if any(v.name == name for v in ws.variants()):
                raise WorkspaceError(f"A base CV named {name} already exists")
            ws.application_dir(name)  # validates the name
            return engine.base_from_archive(ws, name, language)

    @api.put("/variants/{name}")
    def put_variant(name: str, variant: Variant) -> Variant:
        with lock:
            ws.variant(name)
            engine.save_selection(ws, variant.model_copy(update={"name": name}))
            return ws.variant(name)

    @api.get("/variants/{name}/pdf")
    def variant_pdf(name: str) -> Response:
        return Response(engine.build(ws, ws.variant(name))[0], media_type="application/pdf")

    def urls(pages: list[bytes]) -> list[str]:
        return [f"data:image/png;base64,{b64encode(page).decode()}" for page in pages]

    def pages_of(cv: Variant) -> list[str]:
        return urls(engine.preview(ws, cv))

    @api.get("/templates")
    def list_templates() -> list[templates.Template]:
        return templates.available(ws)

    @api.get("/templates/{name}/preview")
    def template_preview(name: str, language: Language = "en") -> list[str]:
        return urls(to_images(templates.sample(language), templates.source(ws, name)))

    @api.post("/templates", status_code=201)
    def add_template(file: UploadFile) -> templates.Template:
        content = file.file.read(MAX_BYTES + 1)
        if not (file.filename or "").endswith(".typ") or len(content) > MAX_BYTES:
            raise HTTPException(415, "Unsupported type. Use .typ")
        with lock:
            return templates.add(ws, file.filename, content.decode("utf-8", "replace"))

    @api.post("/templates/public", status_code=201)
    def add_public_template(public: PublicTemplate) -> templates.Template:
        with lock:
            return templates.adapt(ws, model(), public.package)

    @api.get("/variants/{name}/preview")
    def variant_preview(name: str) -> list[str]:
        return pages_of(ws.variant(name))

    @api.get("/applications/{name}/preview")
    def application_preview(name: str) -> list[str]:
        with lock:
            return pages_of(ws.application(name))

    @api.get("/applications")
    def list_applications() -> list[Application]:
        return ws.applications()

    def view(name: str) -> ApplicationView:
        application = ws.application(name)
        report = engine.build(ws, application)[1]
        return ApplicationView(application=application, job_ad=ws.job_ad(name), report=report)

    @api.post("/applications", status_code=201)
    def create_application(ad: JobAd) -> ApplicationView:
        with lock:
            engine.tailor(ws, model(), ad.name, ad.job_ad, ad.language)
            return view(ad.name)

    @api.get("/applications/{name}")
    def get_application(name: str) -> ApplicationView:
        with lock:
            return view(name)

    @api.put("/applications/{name}")
    def put_application(name: str, application: Application) -> ApplicationView:
        with lock:
            ws.application(name)
            engine.save_selection(ws, application.model_copy(update={"name": name}))
            return view(name)

    @api.post("/applications/{name}/approve")
    def approve(name: str) -> ApplicationView:
        with lock:
            engine.approve(ws, name)
            return view(name)

    @api.get("/applications/{name}/pdf")
    def application_pdf(name: str) -> Response:
        with lock:
            pdf, _ = engine.build(ws, ws.application(name))
        return Response(pdf, media_type="application/pdf")

    @api.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def unknown(path: str) -> None:
        raise HTTPException(404, "Not found")

    app.include_router(api)
    index = static / "index.html"
    if index.is_file():
        app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")

        # Look the name up in a fixed list: a request never becomes a path.
        files = {p.name: p for p in static.iterdir() if p.is_file()}

        @app.get("/{path:path}", include_in_schema=False)
        def frontend(path: str) -> FileResponse:
            return FileResponse(files.get(path, index))

    return app
