
import datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core import serializers
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_http_methods
from django.core.exceptions import PermissionDenied

from main.models import Experience, Project
from main.forms import ProjectForm, ExperienceForm


def show_main(request):
    last_login = request.COOKIES.get(
        "last_login",
        "Belum ada sesi login / Cookie tidak ditemukan"
    )

    context = {
        "name": "Sultoni Rico Sabillilah",
        "npm": "2506657365",
        "study_program": "S1 Sistem Informasi",
        "bio": "Mahasiswa Sistem Informasi Universitas Indonesia yang tertarik pada pengembangan perangkat lunak, analisis data, dan solusi bisnis berbasis teknologi.",
        "last_login": last_login,
    }

    return render(request, "index.html", context)


# ==========================
# EXPERIENCE
# ==========================

def get_experiences_json(request):
    experience = Experience.objects.all()
    experience_json = serializers.serialize("json", experience)

    return HttpResponse(
        experience_json,
        content_type="application/json"
    )


@require_http_methods(["GET", "POST"])
def experience_ajax(request):

    # GET: Mengambil daftar pengalaman
    if request.method == "GET":
        title_query = request.GET.get("title", "").strip()

        experiences = Experience.objects.prefetch_related(
            "starred_by"
        ).all()

        if title_query:
            experiences = experiences.filter(
                title__icontains=title_query
            )

        data = []

        for experience in experiences:
            starred_users = list(experience.starred_by.all())

            is_starred = (
                request.user.is_authenticated
                and any(
                    user.pk == request.user.pk
                    for user in starred_users
                )
            )

            data.append({
                "id": str(experience.id),
                "title": experience.title,
                "category": experience.category,
                "description": experience.description,
                "thumbnail": experience.thumbnail or "",
                "started_at": (
                    experience.started_at.isoformat()
                    if experience.started_at else None
                ),
                "ended_at": (
                    experience.ended_at.isoformat()
                    if experience.ended_at else None
                ),
                "star_count": len(starred_users),
                "is_starred": is_starred,
            })

        return JsonResponse(data, safe=False)

    # POST: Hanya superuser yang boleh menambahkan pengalaman
    if not request.user.is_authenticated or not request.user.is_superuser:
        return JsonResponse(
            {
                "message": (
                    "Hanya pemilik portofolio yang dapat "
                    "menambahkan pengalaman."
                )
            },
            status=403,
        )

    form = ExperienceForm(request.POST)

    if form.is_valid():
        experience = form.save()

        return JsonResponse(
            {
                "message": "Pengalaman berhasil ditambahkan.",
                "id": str(experience.id),
                "title": experience.title,
                "category": experience.category,
                "description": experience.description,
                "thumbnail": experience.thumbnail or "",
                "star_count": 0,
                "is_starred": False,
            },
            status=201,
        )

    return JsonResponse(
        {
            "message": "Data pengalaman tidak valid.",
            "errors": form.errors.get_json_data(),
        },
        status=400,
    )


def show_experience(request):
    json_response = get_experiences_json(request)

    deserialized_data = serializers.deserialize(
        "json",
        json_response.content.decode("utf-8"),
    )

    experience_list = [
        exp.object for exp in deserialized_data
    ]

    context = {
        "name": "Sultoni Rico Sabillilah",
        "experience_list": experience_list,
        "is_editor": is_editor(request.user),
    }

    return render(request, "experience.html", context)


def create_experience(request):
    form = ExperienceForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Pengalaman baru berhasil ditambahkan"
        )

        return redirect("main:show_experience")

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
        "title_page": "Tambah Pengalaman",
    }

    return render(request, "experience_form.html", context)


def update_experience(request, experience_id):
    experience = get_object_or_404(
        Experience,
        pk=experience_id
    )

    form = ExperienceForm(
        request.POST or None,
        instance=experience
    )

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Pengalaman berhasil diperbarui!"
        )

        return redirect("main:show_experience")

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
        "title_page": "Edit Pengalaman",
    }

    return render(
        request,
        "experience_form.html",
        context
    )


