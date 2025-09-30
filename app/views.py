
from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from app.models import *
from app.serializers import *
from rest_framework import status
from app.permissions import *
from rest_framework.exceptions import ValidationError, PermissionDenied
from django.db import transaction
import requests
from bs4 import BeautifulSoup
from django.contrib.auth import get_user_model

# --- Endpoint para listar roles (JobPosition) ---
class JobPositionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        positions = JobPosition.objects.all()
        data = [
            {
                "id": pos.id,
                "name": pos.name,
                "description": pos.description
            } for pos in positions
        ]
        return Response(data)


class CurrencyRateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rates = CurrencyRate.objects.select_related('currency').all()
        serializer = CurrencyRateSerializer(rates, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CurrencyRateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk=None):
        if pk is None:
            return Response({'error': 'Se requiere el ID de la tasa para actualizar.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            rate = CurrencyRate.objects.get(pk=pk)
        except CurrencyRate.DoesNotExist:
            return Response({'error': 'Tasa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = CurrencyRateSerializer(rate, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk=None):
        if pk is None:
            return Response({'error': 'Se requiere el ID de la tasa para desactivar.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            rate = CurrencyRate.objects.get(pk=pk)
        except CurrencyRate.DoesNotExist:
            return Response({'error': 'Tasa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        rate.is_active = False
        rate.save()
        return Response({'detail': 'Tasa desactivada correctamente.'}, status=status.HTTP_200_OK)

class CurrencyAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        currencies = Currency.objects.all()
        serializer = CurrencySerializer(currencies, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CurrencySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk=None):
        if pk is None:
            return Response({'error': 'Se requiere el ID de la moneda para actualizar.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            currency = Currency.objects.get(pk=pk)
        except Currency.DoesNotExist:
            return Response({'error': 'Moneda no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = CurrencySerializer(currency, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk=None):
        if pk is None:
            return Response({'error': 'Se requiere el ID de la moneda para desactivar.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            currency = Currency.objects.get(pk=pk)
        except Currency.DoesNotExist:
            return Response({'error': 'Moneda no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        currency.is_active = False
        currency.save()
        return Response({'detail': 'Moneda desactivada correctamente.'}, status=status.HTTP_200_OK)

class CustomTokenRefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                refresh = RefreshToken(refresh_token)
                access_token = str(refresh.access_token)
                refresh_token = str(refresh)
                return Response({'access': access_token, 'refresh': refresh_token}, status=status.HTTP_200_OK)
            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'error': 'Refresh token is required'}, status=status.HTTP_400_BAD_REQUEST)

class RegistrationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request):
        # Validar los datos de entrada usando el serializador
        login_serializer = LoginSerializer(data=request.data)
        if not login_serializer.is_valid():
            return Response(login_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        username = login_serializer.validated_data['username']
        password = login_serializer.validated_data['password']

        # Autenticar al usuario
        user = authenticate(username=username, password=password)

        if user:
            # Generar el token
            token_serializer = self.serializer_class(data=request.data)
            if token_serializer.is_valid():
                user_serializer = UserSerializer(user)
                return Response({
                    'access': token_serializer.validated_data['access'],
                    'refresh': token_serializer.validated_data['refresh'],
                    'user': user_serializer.data,
                    'message': 'Inicio de Sesión Exitoso'
                }, status=status.HTTP_200_OK)
            return Response({'error': 'Error al generar el token'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'error': 'Credenciales inválidas'}, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response(status=status.HTTP_400_BAD_REQUEST)



# Vista para listar y crear productos en una sola APIView

class ProductListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    def post(self, request, format=None):
        serializer = ProductSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class InventoryAdjustmentCreateView(APIView):
    permission_classes = [IsAuthenticated, (IsWarehouseUser | IsAdminUser | IsSuperAdminUser)]

    @transaction.atomic
    def post(self, request, format=None):
        serializer = InventoryAdjustmentSerializer(data=request.data)
        if serializer.is_valid():
            product = serializer.validated_data['product']
            quantity_change = serializer.validated_data['quantity_change']

            product.stock_quantity += quantity_change

            if product.stock_quantity < 0:
                raise ValidationError({"quantity_change": "El stock no puede ser negativo."})

            product.save()
            serializer.save(adjusted_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# --- Vista para buscar cliente por cédula ---

# Solo cajero, admin y superadmin pueden acceder
class ClientSearchByCedulaView(APIView):
    permission_classes = [IsAuthenticated, (IsCashierUser | IsAdminUser | IsSuperAdminUser)]

    def get(self, request):
        cedula = request.query_params.get('cedula')
        if not cedula:
            return Response({'error': 'Debe proporcionar el número de cédula en el parámetro "cedula".'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            profile = Profile.objects.get(identity_card=cedula)
            client = Client.objects.get(profile=profile)
        except Profile.DoesNotExist:
            return Response({'error': 'No existe un cliente con esa cédula.'}, status=status.HTTP_404_NOT_FOUND)
        except Client.DoesNotExist:
            return Response({'error': 'No existe un cliente asociado a esa cédula.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ClientSerializer(client)
        return Response(serializer.data, status=status.HTTP_200_OK)

# --- Vista para registrar y editar clientes ---
class ClientCreateUpdateView(APIView):
    permission_classes = [IsAuthenticated, (IsCashierUser | IsAdminUser | IsSuperAdminUser)]

    def post(self, request):
        # Registrar cliente y perfil anidado
        data = request.data.copy()
        profile_data = data.pop('profile', None)
        if not profile_data:
            return Response({'error': 'Debe enviar los datos del perfil en el campo "profile".'}, status=status.HTTP_400_BAD_REQUEST)
        # Validar que la cédula no exista
        if Profile.objects.filter(identity_card=profile_data.get('identity_card')).exists():
            return Response({'error': 'Ya existe un perfil con esa cédula.'}, status=status.HTTP_400_BAD_REQUEST)
        # Convertir prefix a instancia
        prefix_id = profile_data.pop('prefix', None)
        if not prefix_id:
            return Response({'error': 'Debe enviar el id del prefijo en el campo "prefix" dentro de profile.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            prefix_instance = Prefix.objects.get(pk=prefix_id)
        except Prefix.DoesNotExist:
            return Response({'error': 'Prefijo no encontrado.'}, status=status.HTTP_400_BAD_REQUEST)
        profile = Profile.objects.create(prefix=prefix_instance, **profile_data)
        client = Client.objects.create(profile=profile, **data)
        serializer = ClientSerializer(client)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def put(self, request, pk=None):
        # Editar cliente y perfil anidado
        try:
            client = Client.objects.get(pk=pk)
        except Client.DoesNotExist:
            return Response({'error': 'Cliente no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        data = request.data.copy()
        profile_data = data.pop('profile', None)
        # Actualizar datos del cliente
        for attr, value in data.items():
            setattr(client, attr, value)
        client.save()
        # Actualizar datos del perfil si vienen
        if profile_data:
            prefix_id = profile_data.pop('prefix', None)
            if prefix_id:
                try:
                    prefix_instance = Prefix.objects.get(pk=prefix_id)
                    client.profile.prefix = prefix_instance
                except Prefix.DoesNotExist:
                    return Response({'error': 'Prefijo no encontrado.'}, status=status.HTTP_400_BAD_REQUEST)
            for attr, value in profile_data.items():
                setattr(client.profile, attr, value)
            client.profile.save()
        serializer = ClientSerializer(client)
        return Response(serializer.data, status=status.HTTP_200_OK)

# Vista para listar prefijos
class PrefixListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prefixes = Prefix.objects.all()
        serializer = PrefixSerializer(prefixes, many=True)
        return Response(serializer.data)

# Vista para listar categorías de productos

# Vista para listar y crear categorías de productos en una sola APIView

class ProductCategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        categories = ProductCategory.objects.all()
        serializer = ProductCategorySerializer(categories, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ProductCategorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
class PaymentModeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from app.models import BusinessConfig
        mode = BusinessConfig.objects.filter(key="payment_mode").first()
        return Response({"mode": mode.value if mode else "cashier"})

    def post(self, request):
        from app.models import BusinessConfig
        # Solo admin/superadmin pueden cambiar el modo (ID 1 y 2)
        admin_ids = [1, 2]
        user_job_id = getattr(getattr(request.user, "job_position", None), "id", None)
        if user_job_id not in admin_ids:
            return Response({"error": "Solo admin o superadmin pueden cambiar el modo."}, status=403)
        mode = request.data.get("mode")
        if mode not in ["admin", "cashier"]:
            return Response({"error": "Modo inválido. Usa 'admin' o 'cashier'."}, status=400)
        obj, _ = BusinessConfig.objects.get_or_create(key="payment_mode")
        obj.value = mode
        obj.save()
        return Response({"mode": obj.value})

# Vista para crear y listar ventas usando APIView
class SaleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        status_param = request.query_params.get('status')
        cashier_param = request.query_params.get('cashier') or request.query_params.get('user')
        sales = Sale.objects.all()
        if status_param:
            sales = sales.filter(status=status_param)
        if cashier_param:
            sales = sales.filter(cashier_id=cashier_param)
        serializer = SaleSerializer(sales, many=True)
        return Response(serializer.data)

    @transaction.atomic
    def post(self, request):
        serializer = SaleSerializer(data=request.data)
        if serializer.is_valid():
            sale = serializer.save(cashier=request.user)
            # Descontar stock de cada producto vendido
            sale_details = SaleDetail.objects.filter(sale=sale)
            for detail in sale_details:
                product = detail.product
                qty = detail.product_quantity
                if product.stock_quantity < qty:
                    raise ValidationError({"stock_quantity": f"No hay suficiente stock para el producto {product.name}."})
                product.stock_quantity -= qty
                product.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Vista para detalle de venta usando APIView
class SaleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            sale = Sale.objects.get(pk=pk)
        except Sale.DoesNotExist:
            return Response({'error': 'Venta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = SaleSerializer(sale)
        return Response(serializer.data)

# Vista para registrar pago usando APIView
class PaymentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        # Validar modo de cobro
        mode = BusinessConfig.objects.filter(key="payment_mode").first()
        user_role = request.user.job_position.id
        if mode and mode.value == "admin" and user_role != 2:
            return Response({"error": "Solo el administrador puede cobrar en este modo."}, status=403)
        if mode and mode.value == "cashier" and user_role != 4:
            return Response({"error": "Solo el cajero puede cobrar en este modo."}, status=403)
        serializer = PaymentSerializer(data=request.data)
        if serializer.is_valid():
            # Guardar el id del cargo (job_position) que cobró
            paid_by = str(getattr(request.user.job_position, 'id', None))
            payment = serializer.save()
            payment.paid_by = paid_by
            payment.paid_by_user = request.user
            payment.save()
            # Cambiar status de la venta a 'paid'
            sale = payment.sale
            sale.status = 'paid'
            sale.save()
            # Incluir el campo en la respuesta
            response_data = serializer.data
            response_data['paid_by'] = paid_by
            response_data['paid_by_user'] = request.user.id
            return Response(response_data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Vista para listar métodos de pago

# Vista para listar y crear métodos de pago en una sola APIView
class PaymentMethodListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        methods = PaymentMethod.objects.all()
        serializer = PaymentMethodSerializer(methods, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = PaymentMethodSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
 
# --- Vista para ping de autenticación (mantener sesión activa) ---
class AuthPingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"ping": "ok"}, status=status.HTTP_200_OK)

class DolarBCVView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        url_bcv = "https://www.bcv.org.ve/"
        url_mercantil = "https://www.mercantilbanco.com/informacion/tasas,-tarifas-y-comisiones/tasa-mesa-de-cambio"
        valor = None
        fuente = None
        error_bcv = None
        # Primero intenta BCV
        try:
            resp = requests.get(url_bcv, timeout=10, verify=False)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            dolar_div = soup.find("div", id="dolar")
            if dolar_div:
                strong = dolar_div.find("strong")
                if strong:
                    valor = strong.text.strip().replace(".", "").replace(",", ".")
                    if valor:
                        return Response({"usd_bcv": valor, "fuente": "bcv"})
        except Exception as e:
            error_bcv = str(e)
        # Si falla, intenta Mercantil Banco
        try:
            resp = requests.get(url_mercantil, timeout=10, verify=False)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            print("[MERCANTIL] HTML recibido (primeros 500 caracteres):\n", resp.text[:500])
            # Buscar el valor del dólar en el primer <dt>
            import re
            valor = None
            tds = soup.find_all("td")
            for td in tds:
                texto = td.text.strip()
                # Buscar patrón de número con coma decimal (ej: 165,4101)
                match = re.search(r"\d{1,3},\d+", texto)
                if match:
                    valor = match.group(0).replace(".", "").replace(",", ".")
                    print("[MERCANTIL] Valor extraído de td:", valor)
                    return Response({"usd_bcv": valor, "fuente": "mercantil"})
            print("[MERCANTIL] No se encontró el valor del dólar en ninguna fuente.")
            return Response({"error": "No se encontró el valor del dólar en ninguna fuente."}, status=404)
        except Exception as e:
            print(f"[MERCANTIL] Excepción: {str(e)}")
            return Response({"error": f"BCV: {error_bcv if error_bcv else ''} | MERCANTIL: {str(e)}"}, status=500)


    # --- Endpoint público para USDT/VEF desde Binance P2P ---
class UsdtBinanceView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        url = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
        payload = {
            "asset": "USDT",
            "fiat": "VES",
            "merchantCheck": False,
            "page": 1,
            "payTypes": [],
            "publisherType": None,
            "rows": 1,
            "tradeType": "BUY"
        }
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=10, verify=False)
            resp.raise_for_status()
            data = resp.json()
            advs = data.get("data", [])
            if advs:
                price = advs[0]["adv"]["price"]
                return Response({"usdt_binance": price, "fuente": "binance"})
            return Response({"error": "No se encontró el precio USDT en Binance P2P."}, status=404)
        except Exception as e:
            return Response({"error": f"BINANCE: {str(e)}"}, status=500)


# Endpoint para aprobar una venta (admin)
class SaleApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            sale = Sale.objects.get(pk=pk)
        except Sale.DoesNotExist:
            return Response({'error': 'Venta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        # Solo permitir si no está ya pagada o rechazada
        if sale.status == 'paid':
            return Response({'error': 'La venta ya fue aprobada/pagada.'}, status=400)
        if sale.status == 'rejected':
            return Response({'error': 'La venta ya fue rechazada.'}, status=400)

        # Registrar vueltos si vienen en el request
        change_given = request.data.get('change_given')
        if change_given is not None:
            # Si quieres guardar vueltos, deberías tener un campo en Sale o Payment
            sale.change_given = change_given

        sale.status = 'paid'
        sale.save()
        serializer = SaleSerializer(sale)
        return Response(serializer.data, status=status.HTTP_200_OK)

# Endpoint para rechazar una venta (admin)
class SaleRejectView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            sale = Sale.objects.get(pk=pk)
        except Sale.DoesNotExist:
            return Response({'error': 'Venta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        if sale.status == 'rejected':
            return Response({'error': 'La venta ya fue rechazada.'}, status=400)
        if sale.status == 'paid':
            return Response({'error': 'La venta ya fue pagada/aprobada.'}, status=400)

        sale.status = 'rejected'
        sale.save()
        serializer = SaleSerializer(sale)
        return Response(serializer.data, status=status.HTTP_200_OK)
# Endpoint para marcar una venta como entregada
from django.utils import timezone

class SaleDeliverView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            sale = Sale.objects.get(pk=pk)
        except Sale.DoesNotExist:
            return Response({'error': 'Venta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        # Solo permitir si no está ya entregada
        if sale.delivery_status == 'entregado':
            return Response({'error': 'La venta ya fue marcada como entregada.'}, status=400)

        sale.delivery_status = 'entregado'
        sale.delivered_at = timezone.now()
        sale.save()
        serializer = SaleSerializer(sale)
        return Response(serializer.data, status=status.HTTP_200_OK)

class UserListEditAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        User = get_user_model()
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def patch(self, request, pk):
        User = get_user_model()
        try:
            user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({'error': 'Usuario no encontrado.'}, status=404)
        data = request.data.copy()
        profile_data = data.pop('profile', None)
        job_position_id = data.pop('job_position', None)
        serializer = UserSerializer(user, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            if job_position_id is not None:
                from app.models import JobPosition
                try:
                    job_position = JobPosition.objects.get(pk=job_position_id)
                    user.job_position = job_position
                except JobPosition.DoesNotExist:
                    return Response({'error': 'JobPosition no encontrado.'}, status=400)
            if profile_data:
                profile = user.profile
                prefix_id = profile_data.pop('prefix', None)
                if prefix_id is not None:
                    from app.models import Prefix
                    try:
                        prefix_instance = Prefix.objects.get(pk=prefix_id)
                        profile.prefix = prefix_instance
                    except Prefix.DoesNotExist:
                        return Response({'error': 'Prefix no encontrado.'}, status=400)
                for attr, value in profile_data.items():
                    setattr(profile, attr, value)
                profile.save()
            user.save()
            return Response(UserSerializer(user).data)
        return Response(serializer.errors, status=400)

# Vista para editar productos por id usando PATCH
from app.serializers import ProductSerializer
from app.models import Product

class ProductEditAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({'error': 'Producto no encontrado.'}, status=404)
        serializer = ProductSerializer(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)