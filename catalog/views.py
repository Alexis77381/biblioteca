from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from .forms import BookForm
from .models import Book, Category

User = get_user_model()


def superuser_required(view_func):
    @wraps(view_func)
    @login_required(login_url='accounts:login')
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_superuser:
            messages.warning(request, 'No tienes permisos para acceder al panel administrativo.')
            return redirect('book_list')
        return view_func(request, *args, **kwargs)

    return _wrapped_view


def book_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()

    books_qs = Book.objects.select_related('author', 'category')

    if query:
        books_qs = books_qs.filter(Q(title__icontains=query) | Q(author__name__icontains=query))

    selected_category = ''
    if category_id.isdigit():
        selected_category = int(category_id)
        books_qs = books_qs.filter(category_id=selected_category)

    paginator = Paginator(books_qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.annotate(book_count=Count('books'))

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
    books = Book.objects.select_related('author', 'category')

    stats = books.aggregate(
        total_books=Count('id'),
        total_stock=Sum('stock'),
        available_books=Count('id', filter=Q(stock__gt=0)),
        low_stock_books=Count('id', filter=Q(stock__gt=0, stock__lte=3)),
        out_of_stock_books=Count('id', filter=Q(stock=0)),
    )

    total_categories = Category.objects.count()
    total_users = User.objects.count()

    return render(
        request,
        'catalog/admin_dashboard.html',
        {
            'books': books,
            'total_books': stats['total_books'] or 0,
            'total_categories': total_categories,
            'total_stock': stats['total_stock'] or 0,
            'available_books': stats['available_books'] or 0,
            'low_stock_books': stats['low_stock_books'] or 0,
            'out_of_stock_books': stats['out_of_stock_books'] or 0,
            'total_users': total_users,
        },
    )


@superuser_required
def book_manage_list(request):
    books = Book.objects.select_related('author', 'category')
    return render(request, 'catalog/admin_dashboard.html', {'books': books})


@superuser_required
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            messages.success(request, f'El libro "{book.title}" se registró correctamente.')
            return redirect('admin_dashboard')
        messages.error(request, 'Revisa los datos del formulario; no se pudo registrar el libro.')
    else:
        form = BookForm()
    return render(request, 'catalog/book_form.html', {'form': form, 'title': 'Registrar Libro'})


@superuser_required
def book_update(request, pk):
    book = get_object_or_404(Book.objects.select_related('author', 'category'), pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            updated_book = form.save()
            messages.success(request, f'El libro "{updated_book.title}" se actualizó correctamente.')
            return redirect('admin_dashboard')
        messages.warning(request, 'Corrige los campos marcados para guardar los cambios.')
    else:
        form = BookForm(instance=book)
    return render(request, 'catalog/book_form.html', {'form': form, 'title': 'Editar Libro'})


@superuser_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        title = book.title
        book.delete()
        messages.success(request, f'El libro "{title}" se eliminó correctamente.')
        return redirect('admin_dashboard')
    return render(request, 'catalog/book_confirm_delete.html', {'book': book})