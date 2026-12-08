import random

from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.utils import timezone

from collects.models import Collect, Payment, Subscription
from users.models import User

FIRST_NAMES = [
    "Анна", "Борис", "Вера", "Григорий", "Дарья", "Егор", "Жанна",
    "Захар", "Ирина", "Кирилл", "Лариса", "Максим", "Надежда", "Олег",
]
LAST_NAMES = [
    "Александров", "Борисова", "Волков", "Гусева", "Дмитриев", "Ершова",
    "Жуков", "Зайцева", "Иванов", "Козлов", "Лебедева", "Морозов",
]
DESCRIPTIONS = [
    "Собираем на подарок, любая сумма важна!",
    "Помогите воплотить мечту в реальность.",
    "Присоединяйтесь к поздравлению, будем рады каждому.",
    "Небольшой вклад — большой результат.",
]

# поводы берём из модели
OCCASIONS = [choice for choice, _ in Collect.Occasion.choices]


class Command(BaseCommand):
    help = "Генерирует моковые данные: пользователей, сборы и платежи."

    def add_arguments(self, parser):
        parser.add_argument("--users", type=int, default=100)
        parser.add_argument("--collects", type=int, default=500)
        parser.add_argument("--payments", type=int, default=5000)

    def handle(self, *args, **options):
        n_users = options["users"]
        n_collects = options["collects"]
        n_payments = options["payments"]

        users = self._create_users(n_users)
        collects = self._create_collects(users, n_collects)
        self._create_payments(users, collects, n_payments)
        self._create_subscriptions(users, collects)

        cache.delete("top_collects")

        self.stdout.write(self.style.SUCCESS(
            f"Готово: {n_users} пользователей, {n_collects} сборов, "
            f"{n_payments} платежей.",
        ))

    def _create_users(self, n_users):
        """Создаёт пользователей одним пакетом (bulk_create)."""
        existing = User.objects.count()
        today = timezone.localdate()
        users = []
        for i in range(existing, existing + n_users):
            first = random.choice(FIRST_NAMES)
            last = random.choice(LAST_NAMES)
            if random.random() > 0.2:
                birth_date = today.replace(
                    year=random.randint(1970, 2005),
                    month=random.randint(1, 12),
                    day=random.randint(1, 28),
                )
            else:
                birth_date = None
            users.append(User(
                username=f"user_{i}",
                email=f"user_{i}@example.com",
                first_name=first,
                last_name=last,
                birth_date=birth_date,
            ))
        created = User.objects.bulk_create(users, batch_size=500)
        # задаём единый пароль, чтобы можно было зайти под любым моковым юзером
        for u in created:
            u.set_password("Str0ngPass!123")
        User.objects.bulk_update(created, ["password"], batch_size=500)
        self.stdout.write(f"Пользователей создано: {len(created)}")
        return created

    def _create_collects(self, users, n_collects):
        """Создаёт сборы с рандомными поводами, автором и датами."""
        now = timezone.now()
        collects = []
        for i in range(n_collects):
            author = random.choice(users)
            occasion = random.choice(OCCASIONS)
            end = now + timezone.timedelta(
                days=random.randint(1, 90),
            ) if random.random() > 0.1 else now - timezone.timedelta(
                days=random.randint(1, 30),
            )
            collects.append(Collect(
                author=author,
                name=f"Сбор №{i + 1} — {occasion}",
                occasion=occasion,
                description=random.choice(DESCRIPTIONS),
                target_amount=random.choice([10000, 25000, 50000, 100000]),
                end_datetime=end,
            ))
        created = Collect.objects.bulk_create(collects, batch_size=500)
        self.stdout.write(f"Сборов создано: {len(created)}")
        return created

    def _create_payments(self, users, collects, n_payments):
        """Создаёт платежи. Донатер не совпадает с автором сбора."""
        payments = []
        for _ in range(n_payments):
            collect = random.choice(collects)
            payer = random.choice(users)
            while payer == collect.author:
                payer = random.choice(users)
            payments.append(Payment(
                collect=collect,
                payer=payer,
                amount=random.randint(100, 5000),
            ))
        created = Payment.objects.bulk_create(payments, batch_size=1000)
        self.stdout.write(f"Платежей создано: {len(created)}")
        return created

    def _create_subscriptions(self, users, collects):
        """Подписки: только на чужие сборы, без дублей (ignore_conflicts)."""
        subs = []
        for collect in collects:
            for user in random.sample(
                [u for u in users if u != collect.author],
                k=min(5, len(users) - 1),
            ):
                subs.append(Subscription(user=user, collect=collect))
        created = Subscription.objects.bulk_create(
            subs, batch_size=1000, ignore_conflicts=True,
        )
        self.stdout.write(f"Подписок создано: {len(created)}")
        return created
