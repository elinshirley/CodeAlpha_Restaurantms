from django.contrib import admin
from .models import (
    MenuItem,
    Order,
    RestaurantTable,
    Reservation,
    Inventory
)

admin.site.register(MenuItem)
admin.site.register(Order)
admin.site.register(RestaurantTable)
admin.site.register(Reservation)
admin.site.register(Inventory)