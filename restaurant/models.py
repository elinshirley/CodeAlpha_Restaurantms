
from django.db import models
from django.core.validators import MinValueValidator


class MenuItem(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    is_available = models.BooleanField(default=True)
    inventory_item = models.ForeignKey(
    'Inventory',
    on_delete=models.SET_NULL,
    null=True,
    blank=True
)

    def __str__(self):
        return self.name


class RestaurantTable(models.Model):
    table_number = models.PositiveIntegerField(unique=True)
    capacity = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"Table {self.table_number}"


class Inventory(models.Model):
    item_name = models.CharField(max_length=100)
    quantity = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=30)

    def __str__(self):
        return self.item_name


class Reservation(models.Model):
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"
    STATUS_CHOICES = [
        (CONFIRMED, "Confirmed"),
        (CANCELLED, "Cancelled"),
    ]

    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=15)
    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.CASCADE
    )
    reservation_date = models.DateField()
    reservation_time = models.TimeField()
    guests = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=CONFIRMED
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["table", "reservation_date", "reservation_time"],
                condition=models.Q(status="Confirmed"),
                name="unique_confirmed_table_reservation"
            )
        ]

    def __str__(self):
        return f"{self.customer_name} - Table {self.table.table_number}"


class Order(models.Model):
    customer_name = models.CharField(max_length=100)
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default="Pending")

    def __str__(self):
        return f"Order {self.id} - {self.customer_name}"
