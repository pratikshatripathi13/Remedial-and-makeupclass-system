from django.contrib import admin
from .models import Profile, MakeUpClass, Registration, Attendance, Material

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'department', 'student_id')
    list_filter = ('role', 'department')
    search_fields = ('user__username', 'user__email', 'student_id')

@admin.register(MakeUpClass)
class MakeUpClassAdmin(admin.ModelAdmin):
    list_display = ('subject', 'faculty', 'date', 'time', 'status', 'remedial_code', 'registered_count')
    list_filter = ('status', 'date')
    search_fields = ('subject', 'remedial_code')
    readonly_fields = ('remedial_code',)

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('student', 'make_up_class', 'status', 'applied_at')
    list_filter = ('status',)
    search_fields = ('student__username', 'make_up_class__subject')

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'make_up_class', 'timestamp', 'face_verified')
    list_filter = ('timestamp',)

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'make_up_class', 'uploaded_by', 'uploaded_at')
