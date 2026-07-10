from django.db import models
from simple_history.models import HistoricalRecords
from django.contrib.auth.models import User
    
class Product(models.Model):
    user_id = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100,default='neutral')
    shop_name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    history = HistoricalRecords()
    
    def __str__(self):
        return self.name

class LoginHistory(models.Model):

    STATUS_CHOICES = (
        ("SUCCESS","Success"),
        ("FAILED","Failed"),
    )   

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    username = models.CharField(max_length=150)
    login_time=models.DateTimeField(auto_now_add=True)
    logout_time=models.DateTimeField(null=True,blank=True)


    status = models.CharField(max_length=10,choices=STATUS_CHOICES,default="SUCCESS")
    failure_reason = models.CharField(max_length=255,blank=True)

    class Meta:
        ordering=["-login_time"]

    def __str__(self):
        return f"{self.username} - {self.status}"
    

