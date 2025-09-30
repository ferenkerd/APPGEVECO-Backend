# app/serializers.py

from app.models import *
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.db import IntegrityError, transaction

# Serializador para Currency
class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ['id', 'code', 'name', 'symbol', 'is_active']

# Serializador para CurrencyRate
class CurrencyRateSerializer(serializers.ModelSerializer):
    currency = CurrencySerializer(read_only=True)
    currency_id = serializers.PrimaryKeyRelatedField(queryset=Currency.objects.all(), source='currency', write_only=True)

    class Meta:
        model = CurrencyRate
        fields = ['id', 'currency', 'currency_id', 'rate', 'date', 'source', 'is_active']
from app.models import *

class PrefixInputSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=4, required=False, allow_blank=True,
                                 help_text="Código del prefijo existente (ej: '414').")

    def validate(self, data):
        code = data.get('code')
        if code:
            try:
                data['prefix_instance'] = Prefix.objects.get(code=code) 
            except Prefix.DoesNotExist:
                raise serializers.ValidationError(f"El prefijo con código '{code}' no existe. Por favor, asegúrate de que el prefijo esté registrado.")
        
        return data

class ProfileCreationSerializer(serializers.ModelSerializer):
    prefix_data = PrefixInputSerializer(write_only=True, required=True)
    
    class Meta:
        model = Profile
        fields = [
            'identity_card', 'last_name', 'gender', 
            'contact_phone', 'address', 'prefix_data'
        ]
        extra_kwargs = {
            'identity_card': {'required': True},
            'last_name': {'required': True},
            'gender': {'required': True},
            'contact_phone': {'required': True},
        }

class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
    profile_data = ProfileCreationSerializer(write_only=True, required=True)
    
    job_position_id = serializers.IntegerField(
        write_only=True, required=True, 
        help_text="ID del cargo (JobPosition) al que pertenece el usuario."
    )

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password', 'password2', 
            'profile_data', 'job_position_id'
        )
        extra_kwargs = {
            'username': {'required': True},
            'email': {'required': True},
        }

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Las contraseñas no coinciden."})

        job_position_id = data.get('job_position_id')
        if job_position_id is not None: # Asegurarse de que el ID no sea None
            try:
                # Almacenamos la instancia de JobPosition en los validated_data
                data['job_position_instance'] = JobPosition.objects.get(id=job_position_id)
            except JobPosition.DoesNotExist:
                raise serializers.ValidationError({"job_position_id": f"El cargo con ID '{job_position_id}' no existe. Por favor, seleccione un ID de cargo válido."})
        else:
             raise serializers.ValidationError({"job_position_id": "El ID del cargo es requerido."})
        
        return data

    @transaction.atomic 
    def create(self, validated_data):
        profile_data = validated_data.pop('profile_data')
        job_position_instance = validated_data.pop('job_position_instance')
        password = validated_data.pop('password')
        validated_data.pop('password2') 

        # --- ORDEN CRÍTICO DE CREACIÓN: Profile -> User ---

        # 1. Obtener la instancia de Prefix (ya validada por PrefixInputSerializer)
        # Accedemos a la instancia de prefix que fue guardada en validated_data['prefix_data']['prefix_instance']
        prefix_instance = profile_data.pop('prefix_data')['prefix_instance']
        
        # 2. Crear la instancia de Profile
        try:
            profile = Profile.objects.create(
                prefix=prefix_instance, # Asignamos directamente la instancia de Prefix
                **profile_data          # Pasa el resto de los datos del perfil
            )
        except IntegrityError:
            raise serializers.ValidationError({"profile_data": "Ya existe un perfil con esta Cédula de Identidad."})
        except Exception as e:
            raise serializers.ValidationError({"profile_data": f"Error inesperado al crear el perfil: {e}"})

        # 3. Crear la instancia de User
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=password,
            profile=profile,            
            job_position=job_position_instance 
        )
        return user

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    pass

class UserSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(required=False)
    from app.models import Profile, JobPosition

    # Serializadores anidados para profile y job_position
    class ProfileSerializer(serializers.ModelSerializer):
        class Meta:
            model = Profile
            fields = ['id', 'identity_card', 'last_name', 'gender', 'prefix', 'contact_phone', 'address']

    class JobPositionSerializer(serializers.ModelSerializer):
        class Meta:
            model = JobPosition
            fields = ['id', 'name', 'description']

    profile = ProfileSerializer(read_only=True)
    job_position = JobPositionSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'email', 'profile', 'job_position',
            'is_active', 'is_staff', 'is_superuser',
            'date_joined', 'last_login'
        ]

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ['id', 'name', 'description']
        read_only_fields = ['id']

class ProductSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(required=False)
    class Meta:
        model = Product
        fields = ['id', 'code', 'name', 'purchase_price', 'sale_price', 'stock_quantity', 'category', 'is_active']
        read_only_fields = ['id']

class InventoryAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryAdjustment
        # 'adjusted_by' y 'adjustment_date' se establecerán automáticamente en la vista
        fields = ['id', 'product', 'adjustment_type', 'quantity_change', 'reason', 'adjusted_by', 'adjustment_date']
        read_only_fields = ['id', 'adjusted_by', 'adjustment_date']

    def validate_quantity_change(self, value):
        if value == 0:
            raise serializers.ValidationError("La cantidad de ajuste no puede ser cero.")
        return value

