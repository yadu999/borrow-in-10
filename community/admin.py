from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Block, Building, Item, LoanRequest, PushSubscription, Report, Resident


@admin.register(Resident)
class ResidentAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Building profile", {"fields": ("display_name", "flat_number", "building")}),)
    list_display = ("username", "display_name", "flat_number", "building", "is_staff")
    list_filter = ("building", "is_staff", "is_active")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("created_at", "reason", "reporter", "reported", "loan")
    list_filter = ("reason", "created_at")
    readonly_fields = ("created_at", "reporter", "reported", "loan", "reason", "details")


admin.site.register((Building, Block, Item, LoanRequest, PushSubscription))
