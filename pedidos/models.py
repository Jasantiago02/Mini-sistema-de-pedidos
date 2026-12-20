from django.db import models
from django.conf import settings
from django.db import models
import random
import string

class Comercio(models.Model):
    nombre=models.CharField(max_length=100)
    slug= models.SlugField(unique=True)
    usuario= models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comercio'
    )
    def __str__(self):
        return self.name

    
class producto(models.Model):
    comercio = models.ForeignKey(
        Comercio, on_delete=models.CASCADE, related_name='productos'
        )
    nombre= models.CharField(max_length=100)
    precio_usd=models.DecimalField(max_digits=5, decimal_places=2)
    foto = models.ImageField(upload_to='productos/', blank=True, null=True)
    disponible= models.models.BooleanField(default=True)

    def __str__(self):
        return f'{self.nombre,}{self.precio_usd}'

class pedido(models.Model):
    estadoRecibido='Recibido'
    estadoPreparando='en-preparacion'
    estadoListo= 'listo'
    estadoEntregado= 'entregado'
    Estados[
        (estadoRecibido='Recibido'),
        (estadoPreparando='en-preparando'),
        (estadoListo= 'listo'),
        (estadoEntregado= 'entregado'),
    ]
    comercio = models.models.ForeignKey(Comercio, on_delete=models.CASCADE,related_name='pedidos')

    numero=models.CharField(max_length=10,unique=True,editable=False)
    nombre-cliente= models.CharField(max_length=50)
    numero-tlf= models.CharField(max_length=12)

    
    
