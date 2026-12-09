from celery import shared_task
from django.core.mail import send_mail


@shared_task
def send_collect_created_email(collect_id):
    from collects.models import Collect

    try:
        collect = Collect.objects.get(pk=collect_id)
    except Collect.DoesNotExist:
        return
    send_mail(
        subject=f"Сбор «{collect.name}» создан",
        message=(
            f"Здравствуйте, "
            f"{collect.author.get_full_name() or collect.author.username}!\n\n"
            f"Ваш групповой сбор «{collect.name}» успешно создан.\n"
            f"Повод: {collect.get_occasion_display()}\n"
            f"Планируемая сумма: {collect.target_amount or 'без верхней границы'}\n"
        ),
        from_email=None,
        recipient_list=[collect.author.email],
        fail_silently=True,
    )


@shared_task
def send_payment_email(payment_id):
    from collects.models import Payment

    try:
        payment = Payment.objects.get(pk=payment_id)
    except Payment.DoesNotExist:
        return
    send_mail(
        subject=f"Платёж по сбору «{payment.collect.name}» отправлен",
        message=(
            f"Здравствуйте, "
            f"{payment.payer.get_full_name() or payment.payer.username}!\n\n"
            f"Ваш платёж на сумму {payment.amount} по сбору "
            f"«{payment.collect.name}» успешно отправлен.\n"
        ),
        from_email=None,
        recipient_list=[payment.payer.email],
        fail_silently=True,
    )
