from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from .forms import CustomUserCreationForm


def signup(request):
    if request.user.is_authenticated:
        return redirect('book_list')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = False
            user.is_superuser = False
            user.save()
            login(request, user)
            messages.success(request, f'¡Bienvenido, {user.username}! Tu cuenta estándar ha sido creada.')
            return redirect('book_list')
    else:
        form = CustomUserCreationForm()

    return render(request, 'accounts/signup.html', {'form': form})