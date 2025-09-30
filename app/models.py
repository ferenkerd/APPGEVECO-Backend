
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator

# --- Modelo para monedas ---
class Currency(models.Model):

    code = models.CharField(max_length=10, unique=True, help_text="Código de la moneda, ej: USD, VES, COP")
    name = models.CharField(max_length=50, help_text="Nombre de la moneda")
    symbol = models.CharField(max_length=10, help_text="Símbolo, ej: $, Bs, COL$")
    is_active = models.BooleanField(default=True, help_text="Indica si la moneda está activa para uso.")

    def __str__(self):
        return f"{self.code} - {self.name}"

# --- Modelo para tasas de cambio ---
class CurrencyRate(models.Model):

    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    rate = models.DecimalField(max_digits=15, decimal_places=6, help_text="Tasa respecto al USD")
    date = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=50, blank=True, help_text="Fuente de la tasa: manual, API, etc.")
    is_active = models.BooleanField(default=True, help_text="Indica si la tasa está activa para uso.")

    def __str__(self):
        return f"{self.currency.code} - {self.rate} ({self.date:%Y-%m-%d %H:%M})"

class JobPosition(models.Model):
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=200, null=True, blank=True)

    def __str__(self):
        return str(self.id) + " | " +self.name

class Prefix(models.Model):
    code = models.CharField(max_length=4, unique=True)
    country = models.CharField(max_length=50)
    company = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.code} - {self.country} - {self.company}"

class Profile(models.Model):
    identity_card = models.CharField(max_length=9, unique=True)
    last_name = models.CharField(max_length=50)
    gender = models.CharField(max_length=1, choices=[('M', 'Masculino'), ('F', 'Femenino')])
    prefix = models.ForeignKey(Prefix, on_delete=models.CASCADE)
    contact_phone = models.CharField(
        max_length=8,
        validators=[
            RegexValidator(
                regex=r'^\d{7,8}$',
                message="El número de teléfono debe tener entre 7 y 8 dígitos."
            ),
        ]
    )
    address = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.identity_card} - {self.last_name}"


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)

class User(AbstractUser):
    profile = models.OneToOneField('Profile', on_delete=models.CASCADE)
    job_position = models.ForeignKey('JobPosition', on_delete=models.CASCADE)

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.username} - {self.job_position}"

class Client(models.Model):
    profile = models.OneToOneField(Profile, on_delete=models.CASCADE)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    registration_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class ProductCategory(models.Model):
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    code = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=50)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    sale_price = models.DecimalField(max_digits=10, decimal_places=2) 
    stock_quantity = models.IntegerField(default=0)
    category = models.ForeignKey(ProductCategory, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True, help_text="Indica si el producto está habilitado para la venta.")

    def __str__(self):
        return f"{self.code} - {self.name}"

class InventoryAdjustment(models.Model):
    ADJUSTMENT_TYPES = [
        ('error', 'Error de Conteo'),
        ('spoilage', 'Merma'),
        ('other', 'Otro')
    ]
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    adjustment_type = models.CharField(max_length=20, choices=ADJUSTMENT_TYPES)
    quantity_change = models.IntegerField(help_text="Cambio en la cantidad del stock (ej. -5 para 5 mermas)")
    reason = models.TextField(blank=True)
    adjusted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    adjustment_date = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"Ajuste de {self.quantity_change} para {self.product.name}"

class Sale(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('paid', 'Pagada'),
        ('cancelled', 'Cancelada'),
        ('rejected', 'Rechazada'),
    ]

    DELIVERY_STATUS_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('listo', 'Listo'),
        ('entregado', 'Entregado'),
    ]
    cashier = models.ForeignKey(User, on_delete=models.CASCADE)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    sale_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    delivery_status = models.CharField(max_length=15, choices=DELIVERY_STATUS_CHOICES, default='pendiente')
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Sale #{self.id} - {self.sale_date}"

class SaleDetail(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    product_quantity = models.IntegerField()
    sale_price_at_time_of_sale = models.DecimalField(max_digits=10, decimal_places=2)
    applied_discount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = (('sale', 'product'),)

    def __str__(self):
        return f"Sale Detail #{self.id} - Sale #{self.sale.id}"

class Promotion(models.Model):
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    discount_percentage = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.name

class ProductPromotion(models.Model):
    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    class Meta:
        unique_together = (('promotion', 'product'),)

    def __str__(self):
        return f"{self.product.name} - {self.promotion.name}"

class PaymentMethod(models.Model):
    name = models.CharField(max_length=50)
    description = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.name

class Payment(models.Model):

    sale = models.OneToOneField(Sale, on_delete=models.CASCADE)
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Monto en dólares (USD)")
    payment_date = models.DateTimeField(auto_now_add=True)
    paid_by = models.CharField(max_length=20, blank=True, null=True, help_text="Quién cobró: admin o cajero")
    # Nuevos campos para multi-moneda
    currency = models.CharField(max_length=10, default="USD", help_text="Moneda en la que se realizó el pago, ej: USD, VES, COP")
    exchange_rate = models.DecimalField(max_digits=15, decimal_places=6, default=1, help_text="Tasa de cambio usada para convertir de USD a la moneda seleccionada")
    paid_amount_in_currency = models.DecimalField(max_digits=15, decimal_places=2, default=0, help_text="Monto cobrado en la moneda seleccionada")

    def __str__(self):
        return f"Payment #{self.id} - Sale #{self.sale.id}"

class FrequentClient(models.Model):
    client = models.OneToOneField(Client, on_delete=models.CASCADE)
    accumulated_points = models.IntegerField(default=0)
    level = models.CharField(max_length=50, choices=[('Bronce', 'Bronce'), ('Plata', 'Plata'), ('Oro', 'Oro')])

    def __str__(self):
        return f"{self.client.first_name} {self.client.last_name} - {self.level}"

class Return(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE)
    return_date = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=200)

    def __str__(self):
        return f"Return #{self.id} - Sale #{self.sale.id}"

class ReturnDetail(models.Model):
    return_obj = models.ForeignKey(Return, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()

    class Meta:
        unique_together = (('return_obj', 'product'),)

    def __str__(self):
        return f"Return Detail #{self.id} - Return #{self.return_obj.id}"

class Audit(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=200)
    action_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Audit #{self.id} - {self.user.username} - {self.action}"

# Modelo de configuración de negocio
class BusinessConfig(models.Model):
    key = models.CharField(max_length=50, unique=True)
    value = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.key}: {self.value}"
