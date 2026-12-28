from django.shortcuts import render
from .catalog import PROJECTS


def project_list(request):
    return render(request, "projects/project_list.html", {"projects": PROJECTS})


def detail(request):
    project = next(p for p in PROJECTS if p["key"] == request.resolver_match.url_name)
    return render(request, "projects/detail.html", {"project": project})
