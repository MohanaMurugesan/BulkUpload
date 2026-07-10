from celery import Celery
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mart.settings')

app=Celery('mart')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()