def delete_experience(request, experience_id):
    experience = get_object_or_404(
        Experience,
        pk=experience_id
    )

    if request.method == "POST":
        experience.delete()

        messages.success(
            request,
            "Pengalaman berhasil dihapus!"
        )

    return redirect("main:show_experience")


# ==========================
# PROJECTS
# ==========================

def get_projects_json(request):
    title_query = request.GET.get("title", "").strip()

    projects = Project.objects.prefetch_related(
        "starred_by"
    ).all()

    if title_query:
        projects = projects.filter(
            title__icontains=title_query
        )

    data = []

    for project in projects:
        starred_users = project.starred_by.all()

        is_starred = (
            request.user in starred_users
            if request.user.is_authenticated
            else False
        )

        starred_by_names = ", ".join(
            [user.username for user in starred_users]
        )

        data.append({
            "pk": str(project.id),
            "fields": {
                "title": project.title,
                "category": project.category,
                "description": project.description,
                "star_count": starred_users.count(),
                "is_starred": is_starred,
                "starred_by_names": starred_by_names,
            }
        })

    return JsonResponse(data, safe=False)


def is_editor(user):
    return (
        user.is_authenticated
        and user.groups.filter(name="Editor").exists()
    )


def show_projects(request):
    title_query = request.GET.get("title", "").strip()

    context = {
        "name": "Sultoni Rico Sabillilah",
        "title_query": title_query,
        "is_editor": is_editor(request.user),
        "form": ProjectForm(),
    }

    return render(request, "projects.html", context)


@require_POST
def create_project_ajax(request):
    if not request.user.is_superuser:
        return JsonResponse(
            {
                "message": (
                    "Hanya pemilik portofolio yang dapat "
                    "menambahkan proyek."
                )
            },
            status=403,
        )

    form = ProjectForm(request.POST)

    if form.is_valid():
        project = form.save()

        return JsonResponse(
            {
                "message": "Proyek berhasil ditambahkan.",
                "pk": str(project.id),
            },
            status=201,
        )

    return JsonResponse(
        {"errors": form.errors.get_json_data()},
        status=400,
    )


@login_required(login_url="/login/")
def create_project(request):
    if not request.user.is_superuser:
        raise PermissionDenied

    form = ProjectForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Proyek baru berhasil ditambahkan!"
        )

        return redirect("main:show_projects")

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
    }

    return render(
        request,
        "projects_form.html",
        context
    )


@login_required(login_url="/login/")
def update_project(request, project_id):
    if not request.user.is_superuser and not is_editor(request.user):
        raise PermissionDenied

    project = get_object_or_404(
        Project,
        pk=project_id
    )

    form = ProjectForm(
        request.POST or None,
        instance=project
    )

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Proyek berhasil diperbarui!"
        )

        return redirect("main:show_projects")

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
        "project": project,
    }

    return render(
        request,
        "projects_form.html",
        context
    )


@login_required(login_url="/login/")
def delete_project(request, project_id):
    if not request.user.is_superuser:
        raise PermissionDenied

    project = get_object_or_404(
        Project,
        pk=project_id
    )

    if request.method == "POST":
        project.delete()

        messages.success(
            request,
            "Project berhasil dihapus!"
        )

    return redirect("main:show_projects")


@login_required(login_url="/login/")
def toggle_star(request, project_id):
    project = get_object_or_404(
        Project,
        pk=project_id
    )

    if request.method == "POST":
        if request.user in project.starred_by.all():
            project.starred_by.remove(request.user)
        else:
            project.starred_by.add(request.user)

    return redirect("main:show_projects")


# ==========================
# AUTHENTICATION
# ==========================

def register(request):
    form = UserCreationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Akun berhasil dibuat. Silakan login."
        )

        return redirect("main:login")

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
    }

    return render(
        request,
        "register.html",
        context
    )


def login_user(request):
    form = AuthenticationForm(
        request,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)

        response = redirect("main:show_main")

        response.set_cookie(
            "last_login",
            datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        )

        return response

    context = {
        "name": "Sultoni Rico Sabillilah",
        "form": form,
    }

    return render(
        request,
        "login.html",
        context
    )


def logout_user(request):
    logout(request)

    response = redirect("main:show_main")
    response.delete_cookie("last_login")

    return response
