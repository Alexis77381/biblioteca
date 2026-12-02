from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from catalog.models import Book
from .models import Cart, CartItem


def _get_or_create_user_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@login_required(login_url='accounts:login')
def cart_detail(request):
    cart = _get_or_create_user_cart(request.user)
    items = cart.items.select_related('book', 'book__author').order_by('-added_at')
    return render(
        request,
        'cart/cart_detail.html',
        {
            'cart': cart,
            'items': items,
        },
    )


@login_required(login_url='accounts:login')
@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    if book.stock <= 0:
        messages.error(request, f'"{book.title}" no está disponible en este momento.')
        return redirect(request.META.get('HTTP_REFERER', 'book_list'))

    cart = _get_or_create_user_cart(request.user)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        book=book,
        defaults={
            'quantity': 1,
            'price_at_addition': book.price,
        },
    )

    if not created:
        if item.quantity + 1 > book.stock:
            messages.warning(
                request,
                f'Solo hay {book.stock} unidades disponibles de "{book.title}".',
            )
            return redirect(request.META.get('HTTP_REFERER', 'cart:cart_detail'))
        item.quantity += 1
        try:
            item.save(update_fields=['quantity'])
        except IntegrityError:
            messages.error(request, 'No se pudo actualizar la cantidad en el carrito.')
            return redirect(request.META.get('HTTP_REFERER', 'cart:cart_detail'))
        messages.success(
            request,
            f'Se incrementó la cantidad de "{book.title}" en tu carrito (total: {item.quantity}).',
        )
    else:
        messages.success(request, f'"{book.title}" se agregó correctamente a tu carrito.')

    return redirect(request.META.get('HTTP_REFERER', 'book_list'))


@login_required(login_url='accounts:login')
@require_POST
def cart_remove(request, item_id):
    cart = _get_or_create_user_cart(request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    book_title = item.book.title
    item.delete()
    messages.success(request, f'Se eliminó "{book_title}" de tu carrito.')
    return redirect('cart:cart_detail')