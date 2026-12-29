from datetime import timedelta
from decimal import Decimal

from django.contrib import admin
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import (
    Inventory,
    MenuItem,
    Order,
    Reservation,
    RestaurantTable,
)


class RestaurantApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.inventory = Inventory.objects.create(
            item_name="Flour",
            quantity=10,
            unit="kg",
        )
        self.menu_item = MenuItem.objects.create(
            name="Bread",
            price=Decimal("12.50"),
            inventory_item=self.inventory,
        )

    def test_order_calculates_total_and_deducts_inventory(self):
        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Ari",
                "menu_item": self.menu_item.pk,
                "quantity": 3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_price"], "37.50")
        self.assertEqual(Inventory.objects.get(pk=self.inventory.pk).quantity, 7)
        self.assertEqual(Order.objects.count(), 1)

    def test_insufficient_inventory_rejects_order_without_side_effects(self):
        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Ari",
                "menu_item": self.menu_item.pk,
                "quantity": 11,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Inventory.objects.get(pk=self.inventory.pk).quantity, 10)
        self.assertEqual(Order.objects.count(), 0)

    def test_order_rejects_missing_or_invalid_fields(self):
        missing_customer = self.client.post(
            "/api/orders/",
            {"menu_item": self.menu_item.pk, "quantity": 1},
            format="json",
        )
        invalid_quantity = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Ari",
                "menu_item": self.menu_item.pk,
                "quantity": "not-a-number",
            },
            format="json",
        )

        self.assertEqual(missing_customer.status_code, 400)
        self.assertIn("customer_name", missing_customer.data)
        self.assertEqual(invalid_quantity.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_unavailable_menu_item_cannot_be_ordered(self):
        self.menu_item.is_available = False
        self.menu_item.save(update_fields=["is_available"])

        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Ari",
                "menu_item": self.menu_item.pk,
                "quantity": 1,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Inventory.objects.get(pk=self.inventory.pk).quantity, 10)
        self.assertEqual(Order.objects.count(), 0)

    def test_reservation_rejects_duplicate_confirmed_table_slot(self):
        table = RestaurantTable.objects.create(table_number=1, capacity=4)
        reservation_data = {
            "customer_name": "Ari",
            "customer_phone": "5551234567",
            "table": table.pk,
            "reservation_date": (timezone.localdate() + timedelta(days=1)).isoformat(),
            "reservation_time": "18:00:00",
            "guests": 2,
        }

        first = self.client.post(
            "/api/reservations/", reservation_data, format="json"
        )
        duplicate = self.client.post(
            "/api/reservations/", reservation_data, format="json"
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_reservation_rejects_past_date_and_over_capacity(self):
        table = RestaurantTable.objects.create(table_number=1, capacity=2)
        base_data = {
            "customer_name": "Ari",
            "customer_phone": "5551234567",
            "table": table.pk,
            "reservation_date": (timezone.localdate() + timedelta(days=1)).isoformat(),
            "reservation_time": "18:00:00",
            "guests": 3,
        }

        over_capacity = self.client.post(
            "/api/reservations/", base_data, format="json"
        )
        base_data["guests"] = 1
        base_data["reservation_date"] = (
            timezone.localdate() - timedelta(days=1)
        ).isoformat()
        past_date = self.client.post(
            "/api/reservations/", base_data, format="json"
        )

        self.assertEqual(over_capacity.status_code, 400)
        self.assertEqual(past_date.status_code, 400)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_unavailable_table_cannot_be_reserved(self):
        table = RestaurantTable.objects.create(
            table_number=1,
            capacity=4,
            is_available=False,
        )
        response = self.client.post(
            "/api/reservations/",
            {
                "customer_name": "Ari",
                "customer_phone": "5551234567",
                "table": table.pk,
                "reservation_date": (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                "reservation_time": "18:00:00",
                "guests": 2,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_database_constraint_prevents_duplicate_confirmed_slots(self):
        table = RestaurantTable.objects.create(table_number=1, capacity=4)
        date = timezone.localdate() + timedelta(days=1)
        Reservation.objects.create(
            customer_name="Ari",
            customer_phone="5551234567",
            table=table,
            reservation_date=date,
            reservation_time="18:00:00",
            guests=2,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Reservation.objects.create(
                    customer_name="Bea",
                    customer_phone="5557654321",
                    table=table,
                    reservation_date=date,
                    reservation_time="18:00:00",
                    guests=2,
                )

    def test_inventory_update_rejects_negative_quantity(self):
        response = self.client.patch(
            f"/api/inventory/{self.inventory.pk}/",
            {"quantity": -1},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Inventory.objects.get(pk=self.inventory.pk).quantity, 10)

    def test_all_required_models_are_registered_in_admin(self):
        for model in (MenuItem, Order, RestaurantTable, Reservation, Inventory):
            with self.subTest(model=model.__name__):
                self.assertIn(model, admin.site._registry)

    def test_read_endpoints_and_supported_http_methods(self):
        unavailable_item = MenuItem.objects.create(
            name="Soup",
            price=Decimal("5.00"),
            is_available=False,
        )
        table = RestaurantTable.objects.create(table_number=1, capacity=4)

        menu_response = self.client.get("/api/menu/")
        tables_response = self.client.get("/api/tables/")
        inventory_response = self.client.get("/api/inventory/")

        self.assertEqual(menu_response.status_code, 200)
        self.assertEqual(len(menu_response.data), 1)
        self.assertNotEqual(menu_response.data[0]["id"], unavailable_item.pk)
        self.assertNotIn("inventory_item", menu_response.data[0])
        self.assertEqual(tables_response.status_code, 200)
        self.assertEqual(tables_response.data[0]["id"], table.pk)
        self.assertEqual(inventory_response.status_code, 200)

        unsupported_methods = (
            self.client.get("/api/orders/"),
            self.client.get("/api/reservations/"),
            self.client.post("/api/menu/", {}, format="json"),
        )
        for response in unsupported_methods:
            with self.subTest(status=response.status_code):
                self.assertEqual(response.status_code, 405)
