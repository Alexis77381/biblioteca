from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from orders.models import Order
from .forms import BookForm
from .models import Author, Book


def superuser_required(view_func):
    @wraps(view_func)
    @login_required(login_url='accounts:login')
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_superuser:
            return render(request, 'catalog/403_superuser.html', status=403)
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def book_list(request):
    books = Book.objects.select_related('author').all()
    return render(request, 'catalog/book_list.html', {'books': books})


def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    return render(request, 'catalog/book_detail.html', {'book': book})


@superuser_required
def admin_dashboard(request):
    total_books = Book.objects.count()
    total_authors = Author.objects.count()
    total_orders = Order.objects.count()
    paid_orders = Order.objects.filter(paid=True).count()
    low_stock_books = Book.objects.filter(stock__lte=3).count()
    recent_books = Book.objects.select_related('author').order_by('-created_at')[:5]

    context = {
        'total_books': total_books,
        'total_authors': total_authors,
        'total_orders': total_orders,
        'paid_orders': paid_orders,
        'low_stock_books': low_stock_books,
        'recent_books': recent_books,
    }
    return render(request, 'catalog/admin_dashboard.html', context)


@superuser_required
def book_manage_list(request):
    books = Book.objects.select_related('author').order_by('-created_at')
    return render(request, 'catalog/book_manage_list.html', {'books': books})


@superuser_required
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Libro registrado correctamente.')
            return redirect('book_manage_list')
    else:
        form = BookForm()
    return render(request, 'catalog/book_form.html', {
        'form': form,
        'form_title': 'Registrar Nuevo Libro',
        'button_text': 'Guardar Libro',
    })


@superuser_required
def book_update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, 'Libro actualizado correctamente.')
            return redirect('book_manage_list')
    else:
        form = BookForm(instance=book)
    return render(request, 'catalog/book_form.html', {
        'form': form,
        'form_title': f'Editar Libro: {book.title}',
        'button_text': 'Actualizar Libro',
    })


@superuser_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        book.delete()
        messages.success(request, 'Libro eliminado correctamente.')
        return redirect('book_manage_list')
    return render(request, 'catalog/book_confirm_delete.html', {'book': book})