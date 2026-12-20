from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from pedidos.models import Comercio, producto

User = get_user_model()

class Command(BaseCommand):
    help= 'Crea dos comercios con produtos y un usuario por comercio'

    def handle(self, *args, **options):
            datos= [
                {
                'comercio': 'Pizzería El Sol',
                'slug': 'pizzeria-el-sol',
                'username': 'pizzeria',
                'password': 'pizzeria123',
                'productos': [
                    ('Pizza Margarita', Decimal('8.50')),
                    ('Pizza Pepperoni', Decimal('10.00')),
                    ('Refresco 2L', Decimal('2.50')),
                    ],
                },
                {
                    'comercio': 'Burger House',
                    'slug': 'burger-house',
                    'username': 'burger',
                    'password': 'burger123',
                    'productos': [
                        ('Hamburguesa Clásica', Decimal('6.00')),
                        ('Hamburguesa Doble', Decimal('8.50')),
                        ('Papas Fritas', Decimal('3.00')),
                    ],
                },
            ]
            for item in datos:
                usuario, creado = User.objects.get_or_create(
                    username= item['username']
                )
                if creado:
                    usuario. set_password(item['password'])
                    usuario.save()

                comercio, _ = Comercio.objects.get_or_create(
                    slug=item['slug'],
                    defaults= {
                        'nombre': item['comercio'],
                        'usuario': usuario,
                    },
                )
                if comercio.usuario_id != usuario.id:
                    comercio.usuario= usuario
                    comercio.save()
                for nombre, precio in item['productos']:
                    producto.objects.get_or_create(
                        comercio=comercio,
                        nombre=nombre,
                        defaults={
                                  'precio_usd': precio,
                                  'disponible': True,
                                },
                    )
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Comercio Listo {comercio.nombre}'
                        f'(usuario: {usuario.username} / {item['password']})'
                    )
                )