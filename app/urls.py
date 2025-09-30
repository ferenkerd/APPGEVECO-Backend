# app/urls.py
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from app.views import *
from app.views import UsdtBinanceView
from app.views import UserListEditAPIView
from app.views import ProductEditAPIView
from app.views import CurrencyAPIView
from app.views import CurrencyRateAPIView
from app.views import JobPositionListView

urlpatterns = [
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/register/', RegistrationView.as_view(), name='register'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('inventory/adjust/', InventoryAdjustmentCreateView.as_view(), name='inventory-adjust'),
    path('clients/search-by-cedula/', ClientSearchByCedulaView.as_view(), name='client-search-by-cedula'),
    path('clients/register/', ClientCreateUpdateView.as_view(), name='client-register'),
    path('clients/<int:pk>/edit/', ClientCreateUpdateView.as_view(), name='client-edit'),
    path('prefixes/', PrefixListView.as_view(), name='prefix-list'),
    path('categories/', ProductCategoryListCreateView.as_view(), name='category-list-create'),
    path('products/', ProductListCreateView.as_view(), name='product-list-create'),
    path('products/<int:pk>/', ProductEditAPIView.as_view()),  # Endpoint para editar producto por id
    path('business/payment-mode/', PaymentModeView.as_view(), name='payment-mode'),
    path('sales/', SaleListCreateView.as_view(), name='sale-list-create'),
    path('sales/<int:pk>/', SaleDetailView.as_view(), name='sale-detail'),
    path('sales/<int:pk>/deliver/', SaleDeliverView.as_view(), name='sale-deliver'),
    path('sales/<int:pk>/approve/', SaleApproveView.as_view(), name='sale-approve'),
    path('sales/<int:pk>/reject/', SaleRejectView.as_view(), name='sale-reject'),
    path('payments/', PaymentCreateView.as_view(), name='payment-create'),
    path('payment-methods/', PaymentMethodListCreateView.as_view(), name='payment-method-list'),
    path('auth/ping/', AuthPingView.as_view(), name='auth-ping'),
    path('dolar-bcv/', DolarBCVView.as_view(), name='dolar-bcv'),
    path('usdt-binance/', UsdtBinanceView.as_view(), name='usdt-binance'),
    path('usuarios/', UserListEditAPIView.as_view()),           # Listar usuarios (GET)
    path('usuarios/<int:pk>/', UserListEditAPIView.as_view()), # Editar usuario (PATCH)
    path('currencies/', CurrencyAPIView.as_view(), name='currency-list-create'),
    path('currencies/<int:pk>/', CurrencyAPIView.as_view(), name='currency-detail'),
    path('currency-rates/', CurrencyRateAPIView.as_view(), name='currencyrate-list-create'),
    path('currency-rates/<int:pk>/', CurrencyRateAPIView.as_view(), name='currencyrate-detail'),
    path('job-positions/', JobPositionListView.as_view(), name='job-position-list'),
]