# This file is no longer used since we're using template-based admin functionality
# All admin functions are now handled through custom views and templates

# If you need to use Django admin in the future, uncomment and modify the code below:

# from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
# from .models import CustomUser, Ticket, TicketAttachment, TicketComment

# @admin.register(CustomUser)
# class CustomUserAdmin(UserAdmin):
#     list_display = ['username', 'email', 'role', 'is_active', 'date_joined']
#     list_filter = ['role', 'is_active', 'date_joined']
#     search_fields = ['username', 'email', 'first_name', 'last_name']
#     ordering = ['-date_joined']
    
#     fieldsets = (
#         (None, {'fields': ('username', 'password')}),
#         ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'role')}),
#         ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
#         ('Important dates', {'fields': ('last_login', 'date_joined')}),
#     )
    
#     add_fieldsets = (
#         (None, {
#             'classes': ('wide',),
#             'fields': ('username', 'email', 'password1', 'password2', 'role'),
#         }),
#     )

# @admin.register(Ticket)
# class TicketAdmin(admin.ModelAdmin):
#     list_display = ['title', 'status', 'category', 'created_by', 'assigned_to', 'created_at', 'updated_at']
#     list_filter = ['status', 'category', 'created_at', 'updated_at']
#     search_fields = ['title', 'description', 'created_by__username', 'assigned_to__username']
#     date_hierarchy = 'created_at'
#     readonly_fields = ['created_at', 'updated_at']

# @admin.register(TicketAttachment)
# class TicketAttachmentAdmin(admin.ModelAdmin):
#     list_display = ['ticket', 'uploaded_by', 'file', 'uploaded_at']
#     list_filter = ['uploaded_at']
#     search_fields = ['ticket__title', 'uploaded_by__username']
#     readonly_fields = ['uploaded_at']

# @admin.register(TicketComment)
# class TicketCommentAdmin(admin.ModelAdmin):
#     list_display = ['ticket', 'author', 'content_preview', 'created_at']
#     list_filter = ['created_at']
#     search_fields = ['ticket__title', 'author__username', 'content']
#     readonly_fields = ['created_at']

