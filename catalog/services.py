from django.db import transaction
from django.db.models import F
from .models import Book


class StockError(Exception):
    """Error de negocio cuando no hay stock suficiente o la cantidad es inválida."""


def validate_positive_quantity(quantity):
    if quantity is None or int(quantity) <= 0:
        raise StockError('La cantidad debe ser mayor a 0 y no puede ser negativa.')
    return int(quantity)


def check_book_stock(book, requested_quantity):
    qty = validate_positive_quantity(requested_quantity)
    if book.stock <= 0:
        raise StockError(f'El libro "{book.title}" está agotado.')
    if qty > book.stock:
        raise StockError(
            f'Solo hay {book.stock} unidad(es) disponible(s) de "{book.title}".'
        )
    return qty


@transaction.atomic
def confirm_cart_purchase(cart_items):
    """
    Valida existencias de todos los ítems del carrito y descuenta el stock
    de forma atómica al confirmar una compra.
    """
    items_list = list(cart_items)
    if not items_list:
        raise StockError('Tu carrito está vacío.')

    book_ids = [item.book_id for item in items_list]
    locked_books = {
        b.id: b for b in Book.objects.select_for_update().filter(id__in=book_ids)
    }

    for item in items_list:
        book = locked_books.get(item.book_id)
        if not book:
            raise StockError('Uno de los libros ya no existe en el catálogo.')
        if item.quantity <= 0:
            raise StockError(f'Cantidad inválida para "{book.title}".')
        if book.stock <= 0:
            raise StockError(f'El libro "{book.title}" está agotado.')
        if item.quantity > book.stock:
            raise StockError(
                f'No hay stock suficiente de "{book.title}" (disponibles: {book.stock}, en carrito: {item.quantity}).'
            )

    for item in items_list:
        Book.objects.filter(pk=item.book_id).update(stock=F('stock') - item.quantity)

    return items_list