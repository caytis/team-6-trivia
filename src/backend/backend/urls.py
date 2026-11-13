from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve


def serve_frontend(request, path, document_root):
    """Serve a frontend file and make the browser re-check it on every load.

    Without this, browsers reuse old copies of the pages and scripts after a pull,
    so new features (e.g. the CSRF header in api.js) silently go missing.
    Unchanged files still come back as a quick 304 Not Modified. Development only:
    production uses backend.production_urls.
    """
    response = serve(request, path, document_root=document_root)
    response["Cache-Control"] = "no-cache"
    return response


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("trivia.urls")),
    # Frontend pages and assets (index.html, browse.html, quiz.html, css/, js/)
    path("", serve_frontend, {"path": "index.html", "document_root": settings.FRONTEND_DIR}),
    re_path(
        r"^(?P<path>.+\.(?:html|css|js|png|jpg|jpeg|svg|ico))$",
        serve_frontend,
        {"document_root": settings.FRONTEND_DIR},
    ),
]
