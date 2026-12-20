from django.shortcuts import render
import hashlib
import hmac
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .models import Comercio, ItemPedido, Pedido, Producto

def menu_comercio(request, slug):
    comercio = get_object_or_404(Comercio, slug=slug)
    productos = comercio.productos.filter(disponible=True)
    return render(request,'pedido/menu.html',{
        'comercio': comercio,
        'productos': productos,
        'tasa_bs': settings.TASA_BS,
    })

@require_POST
def confirmar_pedido(request, slug):
    comercio = get_object_or_404(Comercio, slug=slug)
    nombre = request.POST.get('cliente_nombre','').strip()
    telefono = request.POST.get('cliente_telefono','').strip()

    if not nombre or not telefono:
        return redirect('menu_comercio', slug=slug)
    
    items_a_crear = []
    total = Decimal('0.00')

    for producto in comercio.productos.filter(disponible=True):
        cantidad_str = request.POST.get(f'cantidad_{producto.id}', '0').strip()
        try:
            cantidad = int(cantidad_str)
        except ValueError:
            cantidad = 0

        if cantidad > 0:
            total += producto.precio_usd * cantidad
            items_a_crear.append((producto, cantidad))

    if not items_a_crear:
        return redirect('menu_comercio', slug=slug)

    with transaction.atomic():
        pedido = Pedido.objects.create(
            comercio=comercio,
            cliente_nombre=nombre,
            cliente_telefono=telefono,
            total_usd=total,
            )
        for producto, cantidad, in items_a_crear:
            ItemPedido.objects.create(
                pedido=pedido,
                producto=producto,
                cantidad=cantidad,
                precio_usd=producto.precio_usd,
            )
    return redirect('estado_pedido', numero=pedido.numero)

def estado_pedido(request, numero):
    pedido = get_object_or_404(Pedido, numero=numero)
    return render(request, 'pedidos/estado.html', {
        'pedido': pedido,
        'total_bs': pedido.total_usd * Decimal(str(settings.TASA_BS)),
        'tasa_bs': settings.TASA_BS,
    })

def estado_pedido_json(request, numero):
    pedido = get_object_or_404(Pedido, numero=numero)
    return JsonResponse({
        'numero': pedido.numero,
        'estado': pedido.estado,
        'estado_display': pedido.get_estado_display(),
        'pagado': pedido.pagado,
    })

#--------------- Panel comercio -----------------

def panel_pedidos(request):
    comercio = getattr(request.user, 'comercio', None)
    if comercio is None:
         return render(request, 'pedidos/sin_comercio         .html', status=403)

    pedidos = comercio.pedidos.all().order_by('-creado_en')
    return render(request, 'pedidos/panel.html',{
        'comercio': comercio,
        'pedidos': pedidos,
        'estados': Pedido.ESTADOS
    })

@login_required
@require_POST

def cambiar_estado(request, pk):
    comercio = getattr(request.user, 'comercio', None)
    if comercio is None:
        return JsonResponse({'error': 'Sin comercio'}, status=403)
    
    pedido = get_object_or_404(Pedido, pk=pk, comercio=comercio)
    nuevo_estado = request.POST.get('estado')

    estados_validos = dict(Pedido.ESTADOS)
    if nuevo_estado not in estados_validos:
        return JsonResponse({'error': 'Estado inválido'}, status=400)

    pedido.estado = nuevo_estado
    pedido.save(update_fields=['estado'])
    return redirect('panel_pedidos')


# Pasarela de pago simulada

@csrf_exempt
@require_POST

def pago_notificacion(request):
    firma_recibida = request.headers.get('X-Firma', '')
    secreto = settings.PAGO_SECRET_KEY.encode()
    firma_esperada = hmac.new(secreto, request.body, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(firma_recibida, firma_esperada):
        return JsonResponse({'error': 'Firma inválida'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'error': 'JSON inválido'}, status=400)

    pedido_ref = data.get('pedido')
    referencia = data.get('referencia')
    monto_raw = data.get('monto')

    if pedido_ref is None or not referencia or monto_raw is None:
        return JsonResponse({'error': 'Faltan campos'}, status=400)

    # Buscar pedido por número o por id
    try:
        pedido = Pedido.objects.get(numero=str(pedido_ref))
    except Pedido.DoesNotExist:
        try:
            pedido = Pedido.objects.get(pk=int(pedido_ref))
        except (ValueError, Pedido.DoesNotExist):
            return JsonResponse({'error': 'Pedido no encontrado'}, status=404)

    try:
        monto = Decimal(str(monto_raw))
    except (InvalidOperation, ValueError):
        return JsonResponse({'error': 'Monto inválido'}, status=400)

    if monto != pedido.total_usd:
        return JsonResponse({'error': 'Monto no coincide'}, status=400)

    with transaction.atomic():
        # Idempotencia: si ya se pagó con la misma referencia, no duplicar ni dar error
        if pedido.pagado and pedido.referencia_pago == referencia:
            return JsonResponse({'ok': True, 'mensaje': 'Notificación ya procesada'}, status=200)

        # Si la referencia ya fue usada en OTRO pedido
        if Pedido.objects.filter(referencia_pago=referencia).exclude(pk=pedido.pk).exists():
            return JsonResponse({'error': 'Referencia duplicada en otro pedido'}, status=409)

        pedido.pagado = True
        pedido.referencia_pago = referencia
        pedido.save(update_fields=['pagado', 'referencia_pago'])

    return JsonResponse({'ok': True, 'pedido': pedido.numero, 'pagado': True}, status=200)