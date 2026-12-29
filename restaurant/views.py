
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import (
    MenuItem,
    Order,
    RestaurantTable,
    Reservation,
    Inventory
)

from .serializers import (
    MenuItemSerializer,
    OrderSerializer,
    RestaurantTableSerializer,
    ReservationSerializer,
    InventorySerializer
)


# View Menu API
class MenuListView(generics.ListAPIView):
    queryset = MenuItem.objects.filter(is_available=True)
    serializer_class = MenuItemSerializer


# Place Order API

class PlaceOrderView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = OrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        item = serializer.validated_data['menu_item']
        quantity = serializer.validated_data['quantity']
        try:
            item = MenuItem.objects.select_for_update().get(
                pk=item.pk,
                is_available=True
            )
        except MenuItem.DoesNotExist:
            return Response(
                {'menu_item': ['This menu item is not available.']},
                status=status.HTTP_400_BAD_REQUEST
            )

        if item.inventory_item_id:
            inventory_updated = Inventory.objects.filter(
                pk=item.inventory_item_id,
                quantity__gte=quantity
            ).update(quantity=F('quantity') - quantity)
            if not inventory_updated:
                return Response(
                    {'error': 'Insufficient inventory stock.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        order = Order.objects.create(
            customer_name=serializer.validated_data['customer_name'],
            menu_item=item,
            quantity=quantity,
            total_price=item.price * quantity
        )
        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )

# Reserve Table API
class ReserveTableView(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = ReservationSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        table = serializer.validated_data['table']
        date = serializer.validated_data['reservation_date']
        time = serializer.validated_data['reservation_time']
        guests = serializer.validated_data['guests']

        if not table.is_available:
            return Response(
                {'error': 'This table is not available for reservations.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if date < timezone.localdate():
            return Response(
                {'error': 'Reservation date cannot be in the past.'},
                status=400
            )

        if guests < 1 or guests > table.capacity:
            return Response(
                {'error': 'Invalid guest count for this table.'},
                status=400
            )

        if Reservation.objects.filter(
            table=table,
            reservation_date=date,
            reservation_time=time,
            status=Reservation.CONFIRMED
        ).exists():
            return Response(
                {'error': 'Table is already reserved at this time.'},
                status=400
            )

        try:
            with transaction.atomic():
                reservation = serializer.save()
        except IntegrityError:
            return Response(
                {'error': 'Table is already reserved at this time.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ReservationSerializer(reservation).data,
            status=status.HTTP_201_CREATED
        )


# Update Inventory API
class InventoryUpdateView(generics.UpdateAPIView):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer


# View Restaurant Tables
class TableListView(generics.ListAPIView):
    queryset = RestaurantTable.objects.all()
    serializer_class = RestaurantTableSerializer


# View Inventory
class InventoryListView(generics.ListAPIView):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer
