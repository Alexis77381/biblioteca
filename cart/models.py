from decimal import Decimal
from django.conf import settings
from django.db import models
from catalog.models import Book


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart',
        verbose_name='Usuario',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Creado el')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Actualizado el')

    class Meta:
        verbose_name = 'Carrito'
        verbose_name_plural = 'Carritos'

    def __str__(self):
        return f'Carrito de {self.user.username}'

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        return sum((item.subtotal for item in self.items.all()), Decimal('0.00'))


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Carrito',
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='Libro',
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Cantidad')
    price_at_addition = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Precio al agregar',
    )
    added_at = models.DateTimeField(auto_now_add=True, verbose_name='Agregado el')

    class Meta:
        verbose_name = 'Producto en carrito'
        verbose_name_plural = 'Productos en carrito'
        constraints = [
            models.UniqueConstraint(
                fields=['cart', 'book'],
                name='unique_book_per_cart',
            )
        ]

    def __str__(self):
        return f'{self.quantity} x {self.book.title}'

    @property
    def subtotal(self):
        return self.price_at_addition * self.quantity