from django.urls import path
from .views import (
    MenuListView,
    PlaceOrderView,
    ReserveTableView,
    InventoryUpdateView,
    TableListView,
    InventoryListView
)

urlpatterns = [
    path('menu/', MenuListView.as_view()),
    path('orders/', PlaceOrderView.as_view()),
    path('reservations/', ReserveTableView.as_view()),
    path('inventory/', InventoryListView.as_view()),
    path('inventory/<int:pk>/', InventoryUpdateView.as_view()),
    path('tables/', TableListView.as_view()),
]