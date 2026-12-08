from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from .forms import BookForm
from .models import Book, Category


def superuser_required(view_func):
    @wraps(view_func)
    @login_required(login_url='accounts:login')
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.error(request, 'No tienes permisos para acceder a esta sección.')
            return redirect('book_list')
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def book_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()

    books_qs = Book.objects.select_related('author', 'category').all()

    if query:
        books_qs = books_qs.filter(title__icontains=query)

    selected_category = ''
    if category_id.isdigit():
        selected_category = int(category_id)
        books_qs = books_qs.filter(category_id=selected_category)

    paginator = Paginator(books_qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    return render(
        request,
        'catalog/book_list.html',
        {
            'books': page_obj,
            'page_obj': page_obj,
            'categories': categories,
            'query': query,
            'selected_category': selected_category,
            'total_results': paginator.count,
        },
    )


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related('author', 'category'), pk=pk)
    return render(request, 'catalog/book_detail.html', {'book': book})


@superuser_required
def admin_dashboard(request):
    books = Book.objects.select_related('author', 'category').all()
    total_books = books.count()
    total_stock = sum(book.stock for book in books)
    out_of_stock = books.filter(stock=0).count()

    return render(
        request,
        'catalog/admin_dashboard.html',
        {
            'books': books,
            'total_books': total_books,
            'total_stock': total_stock,
            'out_of_stock': out_of_stock,
        },
    )


@superuser_required
def book_manage_list(request):
    books = Book.objects.select_related('author', 'category').all()
    return render(request, 'catalog/admin_dashboard.html', {'books': books})


@superuser_required
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Libro registrado correctamente.')
            return redirect('admin_dashboard')
    else:
        form = BookForm()
    return render(request, 'catalog/book_form.html', {'form': form, 'title': 'Registrar Libro'})


@superuser_required
def book_update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, 'Libro actualizado correctamente.')
            return redirect('admin_dashboard')
    else:
        form = BookForm(instance=book)
    return render(request, 'catalog/book_form.html', {'form': form, 'title': 'Editar Libro'})


@superuser_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        book.delete()
        messages.success(request, 'Libro eliminado correctamente.')
        return redirect('admin_dashboard')
    return render(request, 'catalog/book_confirm_delete.html', {'book': book})