from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from catalog.models import Book
from catalog.services import StockError, check_book_stock, confirm_cart_purchase
from .models import Cart, CartItem


def _get_user_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def _build_cart_items_and_total(cart):
    raw_items = list(cart.items.select_related('book', 'book__author', 'book__category'))
    items_data = []
    total = Decimal('0.00')

    for item in raw_items:
        unit_price = item.price_at_addition if item.price_at_addition is not None else item.book.price
        subtotal = unit_price * item.quantity
        total += subtotal
        items_data.append({
            'item': item,
            'unit_price': unit_price,
            'subtotal': subtotal,
        })

    return items_data, total


@login_required(login_url='accounts:login')
def cart_detail(request):
    cart = _get_user_cart(request.user)
    items_data, total = _build_cart_items_and_total(cart)
    return render(
        request,
        'cart/cart_detail.html',
        {
            'cart': cart,
            'items_data': items_data,
            'items': [row['item'] for row in items_data],
            'total': total,
        },
    )


@login_required(login_url='accounts:login')
@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    cart = _get_user_cart(request.user)

    try:
        add_qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Cantidad inválida.')
        return redirect('book_list')

    existing_item = CartItem.objects.filter(cart=cart, book=book).first()
    desired_total_qty = (existing_item.quantity if existing_item else 0) + add_qty

    try:
        check_book_stock(book, desired_total_qty)
    except StockError as exc:
        messages.warning(request, str(exc))
        return redirect(request.META.get('HTTP_REFERER') or 'book_list')

    if existing_item:
        existing_item.quantity = desired_total_qty
        existing_item.save(update_fields=['quantity'])
    else:
        CartItem.objects.create(
            cart=cart,
            book=book,
            quantity=add_qty,
            price_at_addition=book.price,
        )

    messages.success(request, f'"{book.title}" se agregó al carrito.')
    return redirect(request.META.get('HTTP_REFERER') or 'book_list')


@login_required(login_url='accounts:login')
@require_POST
def cart_update_quantity(request, item_id):
    item = get_object_or_404(
        CartItem.objects.select_related('cart', 'book'),
        pk=item_id,
        cart__user=request.user,
    )

    try:
        new_qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Cantidad inválida.')
        return redirect('cart:cart_detail')

    try:
        check_book_stock(item.book, new_qty)
    except StockError as exc:
        messages.warning(request, str(exc))
        return redirect('cart:cart_detail')

    item.quantity = new_qty
    item.save(update_fields=['quantity'])
    messages.success(request, f'Cantidad actualizada a {new_qty} para "{item.book.title}".')
    return redirect('cart:cart_detail')


@login_required(login_url='accounts:login')
@require_POST
def cart_remove(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    title = item.book.title
    item.delete()
    messages.success(request, f'"{title}" se eliminó del carrito.')
    return redirect('cart:cart_detail')


@login_required(login_url='accounts:login')
@require_POST
def cart_checkout(request):
    cart = _get_user_cart(request.user)
    items = cart.items.select_related('book')

    try:
        confirm_cart_purchase(items)
    except StockError as exc:
        messages.warning(request, str(exc))
        return redirect('cart:cart_detail')

    items.delete()
    messages.success(request, '¡Compra confirmada! El stock de los libros se actualizó correctamente.')
    return redirect('book_list')