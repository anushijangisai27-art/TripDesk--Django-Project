from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from .forms import CustomerLoginForm, SignupForm


class CustomerLoginView(LoginView):
    """Show the built-in authentication form with TripDesk styling."""

    template_name = "accounts/login.html"
    authentication_form = CustomerLoginForm
    redirect_authenticated_user = True


class CustomerLogoutView(LogoutView):
    """End the session through a CSRF-protected POST request."""


def signup(request):
    """Create a customer account and sign the customer in."""
    if request.user.is_authenticated:
        return redirect("accounts:account")

    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("accounts:account")

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def account(request):
    """Show the account page to the signed-in customer."""
    return render(request, "accounts/account.html")
