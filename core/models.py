from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
import random
import string
import os


class Profile(models.Model):
    ROLE_CHOICES = (
        ('faculty', 'Faculty'),
        ('student', 'Student'),
        ('admin', 'Admin'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    department = models.CharField(max_length=100, blank=True)
    student_id = models.CharField(max_length=20, blank=True)
    avatar_color = models.CharField(max_length=7, default='#6366f1')

    def __str__(self):
        return f"{self.user.username} ({self.role})"


@receiver(post_save, sender=User)
def create_or_save_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        Profile.objects.get_or_create(user=instance)


class MakeUpClass(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open for Registration'),
        ('closed', 'Closed'),
        ('completed', 'Completed'),
    )
    faculty = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_classes')
    subject = models.CharField(max_length=200)
    date = models.DateField()
    time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    room = models.CharField(max_length=100)
    max_students = models.PositiveIntegerField(default=30)
    remedial_code = models.CharField(max_length=8, unique=True, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.remedial_code:
            self.remedial_code = self._generate_unique_code()
        super().save(*args, **kwargs)

    def _generate_unique_code(self):
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            if not MakeUpClass.objects.filter(remedial_code=code).exists():
                return code

    @property
    def registered_count(self):
        return self.registrations.filter(status='approved').count()

    @property
    def seats_available(self):
        return self.max_students - self.registered_count

    def __str__(self):
        return f"{self.subject} — {self.date} [{self.remedial_code}]"

    class Meta:
        ordering = ['-date', '-time']
        verbose_name_plural = "Make-Up Classes"


class Registration(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='registrations')
    make_up_class = models.ForeignKey(MakeUpClass, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    reason = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'make_up_class')

    def __str__(self):
        return f"{self.student.username} → {self.make_up_class.subject} [{self.status}]"


class Attendance(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    make_up_class = models.ForeignKey(MakeUpClass, on_delete=models.CASCADE, related_name='attendance_records')
    timestamp = models.DateTimeField(auto_now_add=True)
    face_verified = models.BooleanField(default=False)

    class Meta:
        unique_together = ('student', 'make_up_class')

    def __str__(self):
        return f"{self.student.username} ✓ {self.make_up_class.subject}"


def material_upload_path(instance, filename):
    return os.path.join('materials', str(instance.make_up_class.id), filename)


class Material(models.Model):
    make_up_class = models.ForeignKey(MakeUpClass, on_delete=models.CASCADE, related_name='materials')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=material_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} — {self.make_up_class.subject}"

    @property
    def filename(self):
        return os.path.basename(self.file.name)
