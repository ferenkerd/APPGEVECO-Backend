from django.contrib import admin
from .models import (
    JobPosition, Prefix, Profile, User, Client, ProductCategory, Product,
    InventoryAdjustment, Sale, SaleDetail, Promotion, ProductPromotion,
    PaymentMethod, Payment, FrequentClient, Return, ReturnDetail, Audit, BusinessConfig
)

admin.site.register(JobPosition)
admin.site.register(Prefix)
admin.site.register(Profile)
admin.site.register(User)
admin.site.register(Client)
admin.site.register(ProductCategory)
admin.site.register(Product)
admin.site.register(InventoryAdjustment)
admin.site.register(Sale)
admin.site.register(SaleDetail)
admin.site.register(Promotion)
admin.site.register(ProductPromotion)
admin.site.register(PaymentMethod)
admin.site.register(Payment)
admin.site.register(FrequentClient)
admin.site.register(Return)
admin.site.register(ReturnDetail)
admin.site.register(Audit)
admin.site.register(BusinessConfig)