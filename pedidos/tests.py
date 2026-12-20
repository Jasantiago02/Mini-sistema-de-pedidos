import hashlib
import hmac
import json
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Comercio, Pedido

User = get_user_model()


@override_settings(PAGO_SECRET_KEY='test_secret_key')
class PagoNotificacionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='c1', password='pass')
        self.comercio = Comercio.objects.create(
            nombre='Comercio Test', slug='comercio-test', usuario=self.user
        )
        self.pedido = Pedido.objects.create(
            comercio=self.comercio,
            nombre_cliente='Ana',
            numero_tlf='123',
            total_usd=Decimal('10.50'),
        )
        self.url = reverse('pago_notificacion')

    def _firmar(self, body: bytes) -> str:
        return hmac.new(
            settings.PAGO_SECRET_KEY.encode(), body, hashlib.sha256
        ).hexdigest()

    def _post(self, payload: dict, firma: str):
        body = json.dumps(payload).encode('utf-8')
        return self.client.post(
            self.url,
            data=body,
            content_type='application/json',
            HTTP_X_FIRMA=firma,
        )

    def test_firma_valida_marca_pagado(self):
        payload = {
            'pedido': self.pedido.numero,
            'referencia': 'REF-001',
            'monto': '10.50',
        }
        body = json.dumps(payload).encode('utf-8')
        firma = self._firmar(body)
        res = self.client.post(
            self.url, data=body, content_type='application/json', HTTP_X_FIRMA=firma
        )
        self.assertEqual(res.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)
        self.assertEqual(self.pedido.nro_referencia, 'REF-001')

    def test_firma_invalida_rechazada(self):
        payload = {
            'pedido': self.pedido.numero,
            'referencia': 'REF-002',
            'monto': '10.50',
        }
        res = self._post(payload, firma='firma_mala')
        self.assertEqual(res.status_code, 401)
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)

    def test_notificacion_repetida_no_duplica_ni_da_error(self):
        payload = {
            'pedido': self.pedido.numero,
            'referencia': 'REF-003',
            'monto': '10.50',
        }
        body = json.dumps(payload).encode('utf-8')
        firma = self._firmar(body)

        res1 = self.client.post(
            self.url, data=body, content_type='application/json', HTTP_X_FIRMA=firma
        )
        res2 = self.client.post(
            self.url, data=body, content_type='application/json', HTTP_X_FIRMA=firma
        )
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertTrue(self.pedido.pagado)
        self.assertEqual(self.pedido.nro_referencia, 'REF-003')
        self.assertEqual(Pedido.objects.filter(nro_referencia='REF-003').count(), 1)

    def test_monto_no_coincide_rechazado(self):
        payload = {
            'pedido': self.pedido.numero,
            'referencia': 'REF-004',
            'monto': '99.99',
        }
        body = json.dumps(payload).encode('utf-8')
        firma = self._firmar(body)
        res = self.client.post(
            self.url, data=body, content_type='application/json', HTTP_X_FIRMA=firma
        )
        self.assertEqual(res.status_code, 400)
        self.pedido.refresh_from_db()
        self.assertFalse(self.pedido.pagado)