from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('demo-login/<str:role>/', views.demo_login, name='demo_login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # ── Student ───────────────────────────────────────────
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('student/apply/<int:class_id>/', views.apply_for_class, name='apply_for_class'),
    path('student/attendance/', views.mark_attendance, name='mark_attendance'),
    path('student/class/<int:class_id>/', views.student_class_detail, name='student_class_detail'),

    # ── Faculty ───────────────────────────────────────────
    path('faculty/', views.faculty_dashboard, name='faculty_dashboard'),
    path('faculty/schedule/', views.schedule_class, name='schedule_class'),
    path('faculty/class/<int:class_id>/', views.faculty_class_detail, name='faculty_class_detail'),
    path('faculty/approve/<int:reg_id>/', views.approve_registration, name='approve_registration'),
    path('faculty/export/<int:class_id>/', views.export_attendance, name='export_attendance'),

    # ── Admin ─────────────────────────────────────────────
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/role/<int:user_id>/', views.admin_change_role, name='admin_change_role'),
]
