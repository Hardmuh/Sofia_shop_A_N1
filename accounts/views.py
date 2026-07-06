from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render

from .forms import ProfileForm, SignUpForm, UserForm
from .models import Profile


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Регистрация завершена.")
        return redirect("accounts:profile")

    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    profile_obj, _ = Profile.objects.get_or_create(user=request.user)
    active_tab = request.GET.get("tab", "personal")
    if active_tab not in {"personal", "orders", "security"}:
        active_tab = "personal"

    user_form = UserForm(instance=request.user)
    profile_form = ProfileForm(instance=profile_obj)
    password_form = PasswordChangeForm(request.user)

    if request.method == "POST":
        form_type = request.POST.get("form_type", "personal")

        if form_type == "security":
            active_tab = "security"
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Пароль обновлён.")
                return redirect("/accounts/profile/?tab=security")
        else:
            active_tab = "personal"
            user_form = UserForm(request.POST, instance=request.user)
            profile_form = ProfileForm(request.POST, request.FILES, instance=profile_obj)
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                messages.success(request, "Профиль сохранён.")
                return redirect("accounts:profile")

    orders = request.user.orders.prefetch_related("items__product")

    return render(
        request,
        "accounts/profile.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "password_form": password_form,
            "orders": orders,
            "active_tab": active_tab,
        },
    )
