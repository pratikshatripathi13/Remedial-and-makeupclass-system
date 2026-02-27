from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponse
from django.db.models import Count, Q
import csv
import random
from .models import Profile, MakeUpClass, Registration, Attendance, Material
from .forms import LoginForm, MakeUpClassForm, AttendanceCodeForm, MaterialUploadForm, RegistrationApplyForm


# ─────────────────────────── Auth ───────────────────────────
def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    features = [
        {'icon': '🎓', 'title': 'Student Registration', 'desc': 'Browse classes, apply to sessions, and track approval status in real time.'},
        {'icon': '👨‍🏫', 'title': 'Faculty Tools',       'desc': 'Schedule sessions, manage student requests, upload materials, and export attendance.'},
        {'icon': '🛡️',  'title': 'Admin Analytics',    'desc': 'Monitor all sessions, manage user roles, and view live performance charts.'},
        {'icon': '🤖', 'title': 'AI Insights',         'desc': 'Rush prediction, smart scheduling tips, and automated student notifications.'},
    ]
    return render(request, 'core/home.html', {'features': features})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password']
        )
        if user:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'core/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


def demo_login(request, role):
    if role not in ['student', 'faculty', 'admin']:
        return redirect('login')
        
    username = f"demo_{role}"
    user, created = User.objects.get_or_create(username=username)
    if created:
        user.set_password('demo123')
        if role == 'admin':
            user.is_superuser = True
            user.is_staff = True
        user.first_name = "Demo"
        user.last_name = role.capitalize()
        user.save()
        
        Profile.objects.update_or_create(user=user, defaults={'role': role})
        
        # Add a dummy class for faculty or student so it's not totally empty
        if role == 'faculty':
            MakeUpClass.objects.create(
                faculty=user,
                subject='Demo Analytics Class',
                remedial_code='DEMO123',
                date=timezone.now().date(),
                time=timezone.now().time(),
                room='Demo Room 101',
                max_students=30
            )

    login(request, user)
    return redirect('dashboard')


@login_required
def dashboard(request):
    if request.user.is_superuser:
        return redirect('admin_dashboard')
        
    role = request.user.profile.role
    if role == 'faculty':
        return redirect('faculty_dashboard')
    elif role == 'admin':
        return redirect('admin_dashboard')
    return redirect('student_dashboard')


# ─────────────────────────── Student ───────────────────────────
@login_required
def student_dashboard(request):
    if request.user.is_superuser or request.user.profile.role != 'student':
        return redirect('dashboard')
    my_registrations = Registration.objects.filter(student=request.user).select_related('make_up_class')
    available_classes = MakeUpClass.objects.filter(status='open').exclude(
        registrations__student=request.user
    )
    upcoming_today = MakeUpClass.objects.filter(date=timezone.now().date()).filter(
        registrations__student=request.user, registrations__status='approved'
    )
    alert = None
    if upcoming_today.exists():
        c = upcoming_today.first()
        alert = f"Reminder: '{c.subject}' starts at {c.time.strftime('%I:%M %p')} in {c.room}."
    
    return render(request, 'core/student/dashboard.html', {
        'my_registrations': my_registrations,
        'available_classes': available_classes,
        'alert': alert,
    })


@login_required
def apply_for_class(request, class_id):
    if request.user.is_superuser or request.user.profile.role != 'student':
        return redirect('dashboard')
    mc = get_object_or_404(MakeUpClass, id=class_id, status='open')
    if Registration.objects.filter(student=request.user, make_up_class=mc).exists():
        messages.warning(request, 'You have already applied for this class.')
    elif mc.seats_available <= 0:
        messages.error(request, 'No seats available for this class.')
    else:
        Registration.objects.create(student=request.user, make_up_class=mc)
        messages.success(request, f'Applied for "{mc.subject}". Awaiting faculty approval.')
    return redirect('student_dashboard')


@login_required
def mark_attendance(request):
    if request.user.is_superuser or request.user.profile.role != 'student':
        return redirect('dashboard')
    form = AttendanceCodeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code'].strip().upper()
        try:
            mc = MakeUpClass.objects.get(remedial_code=code)
            reg = Registration.objects.filter(student=request.user, make_up_class=mc, status='approved').first()
            if not reg:
                messages.error(request, 'You are not approved for this class, or this code is invalid.')
            elif Attendance.objects.filter(student=request.user, make_up_class=mc).exists():
                messages.warning(request, 'Attendance already recorded for this session.')
            else:
                Attendance.objects.create(student=request.user, make_up_class=mc)
                messages.success(request, f'✅ Attendance marked for "{mc.subject}"!')
                return redirect('student_dashboard')
        except MakeUpClass.DoesNotExist:
            messages.error(request, 'Invalid remedial code.')
    return render(request, 'core/student/mark_attendance.html', {'form': form})


@login_required
def student_class_detail(request, class_id):
    mc = get_object_or_404(MakeUpClass, id=class_id)
    registration = Registration.objects.filter(student=request.user, make_up_class=mc).first()
    materials = mc.materials.all() if registration and registration.status == 'approved' else None
    return render(request, 'core/student/class_detail.html', {
        'mc': mc, 'registration': registration, 'materials': materials
    })


# ─────────────────────────── Faculty ───────────────────────────
def _require_faculty(request):
    return request.user.is_authenticated and request.user.profile.role == 'faculty'


