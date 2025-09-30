from rest_framework.permissions import BasePermission

class IsSuperAdminUser(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.job_position.name == 'Superadministrador'
    

class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        try:
            return request.user.is_authenticated and request.user.job_position.name == 'Administrador'
        except AttributeError:
            return False

class IsWarehouseUser(BasePermission):
    def has_permission(self, request, view):
        try: 
            return request.user.is_authenticated and request.user.job_position.name == 'Almacenista'
        except AttributeError:
            return False

class IsCashierUser(BasePermission):
    def has_permission(self, request, view):
        try:
            return request.user.is_authenticated and request.user.job_position.name == 'Cajero'
        except AttributeError:
            return False