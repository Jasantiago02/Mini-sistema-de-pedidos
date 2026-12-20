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
    disponible= models.BooleanField(default=True)

    def __str__(self):
        return f'{self.nombre,}{self.precio_usd}'

class pedido(models.Model):
    estadoRecibido='Recibido'
    estadoPreparando='en-preparacion'
    estadoListo= 'listo'
    estadoEntregado= 'entregado'
    Estados=[
        (estadoRecibido,'Recibido'),
        (estadoPreparando,'en-preparando'),
        (estadoListo, 'listo'),
        (estadoEntregado, 'entregado'),
    ]
    comercio = models.ForeignKey(Comercio, on_delete=models.CASCADE,related_name='pedidos')

    numero=models.CharField(max_length=10,unique=True,editable=False)
    nombre_cliente= models.CharField(max_length=50)
    numero_tlf= models.CharField(max_length=12)
    estado= models.CharField( max_length=50,choices=Estados, default=estadoRecibido )
    total_usd = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pagado= models.BooleanField(default=False)
    nro_referencia= models.CharField( max_length=100,unique=True, null=True)
    creado_en= models.DateTimeField(auto_now_add=True)

    def save(self,*args,**kwargs):
        if not self.numero:
            codigo = ''.join(
                random.choices(string.ascii_uppercase + string.digits, k=6)
            )
            self.numero = f'PED-{codigo}'
        super().save(*args,**kwargs)
    def __str__(self):
        return f'{self.numero} - {self.comercio.nombre}'
    
class item_pedido(models.Model):
    pedido= models.ForeignKey( pedido, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(producto, on_delete=models.PROTECT)
    cantidad= models.PositiveIntegerField(default=1)
    precio_unitario= models.DecimalField(max_digits=5, decimal_places=2)

    @property
    def subtotal(self):
        return self.cantidad * self.precio-unitario

    def __str__(self):
        return f'{self.cantidad} x {self.produto.nombre}'
    
