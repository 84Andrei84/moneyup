import os
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from users.models import User

from .models import Collect, Payment, Subscription

PASSWORD = "Str0ngPass!123"


def user_data(username: str = "testuser") -> dict:
    return {
        "username": username,
        "email": f"{username}@example.com",
        "first_name": "Тест",
        "last_name": "Тестов",
        "password": PASSWORD,
    }


def create_user(username: str = "testuser") -> User:
    return User.objects.create_user(**user_data(username))


def collect_data(**overrides) -> dict:
    data = {
        "name": "День рождения",
        "occasion": Collect.Occasion.BIRTHDAY,
        "description": "Собираем на подарок",
        "target_amount": 10000,
        "end_datetime": timezone.now() + timezone.timedelta(days=7),
    }
    data.update(overrides)
    return data


def create_collect(author: User, **overrides) -> Collect:
    return Collect.objects.create(author=author, **collect_data(**overrides))


class CollectModelTests(TestCase):
    def test_str_returns_name(self):
        collect = create_collect(create_user())
        self.assertIn(collect.name, str(collect))

    def test_collected_amount_and_donators(self):
        collect = create_collect(create_user())
        payer = create_user("payer")
        Payment.objects.create(collect=collect, payer=payer, amount=500)
        Payment.objects.create(collect=collect, payer=payer, amount=300)
        Payment.objects.create(
            collect=collect, payer=create_user("payer2"), amount=100,
        )
        self.assertEqual(collect.collected_amount, 900)
        self.assertEqual(collect.count_donators, 2)


class SubscriptionModelTests(TestCase):
    def test_duplicate_subscription_forbidden(self):
        author = create_user("author")
        collect = create_collect(author)
        subscriber = create_user("subscriber")
        Subscription.objects.create(user=subscriber, collect=collect)
        with self.assertRaises(IntegrityError):
            Subscription.objects.create(user=subscriber, collect=collect)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class CoverDeletionTests(TestCase):
    """Картинка удаляется с диска вместе с записью."""

    def test_cover_file_removed_on_delete(self):
        collect = create_collect(create_user())
        collect.cover = SimpleUploadedFile(
            "cover.png", b"\x89PNG\r\n\x1a\n\x00\x00", content_type="image/png",
        )
        collect.save()
        cover_path = collect.cover.path
        self.assertTrue(os.path.exists(cover_path))
        collect.delete()
        self.assertFalse(os.path.exists(cover_path))


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registration_and_token(self):
        response = self.client.post("/api/users/", user_data())
        self.assertEqual(response.status_code, 201)
        token = self.client.post(
            "/api/token/",
            {"username": "testuser", "password": PASSWORD},
        )
        self.assertEqual(token.status_code, 200)
        self.assertIn("access", token.data)


class SubscribeApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = create_user("author")
        self.stranger = create_user("stranger")
        self.collect = create_collect(self.author)
        self.url = f"/api/collects/{self.collect.pk}/subscribe/"

    def test_stranger_can_subscribe(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            Subscription.objects.filter(
                user=self.stranger, collect=self.collect,
            ).count(),
            1,
        )

    def test_resubscribe_does_not_duplicate(self):
        self.client.force_authenticate(self.stranger)
        self.client.post(self.url)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 201)

    def test_author_cannot_subscribe_to_own_collect(self):
        self.client.force_authenticate(self.author)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            Subscription.objects.count(), 0,
        )

    def test_requires_authentication(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 401)


class CollectValidationApiTests(TestCase):
    """Проверяем валидаторы"""

    def setUp(self):
        self.client = APIClient()
        self.author = create_user("author")
        self.client.force_authenticate(self.author)
        self.url = "/api/collects/"

    def test_past_end_datetime_rejected(self):
        data = collect_data(
            end_datetime=timezone.now() - timezone.timedelta(days=1),
        )
        response = self.client.post(self.url, data, format="json")
        self.assertEqual(response.status_code, 400)

    def test_zero_target_amount_rejected(self):
        response = self.client.post(
            self.url, collect_data(target_amount=0), format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_negative_target_amount_rejected(self):
        response = self.client.post(
            self.url, collect_data(target_amount=-100), format="json",
        )
        self.assertEqual(response.status_code, 400)


class PaymentValidationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = create_user("author")
        self.payer = create_user("payer")
        self.collect = create_collect(self.author)
        self.url = f"/api/collects/{self.collect.pk}/payments/"
        self.client.force_authenticate(self.payer)

    def test_zero_amount_rejected(self):
        response = self.client.post(self.url, {"amount": 0}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_negative_amount_rejected(self):
        response = self.client.post(self.url, {"amount": -50}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_valid_payment_created(self):
        response = self.client.post(self.url, {"amount": 150}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.collect.collected_amount, 150)


class TopCollectsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = create_user("author")
        self.rich = create_collect(self.author, name="Популярный")
        for i in range(3):
            Payment.objects.create(
                collect=self.rich,
                payer=create_user(f"payer{i}"),
                amount=100 + i,
            )
        self.poor = create_collect(self.author, name="Пустой")
        self.url = "/api/collects/top/"

    def test_top_orders_by_donators(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.data]
        self.assertEqual(ids[0], self.rich.id)

    def test_cache_invalidated_on_new_payment(self):
        before = self.client.get(self.url).data
        Payment.objects.create(
            collect=self.poor,
            payer=create_user("late_payer"),
            amount=9999,
        )
        after = self.client.get(self.url).data
        self.assertNotEqual(before, after)