@login_required
def faculty_dashboard(request):
    if not _require_faculty(request):
        return redirect('dashboard')
    classes = request.user.scheduled_classes.all()
    total_students = Registration.objects.filter(make_up_class__faculty=request.user, status='approved').count()
    pending_count = Registration.objects.filter(make_up_class__faculty=request.user, status='pending').count()

    all_open = MakeUpClass.objects.filter(status='open')
    rush = 'Low'
    max_reg = max((c.registered_count for c in all_open), default=0)
    if max_reg > 20: rush = 'High'
    elif max_reg > 10: rush = 'Medium'

    recommendations = [
        "Morning sessions (8–10 AM) see 30% higher attendance.",
        "Smaller batches (≤15) improve interaction quality.",
        "Upload materials before the class for best results.",
        "Friday sessions tend to have lower completion rates.",
    ]
    return render(request, 'core/faculty/dashboard.html', {
        'classes': classes,
        'total_students': total_students,
        'pending_count': pending_count,
        'rush': rush,
        'recommendation': random.choice(recommendations),
    })


@login_required
def schedule_class(request):
    if not _require_faculty(request):
        return redirect('dashboard')
    form = MakeUpClassForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        mc = form.save(commit=False)
        mc.faculty = request.user
        mc.save()
        messages.success(request, f'Session created! Remedial Code: {mc.remedial_code}')
        return redirect('faculty_dashboard')
    return render(request, 'core/faculty/schedule_class.html', {'form': form})


@login_required
def faculty_class_detail(request, class_id):
    if not _require_faculty(request):
        return redirect('dashboard')
    mc = get_object_or_404(MakeUpClass, id=class_id, faculty=request.user)
    registrations = mc.registrations.select_related('student').all()
    attendance = mc.attendance_records.select_related('student').all()
    materials = mc.materials.all()
    mat_form = MaterialUploadForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and 'upload_material' in request.POST and mat_form.is_valid():
        m = mat_form.save(commit=False)
        m.make_up_class = mc
        m.uploaded_by = request.user
        m.save()
        messages.success(request, 'Material uploaded successfully.')
        return redirect('faculty_class_detail', class_id=class_id)
    return render(request, 'core/faculty/class_detail.html', {
        'mc': mc, 'registrations': registrations, 'attendance': attendance,
        'materials': materials, 'mat_form': mat_form,
    })


@login_required
def approve_registration(request, reg_id):
    if not _require_faculty(request):
        return redirect('dashboard')
    reg = get_object_or_404(Registration, id=reg_id, make_up_class__faculty=request.user)
    action = request.POST.get('action')
    if action == 'approve':
        reg.status = 'approved'
        reg.reviewed_at = timezone.now()
        reg.save()
        messages.success(request, f'Approved {reg.student.get_full_name() or reg.student.username}.')
    elif action == 'reject':
        reg.status = 'rejected'
        reg.reviewed_at = timezone.now()
        reg.save()
        messages.warning(request, f'Rejected {reg.student.get_full_name() or reg.student.username}.')
    return redirect('faculty_class_detail', class_id=reg.make_up_class_id)


@login_required
def export_attendance(request, class_id):
    if not _require_faculty(request):
        return redirect('dashboard')
    mc = get_object_or_404(MakeUpClass, id=class_id, faculty=request.user)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{mc.subject}_attendance.csv"'
    writer = csv.writer(response)
    writer.writerow(['Name', 'Username', 'Email', 'Timestamp'])
    for r in mc.attendance_records.select_related('student').all():
        writer.writerow([
            r.student.get_full_name() or r.student.username,
            r.student.username, r.student.email,
            r.timestamp.strftime('%Y-%m-%d %H:%M'),
        ])
    return response


# ─────────────────────────── Admin ───────────────────────────
def _require_admin(request):
    return request.user.is_authenticated and (request.user.is_superuser or request.user.profile.role == 'admin')


@login_required
def admin_dashboard(request):
    if not _require_admin(request):
        return redirect('dashboard')
    total_users = User.objects.count()
    total_classes = MakeUpClass.objects.count()
    total_attendance = Attendance.objects.count()
    total_registrations = Registration.objects.count()
    pending = Registration.objects.filter(status='pending').count()

    # Analytics: classes per faculty
    faculty_data = (
        MakeUpClass.objects.values('faculty__first_name', 'faculty__username')
        .annotate(count=Count('id')).order_by('-count')[:5]
    )
    faculty_labels = [f.get('faculty__first_name') or f['faculty__username'] for f in faculty_data]
    faculty_counts = [f['count'] for f in faculty_data]

    # Active users
    students = Profile.objects.filter(role='student').count()
    faculties = Profile.objects.filter(role='faculty').count()

    # Recent registrations
    recent_regs = Registration.objects.select_related('student', 'make_up_class').order_by('-applied_at')[:6]
    all_users = User.objects.select_related('profile').all().order_by('-date_joined')[:10]

    return render(request, 'core/admin/dashboard.html', {
        'total_users': total_users, 'total_classes': total_classes,
        'total_attendance': total_attendance, 'total_registrations': total_registrations,
        'pending': pending, 'students': students, 'faculties': faculties,
        'recent_regs': recent_regs, 'all_users': all_users,
        'faculty_labels': faculty_labels, 'faculty_counts': faculty_counts,
    })


@login_required
def admin_change_role(request, user_id):
    if not _require_admin(request):
        return redirect('dashboard')
    if request.method == 'POST':
        u = get_object_or_404(User, id=user_id)
        new_role = request.POST.get('role')
        if new_role in ('student', 'faculty', 'admin'):
            u.profile.role = new_role
            u.profile.save()
            messages.success(request, f'{u.username} role changed to {new_role}.')
    return redirect('admin_dashboard')
