from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from catalog.models import Book
from .models import Cart, CartItem


def _get_user_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def _get_owned_cart_item(user, item_id):
    cart = _get_user_cart(user)
    return get_object_or_404(CartItem, pk=item_id, cart=cart)


@login_required(login_url='accounts:login')
def cart_detail(request):
    cart = _get_user_cart(request.user)
    items = list(
        CartItem.objects.filter(cart=cart)
        .select_related('book', 'book__author')
        .order_by('-added_at')
    )
    general_subtotal = sum((item.subtotal for item in items), Decimal('0.00'))
    total_purchase = general_subtotal

    return render(
        request,
        'cart/cart_detail.html',
        {
            'cart': cart,
            'items': items,
            'general_subtotal': general_subtotal,
            'total_purchase': total_purchase,
        },
    )


@login_required(login_url='accounts:login')
@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    if book.stock <= 0:
        messages.error(request, f'"{book.title}" no está disponible en este momento.')
        return redirect(request.META.get('HTTP_REFERER', 'book_list'))

    cart = _get_user_cart(request.user)

    with transaction.atomic():
        item, created = CartItem.objects.select_for_update().get_or_create(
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

            cart.save(update_fields=['updated_at'])
            messages.success(
                request,
                f'Se incrementó la cantidad de "{book.title}" en tu carrito (total: {item.quantity}).',
            )
        else:
            cart.save(update_fields=['updated_at'])
            messages.success(request, f'"{book.title}" se agregó correctamente a tu carrito.')

    return redirect(request.META.get('HTTP_REFERER', 'book_list'))


@login_required(login_url='accounts:login')
@require_POST
def cart_update_quantity(request, item_id):
    item = _get_owned_cart_item(request.user, item_id)
    book = item.book

    action = request.POST.get('action', '').strip()
    raw_quantity = request.POST.get('quantity', '').strip()

    if action == 'increment':
        new_quantity = item.quantity + 1
    elif action == 'decrement':
        new_quantity = item.quantity - 1
    else:
        try:
            new_quantity = int(raw_quantity)
        except (TypeError, ValueError):
            messages.error(request, 'Ingresa una cantidad numérica válida.')
            return redirect('cart:cart_detail')

    if new_quantity <= 0:
        messages.warning(
            request,
            'La cantidad debe ser mayor que 0. Si deseas quitar el producto, usa el botón Eliminar.',
        )
        return redirect('cart:cart_detail')

    if book.stock <= 0:
        messages.error(request, f'"{book.title}" ya no cuenta con existencias disponibles.')
        return redirect('cart:cart_detail')

    if new_quantity > book.stock:
        messages.warning(
            request,
            f'La cantidad solicitada ({new_quantity}) supera las existencias disponibles de "{book.title}" ({book.stock}).',
        )
        return redirect('cart:cart_detail')

    with transaction.atomic():
        locked_item = get_object_or_404(
            CartItem.objects.select_for_update(),
            pk=item.pk,
            cart__user=request.user,
        )
        locked_item.quantity = new_quantity
        locked_item.save(update_fields=['quantity'])
        locked_item.cart.save(update_fields=['updated_at'])

    messages.success(
        request,
        f'Cantidad de "{book.title}" actualizada a {new_quantity}.',
    )
    return redirect('cart:cart_detail')


@login_required(login_url='accounts:login')
@require_POST
def cart_remove(request, item_id):
    item = _get_owned_cart_item(request.user, item_id)
    book_title = item.book.title

    with transaction.atomic():
        locked_item = get_object_or_404(
            CartItem.objects.select_for_update(),
            pk=item.pk,
            cart__user=request.user,
        )
        cart = locked_item.cart
        locked_item.delete()
        cart.save(update_fields=['updated_at'])

    messages.success(request, f'Se eliminó "{book_title}" de tu carrito.')
    return redirect('cart:cart_detail')