from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .website import allowed_origins, router


def create_app():
    # This app exposes only the website chatbot routes.
    app = FastAPI(title="Website AI Chatbot", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=allowed_origins(),
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    app.include_router(router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
