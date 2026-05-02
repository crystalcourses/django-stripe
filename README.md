# Django Shop + Stripe

Django проект (магазин) с подключенной платежной системой Stripe

## Реализовано

- модель товара Item
- страница товара с кнопкой оплаты
- создание Stripe Checkout Session через `/buy/<id>/`
- модель заказа Order с несколькими товарами
- скидки и налоги для заказа
- разные валюты у товаров
- обновление статуса заказа после успешной оплаты
- Django Admin
- переменные окружения через `.env`
- запуск через Docker

## Запуск локально

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Админка
/admin

## Docker сбор
```bash
docker compose up --build
```

## Создание администратора через Docker
```bash
docker compose exec web python manage.py createsuperuser
```