# --- Serializador para búsqueda de cliente por cédula ---
class ClientSerializer(serializers.ModelSerializer):
    identity_card = serializers.CharField(source='profile.identity_card', read_only=True)
    last_name = serializers.CharField(source='profile.last_name', read_only=True)
    gender = serializers.CharField(source='profile.gender', read_only=True)
    contact_phone = serializers.CharField(source='profile.contact_phone', read_only=True)
    address = serializers.CharField(source='profile.address', read_only=True)
    prefix = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = [
            'id', 'first_name', 'last_name', 'identity_card', 'gender',
            'contact_phone', 'address', 'prefix', 'registration_date'
        ]

    def get_prefix(self, obj):
        prefix = obj.profile.prefix
        return {
            "id": prefix.id,
            "code": prefix.code,
            "country": prefix.country,
            "company": prefix.company
        }

# Serializador para Prefix
class PrefixSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prefix
        fields = ['id', 'code', 'country', 'company']

# --- Serializadores para ventas y pagos ---

# Serializador anidado para producto (solo los campos relevantes)
class ProductShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'code', 'sale_price']

class SaleDetailSerializer(serializers.ModelSerializer):
    product = ProductShortSerializer(read_only=True)
    class Meta:
        model = SaleDetail
        fields = ['product', 'product_quantity', 'sale_price_at_time_of_sale', 'applied_discount']


class UserShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name']

class ClientShortSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField()
    last_name = serializers.CharField(source='profile.last_name')
    identity_card = serializers.CharField(source='profile.identity_card')
    class Meta:
        model = Client
        fields = ['id', 'first_name', 'last_name', 'identity_card']


class SaleSerializer(serializers.ModelSerializer):
    payment = serializers.SerializerMethodField(read_only=True)
    def get_payment(self, obj):
        try:
            payment = obj.payment
        except (AttributeError, Payment.DoesNotExist):
            return None
        # Anidar el método de pago
        from .serializers import PaymentMethodSerializer
        payment_method = PaymentMethodSerializer(payment.payment_method).data if payment.payment_method else None
        return {
            'id': payment.id,
            'paid_amount': payment.paid_amount,
            'payment_date': payment.payment_date,
            'payment_method': payment_method,
        }
    delivery_status = serializers.CharField(read_only=True)
    delivered_at = serializers.DateTimeField(read_only=True)
    prefix = serializers.SerializerMethodField(read_only=True)

    def get_prefix(self, obj):
        prefix = obj.client.profile.prefix
        return {
            "id": prefix.id,
            "code": prefix.code,
            "country": prefix.country,
            "company": prefix.company
        }
    status_display = serializers.SerializerMethodField(read_only=True)

    def get_status_display(self, obj):
        return obj.get_status_display()
    contact_phone = serializers.CharField(source='client.profile.contact_phone', read_only=True)

    @transaction.atomic
    def create(self, validated_data):
        print('validated_data:', validated_data)
        request = self.context.get('request')
        if request:
            print('request.data:', request.data)
        details_data = validated_data.pop('details_input', None)
        print('Detalles recibidos en details_input:', details_data)
        if not details_data or not isinstance(details_data, list) or len(details_data) == 0:
            raise serializers.ValidationError({'details': 'Debe registrar al menos un detalle de venta.'})
        sale = Sale.objects.create(**validated_data)
        print('Creada venta:', sale)
        for detail in details_data:
            print('Creando detalle:', detail)
            product_id = detail.pop('product')
            try:
                product_instance = Product.objects.get(pk=product_id)
            except Product.DoesNotExist:
                raise serializers.ValidationError({'details': f'Producto con id {product_id} no existe.'})
            SaleDetail.objects.create(sale=sale, product=product_instance, **detail)
        return sale
    cashier = UserShortSerializer(read_only=True)
    client = ClientShortSerializer(read_only=True)
    client_id = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all(), write_only=True, source='client')
    details = SaleDetailSerializer(source='saledetail_set', many=True, read_only=True)
    details_input = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=True,
        help_text="Lista de detalles de venta (solo para creación)"
    )

    class Meta:
        model = Sale
        fields = ['id', 'cashier', 'client', 'client_id', 'sale_date', 'total_amount', 'status', 'status_display', 'details', 'details_input', 'contact_phone', 'prefix', 'delivery_status', 'delivered_at', 'payment']
        read_only_fields = ['id', 'cashier', 'sale_date', 'details', 'client', 'contact_phone', 'delivery_status', 'delivered_at', 'payment']

class PaymentSerializer(serializers.ModelSerializer):
    paid_by_user = serializers.PrimaryKeyRelatedField(read_only=True)
    class Meta:
        model = Payment
        fields = ['id', 'sale', 'payment_method', 'paid_amount', 'payment_date', 'paid_by', 'paid_by_user']
        read_only_fields = ['id', 'payment_date', 'paid_by', 'paid_by_user']

# Serializador para métodos de pago
class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = ['id', 'name', 'description']