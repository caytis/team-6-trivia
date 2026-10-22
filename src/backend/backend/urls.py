from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("trivia.urls")),
    # Frontend pages and assets (index.html, browse.html, quiz.html, css/, js/)
    path("", serve, {"path": "index.html", "document_root": settings.FRONTEND_DIR}),
    re_path(
        r"^(?P<path>.+\.(?:html|css|js|png|jpg|jpeg|svg|ico))$",
        serve,
        {"document_root": settings.FRONTEND_DIR},
    ),
]
