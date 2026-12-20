from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Cliente (sin login)
    path('c/<slug:slug>/', views.menu_comercio, name='menu_comercio'),
    path('c/<slug:slug>/confirmar/', views.confirmar_pedido, name='confirmar_pedido'),
    path('pedido/<str:numero>/', views.estado_pedido, name='estado_pedido'),
    path('pedido/<str:numero>/estado.json', views.estado_pedido_json, name='estado_pedido_json'),

    # Panel del comercio (con login)
    path('panel/login/', auth_views.LoginView.as_view(
        template_name='pedidos/login.html'
    ), name='login'),
    path('panel/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('panel/', views.panel_pedidos, name='panel_pedidos'),
    path('panel/pedido/<int:pk>/estado/', views.cambiar_estado, name='cambiar_estado'),

    # Pasarela de pago simulada
    path('api/pagos/notificacion', views.pago_notificacion, name='pago_notificacion'),
]