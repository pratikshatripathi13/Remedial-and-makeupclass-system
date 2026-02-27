import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'remedial_system.settings')
django.setup()

from django.contrib.auth.models import User
from core.models import Profile

for u, role in [('test_student', 'student'), ('test_faculty', 'faculty'), ('test_admin', 'admin')]:
    user, created = User.objects.get_or_create(username=u)
    if created:
        user.set_password('pw')
        user.save()
    Profile.objects.update_or_create(user=user, defaults={'role': role})
    
print("Users created: test_student, test_faculty, test_admin (password: pw)")
