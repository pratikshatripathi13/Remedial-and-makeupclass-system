import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'remedial_system.settings')
django.setup()

from django.contrib.auth.models import User
from core.models import Profile

def create_user(username, password, first_name, last_name, role, dept):
    if User.objects.filter(username=username).exists():
        print(f'  [skip] {username} already exists')
        return
    u = User.objects.create_user(username, f'{username}@university.edu', password)
    u.first_name = first_name
    u.last_name = last_name
    u.save()
    p, _ = Profile.objects.get_or_create(user=u)
    p.role = role
    p.department = dept
    p.save()
    print(f'  [ok] Created {role}: {username} / {password}')

if __name__ == '__main__':
    print('Seeding database...')
    create_user('admin1',   'admin123',   'Super', 'Admin',   'admin',   'Administration')
    create_user('faculty1', 'faculty123', 'Dr. James', 'Lee',  'faculty', 'Computer Science')
    create_user('faculty2', 'faculty123', 'Prof. Sara', 'Khan','faculty', 'Mathematics')
    create_user('student1', 'student123', 'Alice',  'Johnson', 'student', 'Computer Science')
    create_user('student2', 'student123', 'Bob',    'Smith',   'student', 'Mathematics')
    create_user('student3', 'student123', 'Claire', 'Davis',   'student', 'Computer Science')
    print('Done! ✅')
