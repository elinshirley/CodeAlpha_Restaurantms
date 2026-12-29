
from rest_framework import serializers
from .models import (
    MenuItem,
    Order,
    RestaurantTable,
    Reservation,
    Inventory
)


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = ['id', 'name', 'description', 'price', 'is_available']


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['total_price', 'created_at', 'status']

    def validate_menu_item(self, menu_item):
        if not menu_item.is_available:
            raise serializers.ValidationError(
                'This menu item is not available.'
            )
        return menu_item


class RestaurantTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = RestaurantTable
        fields = '__all__'


class ReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reservation
        fields = '__all__'
        read_only_fields = ['status']


class InventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Inventory
        fields = '__all__'
