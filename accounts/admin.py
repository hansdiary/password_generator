from django.contrib import admin

from .models import InvitationToken, Role, User


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ["label", "code", "rank"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["full_name", "email", "role", "is_active", "activated_at", "created_at"]
    list_filter = ["role", "is_active"]
    search_fields = ["full_name", "email"]
    # Le hash du mot de passe n'est jamais affiché ni modifiable ici.
    fields = ["full_name", "email", "role", "is_active", "created_by", "created_at", "activated_at"]
    readonly_fields = ["created_by", "created_at", "activated_at"]


@admin.register(InvitationToken)
class InvitationTokenAdmin(admin.ModelAdmin):
    list_display = ["user", "created_at", "expires_at", "used_at", "revoked_at"]
    exclude = ["token_hash"]
    readonly_fields = ["user", "created_at", "expires_at", "used_at", "revoked_at"]

    def has_add_permission(self, request):
        return False
